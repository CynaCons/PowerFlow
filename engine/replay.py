"""Try a new skill version on past requests before anyone relies on it.

Every closed request with tests that failed on the old code is an exam
question: start from the old code, give the agent the working prompt, then run
the tests that were written for it. The current skill and the candidate sit the
same exam. Costs real agent runs, so it only starts when asked to.
"""
from __future__ import annotations

import difflib
import contextlib
import hashlib
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import learning
import proof
import request
from core import Project, Refusal, git, log, now, read_json, write_json

TRIALS = 3
CASES = 5
EDITS = 4
GAIN = 3
SIZE = 8000


def cases(project: Project, without: list[str]) -> list[dict]:
    found = [read_json(p, {}) for p in request.folder(project).glob("INT-*.json")]
    return sorted((m for m in found if m.get("exam") and its_tests(project, m) and m["id"] not in without), key=lambda m: m["closed"], reverse=True)


def its_tests(project: Project, case: dict) -> list[str]:
    """The test files written for a request. Without any it can't judge an answer."""
    names = git(project.root, "diff", "--name-only", "--no-renames", "--diff-filter=d", case["base"], case["end"], check=False)
    names = [f for f in names.splitlines() if project.is_test(f)]
    return names if any(proof.runnable(project, f) for f in names) else []


