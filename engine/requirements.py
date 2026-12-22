"""Requirements tables: read, analyse, trace to tests, and fill in the evidence column.

One row is one requirement. The agent writes every column except Evidence,
which comes only from proofs.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from core import Project

COLUMNS = ["ID", "Requirement", "Type", "Source", "Priority", "Verification criterion", "Method", "Status", "Evidence"]
TYPES = {"functional", "interface", "performance", "safety", "security", "usability", "constraint", "data"}
PRIORITIES = {"must", "should", "could"}
METHODS = {"test", "analysis", "review", "demo"}
STATUSES = {"draft", "agreed", "rejected", "superseded"}
VAGUE = re.compile(r"(?<![\w/.-])(fast|quick(?:ly)?|easy|easily|user[- ]friendly|appropriate(?:ly)?|as needed|if possible|"
                   r"etc|and/or|robust|flexible|intuitive|seamless(?:ly)?|efficient(?:ly)?|reasonable|adequate|"
                   r"sufficient|nice|tbd)(?![\w/-])", re.I)


@dataclass
class Row:
    file: str
    line: int
    cells: dict
    tests: list = field(default_factory=list)

    def __getattr__(self, name):
        return self.cells.get({"criterion": "Verification criterion"}.get(name, name.upper() if name == "id" else name.capitalize()), "")

    @property
    def live(self) -> bool:
        return self.status.lower().split(" ")[0] not in {"superseded", "rejected"}


def split(line: str) -> list[str]:
    parts = re.split(r"(?<!\\)\|", line.strip())
    return [c.strip().replace("\\|", "|") for c in parts[1:-1 if parts[-1] == "" else None]] or [""]


def folder(project: Project) -> Path:
    return project.root / project.config["requirements"]


def rows(project: Project) -> list[Row]:
    out = []
    pattern = re.compile(rf"^(?:{project.config['requirement_id']})$")
    for path in sorted(folder(project).glob("*.md")) if folder(project).is_dir() else []:
        head = None
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
            if not line.lstrip().startswith("|"):
                head = None
                continue
            cells = split(line)
            if head is None:
                head = cells if cells and cells[0].lower() == "id" and len(cells) > 2 else []
            elif head and pattern.match(cells[0].strip("`*")):
                cells[0] = cells[0].strip("`*")
                out.append(Row(path.relative_to(project.root).as_posix(), number, dict(zip(head, cells))))
    return out


def odd_ids(project: Project) -> list[str]:
    """Rows of a requirements table whose ID the engine does not recognise, so it would skip them."""
    pattern, out = re.compile(rf"^(?:{project.config['requirement_id']})$"), []
    for path in sorted(folder(project).glob("*.md")) if folder(project).is_dir() else []:
        head = None
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.lstrip().startswith("|"):
                head = None
                continue
            cells = split(line)
            if head is None:
                head = cells
            elif head[0].lower() == "id" and "Requirement" in head and not re.match(r"^:?-*:?$", cells[0]) \
                    and not pattern.match(cells[0].strip("`*")):
                out.append(f"{path.name}: '{cells[0]}' is not an ID the engine reads. Pattern: {project.config['requirement_id']}")
    return out


def analyse(project: Project, found: list[Row]) -> list[str]:
    """What a reviewer would send back before reading the content."""
    problems, seen = [], {}
    for row in found:
        at = f"{row.file}: {row.id}"
        if row.id in seen:
            problems.append(f"{at} is also defined in {seen[row.id]}. Numbers are never reused.")
        seen.setdefault(row.id, row.file)
        if not row.live:
            continue
        missing = [c for c in COLUMNS if c not in row.cells]
        if missing:
            problems.append(f"{at} has no column for {', '.join(missing)}. Columns: {' | '.join(COLUMNS)}")
            continue
        text = row.requirement
        if len(re.findall(r"\bshall\b", text, re.I)) != 1:
            problems.append(f"{at} needs exactly one 'shall'. One row, one thing to test.")
        vague = VAGUE.search(text) or VAGUE.search(row.criterion)
        if vague:
            problems.append(f"{at} says '{vague.group(0)}'. Replace it with something a test can measure.")
        for name, allowed in (("Type", TYPES), ("Priority", PRIORITIES), ("Method", METHODS), ("Status", STATUSES)):
            value = row.cells[name].lower()
            if (value.split(" ")[0] if name == "Status" else value) not in allowed:
                problems.append(f"{at}: {name} is '{row.cells[name]}', use one of {', '.join(sorted(allowed))}.")
        if not row.source:
            problems.append(f"{at} has no Source. Name the request (INT-…), a parent requirement, or a decision.")
        if len(row.criterion.split()) < 4:
            problems.append(f"{at} has no real Verification criterion. Say what is observed, and the expected result.")
    return problems


def ids_in(project: Project, text: str) -> set[str]:
    """Requirement IDs in a test name. test_srs_io_003_saves counts as SRS-IO-003."""
    pattern = project.config["requirement_id"]
    loose = re.sub(r"[_\s]+", "-", text).upper()
    return set(re.findall(pattern, text)) | set(re.findall(pattern, loose))


def link(found: list[Row], tests: list[dict]) -> None:
    for row in found:
        row.tests = [t for t in tests if row.id in t["ids"]]


def evidence(row: Row, notes: dict) -> str:
    """The Evidence cell: what the engine saw, in a few words."""
    if row.method.lower() != "test":
        note = notes.get(row.id)
        return f"{note['method']}, {note['at'][:10]}: {note['note']}" if note else ""
    if not row.tests:
        return ""
    failed, passed = ([t for t in row.tests if t["status"] == s] for s in ("failed", "passed"))
    if failed:
        return f"FAILED: {failed[0]['name']}"
    if not passed:
        return "only skipped tests"
    return f"passed: {passed[0]['name']}" + (f" (+{len(passed) - 1})" if len(passed) > 1 else "")


def verified(row: Row, notes: dict) -> bool:
    if row.method.lower() != "test":
        return row.id in notes
    states = {t["status"] for t in row.tests}  # a test skipped on this platform doesn't undo one that passed
    return "passed" in states and "failed" not in states


def sync(project: Project, found: list[Row], notes: dict) -> int:
    """Write the Evidence column. Every other character of the files stays as it is."""
    changed = 0
    for name in {r.file for r in found}:
        path = project.root / name
        lines = path.read_bytes().decode("utf-8").split("\n")  # keeps CRLF files as they are
        before = list(lines)
        for row in (r for r in found if r.file == name and "Evidence" in r.cells and r.live):
            parts = re.split(r"(?<!\\)\|", lines[row.line])
            place = list(row.cells).index("Evidence") + 1  # the text before the first pipe is part 0
            text = evidence(row, notes).replace("|", "\\|")
            if (text or not row.tests) and place < len(parts):
                parts[place] = f" {text} " if text else " "
                lines[row.line] = "|".join(parts)
        if lines != before:
            path.write_bytes("\n".join(lines).encode("utf-8"))
            changed += 1
    return changed
