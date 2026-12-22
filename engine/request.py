"""One request, from the user's words to a closed, proven result."""
from __future__ import annotations

import re

import learning
import proof
import requirements as req
from core import (Project, Refusal, git, heard, ledger, load_session, log, marks, matches, new_id, now, read_json, save_session,
                  write, write_json)

SIZES = {"S": "small", "M": "a feature", "L": "large or risky"}
SECTIONS = ["Said", "Implied", "Assumed", "Done when", "Working prompt"]
SHAPE = """## Said
What was asked, in your words.
## Implied
What they expect without saying it.
## Assumed
What you decided for them, and how to change it.
## Done when
- One observable result per line.
## Working prompt
The full brief you or a worker will follow: goal, context with path:line, limits, how to verify."""


def section(text: str, title: str) -> str:
    """One part of a request. Only the request's own headings end it, so a prompt may have headings of its own."""
    names = "|".join(re.escape(s) for s in (*SECTIONS, "Their words"))
    found = re.search(rf"^##[ \t]+{re.escape(title)}[ \t]*\n(.*?)(?=^##[ \t]+(?:{names})[ \t]*$|\Z)", text, flags=re.S | re.M)
    return found.group(1).strip() if found else ""


def folder(project: Project):
    return project.local / "requests"


def get(project: Project, request: str) -> dict:
    meta = read_json(folder(project) / f"{request}.json", None)
    if not meta:
        raise Refusal(f"There is no request {request} on this machine.")
    return meta


def body(project: Project, request: str) -> str:
    path = folder(project) / f"{request}.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def save(project: Project, meta: dict) -> None:
    write_json(folder(project) / f"{meta['id']}.json", meta)


def all_open(project: Project) -> list[dict]:
    found = [read_json(p, {}) for p in folder(project).glob("INT-*.json")]
    return sorted((m for m in found if m["state"] == "open"), key=lambda m: m["opened"])


def current(project: Project, session: str) -> dict:
    """The request this session is working on, or nothing."""
    name = load_session(session).get("requests", {}).get(str(project.root))
    meta = read_json(folder(project) / f"{name}.json", {}) if name else {}
    return meta if meta.get("state") == "open" else {}


def attach(project: Project, session: str, request: str | None) -> None:
    state = load_session(session)
    state.setdefault("requests", {})[str(project.root)] = request
    if request and state.get("turn", {}).get("running"):  # opened in the middle of a turn, maybe in another project
        state["turn"].setdefault("marks", {}).setdefault(str(project.root), marks(project))
    save_session(session, state)


def need(project: Project, session: str, request: str = "") -> dict:
    meta = get(project, request) if request else current(project, session)
    if not meta:
        others = ", ".join(m["id"] for m in all_open(project))
        raise Refusal("No request is open in this session." + (f" Open here: {others}. Take one over: flow resume <id>." if others else
                      " Start one with flow open."))
    return meta


def check_body(text: str, size: str) -> None:
    needed = SECTIONS[3:] if size == "S" else SECTIONS
    missing = [s for s in needed if not section(text, s)]
    if re.search(r"^##[ \t]+Their words[ \t]*$", text, flags=re.M):
        raise Refusal("Leave out the heading '## Their words'. The engine adds the user's messages itself.")
    if missing:
        raise Refusal(f"The request needs these sections filled in: {', '.join(missing)}. Send it on standard input:\n{SHAPE}")


def new_words(project: Project, session: str) -> list[str]:
    """What the user said in this session since the last request was opened."""
    since = max((r["at"] for r in heard(project, session, "opened") if r["session"] == session), default="")
    return [r["words"] for r in heard(project, session) if r["session"] == session and r["at"] > since]


