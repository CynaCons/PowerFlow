#!/usr/bin/env python3
"""flow: the PowerFlow engine on the command line. The agent runs it, you rarely need to.

A request
  flow open "title" --size S|M|L --files GLOBS --p 0.8 [--crew solo|crew] < request.md
  flow amend < request.md         new words changed the task
  flow size M                     it grew
  flow proof [CHECK ...]          run the project's checks and keep the result
  flow proof --req ID --note ".." evidence for a row a test can't verify
  flow req                        analyse the requirements tables, show what is verified
  flow seen 1 "what you saw"      a done-when line, tried for real. Or: --open "why not yet"
  flow found "text"               noticed on the way, not part of it. --then "where it went"
  flow brief                      the brief for an independent reviewer
  flow brief --worker             the brief for a worker [--paths GLOBS] [--part "what"] [--rows IDS]
  flow review FILE                a verdict from a reviewer outside this session
  flow close                      everything checked, then closed
    --already-there "ID why"      a row describes what already worked
    --untried "why"               the tests can't run on a copy of the old code
    --fewer-tests "why"           tests were removed on purpose
  flow park | resume ID | drop "why"

What it learns
  flow correct "their words"      the user corrected you. --assumption N [--of ID]: that one was wrong
  flow learn "When X, do Y" [--told "their words"] [--paths GLOBS] [--everywhere]
  flow learn --again ID           seen a second time
  flow harden "message" --forbid REGEX --in GLOBS --bad "example" [--lesson ID]
  flow try FOLDER [--from IDS]    a new version of a skill on past requests: what it costs. --go runs it
  flow gates                      what each check did for the closed requests
  flow lessons | forget ID "why" | soften ID "why" | sleep | merge A B "text" | undo [OP]

Looking
  flow card [ID] | trace [ID] | page [FILE] | init
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import signal
import sys
from pathlib import Path

import learning
import page
import proof
import replay
import request
import requirements as req
from core import Project, Refusal, current_session, log, now, write_json


def stdin() -> str:
    return "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()


def ready(project: Project) -> None:
    if not project.active:
        raise Refusal("PowerFlow is not set up here. Run flow init.")


def do_init(project, session, a):
    fresh = project.init()
    print(f"{'Set up' if fresh else 'Already set up'}: {project.home}")
    checks = project.config["checks"]
    print("Checks: " + (", ".join(f"{k} = {v['run']}" for k, v in checks.items()) if checks else
          "none found. Add the test command to .powerflow/config.json."))
    if not importlib.util.find_spec("powerplan") and not shutil.which("uvx") and not shutil.which("powerplan-mcp"):
        print('PowerPlan is not installed, and only it may write the plan: pip install powerplan-mcp. '
              'Or set "track" to "none" in .powerflow/config.json to work without a plan.')
    if fresh:
        print("Next: fill in .powerflow/PROFILE.md with the direction, commands and conventions that would be costly to miss.")


def do_open(project, session, a):
    meta = request.open_request(project, session, a.title, stdin(), size=a.size, files=a.files, p=a.p, crew=a.crew, builder=a.builder)
    print(f"{meta['id']} is open ({request.SIZES[a.size]}, {a.crew}).")
    if not meta["tests_before"] and project.config["checks"]:
        print("No earlier proof to compare with. Run flow proof before the first edit, so tests that get lost are noticed.")
    if not request.new_words_kept(project, meta):
        print("Their words were not captured, because no hook heard them. Put what they said into Said as exactly as you can.")
    if a.size in "ML":
        print("Before you build, tell the user in at most five lines what you understood and what you assume. Don't wait for an answer.")
        print(f"Requirements first: rows in {project.config['requirements']}/SRS-<feature>.md with Source {meta['id']}.\n| {' | '.join(req.COLUMNS)} |")


def do_amend(project, session, a):
    request.amend(project, session, request.need(project, session), stdin())
    print("Updated.")


def do_size(project, session, a):
    meta = request.need(project, session)
    if "SML".index(a.size) < "SML".index(meta["size"]):
        raise Refusal("A request can grow, not shrink. If it was oversized, say so when you close it.")
    meta["size"] = a.size
    request.save(project, meta)
    log(project, "resized", session, request=meta["id"], size=a.size)
    print(f"{meta['id']} is now {a.size}.")


def do_proof(project, session, a):
    meta = request.current(project, session)
    if a.req:
        row = next((r for r in req.rows(project) if r.id == a.req), None)
        if not row or row.method.lower() == "test":
            raise Refusal(f"{a.req} is {'verified by tests: run flow proof' if row else 'not in the requirements tables'}.")
        if len(a.note.split()) < 4:
            raise Refusal("Say what you did and what you saw, in --note.")
        notes = proof.notes(project)
        notes[a.req] = {"at": now(), "note": a.note, "method": row.method, "request": meta.get("id", ""), "of": project.product()}
        write_json(project.local / "notes.json", notes)
        log(project, "noted", session, requirement=a.req, note=a.note)
        found = req.rows(project)
        req.link(found, proof.tests_of(proof.last_full(project)))
        req.sync(project, found, notes)
        print(f"{a.req}: recorded.")
        return 0
    record = proof.prove(project, session, meta.get("id", ""), a.checks or None)
    for r in record["results"]:
        bad = [t for t in r["tests"] if t["status"] == "failed"]
        passed = sum(t["status"] == "passed" for t in r["tests"])
        print(f"{r['check']}: exit {r['exit']}, {r['seconds']} s" + (f", {passed} passed, {len(bad)} failed" if r["tests"] else ""))
        for t in bad[:10]:
            print(f"  failed: {t['name']}")
        if r["exit"]:
            print("  " + r["tail"].strip().replace("\n", "\n  "))
    if record["moved"]:
        print("The project changed while the checks ran. Run this again when nothing is editing.")
    for b in record["reflexes"][:10]:
        print(f"reflex {b['id']}: {b['file']}:{b['line']}: {b['message']}")
    print(f"{record['id']}: {'proven' if record['ok'] else 'NOT proven'}" + ("" if record["complete"] else " (some checks only, does not count for closing)"))
    return 0 if record["ok"] else 1


def do_req(project, session, a):
    found = req.rows(project)
    if not found and not req.odd_ids(project):
        raise Refusal(f"No requirement rows in {project.config['requirements']}. Start one with this header:\n| {' | '.join(req.COLUMNS)} |")
    notes = proof.notes(project)
    req.link(found, proof.tests_of(proof.last_full(project)))
    problems = req.odd_ids(project) + req.analyse(project, found)
    live = [r for r in found if r.live]
    for r in live:
        print(f"{r.id:<16} {'verified' if req.verified(r, notes) else 'open':<9} {r.requirement[:90]}")
    known = {r.id for r in found}
    stray = sorted({i for t in proof.tests_of(proof.last_full(project)) for i in t["ids"]} - known)
    if stray:
        problems.append(f"Tests name requirements that don't exist: {', '.join(stray)}.")
    print(f"\n{sum(req.verified(r, notes) for r in live)} of {len(live)} verified, {len(problems)} problems")
    for p in problems:
        print(f"- {p}")
    return 1 if problems else 0


def do_brief(project, session, a):
    meta = request.need(project, session)
    print(request.worker_brief(project, meta, a.paths, a.part, a.rows) if a.worker else request.brief(project, meta))


def do_seen(project, session, a):
    line = request.seen(project, session, request.need(project, session), a.line, a.note, a.open)
    print(f"{'Still open' if a.open else 'Seen'}: {line}")


def do_found(project, session, a):
    for i, item in enumerate(request.found(project, session, request.need(project, session), a.text, a.then), 1):
        print(f"{i}. {item['text']} -> {item['then'] or '?'}")


def do_card(project, session, a):
    past = page.every_request(project)
    name = a.id or request.current(project, session).get("id") or (past[0]["id"] if past else "")
    print(request.card(project, request.get(project, name)))


def do_review(project, session, a):
    print(request.verdict(project, session, Path(a.file).read_text(encoding="utf-8"), witnessed=False, who=a.by))


def do_close(project, session, a):
    meta = request.need(project, session)
    meta = request.close(project, session, meta, fewer=a.fewer_tests, there=a.already_there, untried=a.untried)
    print(f"{meta['id']} closed. Surprise {meta['surprise']:.2f}" + (f": {'; '.join(meta['why'])}." if meta["why"] else ", as expected."))
    limit = 0.7 if learning.requests_closed(project) <= 5 else 0.5
    if meta["surprise"] >= limit:
        waiting = [l for l in learning.lessons(project) if l["strength"] < learning.ACTIVE][:5]
        for l in waiting:
            print(f"Seen once before: {l['text']} Same thing again: flow learn --again {l['id']}")
        print('Worth one lesson. What would have made this go as predicted? flow learn "When ..., ..." --paths GLOBS')
    print(f"\nFor the user, in their language and as short as it can be:\n\n{request.card(project, meta)}\n")
    if meta.get("slept"):
        show_sleep(meta["slept"])
    print(learning.advice(project))


def do_park(project, session, a):
    meta = request.need(project, session)
    request.attach(project, session, None)
    log(project, "parked", session, request=meta["id"])
    print(f"{meta['id']} is set aside. Come back with flow resume {meta['id']}.")


def do_resume(project, session, a):
    meta = request.get(project, a.id)
    if meta["state"] != "open":
        raise Refusal(f"{a.id} is {meta['state']}.")
    if request.current(project, session):
        raise Refusal("Another request is open in this session. Close or park it first.")
    request.attach(project, session, a.id)
    log(project, "resumed", session, request=a.id)
    print(request.body(project, a.id))


def do_drop(project, session, a):
    meta = request.need(project, session)
    request.drop(project, session, meta, a.why)
    print(f"{meta['id']} dropped.")


def do_correct(project, session, a):
    if not learning.said(project, session, a.words):
        raise Refusal("Those words are not in the user's saved messages. Quote at least three of them exactly.")
    meta = request.current(project, session)
    if meta:
        log(project, "corrected", session, request=meta["id"], words=a.words)
    else:  # it is about work that was already closed
        past = next(iter(learning.history(project)), None)
        log(project, "corrected", session, request=past["id"] if past else "", words=a.words)
        if past:
            write_json(project.home / "history" / f"{past['id']}.json", {**past, "surprise": max(past["surprise"], 0.8), "corrected_later": True})
    if a.assumption:
        about = request.get(project, a.of) if a.of else meta or (request.get(project, past["id"]) if past else {})
        if about:
            print(f"Counted: the assumption about {request.overturn(project, session, about, a.assumption)} was wrong.")
    print('Noted. If it will apply again: flow learn "When ..., ..." --told "their words". '
          "If a pattern can catch it: flow harden.")


def do_learn(project, session, a):
    if not (a.text or a.again):
        raise Refusal('flow learn "When X, do Y", or flow learn --again <id>.')
    meta = request.current(project, session)
    past = meta or next(iter(learning.history(project)), {})
    lesson = learning.learn(project, session, a.text or "", told=a.told, source=past.get("id", ""), paths=a.paths, again=a.again, new=a.new, everywhere=a.everywhere)
    if a.told and meta:
        log(project, "corrected", session, request=meta["id"], words=a.told)
    state = "active" if lesson["strength"] >= learning.ACTIVE else "waiting for a second sighting"
    print(f"{lesson['id']} ({state}): {lesson['text']}")


def do_harden(project, session, a):
    reflex = learning.harden(project, session, a.message, a.forbid, a.where_in, a.bad, a.lesson)
    print(f"{reflex['id']} is a reflex now. It is checked at the end of every turn that changes {reflex['in']}, and with every proof.")
    past = len(reflex["past"])
    if not reflex["looked_at"]:
        print("How often it would have spoken up before is unknown: no snapshots of past requests are here.")
        return
    print(f"In the last {reflex['looked_at']} requests that could be checked it would have spoken up in {past}"
          + (f" ({', '.join(reflex['past'][:5])}). Were those all mistakes? If not, flow undo and make the pattern narrower." if past else "."))


def do_lessons(project, session, a):
    for l in learning.lessons(project):
        print(f"{l['id']}  {'active ' if l['strength'] >= learning.ACTIVE else 'waiting'}  {l['strength']:<4} {l['kind']:<8} {l['text']}")
    for r in learning.reflexes(project):
        print(f"{r['id']}  reflex   in {r['in']}: {r['message']}")
    print(learning.advice(project))


def do_try(project, session, a):
    for stop in {signal.SIGTERM, getattr(signal, "SIGHUP", signal.SIGTERM)}:
        if signal.getsignal(stop) != signal.SIG_IGN:  # under nohup it goes on
            signal.signal(stop, lambda *_: sys.exit(143))  # so the copies are cleaned up when it is stopped
    result = replay.replay(project, session, Path(a.folder), learned_from=req_ids(a.learned_from), go=a.go)
    if not a.go:
        print(f"This starts up to {result['runs']} agent runs with: {project.config['agent']}\nPast requests: {', '.join(result['cases'])}\n"
              "It uses the user's subscription, so ask them first. Then add --go.")
        return 0
    for case, (before, after) in result["scores"].items():
        print(f"{case}  now {before}, new {after}")
    print(f"{'Installed' if result['better'] else 'Not installed'}: {result['why']}. {result['runs']} agent runs."
          + (" flow undo takes it back." if result["better"] else ""))
    return 0 if result["better"] else 1


def req_ids(text: str) -> list[str]:
    return [t for t in text.replace(",", " ").split() if t]


def do_gates(project, session, a):
    print(learning.gates_view(project))


def do_forget(project, session, a):
    learning.forget(project, session, a.id, a.why)
    print("Forgotten. flow undo brings it back.")


def do_soften(project, session, a):
    learning.soften(project, session, a.id, a.why)
    print("Removed. flow undo brings it back.")


def show_sleep(result):
    print(f"Slept: {len(result['weakened'])} lessons weakened, {len(result['dropped'])} let go.")
    for lesson, why in result["dropped"]:
        print(f"  let go: {lesson['text']} ({why})")
    for a, b in result["pairs"]:
        print(f"  alike: {a['id']} \"{a['text']}\" and {b['id']} \"{b['text']}\". If they are one lesson: flow merge {a['id']} {b['id']} \"...\"")
    if result["full"]:
        print("  The rules the user stated fill the space by themselves. Harden or merge some.")


def do_sleep(project, session, a):
    show_sleep(learning.sleep(project, session))


def do_merge(project, session, a):
    print(learning.merge(project, session, a.first, a.second, a.text)["text"])


def do_undo(project, session, a):
    record = learning.undo(project, session, a.op)
    print(f"Undid {record['id']} ({record['event']}): {', '.join(f['path'] for f in record['files'])}")


def do_trace(project, session, a):
    print(page.trace(project, a.id))


def do_page(project, session, a):
    print(page.build(project, Path(a.file) if a.file else project.local / "trace.html"))


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="flow", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    top.add_argument("-C", dest="where", default=".", help="project folder")
    sub = top.add_subparsers(dest="verb", required=True, metavar="COMMAND")

    def verb(name, run, *args):
        p = sub.add_parser(name)
        p.set_defaults(run=run)
        for names, options in args:
            p.add_argument(*names.split(), **options)

    opt = {"default": ""}
    size = {"choices": list("SML")}
    verb("init", do_init)
    verb("open", do_open, ("title", {}), ("--size", {**size, "required": True}), ("--files", opt), ("--p", {"type": float, "default": 0.7}),
         ("--crew", {"choices": ["solo", "crew"], "default": "solo"}), ("--builder", opt))
    verb("amend", do_amend)
    verb("size", do_size, ("size", size))
    verb("proof", do_proof, ("checks", {"nargs": "*"}), ("--req", opt), ("--note", opt))
    verb("req", do_req)
    verb("brief", do_brief, ("--worker", {"action": "store_true"}), ("--paths", opt), ("--part", opt), ("--rows", opt))
    verb("seen", do_seen, ("line", {"type": int}), ("note", {"nargs": "?", "default": ""}), ("--open", opt))
    verb("found", do_found, ("text", {"nargs": "?", "default": ""}), ("--then", opt))
    verb("card", do_card, ("id", {"nargs": "?", "default": ""}))
    verb("review", do_review, ("file", {}), ("--by", {"default": "outside reviewer"}))
    verb("close", do_close, ("--fewer-tests", opt), ("--already-there", opt), ("--untried", opt))
    verb("park", do_park)
    verb("resume", do_resume, ("id", {}))
    verb("drop", do_drop, ("why", {}))
    verb("correct", do_correct, ("words", {}), ("--assumption", {"type": int, "default": 0}), ("--of", opt))
    verb("learn", do_learn, ("text", {"nargs": "?"}), ("--told", opt), ("--paths", opt), ("--again", opt), ("--new", {"action": "store_true"}),
         ("--everywhere", {"action": "store_true"}))
    verb("harden", do_harden, ("message", {}), ("--forbid", {"required": True}), ("--in", {"dest": "where_in", "required": True}),
         ("--bad", {"required": True}), ("--lesson", opt))
    verb("lessons", do_lessons)
    verb("gates", do_gates)
    verb("try", do_try, ("folder", {}), ("--from", {"dest": "learned_from", "default": ""}), ("--go", {"action": "store_true"}))
    verb("forget", do_forget, ("id", {}), ("why", {}))
    verb("soften", do_soften, ("id", {}), ("why", {}))
    verb("sleep", do_sleep)
    verb("merge", do_merge, ("first", {}), ("second", {}), ("text", {}))
    verb("undo", do_undo, ("op", {"nargs": "?", "default": ""}))
    verb("trace", do_trace, ("id", {"nargs": "?", "default": ""}))
    verb("page", do_page, ("file", {"nargs": "?", "default": ""}))
    return top


def main() -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    a = parser().parse_args()
    project = Project(a.where)
    outer = os.environ.get("CLAUDE_PROJECT_DIR")
    if not project.active and a.verb != "init" and outer and Project(outer).active:
        project = Project(outer)  # the shell is somewhere inside a submodule or another folder
    try:
        if a.verb != "init":
            ready(project)
        return a.run(project, current_session(), a) or 0
    except Refusal as no:
        print(no, file=sys.stderr)
        return 2
    except RuntimeError as error:  # git said no
        print(f"PowerFlow stopped: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
