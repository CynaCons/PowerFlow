"""
PowerFlow verify — the one proof command. Exit 1 on any failure.

  1. powerplan check_plan is green on PLAN.md.
  2. .claude-plugin/plugin.json, package.json and the CHANGELOG top section agree on the version.
  3. The opt-in guards' tests pass (node --test extras/guards/tests).
  4. Every skill and agent has a front matter, stays short, and together they cost little in every session.
  5. The engine tests pass (pytest tests).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAIL: list[str] = []


def check_plan() -> None:
    from powerplan import mutations as mut

    report = mut.check_plan(mut.load_plan_for_mutation(ROOT / "PLAN.md"))
    for issue in report["issues"]:
        FAIL.append(f"PLAN.md: {issue['message']}")
    print(f"check_plan ok={report['ok']} current={report['current']} tasks={report['task_progress']['done']}/{report['task_progress']['total']}")


def check_versions() -> None:
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"]
    top = re.search(r"^## (\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), flags=re.M)
    if pkg != plugin:
        FAIL.append(f"package.json {pkg} != plugin.json {plugin}")
    if not top or top.group(1) != plugin:
        FAIL.append(f"CHANGELOG top section {top.group(1) if top else 'missing'} != plugin.json {plugin}")
    print(f"versions: plugin {plugin} / package {pkg} / changelog {top.group(1) if top else '-'}")


def check_guard_tests() -> None:
    # Direct call, no shell: a list + shell=True runs only the first element on POSIX.
    r = subprocess.run(["node", "--test", "extras/guards/tests/**/*.test.mjs"], cwd=ROOT, capture_output=True, text=True)
    passed = re.search(r"^# pass (\d+)", r.stdout, flags=re.M)
    failed = re.search(r"^# fail (\d+)", r.stdout, flags=re.M)
    print(f"guard tests: pass {passed.group(1) if passed else '?'} fail {failed.group(1) if failed else '?'}")
    if r.returncode != 0:
        FAIL.append("guard tests failed")


def check_skills() -> None:
    always_on = 0
    for path in sorted((ROOT / "skills").glob("*/SKILL.md")) + sorted((ROOT / "agents").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        name = path.parent.name if path.name == "SKILL.md" else path.stem
        head = re.match(r"---\n(.*?)\n---\n", text, flags=re.S)
        if not head or not re.search(rf"^name: {name}$", head.group(1), flags=re.M):
            FAIL.append(f"{path.relative_to(ROOT)}: front matter missing or name != {name}")
            continue
        if "disable-model-invocation: true" not in head.group(1):
            always_on += len(re.search(r"^description: (.*)$", head.group(1), flags=re.M).group(1))
        if text.count("\n") > 200:
            FAIL.append(f"{path.relative_to(ROOT)} is {text.count(chr(10))} lines. Split by procedure, limit 200")
    if always_on > 2600:
        FAIL.append(f"descriptions take {always_on} characters of every session, limit 2600")
    print(f"skills and agents: {always_on} characters always on")


def check_engine() -> None:
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-n", "auto", "tests"], cwd=ROOT, capture_output=True, text=True)
    print("engine tests:", (r.stdout.strip().splitlines() or ["did not run"])[-1])
    if r.returncode:
        print(r.stdout[-4000:], r.stderr[-1000:])
        FAIL.append("engine tests failed")


def main() -> int:
    for fn in (check_plan, check_versions, check_guard_tests, check_skills, check_engine):
        if fn is check_engine and "--no-engine" in sys.argv:
            continue
        fn()
    for f in FAIL:
        print(f"FAIL {f}")
    print("check: OK" if not FAIL else f"check: {len(FAIL)} failure(s)")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