def open_request(project: Project, session: str, title: str, text: str, *, size: str, files: str, p: float,
                 crew: str = "solo", builder: str = "") -> dict:
    if size not in SIZES:
        raise Refusal("Size is S, M or L. S: a small fix. M: a feature. L: large, risky or hard to undo.")
    if not 0 <= p <= 1:
        raise Refusal("--p is the chance, from 0 to 1, that the first full proof passes.")
    if not files:
        raise Refusal('Predict the files with --files, for example "src/export/**,src/menu.ts". A wrong guess is how the engine learns.')
    busy = current(project, session)
    if busy:
        raise Refusal(f"{busy['id']} is still open in this session. Close it, or set it aside with flow park.")
    check_body(text, size)
    request = new_id("INT")
    judged(project, session)
    said = new_words(project, session)
    meta = {"id": request, "title": title, "state": "open", "size": size, "crew": crew, "builder": builder or crew,
            "opened": now(), "heard": now(), "session": session, "files": [f.strip() for f in files.split(",") if f.strip()], "p": p,
            "base": project.snapshot(f"{request}/start"), "checks": project.config["checks"], "reviews": [], "tests_before": proof.baseline(project),
            "mark": project.fingerprint(), "proof_before": proof.before_now(project).get("id", ""), "head": git(project.root, "rev-parse", "-q", "--verify", "HEAD", check=False) if project.is_git else ""}
    write(folder(project) / f"{request}.md", f"# {request}: {title}\n\n{text.strip()}\n\n## Their words\n"
          + ("\n\n".join("> " + w.replace("\n", "\n> ") for w in said) or "(not captured)") + "\n")
    save(project, meta)
    attach(project, session, request)
    log(project, "opened", session, request=request, title=title, size=size, crew=crew, p=p, files=meta["files"])
    return meta


def new_words_kept(project: Project, meta: dict) -> bool:
    return "(not captured)" not in body(project, meta["id"]).split("## Their words")[-1]


def amend(project: Project, session: str, meta: dict, text: str) -> None:
    """New words changed the task. The prediction stays: it was made before the work."""
    check_body(text, meta["size"])
    old = body(project, meta["id"])
    their = old[old.index("## Their words"):]
    more = [r["words"] for r in heard(project, session) if r["session"] == session and r["at"] > meta.get("heard", meta["opened"])]
    extra = "".join(f"\n> {w}\n" for w in (m.replace("\n", "\n> ") for m in more))
    write(folder(project) / f"{meta['id']}.md", f"# {meta['id']}: {meta['title']}\n\n{text.strip()}\n\n{their.rstrip()}\n{extra}")
    meta["heard"] = now()
    save(project, meta)
    log(project, "amended", session, request=meta["id"])


def done_lines(project: Project, meta: dict) -> list[str]:
    """What the user will have at the end, one line each. Agreed before the work, looked at after it."""
    text = section(body(project, meta["id"]), "Done when")
    lines = [re.sub(r"^\s*([-*]|\d+[.)])\s+", "", l).strip() for l in re.split(r"\n(?=\s*(?:[-*]|\d+[.)])\s)", text)]
    return [" ".join(l.split()) for l in lines if l]


def seen(project: Project, session: str, meta: dict, number: int, note: str, still_open: str) -> str:
    lines = done_lines(project, meta)
    if not 1 <= number <= len(lines):
        raise Refusal("Which line?\n" + "\n".join(f"{i}. {l}" for i, l in enumerate(lines, 1)))
    if len((note or still_open).split()) < 4:
        raise Refusal("Say what you did and what you saw, or with --open why nobody could look yet. A few words more, please.")
    meta.setdefault("seen", {})[lines[number - 1]] = {"note": note or still_open, "open": not note, "of": project.product(), "at": now()}
    save(project, meta)
    log(project, "looked", session, request=meta["id"], line=number, open=not note)
    return lines[number - 1]


def found(project: Project, session: str, meta: dict, text: str, then: str = "") -> list[dict]:
    """Something noticed on the way that is not part of the request. It must end up somewhere."""
    items = meta.setdefault("found", [])
    if text.isdigit():
        if not (then and 1 <= int(text) <= len(items)):
            raise Refusal('flow found NUMBER --then "where it went, or why not"')
        items[int(text) - 1]["then"] = then
    elif text:
        items.append({"text": " ".join(text.split()), "then": then})
        log(project, "found", session, request=meta["id"], number=len(items))
    save(project, meta)
    return items


