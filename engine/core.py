"""Shared ground for the PowerFlow engine: paths, git snapshots, settings, the ledger.

Standard library only. Nothing here calls a model.
"""
from __future__ import annotations

import contextlib
import fnmatch
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULTS = {
    "plan": "PLAN.md",
    "track": "plan",            # what a turn that changes files must update: plan | board | either | both | none
    "requirements": "docs/srs",
    "requirement_id": r"SRS-[A-Z][A-Z0-9]*-\d{3,}",
    "checks": {},               # name -> {"run": command, "only": command for {tests}}; {junit} is a report path
    "tests": ["**/tests/**", "**/test/**", "**/__tests__/**", "**/*.test.*", "**/*.spec.*", "**/test_*.py", "**/*_test.*",
              "**/*Test.java", "**/*Tests.cs"],
    "ignore": ["*.lock", "package-lock.json", "dist/**", "build/**"],  # never counted as a surprise
    "links": ["node_modules", ".venv", "venv"],  # borrowed by the throwaway copies the engine tests in
    "small": {"files": 3, "lines": 150},
    "max_workers": 3,
    "worker": "sonnet",
    "agent": "claude -p --permission-mode acceptEdits",
    "private_words": True,
    "lesson_chars": 2400,
    "timeout": 900,
}


