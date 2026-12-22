"""Proof: the engine runs the checks itself and ties the result to the exact code it saw."""
from __future__ import annotations

import ast
import contextlib
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requirements as req
from core import DEFAULTS, Project, Refusal, digest, git, log, new_id, now, read_json, write_json

TEST_FILE = re.compile(r"(^|/)(test_[^/]*|[^/]*(\.test|\.spec|_test)\.[^/]+|__tests__/.+|[^/]*Tests?\.(java|kt|cs))$")


def runnable(project: Project, name: str) -> bool:
    """A file the test tool can be pointed at, not a helper next to it. A project's own patterns are taken at their word."""
    return project.is_test(name) and bool(TEST_FILE.search(name) or project.config["tests"] != DEFAULTS["tests"])


def run(project: Project, name: str, check: dict, where: Path, tests: list[str] | None = None) -> dict:
    """Run one check. {junit}, {tests} and {python} are filled in here."""
    command = check.get("only") if tests and check.get("only") else check["run"]
    with tempfile.TemporaryDirectory() as tmp:
        report, steps = Path(tmp) / "junit.xml", Path(tmp) / "steps.jsonl"
        fill = {"junit": str(report), "python": f'"{sys.executable}"', "tests": " ".join(f'"{t}"' for t in tests or [])}
        def put(text):
            for key, value in fill.items():
                text = text.replace("{" + key + "}", value)
            return text
        paths = [str(where), str(where / "src")]
        if where != project.root:
            paths += installed_here(project.root, where, project.config["links"])
        paths.append(os.environ.get("PYTHONPATH", ""))
        env = {**os.environ, "POWERFLOW_STEPS": str(steps), "PYTHONPATH": os.pathsep.join(p for p in paths if p),
               **{k: put(v) for k, v in check.get("env", {}).items()}}
        began = time.monotonic()
        try:
            code, output = shell(put(command), where, env, check.get("timeout", project.config["timeout"]))
        except subprocess.TimeoutExpired as late:
            code, output = 124, f"{late.output}\nStopped after {late.timeout:.0f} s."
        return {"check": name, "run": command, "exit": code, "seconds": round(time.monotonic() - began, 1),
                "tests": read_junit(project, report), "steps": read_steps(steps), "tail": output[-1500:]}


def shell(command: str, where: Path, env: dict, limit: float, words: str = "") -> tuple[int, str]:
    """Run a command line. When it takes too long or is cut off, stop it together with everything it started."""
    windows = os.name == "nt"
    work = subprocess.Popen(command, shell=True, cwd=where, env=env, stdin=subprocess.PIPE if words else subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, start_new_session=not windows)
    try:
        output, _ = work.communicate(words.encode() if words else None, timeout=limit)
    except BaseException as late:
        if windows:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(work.pid)], capture_output=True)
        else:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(work.pid, signal.SIGKILL)
        output, _ = work.communicate()
        if isinstance(late, subprocess.TimeoutExpired):
            late.output = output.decode("utf-8", "replace")
        raise
    return work.returncode, output.decode("utf-8", "replace")


