"""Lessons, sleep and reflexes. A correction starts as a lesson and can harden into a reflex.

Lesson strength: a rule you stated starts at 3, a guess at 1 and stays silent
until it is seen a second time. Use strengthens it, sleep weakens guesses.
"""
from __future__ import annotations

import contextlib
import re
from pathlib import Path

from core import Project, Refusal, heard, ledger, log, matches, new_id, now, read_json, write, write_json

ACTIVE = 2.0
CEILING = 5.0
DECAY = 0.9
SLEEP_EVERY = 10
EXPIRES = 30        # closed requests a guess waits for its second sighting
MERGES = 4          # per sleep


# --- lessons -------------------------------------------------------------------

def lessons(project: Project) -> list[dict]:
    out = [read_json(p, {}) for p in sorted((project.home / "lessons").glob("L-*.json"))]
    return sorted(out, key=lambda l: (-l["strength"], l["id"]))


def path_of(project: Project, lesson: str) -> Path:
    path = project.home / "lessons" / f"{lesson}.json"
    if not path.is_file():
        raise Refusal(f"There is no lesson {lesson}. Known: {', '.join(l['id'] for l in lessons(project)) or 'none yet'}.")
    return path


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in {"when", "the", "and", "for", "with", "that"}}


def alike(a: str, b: str) -> float:
    x, y = words(a), words(b)
    return len(x & y) / len(x | y) if x | y else 0.0


def said(project: Project, session: str, quote: str) -> bool:
    """Did the user really say this? Checked against the saved messages, not against the agent's memory."""
    flat = lambda t: re.sub(r"\W+", " ", t.lower()).strip()
    return len(flat(quote).split()) >= 3 and any(
        flat(quote) in flat(r["words"]) for r in heard(project, session))


def learn(project: Project, session: str, text: str, *, told: str = "", source: str = "",
          paths: str = "", again: str = "", new: bool = False) -> dict:
    if again:
        lesson = read_json(path_of(project, again), {})
        if source and source in lesson["sources"]:
            raise Refusal(f"{again} was already learned from {source}. A second sighting needs a different request.")
        lesson["strength"] = min(CEILING, lesson["strength"] + 1)
        lesson["sources"] = [*lesson["sources"], source or now()[:10]]
    else:
        if not re.match(r"(?i)\s*when\b.+,\s*\S+", text):
            raise Refusal('Write it as "When <situation>, <what to do>". A lesson without a situation gets applied everywhere.')
        if len(text) > 240:
            raise Refusal("Keep a lesson under 240 characters. Two ideas are two lessons.")
        if told and not said(project, session, told):
            raise Refusal("That quote is not in the user's saved messages. Quote at least three of their words exactly, "
                          "or leave --told out and let it be seen a second time.")
        near = [l for l in lessons(project) if alike(l["text"], text) >= 0.4]
        if near and not new:
            shown = "\n".join(f"  {l['id']}  {l['text']}" for l in near)
            raise Refusal(f"This looks like something already learned:\n{shown}\n"
                          "Same thing: flow learn --again <id>. Really different: add --new.")
        lesson = {"id": new_id("L"), "text": text.strip(), "kind": "told" if told else "inferred",
                  "strength": 3.0 if told else 1.0, "sources": [source or now()[:10]], "paths": paths,
                  "born": requests_closed(project)}
    with change(project, session, "learned", lesson=lesson["id"]) as edit:
        edit(project.home / "lessons" / f"{lesson['id']}.json", lesson)
    return lesson


def forget(project: Project, session: str, lesson: str, why: str) -> None:
    path = path_of(project, lesson)
    with change(project, session, "forgot", lesson=lesson, why=why) as edit:
        edit(path, None)


def in_use(project: Project) -> list[dict]:
    """Active lessons that fit in the space there is. The strongest go first."""
    left, out = project.config["lesson_chars"], []
    for lesson in lessons(project):
        if lesson["strength"] >= ACTIVE and len(lesson["text"]) + 12 <= left:
            left -= len(lesson["text"]) + 12
            out.append(lesson)
    return out


def credit(project: Project, session: str, files: list[str], surprise: float) -> None:
    """A lesson about these paths was in view, and the request went as expected: it gets stronger."""
    if surprise >= 0.5:
        return
    helped = [l for l in in_use(project) if l["paths"] and any(matches(f, l["paths"].split(",")) for f in files)]
    if helped:
        with change(project, session, "strengthened", lessons=[l["id"] for l in helped]) as edit:
            for lesson in helped:
                edit(project.home / "lessons" / f"{lesson['id']}.json",
                     {**lesson, "strength": min(CEILING, lesson["strength"] + 1)})


