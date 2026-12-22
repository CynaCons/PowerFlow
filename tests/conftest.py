import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "engine"))

PLAN = "# Demo\n\n## v0.1 - First\n\n### v0.1.0 - Start (ACTIVE)\n**Goal:** g\n- [ ] one\n- [ ] two\n"
REQUEST = """## Said
Export must work.
## Implied
On every platform.
## Assumed
CSV only.
## Done when
- A file is written.
## Working prompt
Write export() in app.py and prove it.
"""
HEAD = "| ID | Requirement | Type | Source | Priority | Verification criterion | Method | Status | Evidence |\n|---|---|---|---|---|---|---|---|---|\n"


class Repo:
    """A small project driven the way Claude Code drives it: hooks on stdin, flow on the command line."""

    def __init__(self, root: Path, home: Path):
        self.root, self.home, self.session = root, home, "s1"
        self.looks = True  # closing needs an observation. Most tests are about something else

    def env(self):
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "POWERFLOW"))}
        # Python takes a file edited twice in one second for unchanged when its size is the same. Tests are that fast.
        return {**clean, "PYTHONDONTWRITEBYTECODE": "1", "POWERFLOW_HOME": str(self.home), "CLAUDE_CODE_SESSION_ID": self.session,
                "CLAUDE_PROJECT_DIR": str(self.root), "GIT_CONFIG_GLOBAL": os.devnull}

    def git(self, *args):
        done = subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                              capture_output=True, text=True, check=True)
        return done.stdout

    def hook(self, name, **event):
        data = {"session_id": self.session, "cwd": str(self.root), **event}
        done = subprocess.run([sys.executable, str(ROOT / "engine/hooks.py"), name], input=json.dumps(data),
                              capture_output=True, text=True, encoding="utf-8", env=self.env())
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout) if done.stdout else None

    def said(self, words):
        out = self.hook("turn-start", prompt=words)
        return out["hookSpecificOutput"]["additionalContext"] if out else None

    def flow(self, *args, stdin="", ok=True):
        if args[0] == "close" and self.looks:
            subprocess.run([sys.executable, str(ROOT / "engine/flow.py"), "seen", "1", "opened it and saw it"], cwd=self.root,
                           capture_output=True, env=self.env())
        done = subprocess.run([sys.executable, str(ROOT / "engine/flow.py"), *args], input=stdin, cwd=self.root,
                              capture_output=True, text=True, encoding="utf-8", env=self.env())
        assert (done.returncode == 0) == ok, f"exit {done.returncode}\n{done.stdout}\n{done.stderr}"
        return done.stdout + done.stderr

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.root / name).read_text(encoding="utf-8")

    def config(self, **values):
        path = self.root / ".powerflow/config.json"
        path.write_text(json.dumps({**json.loads(path.read_text()), **values}))

    def ledger(self, event=None):
        path = self.root / ".powerflow/local/ledger.jsonl"
        rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []
        return [r for r in rows if event in (None, r["event"])]

    def tick(self):
        self.write("PLAN.md", self.read("PLAN.md").replace("[ ]", "[x]", 1))

    def open(self, size="S", files="app.py", p="0.9", title="Export", stdin=REQUEST):
        return self.flow("open", title, "--size", size, "--files", files, "--p", p, stdin=stdin).split()[0]

    def feature(self, request, criterion="Calling export returns the text csv"):
        """A correct M-sized change: a row, code, and a test that fails without the code."""
        self.write("docs/srs/SRS-io.md", "# IO\n\n" + HEAD +
                   f"| SRS-IO-001 | The app shall export csv. | functional | {request} | must | {criterion} | Test | agreed |  |\n")
        self.write("app.py", "x = 1\ndef export():\n    return 'csv'\n")
        self.write("tests/test_io.py", "import app\ndef test_srs_io_001_exports():\n    assert app.export() == 'csv'\n")

    def close_small(self, p="0.9", files="app.py", change="app.py"):
        """One small request from start to end."""
        self.open(files=files, p=p)
        self.write(change, f"x = {os.urandom(4).hex()!r}\n")
        self.flow("proof")
        return self.flow("close")


@pytest.fixture
def bare(tmp_path):
    return project_at(tmp_path / "demo", tmp_path / "home")


def project_at(root, home, powerflow=False):
    root.mkdir()
    repo = Repo(root, home)
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    repo.write("PLAN.md", PLAN)
    repo.write("app.py", "x = 1\n")
    repo.write("tests/test_app.py", "import app\ndef test_x():\n    assert app.x\n")
    repo.write(".gitignore", "__pycache__/\n.pytest_cache/\n")
    repo.git("add", "-A")
    if powerflow:
        repo.flow("init")
    repo.git("commit", "-qm", "start")
    return repo


@pytest.fixture
def second(tmp_path):
    """Another project of the same user."""
    return project_at(tmp_path / "second", tmp_path / "home", powerflow=True)


@pytest.fixture
def repo(bare):
    bare.flow("init")
    bare.git("add", "-A")
    bare.git("commit", "-qm", "powerflow")
    return bare