def card(project: Project, meta: dict) -> str:
    """What the user should hear about a request, without having to look for it."""
    text, looks = body(project, meta["id"]), meta.get("seen", {})
    out = [f"**{meta['title']}** ({meta['id']}, {'closed' if meta['state'] == 'closed' else meta['state']})", ""]
    for line in done_lines(project, meta):
        look = looks.get(line)
        if not look:
            out.append(f"- {line} (not looked at one by one)")
        else:
            out.append(f"- {'STILL OPEN: ' if look['open'] else ''}{line} {'Why' if look['open'] else 'Seen'}: {look['note']}")
    assumed = [l for l in section(text, "Assumed").splitlines() if l.strip()]
    out += ["", "Assumed. Say so if one is wrong:", *assumed]
    done = [p for p in proof.proofs(project, meta["id"]) if p["complete"]]
    rows = [r for r in req.rows(project) if r.live and r.source and meta["id"] in r.source]
    req.link(rows, proof.tests_of(done[-1] if done else {}))
    good = sum(req.verified(r, proof.notes(project)) for r in rows)
    facts = [f"{proof.count(done[-1])} tests pass" if done and (done[-1]["ok"] or old_failures(project, meta, done[-1], run=False)) else "not proven"]
    if rows:
        facts.append(f"{good} of {len(rows)} requirements verified")
    if meta["reviews"]:
        last = meta["reviews"][-1]
        facts.append(f"review: {last['verdict']} by {last['by']}{'' if last['witnessed'] else ', entered by hand'}")
    out += ["", f"Proof: {', '.join(facts)}."]
    out += [f"Exception, {kind}: {why}." for kind, why in meta.get("reasons", {}).items()]
    if meta.get("found"):
        out += ["", "Found on the way:", *(f"- {f['text']} → {f['then'] or 'no destination yet'}" for f in meta["found"])]
    learned = [l["text"] for l in learning.lessons(project) if meta["id"] in l["sources"]]
    if learned:
        out += ["", "Learned:", *(f"- {l}" for l in learned)]
    return "\n".join(out)


def worker_brief(project: Project, meta: dict, paths: str, part: str, rows: str) -> str:
    """Everything one worker needs. It knows nothing else."""
    text = body(project, meta["id"])
    mine = [r for r in req.rows(project) if r.live and r.source and meta["id"] in r.source]
    if rows:
        wanted = req.ids_in(project, rows)
        mine = [r for r in mine if r.id in wanted]
    globs = [g.strip() for g in (paths or ",".join(meta["files"])).split(",") if g.strip()]
    near = [l for l in learning.in_use(project) if not l["paths"] or any(
        matches(a.rstrip("*").rstrip("/") or a, [b]) or matches(b.rstrip("*").rstrip("/") or b, [a]) for a in globs for b in l["paths"].split(","))]
    lines = [f"You build one part of {meta['id']}: {meta['title']}."]
    if part:
        lines.append(f"\nYour part: {part}")
    lines.append(f"\n{section(text, 'Working prompt')}")
    if mine:
        lines += ["\nRequirements. Put the ID in the name of the test that proves it, and make that test fail without your change:",
                  *(f"- {r.id}: {r.requirement} Criterion: {r.criterion}" for r in mine)]
    if near:
        lines += ["\nLearned here before:", *(f"- {l['text']}" for l in near)]
    checks = "\n".join(f"- {c['run'].replace('{python}', 'python').replace(' --junitxml={junit}', '')}" for c in project.config["checks"].values())
    lines.append(f"""
You may change: {', '.join(globs)}, and tests. Not the plan, not the requirements, not .powerflow/. No commits.
If the brief is wrong or you need another file, stop and say so.

Done when these pass:
{checks}

The engine runs these again after you, so report a failing one as it is.

End your report with three parts:
Evidence: each command, its exit code and the test counts. Say what you did not run.
Open: what is missing or could not be tried for real.
Found: things you noticed outside your part, one per line starting with "- ". Don't fix them.""")
    return "\n".join(lines)


def brief(project: Project, meta: dict) -> str:
    """What an independent reviewer gets. Written by the engine, so the builder can't frame it."""
    text = body(project, meta["id"])
    code = new_id("RV")
    meta["review_code"] = code
    meta["review_of"] = project.fingerprint()
    save(project, meta)
    mine = [r for r in req.rows(project) if r.source and meta["id"] in r.source]
    table = "\n".join(f"- {r.id}: {r.requirement} (criterion: {r.criterion})" for r in mine) or "(none)"
    return f"""Review {meta['id']}: {meta['title']}. You did not build this. Judge the result against the user's own words first.

{text[text.index('## Their words'):].strip()}

## Done when
{section(text, 'Done when')}

## Requirements
{table}

## The change
git diff refs/powerflow/{meta['id']}/start   (plus untracked files, see git status)

Look for: something asked and not done, something done and not asked, a requirement whose test does not test it,
and a way this breaks for the user. Try to break it. Do not edit files.
List findings with path:line. Then end your message with exactly one line:
VERDICT {code} PASS
or
VERDICT {code} CHANGES"""