# --- history and temperature -------------------------------------------------------

def history(project: Project) -> list[dict]:
    """Closed requests, newest first. Numbers only: this folder is committed."""
    found = [read_json(p, {}) for p in (project.home / "history").glob("INT-*.json")]
    return sorted(found, key=lambda h: h["closed"], reverse=True)


def requests_closed(project: Project) -> int:
    return len(history(project))


def temperature(project: Project) -> float:
    """0 = nothing surprises it here, 1 = everything does. Starts in the middle."""
    weight = [0.8 ** i for i in range(len(history(project)))]
    total = sum(h["surprise"] * w for h, w in zip(history(project), weight))
    return round((1.5 + total) / (3 + sum(weight)), 2)


def mood(project: Project) -> str:
    heat = temperature(project)
    if heat >= 0.45:
        return f"Temperature {heat}: still learning this project. Ask one short round before M or L work, if someone is there to answer."
    if heat <= 0.25:
        return f"Temperature {heat}: this project is familiar. Assume, say what you assumed, and go."
    return f"Temperature {heat}: ask only when a wrong guess is expensive."


# --- sleep --------------------------------------------------------------------------

def sleep_due(project: Project) -> bool:
    slept = max((h.get("slept_at", 0) for h in [read_json(project.home / "sleep.json", {})]), default=0)
    return requests_closed(project) - slept >= SLEEP_EVERY


def sleep(project: Project, session: str) -> dict:
    """Weaken guesses, drop what expired or no longer fits. No text is rewritten."""
    closed, weakened, dropped = requests_closed(project), [], []
    with change(project, session, "slept") as edit:
        keep = []
        for lesson in lessons(project):
            where = project.home / "lessons" / f"{lesson['id']}.json"
            if lesson["kind"] == "told":
                keep.append(lesson)
                continue
            if lesson["strength"] < ACTIVE and closed - lesson["born"] >= EXPIRES:
                dropped.append((lesson, "never seen a second time"))
                edit(where, None)
                continue
            if lesson["strength"] >= ACTIVE:
                lesson = {**lesson, "strength": round(max(ACTIVE, lesson["strength"] * DECAY), 2)}
                weakened.append(lesson["id"])
                edit(where, lesson)
            keep.append(lesson)
        room = project.config["lesson_chars"]
        for lesson in sorted(keep, key=lambda l: -l["strength"]):
            room -= len(lesson["text"]) + 12
            if room < 0 and lesson["kind"] != "told" and lesson["strength"] >= ACTIVE:
                dropped.append((lesson, "weakest when the space was full"))
                edit(project.home / "lessons" / f"{lesson['id']}.json", None)
        edit(project.home / "sleep.json", {"slept_at": closed, "merges_left": MERGES})
    left = lessons(project)
    pairs = [(a, b) for i, a in enumerate(left) for b in left[i + 1:] if alike(a["text"], b["text"]) >= 0.3]
    return {"weakened": weakened, "dropped": dropped, "pairs": pairs[:MERGES],
            "full": sum(len(l["text"]) + 12 for l in left if l["strength"] >= ACTIVE) > project.config["lesson_chars"]}


def merge(project: Project, session: str, first: str, second: str, text: str) -> dict:
    state = read_json(project.home / "sleep.json", {"slept_at": 0, "merges_left": 0})
    if state["merges_left"] < 1:
        raise Refusal(f"At most {MERGES} merges per sleep. Large rewrites are how memories get lost.")
    a, b = (read_json(path_of(project, x), {}) for x in (first, second))
    if first == second:
        raise Refusal("Merging needs two different lessons.")
    if len(text) > 240:
        raise Refusal("Keep the merged lesson under 240 characters.")
    kept = {**a, "text": text, "strength": max(a["strength"], b["strength"]),
            "kind": "told" if "told" in (a["kind"], b["kind"]) else "inferred",
            "sources": sorted({*a["sources"], *b["sources"]}),
            "paths": ",".join(sorted({p for p in f"{a['paths']},{b['paths']}".split(",") if p}))}
    with change(project, session, "merged", lessons=[first, second]) as edit:
        edit(path_of(project, first), kept)
        edit(path_of(project, second), None)
        edit(project.home / "sleep.json", {**state, "merges_left": state["merges_left"] - 1})
    return kept


# --- reflexes --------------------------------------------------------------------------

def reflexes(project: Project) -> list[dict]:
    return [read_json(p, {}) for p in sorted((project.home / "reflexes").glob("R-*.json"))]


