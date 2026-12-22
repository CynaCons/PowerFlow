"""Lessons, sleep and reflexes. A correction starts as a lesson and can harden into a reflex.

Lesson strength: a rule you stated starts at 3, a guess at 1 and stays silent
until it is seen a second time. It gets stronger when a request about its files
goes as predicted. Sleep weakens guesses until they fall silent again.
"""
from __future__ import annotations

import contextlib
import re
from pathlib import Path

from core import Project, Refusal, git, heard, ledger, log, matches, new_id, now, read_json, user_home, write, write_json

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
          paths: str = "", again: str = "", new: bool = False, everywhere: bool = False) -> dict:
    if everywhere:
        if not told:
            raise Refusal("Only what the user said themselves goes into every project. Add --told with their words.")
        if not said(project, session, told):
            raise Refusal("That quote is not in the user's saved messages.")
        style = user_home() / "STYLE.md"
        old = style.read_text(encoding="utf-8") if style.is_file() else "# Style\n\nHow this user wants work done, in every project. Edit it freely.\n\n"
        with change(project, session, "learned everywhere") as edit:
            edit(style, f"{old.rstrip()}\n- {text.strip()}\n")
        return {"id": "STYLE.md", "text": text.strip(), "strength": CEILING}
    if again:
        lesson = read_json(path_of(project, again), {})
        if source and source in lesson["sources"]:
            raise Refusal(f"{again} was already learned from {source}. A second sighting needs a different request.")
        lesson["strength"] = min(CEILING, max(3.0, lesson["strength"] + 1))
        lesson["born"] = requests_closed(project)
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


# --- history: what to ask, and which checks help -------------------------------------------------------

def history(project: Project) -> list[dict]:
    """Closed requests, newest first. Numbers only: this folder is committed."""
    found = [read_json(p, {}) for p in (project.home / "history").glob("INT-*.json")]
    return sorted(found, key=lambda h: h["closed"], reverse=True)


def requests_closed(project: Project) -> int:
    return len(history(project))


def tendencies(project: Project) -> dict[str, tuple[int, int]]:
    """Per kind of assumption: how many the user has seen, and how many they overturned. Older ones count less."""
    seen: dict[str, list[float]] = {}
    past = [h for h in history(project) if h.get("judged") or h.get("overturned")]
    for age, h in enumerate(past):
        weight = 0.95 ** age
        for kind, n in h.get("assumed", {}).items():
            entry = seen.setdefault(kind, [0.0, 0.0])
            entry[0] += n * weight
            entry[1] += min(n, h.get("overturned", {}).get(kind, 0)) * weight
    return {k: (round(a, 1), round(b, 1)) for k, (a, b) in seen.items()}


def advice(project: Project) -> str:
    """What to ask and what to assume, learned from which assumptions the user overturned."""
    known = tendencies(project)
    ask = [f"{k} ({round(wrong)} of {round(n)} wrong)" for k, (n, wrong) in sorted(known.items()) if n >= 2.5 and wrong / n >= 0.3]
    fine = [k for k, (n, wrong) in sorted(known.items()) if n >= 4.5 and wrong / n < 0.1 and k != "other"]
    out = []
    if ask:
        out.append(f"Your assumptions here were often wrong about: {', '.join(ask)}. Ask about these before you build.")
    if fine:
        out.append(f"They were right about: {', '.join(fine)}. Assume, and say so.")
    if not out:
        out.append("Not enough is known about what this user wants to be asked. Ask one short round before M or L work, if someone is there to answer.")
    return " ".join(out)


def gates(project: Project) -> dict[str, dict[str, int]]:
    """What each check did in the closed requests. A check that never changes anything is only a cost."""
    out: dict[str, dict[str, int]] = {}
    for h in history(project):
        for gate, effect in h.get("gates", {}).items():
            entry = out.setdefault(gate, {"stopped": 0, "changed": 0, "noted": 0, "excused": 0})
            entry["stopped"] += 1
            entry[effect] += 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["stopped"]))


def gates_view(project: Project) -> str:
    known, closed = gates(project), requests_closed(project)
    if not known:
        return f"No check has stopped one of the {closed} closed requests yet."
    lines = [f"{closed} closed requests", f"{'check':<14}{'stopped':>8}{'code changed':>14}{'only a note':>13}{'excused':>9}"]
    lines += [f"{g:<14}{n['stopped']:>8}{n['changed']:>14}{n['noted']:>13}{n['excused']:>9}" for g, n in known.items()]
    idle = [g for g, n in known.items() if n["stopped"] >= 5 and not n["changed"]]
    if idle:
        lines.append(f"Never changed any code: {', '.join(idle)}. Worth proposing to the PowerFlow repository: ask less, or drop it. "
                     "Careful: a check can also work by being expected.")
    return "\n".join(lines)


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
                dropped.append((lesson, "not seen again for a long time"))
                edit(where, None)
                continue
            if lesson["strength"] >= ACTIVE:
                lesson = {**lesson, "strength": round(lesson["strength"] * DECAY, 2)}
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
    reflex["past"], reflex["looked_at"] = backtest(project, reflex)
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


def backtest(project: Project, reflex: dict) -> tuple[list[str], int]:
    """Closed requests that would have ended with this mistake in a file they touched, and how many could be looked at.
    No model needed: the snapshots are there, except in a fresh clone."""
    out, seen = [], 0
    for past in history(project)[:20]:
        ref = f"refs/powerflow/{past['id']}"
        if not project.is_git or not git(project.root, "rev-parse", "-q", "--verify", f"{ref}/end", check=False):
            continue
        seen += 1
        names = git(project.root, "diff", "--name-only", "--diff-filter=d", f"{ref}/start", f"{ref}/end", check=False).splitlines()
        if any(matches(n, reflex["in"].split(",")) and hits(reflex, git(project.root, "show", f"{ref}/end:{n}", check=False)) for n in names):
            out.append(past["id"])
    return out, seen


def reflexes_broken(project: Project, files: list[str] | None, some: list[dict] | None = None) -> list[dict]:
    active = reflexes(project) if some is None else some
    if not active:
        return []
    if files is None:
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
        files.append({"path": path.relative_to(project.root).as_posix() if path.is_relative_to(project.root) else path.as_posix(), "before": before, "after": after})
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