def verdict(project: Project, session: str, text: str, witnessed: bool, who: str) -> str:
    """Read a verdict from a reviewer's own message."""
    found = re.findall(r"VERDICT (RV-[0-9a-f]+) (PASS|CHANGES)\W*$", text.strip())
    meta = next((m for m in all_open(project) if found and m.get("review_code") == found[-1][0]), None)
    if not meta:
        raise Refusal("No verdict for an open review. The last line must be the VERDICT line from the brief.")
    meta["reviews"].append({"at": now(), "verdict": found[-1][1], "of": meta["review_of"], "witnessed": witnessed,
                            "by": who, "text": text[-4000:]})
    save(project, meta)
    log(project, "reviewed", session, request=meta["id"], verdict=found[-1][1], by=who, witnessed=witnessed)
    return found[-1][1]


def surprise(project: Project, meta: dict, files: list[str]) -> tuple[float, list[str]]:
    """How far reality was from the prediction, 0 to 1, with the reasons."""
    real = [f for f in files if not project.is_test(f) and not f.endswith(".md") and not matches(f, project.config["ignore"])]
    if not project.is_git:  # without git nobody knows what changed
        real, files = [], meta["files"]
    odd = [f for f in real if not matches(f, meta["files"])]
    idle = [g for g in meta["files"] if not any(matches(f, [g]) for f in files)]
    miss = len(odd) / len(real) if real else 0.0
    extra = len(idle) / len(meta["files"])
    first = next((p for p in proof.proofs(project, meta["id"]) if p["complete"]), None)
    passed = float(bool(first and first["ok"]))
    score = 0.6 * (0.7 * miss + 0.3 * extra) + 0.4 * abs(meta["p"] - passed)
    why = []
    if odd:
        why.append(f"{len(odd)} of {len(real)} changed files were not predicted ({', '.join(odd[:3])})")
    if idle:
        why.append(f"expected to change {', '.join(idle[:3])}, and did not")
    if abs(meta["p"] - passed) >= 0.5:
        why.append(f"gave the first proof a {meta['p']:.0%} chance, and it {'passed' if passed else 'failed'}")
    if any(r["verdict"] == "CHANGES" for r in meta["reviews"]):
        score = max(score, 0.6)
        why.append("the reviewer asked for changes")
    told = [r for r in ledger(project) if r["event"] == "corrected" and r.get("request") == meta["id"]]
    if told:
        score = max(score, 0.7)
        why.append(f"the user corrected it {len(told)} time{'s' if len(told) > 1 else ''}")
    return round(score, 2), why