def hits(reflex: dict, text: str) -> int | None:
    """Line number of the first match, or None."""
    found = re.search(reflex["forbid"], text, flags=re.M)
    return text.count("\n", 0, found.start()) + 1 if found else None


def harden(project: Project, session: str, message: str, forbid: str, where: str, bad: str, lesson: str = "") -> dict:
    """Turn a correction into a check that needs no model. It must catch the mistake it is about."""
    try:
        re.compile(forbid)
    except re.error as wrong:
        raise Refusal(f"That pattern does not compile: {wrong}")
    reflex = {"id": new_id("R"), "forbid": forbid, "in": where, "message": message, "from": lesson, "bad": bad}
    if hits(reflex, bad) is None:
        raise Refusal("The pattern does not catch the bad example, so it would not have caught the mistake either.")
    old = reflexes_broken(project, None, [reflex])
    if old:
        shown = "\n".join(f"  {b['file']}:{b['line']}" for b in old[:5])
        raise Refusal(f"The project itself breaks this rule now ({len(old)} files):\n{shown}\nFix those first, or narrow --in.")
    with change(project, session, "hardened", reflex=reflex["id"], lesson=lesson) as edit:
        edit(project.home / "reflexes" / f"{reflex['id']}.json", reflex)
        if lesson:
            edit(path_of(project, lesson), None)  # the check replaces the note, and costs no reading
    return reflex


def soften(project: Project, session: str, reflex: str, why: str) -> None:
    path = project.home / "reflexes" / f"{reflex}.json"
    if not path.is_file():
        raise Refusal(f"There is no reflex {reflex}.")
    with change(project, session, "softened", reflex=reflex, why=why) as edit:
        edit(path, None)


def reflexes_broken(project: Project, files: list[str] | None, some: list[dict] | None = None) -> list[dict]:
    active = reflexes(project) if some is None else some
    if not active:
        return []
    if files is None:
        from core import git
        if project.is_git:
            files = git(project.root, "ls-files", "-co", "--exclude-standard").splitlines()
        else:
            files = [p.relative_to(project.root).as_posix() for p in project.root.rglob("*") if p.is_file()][:20000]
    out = []
    for name in files:
        wanted = [r for r in active if matches(name, r["in"].split(","))]
        path = project.root / name
        if not wanted or name.startswith(".powerflow/") or not path.is_file() or path.stat().st_size > 1_000_000:
            continue
        with contextlib.suppress(UnicodeDecodeError):
            text = path.read_text(encoding="utf-8")
            for reflex in wanted:
                line = hits(reflex, text)
                if line:
                    out.append({"file": name, "line": line, "id": reflex["id"], "message": reflex["message"]})
    return out


# --- every change can be undone ----------------------------------------------------------

@contextlib.contextmanager
def change(project: Project, session: str, event: str, **data):
    """Collect file edits, apply them together, and keep the old text so `undo` can bring it back."""
    planned: dict[Path, object] = {}
    yield lambda path, content: planned.__setitem__(path, content)
    if not planned:
        return
    files = []
    for path, content in planned.items():
        before = path.read_text(encoding="utf-8") if path.is_file() else None
        if content is None:
            path.unlink(missing_ok=True)
        elif isinstance(content, str):
            write(path, content)
        else:
            write_json(path, content)
        after = path.read_text(encoding="utf-8") if path.is_file() else None
        files.append({"path": path.relative_to(project.root).as_posix(), "before": before, "after": after})
    step = new_id("OP")
    write_json(project.local / "ops" / f"{step}.json", {"id": step, "at": now(), "event": event, "files": files, **data})
    log(project, event, session, op=step, **data)


def undo(project: Project, session: str, step: str = "") -> dict:
    log_steps = [r["op"] for r in ledger(project) if r.get("op")]
    undone = {r["undid"] for r in ledger(project) if r.get("undid")}
    step = step or next((s for s in reversed(log_steps) if s not in undone), "")
    record = read_json(project.local / "ops" / f"{step}.json", None) if step else None
    if not record:
        raise Refusal(f"Nothing to undo{f' called {step}' if step else ''}.")
    for f in record["files"]:
        path = project.root / f["path"]
        now_text = path.read_text(encoding="utf-8") if path.is_file() else None
        if now_text != f["after"]:
            raise Refusal(f"{f['path']} changed again after {step}. Undo the later change first.")
    for f in record["files"]:
        path = project.root / f["path"]
        path.unlink(missing_ok=True) if f["before"] is None else write(path, f["before"])
    log(project, "undone", session, undid=step)
    return record