# What tools leave behind in any project. Never source, whether or not the project ignores it.
DEBRIS = ("__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".hypothesis")


class Refusal(Exception):
    """The engine says no. The message tells the agent what to do about it."""


# --- git -------------------------------------------------------------------

def git(root: Path, *args: str, env: dict | None = None, check: bool = True) -> str:
    # Without the second setting git diff writes the index, and its lock can stop a git command the user runs.
    done = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", "-c", "diff.autoRefreshIndex=false", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env={**os.environ, **(env or {})})
    if check and done.returncode:
        raise RuntimeError(f"git {args[0]}: {done.stderr.strip()}")
    return done.stdout.strip()


def find_root(start: str | Path) -> Path:
    """The git top level, or the nearest folder holding .powerflow, or the folder itself."""
    start = Path(start).resolve()
    top = git(start, "rev-parse", "--show-toplevel", check=False) if start.is_dir() else ""
    if top:
        return Path(top)
    return next((p for p in (start, *start.parents) if (p / ".powerflow").is_dir()), start)


class Project:
    def __init__(self, start: str | Path = "."):
        self.root = find_root(start)
        self.is_git = bool(git(self.root, "rev-parse", "--git-dir", check=False))
        self.home = self.root / ".powerflow"
        self.config = {**DEFAULTS, **read_json(self.home / "config.json", {})}
        # Worktrees of one repository share what must not be committed.
        main = self.root
        if self.is_git:
            common = Path(git(self.root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
            if common.name == ".git":
                main = common.parent
        self.local = main / ".powerflow" / "local"

    @property
    def active(self) -> bool:
        """PowerFlow is opt-in per project: the plugin stays silent anywhere else."""
        return (self.home / "config.json").is_file()

    @property
    def plan(self) -> Path:
        return self.root / self.config["plan"]

    def init(self) -> bool:
        """Create what is missing. True when the project was not set up before."""
        fresh = not self.active
        write(self.local / ".gitignore", "*\n")  # holds on every branch, also where PowerFlow is not set up
        self.home.mkdir(exist_ok=True)
        for folder in {self.home, self.local.parent}:
            ignore = folder / ".gitignore"
            if not ignore.is_file():
                write(ignore, "# Your words and the working state stay on this machine.\nlocal/\n")
        if fresh:
            checks = guess_checks(self.root)
            write_json(self.home / "config.json", {"track": "plan", "checks": checks})
            self.config["checks"] = checks
        if not (self.home / "PROFILE.md").is_file():
            write(self.home / "PROFILE.md", PROFILE)
        return fresh

    # --- snapshots ---------------------------------------------------------

    @contextlib.contextmanager
    def _index(self, objects: str | None = None):
        """A throwaway index holding the working tree. The real index is never touched."""
        with tempfile.TemporaryDirectory() as tmp:
            env = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
            real = Path(git(self.root, "rev-parse", "--path-format=absolute", "--git-path", "index"))
            if real.is_file():  # start from it, so git re-reads only files that changed
                shutil.copy2(real, env["GIT_INDEX_FILE"])
            if objects is None:
                env["GIT_OBJECT_DIRECTORY"] = tmp
                env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = git(
                    self.root, "rev-parse", "--path-format=absolute", "--git-path", "objects")
            self._add_all(env)
            yield env

    def _add_all(self, env: dict) -> None:
        skip = [f":(exclude,glob)**/{name}/**" for name in DEBRIS]
        while True:
            try:
                git(self.root, "add", "-A", "--", ".", *skip, env=env)
                return
            except RuntimeError as error:  # a nested repository that has no commit yet can't be added
                nested = re.search(r"'(.+?)/?' does not have a commit checked out", str(error))
                if not nested or len(skip) > 20 + len(DEBRIS):
                    raise
                skip.append(f":(exclude){nested.group(1)}")

    def fingerprint(self) -> str:
        """Content hash of the project without the plan, the requirements and PowerFlow's own files."""
        return digest(self.content())

    def product(self) -> str:
        """Content hash of what the user gets: without tests and texts."""
        return digest({k: v for k, v in self.content().items() if not self.is_test(k) and not k.endswith(".md")})

    def content(self) -> dict[str, str]:
        """Every project file with a mark of its content."""
        if not self.is_git:
            return self._walk()
        out = {}
        with self._index() as env:
            listed = git(self.root, "ls-files", "-s", env=env)
        for line in listed.splitlines():
            mark, name = line.split("\t", 1)
            if name == self.config["plan"] or name.startswith((".powerflow/", self.config["requirements"].rstrip("/") + "/")):
                continue
            if mark.startswith("160000"):  # a submodule: git records its commit, not the edits inside it
                inner = Project(self.root / name)
                if inner.root == (self.root / name).resolve():
                    mark += digest(inner.content())
            out[name] = mark
        return out

    def _walk(self) -> dict[str, str]:
        out = {}
        skip = {".git", ".powerflow", "node_modules", ".venv", "venv", "dist", "build", *DEBRIS}
        for base, dirs, files in os.walk(self.root):
            dirs[:] = sorted(d for d in dirs if d not in skip)
            for name in sorted(files):
                path = Path(base) / name
                if path == self.plan:
                    continue
                stat = path.stat()
                out[path.relative_to(self.root).as_posix()] = f"{stat.st_size}|{stat.st_mtime_ns}"
                if len(out) >= 20000:
                    return out
        return out

    def snapshot(self, name: str) -> str:
        """Keep the working tree as a commit under refs/powerflow/, which is never pushed by default."""
        if not self.is_git:
            return ""
        who = {"GIT_AUTHOR_NAME": "PowerFlow", "GIT_AUTHOR_EMAIL": "powerflow@localhost",
               "GIT_COMMITTER_NAME": "PowerFlow", "GIT_COMMITTER_EMAIL": "powerflow@localhost"}
        with self._index(objects="real") as env:
            tree = git(self.root, "write-tree", env=env)
        commit = git(self.root, "commit-tree", tree, "-m", f"powerflow {name}", env=who)
        git(self.root, "update-ref", f"refs/powerflow/{name}", commit)
        return commit

    def changed(self, base: str) -> dict[str, int]:
        """Project files that differ from a snapshot, with the number of changed lines."""
        if not (self.is_git and base):
            return {}
        with self._index() as env:
            tree = git(self.root, "write-tree", env=env)
            rows = git(self.root, "diff", "--numstat", "--no-renames", base, tree, env=env)
        out = {}
        for row in rows.splitlines():
            added, removed, name = row.split("\t", 2)
            out[name.strip('"')] = sum(int(n) for n in (added, removed) if n.isdigit())
        own = (self.config["plan"], ".powerflow/", self.config["requirements"].rstrip("/") + "/")
        return {k: v for k, v in out.items() if not k.startswith(own)}

    def is_test(self, name: str) -> bool:
        return matches(name, self.config["tests"])


def plan_mark(project: Project) -> str:
    return hashlib.sha256(project.plan.read_bytes()).hexdigest() if project.plan.is_file() else ""


def marks(project: Project) -> dict:
    """Where a project stands, to see at the end of a turn what happened to it."""
    return {"mark": project.fingerprint(), "plan": plan_mark(project),
            "head": git(project.root, "rev-parse", "HEAD", check=False) if project.is_git else ""}


# --- files -----------------------------------------------------------------

def digest(content: dict[str, str]) -> str:
    return hashlib.sha256("\n".join(f"{k}|{v}" for k, v in sorted(content.items())).encode()).hexdigest()


def matches(name: str, patterns) -> bool:
    for pattern in patterns:
        pattern = pattern.strip()
        if name == pattern:  # a real path may hold characters that mean something in a pattern: app/[id]/page.tsx
            return True
        if pattern.endswith("/"):
            pattern += "**"
        if fnmatch.fnmatch(name, pattern) or (pattern.startswith("**/") and fnmatch.fnmatch(name, pattern[3:])):
            return True
    return False


def write(path: Path, text: str) -> None:
    """Atomic, UTF-8, LF."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{secrets.token_hex(4)}")
    temp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(temp, path)


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write_json(path: Path, data) -> None:
    write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


@contextlib.contextmanager
def lock(folder: Path, wait: float = 10.0):
    """One writer at a time, on every platform."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / ".lock"
    end = time.monotonic() + wait
    while True:
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            with contextlib.suppress(OSError):
                if time.time() - path.stat().st_mtime > 60:  # left behind by a crash
                    path.unlink()
                    continue
            if time.monotonic() > end:
                raise Refusal("Another session is writing. Try again in a few seconds.")
            time.sleep(0.05)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            path.unlink()


def new_id(prefix: str) -> str:
    """Short and random, so two sessions or two machines never hand out the same one."""
    return f"{prefix}-{secrets.token_hex(3)}"


# --- the ledger --------------------------------------------------------------

def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def log(project: Project, event: str, session: str = "", **data) -> None:
    project.local.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"at": now(), "session": session, "event": event, **data}, ensure_ascii=False) + "\n"
    with lock(project.local), (project.local / "ledger.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(line)


def heard(project: Project, session: str, event: str = "said") -> list[dict]:
    """What the user said (or another event), here and to this session in other projects, oldest first."""
    places = {project.local: project}
    for root in load_session(session).get("roots", []):
        if Path(root).is_dir():
            other = Project(root)
            places.setdefault(other.local, other)
    rows = [r for place in places.values() for r in ledger(place)
            if r["event"] == event and (place is project or r["session"] == session)]
    return sorted(rows, key=lambda r: r["at"])


def ledger(project: Project) -> list[dict]:
    path = project.local / "ledger.jsonl"
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        with contextlib.suppress(json.JSONDecodeError):  # a line cut short by a crash
            rows.append(json.loads(line))
    return rows


# --- sessions ----------------------------------------------------------------

def user_home() -> Path:
    return Path(os.environ.get("POWERFLOW_HOME") or Path.home() / ".powerflow")


def session_path(session: str) -> Path:
    return user_home() / "sessions" / f"{hashlib.sha256(session.encode()).hexdigest()[:16]}.json"


def load_session(session: str) -> dict:
    return read_json(session_path(session), {})


def save_session(session: str, data: dict) -> None:
    write_json(session_path(session), data)


def current_session() -> str:
    """The session a command runs in. Falls back to the one that last started a turn here."""
    known = os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("POWERFLOW_SESSION")
    return known or read_json(user_home() / "last.json", {}).get("session", "terminal")


# --- starting points ----------------------------------------------------------

def guess_checks(root: Path) -> dict:
    """The project's own test command, when it is obvious. Otherwise the agent fills it in."""
    package = read_json(root / "package.json", {})
    uses = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
    if "vitest" in uses:
        run = "npx vitest run --reporter=default --reporter=junit --outputFile.junit={junit}"
        return {"test": {"run": run, "only": run + " {tests}"}}
    if "jest" in uses:
        run = "npx jest --ci"
        if "jest-junit" not in uses:
            return {"test": {"run": run}}
        run += " --reporters=default --reporters=jest-junit"
        return {"test": {"run": run, "only": run + " {tests}", "env": {"JEST_JUNIT_OUTPUT_FILE": "{junit}"}}}
    if "@playwright/test" in uses:
        run = "npx playwright test --reporter=line,junit"
        return {"test": {"run": run, "only": run + " {tests}", "env": {"PLAYWRIGHT_JUNIT_OUTPUT_NAME": "{junit}"}}}
    if (root / "pyproject.toml").is_file() or (root / "pytest.ini").is_file() or any(root.glob("tests/test_*.py")):
        run = "{python} -m pytest -q --junitxml={junit}"
        return {"test": {"run": run, "only": run + " {tests}"}}
    if "node --test" in package.get("scripts", {}).get("test", ""):
        run = "node --test --test-reporter=junit --test-reporter-destination={junit}"
        return {"test": {"run": run, "only": run + " {tests}"}}
    if "no test specified" not in package.get("scripts", {}).get("test", "no test specified"):  # what npm init writes
        return {"test": {"run": "npm test"}}
    return {}


def python_name() -> str:
    return next((n for n in ("python3", "python", "py") if shutil.which(n)), sys.executable)


PROFILE = """# Project profile

Read at the start of every session. Keep it under a page: pointers and rules
that would be costly to miss, not descriptions of the code.

## Direction


## Commands


## Conventions

"""