def blockers(project: Project, meta: dict, fewer: str = "") -> list[tuple[str, str]]:
    """Everything that stands between this request and closed, all at once: which gate, and what to do."""
    out, size = [], meta["size"]
    mark = project.fingerprint()
    changed = project.changed(meta["base"])
    done = [p for p in proof.proofs(project, meta["id"]) if p["complete"]]
    last = done[-1] if done else {}
    if not last:
        out.append(("proof", "Nothing is proven yet. Run flow proof."))
    elif last["moved"]:
        out.append(("proof", f"The project changed while the checks ran ({', '.join(last['moved'][:3])}), so the proof is about neither version. "
                   "If the checks write that file, add it to .gitignore. Then run flow proof again."))
    elif not last["ok"] and not old_failures(project, meta, last):
        out.append(("proof", "The last proof failed. Fix the first error, then run flow proof once."
                    + ("" if meta.get("head") else " Failures from before this request can only be told apart when the project had a commit by then.")))
    elif last["fingerprint"] != mark:
        out.append(("proof", "The code changed after the last proof, so it no longer counts. Run flow proof."))
    source = {f: n for f, n in changed.items() if not project.is_test(f) and not f.endswith(".md")
              and not matches(f, project.config["ignore"])}
    limit = project.config["small"]
    if size == "S" and (len(source) > limit["files"] or sum(source.values()) > limit["lines"]):
        out.append(("size", f"This is no longer small: {len(source)} files, {sum(source.values())} lines. "
                   "Run flow size M, then add the requirements and tests it needs."))
    if last and not fewer:
        before = [proof.count(p) for p in done if p["fingerprint"] == meta.get("mark")]  # proven after opening, before any change
        lost = max(meta["tests_before"], *before, 0) - proof.count(last)
        if lost > 0:
            out.append(("lost tests", f"{lost} fewer tests pass than before this request. Bring them back, or close with --fewer-tests \"why\"."))
    if size in "ML":
        found = [r for r in req.rows(project) if r.live and r.source and meta["id"] in r.source]
        if not found:
            out.append(("requirements", f"No requirement names {meta['id']} as its Source. Add rows to {project.config['requirements']}/SRS-<feature>.md: "
                       f"| {' | '.join(req.COLUMNS)} |"))
        out += [("requirements", problem) for problem in req.odd_ids(project) + req.analyse(project, found)]
        by_test = [r for r in found if r.method.lower() == "test"]
        if by_test and last and not proof.tests_of(last):
            out.append(("requirements", "The checks leave no test report, so no test can be traced to a requirement. Make the test command in "
                       ".powerflow/config.json write JUnit XML to {junit}."))
            found = [r for r in found if r not in by_test]
        req.link(found, proof.tests_of(last))
        notes = proof.notes(project)
        for row in found:
            if row.status.lower().startswith("draft"):
                out.append(("requirements", f"{row.id} is still a draft. Set it to agreed once its meaning is settled."))
            if not req.verified(row, notes):
                how = (f"put {row.id} in the name of the test that proves it" if row.method.lower() == "test"
                       else f'record it with flow proof --req {row.id} --note "what you saw"')
                out.append(("verified", f"{row.id} is not verified: {how}."))
            elif row.method.lower() != "test" and notes[row.id].get("of") != project.product():
                out.append(("verified", f"{row.id} was observed before the code changed. Look again, then record it with flow proof --req {row.id} --note \"...\"."))
    if size in "ML":
        looks, product = meta.get("seen", {}), project.product()
        lines = list(enumerate(done_lines(project, meta), 1))
        blind = [f"{i}. {line}" for i, line in lines if line not in looks]
        if blind:
            out.append(("looked at", "Nobody looked at this for real yet:\n    " + "\n    ".join(blind) + '\n  flow seen 1 "what you did and saw", '
                       'or if that is not possible yet: flow seen 1 --open "why".'))
        out += [("looked at", f'The code changed since you looked at "{line}". Look again: flow seen {i} "...".') for i, line in lines
                if line in looks and not looks[line]["open"] and looks[line]["of"] != product]
    for i, item in enumerate(meta.get("found", []), 1):
        if not item["then"]:
            out.append(("findings", f'Found on the way and not placed: "{item["text"]}". Put it in the plan or decide against it: flow found {i} --then "...".'))
    if size == "L":
        good = [r for r in meta["reviews"] if r["of"] == mark]
        if not good or good[-1]["verdict"] != "PASS":
            out.append(("review", "Needs a passing independent review of the current code. Get the brief with flow brief and give it to a "
                       "fresh agent, the powerflow:reviewer if you have it."))
    return out


