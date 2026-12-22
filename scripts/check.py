"""Check the plan, the versions, the skill and the links. Exit 1 on any failure."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from powerplan import mutations

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "powerflow"
PARTS = [
    "SKILL.md",
    *(f"briefs/{n}.md" for n in ("worker", "duck", "tidy")),
    *(f"templates/{n}" for n in ("AGENTS.md", "PRD.md", "PLAN.md", "PLAN_Feature.md", "knowledge/INDEX.md")),
]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def check_plans() -> list[str]:
    plans = [ROOT / "PLAN.md", SKILL / "templates" / "PLAN.md", SKILL / "templates" / "PLAN_Feature.md"]
    return [
        f"{plan.relative_to(ROOT)}: {issue['message']}"
        for plan in plans
        for issue in mutations.check_plan(mutations.load_plan_for_mutation(plan))["issues"]
    ]


def check_versions() -> list[str]:
    named = re.search(r'^  version: "(.+)"$', read(SKILL / "SKILL.md"), flags=re.M)
    skill = named.group(1) if named else "nothing"
    top = re.search(r"^## (\S+)", read(ROOT / "CHANGELOG.md"), flags=re.M)
    noted = top.group(1) if top else "nothing"
    return [] if noted == skill else [f"CHANGELOG.md starts with {noted}, SKILL.md says {skill}"]


def check_skill() -> list[str]:
    missing = [f"skills/powerflow/{part} is missing" for part in PARTS if not (SKILL / part).is_file()]
    if missing:
        return missing
    text = read(SKILL / "SKILL.md")
    if not re.match(r"---\nname: powerflow\ndescription: .+\nmetadata:\n", text):
        return ["SKILL.md needs a name and a one-line description"]
    return [
        f"SKILL.md names {name}, which doesn't exist"
        for name in re.findall(r"`((?:briefs|templates)/[^`]*)`", text)
        if not (SKILL / name).exists()
    ]


def check_links() -> list[str]:
    files = [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("knowledge/*.md")]
    return [
        f"{path.relative_to(ROOT)}: broken link {target}"
        for path in files
        if path.name not in ("CHANGELOG.md", "DECISIONS.md", "PLAN.md")
        for target in re.findall(r"\]\(([^)#:\s]+)(?:#[^)]*)?\)", read(path))
        if not (path.parent / target).exists()
    ]


def main() -> int:
    problems = [*check_plans(), *check_versions(), *check_skill(), *check_links()]
    for problem in problems:
        print(f"FAIL {problem}")
    print(f"check: {len(problems)} problem(s)" if problems else "check: OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