def read_junit(project: Project, path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with contextlib.suppress(ET.ParseError):
        out = []
        for case in ET.parse(path).getroot().iter("testcase"):
            status = "passed"
            if case.find("failure") is not None or case.find("error") is not None:
                status = "failed"
            elif case.find("skipped") is not None:
                status = "skipped"
            name = case.get("name", "")
            extra = " ".join(p.get("value", "") for p in case.iter("property"))
            where = f"{case.get('classname', '')} {name} {extra}"
            out.append({"name": name, "group": case.get("classname", ""), "status": status,
                        "ids": sorted(req.ids_in(project, where))})
        return out
    return []


def read_steps(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []


def prove(project: Project, session: str, intent: str, only: list[str] | None = None) -> dict:
    checks = project.config["checks"]
    if not checks:
        raise Refusal('No checks are set. Add the project\'s test command to .powerflow/config.json, for example '
                      '{"checks": {"test": {"run": "npm test"}}}. Use {junit} where the tool takes a JUnit report '
                      "path, so results can be traced to requirements.")
    unknown = [n for n in only or [] if n not in checks]
    if unknown:
        raise Refusal(f"No check named {', '.join(unknown)}. Known: {', '.join(checks)}.")
    before = project.content()
    results = [run(project, n, c, project.root) for n, c in checks.items() if not only or n in only]
    after = project.content()
    moved = sorted(f for f in {*before, *after} if before.get(f) != after.get(f))
    from learning import reflexes_broken  # reflexes run with every proof
    broken = reflexes_broken(project, None)
    record = {"id": new_id("PRF"), "at": now(), "intent": intent, "fingerprint": digest(after),
              "complete": not only or set(only) == set(checks), "results": results, "reflexes": broken,
              "moved": moved, "head": git(project.root, "rev-parse", "HEAD", check=False) if project.is_git else "",
              "ok": all(r["exit"] == 0 for r in results) and not broken and not moved}
    write_json(project.local / "proofs" / f"{record['id']}.{intent or 'none'}.json", record)
    log(project, "proof", session, intent=intent, id=record["id"], ok=record["ok"], tests=count(record),
        checks={r["check"]: r["exit"] for r in results}, seconds=sum(r["seconds"] for r in results))
    if record["complete"]:
        for path in last_paths(project):
            write_json(path, record)
        found = req.rows(project)
        req.link(found, tests_of(record))
        req.sync(project, found, notes(project))
    return record


def tests_of(record: dict) -> list[dict]:
    return [t for r in record.get("results", []) for t in r["tests"]]


def count(record: dict) -> int:
    return sum(t["status"] == "passed" for t in tests_of(record))


def proofs(project: Project, intent: str) -> list[dict]:
    """All proofs of one request, oldest first. The file name carries the request, so others are not read."""
    found = [read_json(p, {}) for p in (project.local / "proofs").glob(f"PRF-*.{intent}.json")]
    return sorted(found, key=lambda p: p["at"])


def by_id(project: Project, name: str) -> dict:
    return next((read_json(p, {}) for p in (project.local / "proofs").glob(f"{name}.*.json")), {}) if name else {}


def last_paths(project: Project) -> list[Path]:
    """The last full proof of this worktree, and of any worktree for one that has none yet."""
    here = hashlib.sha256(str(project.root).encode()).hexdigest()[:12]
    return [project.local / "last-proof" / f"{here}.json", project.local / "last-proof.json"]


def last_full(project: Project) -> dict:
    return next((r for p in last_paths(project) if (r := read_json(p, {}))), {})


def red(record: dict) -> list[str]:
    """The tests that failed in a proof."""
    return sorted({f"{t['group']} {t['name']}".strip() for t in tests_of(record) if t["status"] == "failed"})


def before_now(project: Project) -> dict:
    """The last proof, if it is about this line of work and not about another branch."""
    last = last_full(project)
    head = last.get("head")
    return {} if head and git(project.root, "merge-base", head, "HEAD", check=False) != head else last


def baseline(project: Project) -> int:
    return count(before_now(project))


def notes(project: Project) -> dict:
    """Evidence for rows that a test can't verify, by requirement ID."""
    return read_json(project.local / "notes.json", {})


@contextlib.contextmanager
def copy_at(project: Project, commit: str):
    """A throwaway checkout of a snapshot, borrowing installed dependencies from the project."""
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            where = Path(tmp) / project.root.name
            # The project's own git hooks have no business in a throwaway copy.
            git(project.root, "-c", f"core.hooksPath={os.devnull}", "worktree", "add", "-q", "--detach", str(where), commit)
            borrowed = []
            try:
                for name in project.config["links"]:
                    source, target = project.root / name, where / name
                    if source.is_dir() and not target.exists():
                        with contextlib.suppress(OSError):  # Windows without the right to link
                            borrowed.append(target)
                            borrow(project.root, source, target)
                yield where
            finally:
                for target in borrowed:  # links only, never what they point to
                    target.unlink() if target.is_symlink() else shutil.rmtree(target, ignore_errors=True)
                git(project.root, "worktree", "remove", "--force", str(where), check=False)
    finally:
        git(project.root, "worktree", "prune", check=False)  # also when it was stopped halfway


def borrow(root: Path, source: Path, target: Path) -> None:
    """Link installed packages into the copy. A package that lives in the project itself points at the copy."""
    if source.name != "node_modules":
        target.symlink_to(source, target_is_directory=True)
        return
    where = target.parent
    for item in source.iterdir():
        inner = list(item.iterdir()) if item.name.startswith("@") and item.is_dir() else [item]
        for package in inner:
            place = target / package.relative_to(source)
            place.parent.mkdir(parents=True, exist_ok=True)
            real = package.resolve()
            own = real.is_relative_to(root) and not real.is_relative_to(source)
            place.symlink_to(where / real.relative_to(root) if own else real, target_is_directory=real.is_dir())


def installed_here(root: Path, where: Path, links: list[str]) -> list[str]:
    """Folders of the project that an editable install put on the Python path, inside the copy."""
    import site
    folders = [Path(p) for p in site.getsitepackages()]
    folders += [p for name in links for p in (root / name).glob("**/site-packages") if name != "node_modules"]
    out = []
    for path in (p for folder in folders for p in folder.glob("*.pth")):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip() and not line.startswith("import") and Path(line).is_relative_to(root):
                out.append(str(where / Path(line).relative_to(root)))
    # Other editable installs map package names to folders in a small module of their own.
    names = {}
    for finder in (p for folder in folders for p in folder.glob("__editable__*.py")):
        found = re.search(r"^MAPPING\b[^=]*= (\{.*\})$", finder.read_text(encoding="utf-8", errors="replace"), flags=re.M)
        with contextlib.suppress(ValueError, SyntaxError):
            names.update(ast.literal_eval(found.group(1)) if found else {})
    shims = where.parent / "packages"
    for name, target in names.items():
        if "." not in name and Path(target).is_relative_to(root):
            shims.mkdir(exist_ok=True)
            with contextlib.suppress(OSError):  # it exists, or Windows without the right to link
                (shims / name).symlink_to(where / Path(target).relative_to(root), target_is_directory=True)
    return [str(shims), *out] if shims.is_dir() else out


def in_a_copy(project: Project, commit: str, files: list[str]) -> list[dict]:
    """Run the request's tests on the code of a snapshot."""
    changed_tests = [f for f in files if project.is_test(f)]
    with copy_at(project, commit) as where:
        for name in changed_tests:
            source, target = project.root / name, where / name
            if source.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
            elif target.is_file():
                target.unlink()
        run_these = [f for f in changed_tests if runnable(project, f) and (project.root / f).is_file()]
        return [run(project, n, c, where, run_these) for n, c in project.config["checks"].items()
                if c.get("counterfactual", True)]