def close(project: Project, session: str, meta: dict, fewer: str = "", there: str = "", untried: str = "") -> dict:
    stop = blockers(project, meta, fewer)
    changed = project.changed(meta["base"])
    files = list(changed)
    if not stop and meta["size"] in "ML" and project.is_git and source_changed(project, files) and not untried:
        stop = [("old code", s) for s in tests_that_prove_nothing(project, meta, files, there)]
        meta["exam"] = not stop and any(proof.runnable(project, f) for f in files) and any(
            r.method.lower() == "test" for r in req.rows(project) if r.live and r.source and meta["id"] in r.source)
        # It has to tell a solved copy from an unsolved one: no excused rows, and no old failures that would fail every copy.
        meta["exam"] = meta["exam"] and not there and [p for p in proof.proofs(project, meta["id"]) if p["complete"]][-1]["ok"]
    if stop:
        for gate, _ in stop:
            meta.setdefault("stops", {}).setdefault(gate, project.fingerprint())
        save(project, meta)
        log(project, "not closed", session, request=meta["id"], gates=sorted({g for g, _ in stop}))
        raise Refusal(f"{meta['id']} can't close yet:\n" + "\n".join(f"- {s}" for _, s in stop))
    score, why = surprise(project, meta, files)
    last = [p for p in proof.proofs(project, meta["id"]) if p["complete"]][-1]
    final = project.snapshot(f"{meta['id']}/end")
    meta.update(state="closed", closed=now(), surprise=score, why=why, end=final, proof=last["id"],
                reasons={k: v for k, v in {"fewer tests": fewer, "already there": there, "not tried on the old code": untried,
                         "failed before and still fails": ", ".join(old_failures(project, meta, last)[:5]),
                         "checks": "the commands in config.json changed during this request" if meta["checks"] != project.config["checks"] else ""
                         }.items() if v})
    save(project, meta)
    rows = [r.id for r in req.rows(project) if r.source and meta["id"] in r.source]
    # Committed, so it survives a throwaway machine. No words and no title in it.
    write_json(project.home / "history" / f"{meta['id']}.json", {
        "id": meta["id"], "opened": meta["opened"], "closed": meta["closed"], "size": meta["size"], "crew": meta["crew"],
        "builder": meta["builder"], "surprise": score, "first_proof": bool(next(
            p for p in proof.proofs(project, meta["id"]) if p["complete"])["ok"]),
        "tests": proof.count(last), "requirements": rows,
        "review": meta["reviews"][-1]["verdict"] if meta["reviews"] else None,
        "gates": what_the_gates_did(project, meta), "assumed": count_kinds(kinds(project, meta)), "overturned": count_kinds(
            meta.get("overturned", []))})
    attach(project, session, None)
    log(project, "closed", session, request=meta["id"], surprise=score, why=why)
    learning.credit(project, session, files, score)
    if learning.sleep_due(project):
        meta["slept"] = learning.sleep(project, session)
    return meta


def old_failures(project: Project, meta: dict, last: dict, run: bool = True) -> list[str]:
    """The tests that fail, when each of them also fails without this request and nothing else is wrong.
    That is tried, not remembered, on the last commit and on the code this request started from: broken work nobody
    committed is not an old failure, and neither is breaking a fix nobody committed."""
    if last["ok"] or last["moved"] or last["reflexes"] or not meta.get("head"):
        return []
    failed = set(proof.red(last))
    if not failed or any(r["exit"] and not proof.red({"results": [r]}) for r in last["results"]):
        return []
    was_green = {f"{t['group']} {t['name']}".strip() for p in [*proof.proofs(project, meta["id"]), proof.by_id(project, meta.get("proof_before", ""))]
                 for t in proof.tests_of(p) if t["status"] == "passed"}
    if failed & was_green:
        return []
    if "red_without" not in meta:
        if not run:  # looking at a request should not start its tests
            return []
        checks = [(n, c) for n, c in project.config["checks"].items() if any(r["check"] == n and r["exit"] for r in last["results"])]
        both = []
        for commit in (meta["head"], meta["base"]):
            with proof.copy_at(project, commit) as where:
                both.append(set(proof.red({"results": [proof.run(project, n, c, where) for n, c in checks]})))
        meta["red_without"] = sorted(both[0] & both[1])
        save(project, meta)
    return sorted(failed) if failed <= set(meta["red_without"]) else []


WAIVED = {"lost tests": "fewer tests", "old code": "already there"}


def what_the_gates_did(project: Project, meta: dict) -> dict[str, str]:
    """For each check that stopped this request: did the code change after it, was it excused, or was only a note added?"""
    mark, reasons = project.fingerprint(), meta.get("reasons", {})
    excused = {g for g, reason in WAIVED.items() if reason in reasons} | ({"old code"} if "not tried on the old code" in reasons else set())
    return {g: "excused" if g in excused else "changed" if before != mark else "noted" for g, before in meta.get("stops", {}).items()}


