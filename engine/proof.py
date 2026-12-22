"""Proof: the engine runs the checks itself and ties the result to the exact code it saw."""
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requirements as req
from core import Project, Refusal, git, log, new_id, now, read_json, write_json

TEST_FILE = re.compile(r"(^|/)(test_[^/]*|[^/]*(\.test|\.spec|_test)\.[^/]+)$")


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
        paths = [str(where), str(where / "src"), os.environ.get("PYTHONPATH", "")]
        env = {**os.environ, "POWERFLOW_STEPS": str(steps), "PYTHONPATH": os.pathsep.join(p for p in paths if p),
               **{k: put(v) for k, v in check.get("env", {}).items()}}
        began = time.monotonic()
        try:
            done = subprocess.run(put(command), shell=True, cwd=where, env=env, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                  errors="replace", timeout=check.get("timeout", project.config["timeout"]))
            code, output = done.returncode, done.stdout
        except subprocess.TimeoutExpired as late:
            code, output = 124, f"{late.output or ''}\nStopped after {late.timeout:.0f} s."
        return {"check": name, "run": command, "exit": code, "seconds": round(time.monotonic() - began, 1),
                "tests": read_junit(project, report), "steps": read_steps(steps), "tail": output[-1500:]}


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
    before = project.fingerprint()
    results = [run(project, n, c, project.root) for n, c in checks.items() if not only or n in only]
    after = project.fingerprint()
    from learning import reflexes_broken  # reflexes run with every proof
    broken = reflexes_broken(project, None)
    record = {"id": new_id("PRF"), "at": now(), "intent": intent, "fingerprint": after,
              "complete": not only or set(only) == set(checks), "results": results, "reflexes": broken,
              "changed_itself": before != after,
              "ok": all(r["exit"] == 0 for r in results) and not broken}
    write_json(project.local / "proofs" / f"{record['id']}.json", record)
    log(project, "proof", session, intent=intent, id=record["id"], ok=record["ok"], tests=count(record),
        checks={r["check"]: r["exit"] for r in results}, seconds=sum(r["seconds"] for r in results))
    if record["complete"]:
        found = req.rows(project)
        req.link(found, tests_of(record))
        req.sync(project, found, notes(project))
    return record


def tests_of(record: dict) -> list[dict]:
    return [t for r in record.get("results", []) for t in r["tests"]]


def count(record: dict) -> int:
    return sum(t["status"] == "passed" for t in tests_of(record))


def proofs(project: Project, intent: str | None = None) -> list[dict]:
    found = [read_json(p, {}) for p in (project.local / "proofs").glob("PRF-*.json")]
    return sorted((p for p in found if intent is None or p["intent"] == intent), key=lambda p: p["at"])


def last_full(project: Project) -> dict:
    return next((p for p in reversed(proofs(project)) if p["complete"]), {})


def notes(project: Project) -> dict:
    """Evidence for rows that a test can't verify, by requirement ID."""
    return read_json(project.local / "notes.json", {})


@contextlib.contextmanager
def copy_at(project: Project, commit: str):
    """A throwaway checkout of a snapshot, borrowing installed dependencies from the project."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        where = Path(tmp) / project.root.name
        git(project.root, "worktree", "add", "-q", "--detach", str(where), commit)
        try:
            for name in project.config["links"]:
                if (project.root / name).is_dir() and not (where / name).exists():
                    with contextlib.suppress(OSError):  # Windows without the right to link
                        (where / name).symlink_to(project.root / name, target_is_directory=True)
            yield where
        finally:
            for name in project.config["links"]:
                if (where / name).is_symlink():
                    (where / name).unlink()
            git(project.root, "worktree", "remove", "--force", str(where), check=False)


def without_the_change(project: Project, base: str, files: list[str]) -> list[dict]:
    """Run the new tests on the old code. A test that passes there proves nothing about the change."""
    changed_tests = [f for f in files if project.is_test(f)]
    with copy_at(project, base) as where:
        for name in changed_tests:
            source, target = project.root / name, where / name
            if source.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
            elif target.is_file():
                target.unlink()
        run_these = [f for f in changed_tests if TEST_FILE.search(f) and (project.root / f).is_file()]
        return [run(project, n, c, where, run_these) for n, c in project.config["checks"].items()
                if c.get("counterfactual", True)]