def load_candidate(project: Project, folder: Path) -> dict:
    main = folder / "SKILL.md"
    if not main.is_file():
        raise Refusal(f"{folder} has no SKILL.md.")
    text = main.read_text(encoding="utf-8")
    head = re.match(r"---\n(.*?)\n---\n", text, flags=re.S)
    name = re.search(r"^name:\s*([a-z0-9-]+)\s*$", head.group(1), flags=re.M) if head else None
    if not name or "description:" not in head.group(1):
        raise Refusal("SKILL.md needs a front matter with a kebab-case name and a description.")
    files = {p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8") for p in folder.rglob("*") if p.is_file()}
    if sum(map(len, files.values())) > SIZE:
        raise Refusal(f"A learned skill stays under {SIZE} characters. Focused skills work better than bundles.")
    old = project.root / ".claude" / "skills" / name.group(1) / "SKILL.md"
    if old.is_file():
        blocks = difflib.SequenceMatcher(None, old.read_text(encoding="utf-8").splitlines(), text.splitlines()).get_opcodes()
        edits = sum(tag != "equal" for tag, *_ in blocks)
        if edits > EDITS:
            raise Refusal(f"{edits} separate edits. At most {EDITS} at a time, so it stays clear which one helped.")
    mark = hashlib.sha256(repr(sorted(files.items())).encode()).hexdigest()[:16]
    if mark in {r["mark"] for r in rejected(project)}:
        raise Refusal("This exact version already failed. Change it before trying again.")
    return {"name": name.group(1), "files": files, "mark": mark}


def rejected(project: Project) -> list[dict]:
    return read_json(project.home / "rejected.json", [])


class AgentFailed(Refusal):
    """The agent itself did not run. That says nothing about the skill."""


def sit(project: Project, case: dict, skill: dict | None) -> bool:
    """One agent, one past request, one try: do the tests written for it pass?"""
    prompt = request.section(request.body(project, case["id"]), "Working prompt")
    with proof.copy_at(project, case["base"]) as where:
        if skill:
            target = where / ".claude" / "skills" / skill["name"]
            shutil.rmtree(target, ignore_errors=True)
            for name, text in skill["files"].items():
                (target / name).parent.mkdir(parents=True, exist_ok=True)
                (target / name).write_text(text, encoding="utf-8", newline="\n")
        env = {**os.environ, "POWERFLOW_OFF": "1"}
        with without_history(where):
            try:
                code, output = proof.shell(project.config["agent"], where, env, project.config["timeout"], prompt)
            except subprocess.TimeoutExpired:
                return False
            if code:
                raise AgentFailed(f"The agent stopped with exit code {code}, so nothing was judged:\n{output[-600:].strip()}\n"
                                  "Finished runs are kept. Fix it and start the same command again.")
        tests = its_tests(project, case)
        for name in tests:  # the agent may have written files of the same name
            (where / name).unlink(missing_ok=True)
        git(where, "checkout", case["end"], "--", *tests)
        these = [t for t in tests if proof.runnable(project, t)]
        results = [proof.run(project, n, c, where, these) for n, c in project.config["checks"].items()
                   if c.get("counterfactual", True)]
        return bool(results) and all(r["exit"] == 0 for r in results)


@contextlib.contextmanager
def without_history(where: Path):
    """The copy belongs to the real repository, whose history holds the solution. Give the agent a fresh one."""
    link = where / ".git"
    pointer = link.read_text(encoding="utf-8")
    link.unlink()
    who = ("-c", "user.name=PowerFlow", "-c", "user.email=powerflow@localhost", "-c", f"core.hooksPath={os.devnull}")
    git(where, "init", "-q")
    git(where, "add", "-A")
    git(where, *who, "commit", "-q", "--allow-empty", "-m", "start")
    try:
        yield
    finally:
        def writable(retry, path, _):  # git keeps its objects read-only, and Windows then refuses to delete them
            os.chmod(path, 0o700)
            retry(path)
        if link.exists():  # the agent can do what it likes in there
            shutil.rmtree(link, onerror=writable) if link.is_dir() else link.unlink()
        link.write_text(pointer, encoding="utf-8")


def judge(scores: dict[str, tuple[int, int]], trials: int = TRIALS) -> tuple[bool, str]:
    """Better by a clear margin, and nothing that worked before breaks."""
    gain = sum(new - old for old, new in scores.values())
    broke = [c for c, (old, new) in scores.items() if old >= trials * 2 / 3 and new <= trials / 3]
    if broke:
        return False, f"it breaks {', '.join(broke)}, which worked before"
    if gain < GAIN:
        return False, f"{gain:+d} passes over {len(scores) * trials} tries each, and it needs +{GAIN} to be more than luck"
    return True, f"{gain:+d} passes over {len(scores) * trials} tries each, nothing broke"


def replay(project: Project, session: str, folder: Path, *, learned_from: list[str], go: bool) -> dict:
    candidate = load_candidate(project, folder)
    exam = cases(project, learned_from)[:8]
    if len(exam) < CASES:
        raise Refusal(f"Only {len(exam)} past requests can serve as a test, and it takes {CASES}. "
                      "Until then keep it as a lesson: flow learn.")
    runs = len(exam) * TRIALS * 2
    if not go:
        return {"runs": runs, "cases": [c["id"] for c in exam]}
    current = project.root / ".claude" / "skills" / candidate["name"]
    old = {"name": candidate["name"], "files": {p.relative_to(current).as_posix(): p.read_text(encoding="utf-8")
           for p in current.rglob("*") if p.is_file()}} if current.is_dir() else None
    began, done = time.monotonic(), 0
    git(project.root, "worktree", "prune", check=False)
    # Each result is kept at once, so a try that was cut off goes on where it stopped.
    # They only fit this skill, this agent and these checks.
    setup = repr((candidate["mark"], sorted(old["files"].items()) if old else None, project.config["agent"], project.config["checks"]))
    kept = project.local / "tries" / f"{hashlib.sha256(setup.encode()).hexdigest()[:16]}.json"
    results = read_json(kept, {})
    tally = {case["id"]: [0, 0] for case in exam}
    for turn in range(1, TRIALS + 1):
        for case in exam:
            for arm, skill in enumerate((old, candidate)):
                key = f"{case['id']} {'new' if arm else 'now'} {turn}"
                if key not in results:
                    results[key] = sit(project, case, skill)
                    write_json(kept, results)
                    done += 1
                tally[case["id"]][arm] += results[key]
        if turn >= 2 and sum(new - before for before, new in tally.values()) < 1:
            break  # not ahead after two rounds: the third would cost more than it could tell
    scores = {k: tuple(v) for k, v in tally.items()}
    better, why = judge(scores, turn)
    kept.unlink(missing_ok=True)
    log(project, "replayed", session, skill=candidate["name"], better=better, why=why, scores=scores, runs=done,
        seconds=round(time.monotonic() - began))
    if better:
        with learning.change(project, session, "evolved", skill=candidate["name"], why=why) as edit:
            for name in set(old["files"] if old else ()) - set(candidate["files"]):
                edit(current / name, None)
            for name, text in candidate["files"].items():
                edit(current / name, text)
    else:
        write_json(project.home / "rejected.json", [*rejected(project), {
            "at": now(), "skill": candidate["name"], "mark": candidate["mark"], "why": why}])
    return {"runs": done, "better": better, "why": why, "scores": scores}