def kinds(project: Project, meta: dict) -> list[str]:
    """The kind of each assumption, from its line: '- [naming] The button is called Export.'"""
    lines = re.findall(r"^\s*(?:[-*]|\d+[.)])\s+(.*)", section(body(project, meta["id"]), "Assumed"), flags=re.M)
    return [found.group(1).lower() if (found := re.match(r"\[([\w -]{2,20})\]", l)) else "other" for l in lines]


def count_kinds(names: list[str]) -> dict[str, int]:
    return {n: names.count(n) for n in sorted(set(names))}


def overturn(project: Project, session: str, meta: dict, number: int) -> str:
    """The user corrected one of the assumptions. Which kind it was is what the engine learns from."""
    mine = kinds(project, meta)
    if not 1 <= number <= len(mine):
        raise Refusal(f"{meta['id']} has {len(mine)} assumptions, one per line. Which one was wrong?\n{section(body(project, meta['id']), 'Assumed')}")
    meta.setdefault("overturned", []).append(mine[number - 1])
    save(project, meta)
    past = project.home / "history" / f"{meta['id']}.json"
    if past.is_file():
        write_json(past, {**read_json(past, {}), "overturned": count_kinds(meta["overturned"])})
    return mine[number - 1]


def judged(project: Project, session: str) -> None:
    """Silence is not agreement: a closed request counts only once the user has said something after it."""
    for past in learning.history(project)[:5]:
        if not past.get("judged") and (whose := read_json(folder(project) / f"{past['id']}.json", {}).get("session")) and any(
                r["at"] > past["closed"] and r["session"] == whose for r in heard(project, session)):
            write_json(project.home / "history" / f"{past['id']}.json", {**past, "judged": True})


def source_changed(project: Project, files: list[str]) -> bool:
    return any(not project.is_test(f) and not f.endswith(".md") for f in files)


def tests_that_prove_nothing(project: Project, meta: dict, files: list[str], there: str) -> list[str]:
    """An experiment with a control: the new tests have to fail on the old code and pass on the new, in the same kind of copy."""
    rows = [r for r in req.rows(project) if r.live and r.source and meta["id"] in r.source and r.method.lower() == "test"
            and r.id not in req.ids_in(project, there)]
    if not rows:
        return []
    if not any(proof.runnable(project, f) for f in files):
        return ["No test file changed, so nothing new is proven. If your tests live somewhere unusual, add the pattern to "
                '"tests" in .powerflow/config.json. If they sit inside the source files, close with --untried "why".']
    passed = lambda results: {(t["group"], t["name"]) for r in results for t in r["tests"] if t["status"] == "passed"}
    before = proof.in_a_copy(project, meta["base"], files)
    if any(r["exit"] == 124 for r in before):
        return ["The tests did not finish on the old code, so they show nothing about it. Often one waits for something that only the new "
                "code does. Give that wait a limit, or raise \"timeout\" in .powerflow/config.json."]
    old = passed(before)
    again = proof.in_a_copy(project, project.snapshot(f"{meta['id']}/control"), files)
    control, ran = passed(again), {(t["group"], t["name"]) for r in again for t in r["tests"]}
    mark = [p for p in proof.proofs(project, meta["id"]) if p["complete"]][-1]
    req.link(rows, proof.tests_of(mark))
    mine = {r.id: {(t["group"], t["name"]) for t in r.tests if t["status"] == "passed"} for r in rows}
    # A test that did not run in the copy sits in a file this request left alone, so it can't show the change.
    empty = [r for r in rows if ran and (not mine[r.id] & ran or mine[r.id] & control and mine[r.id] & control <= old)]
    if empty:
        return [f"{r.id}: its tests also pass on the old code ({r.tests[0]['name']}), so they don't prove this change. "
                f"Write one that fails without it. If the row describes what already worked: --already-there \"{r.id} because ...\"."
                for r in empty]
    lost = [r.id for r in rows if not mine[r.id] & control]
    if lost:
        return [f"The tests for {', '.join(lost)} can't run in a clean copy, not even with the new code, so failing on the old code "
                "means nothing. Often a file that git ignores is missing. Fix that, or close with --untried \"why\"."]
    return []


def drop(project: Project, session: str, meta: dict, why: str) -> None:
    meta.update(state="dropped", closed=now(), why=[why])
    save(project, meta)
    attach(project, session, None)
    log(project, "dropped", session, request=meta["id"], why=why)
