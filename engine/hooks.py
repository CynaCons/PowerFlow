"""What the hooks do. One function per event, no model, and never in the way when something breaks."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import learning
import proof
import request
from core import (Project, Refusal, git, ledger, load_session, log, save_session, user_home, write_json)

FLOW = Path(__file__).resolve().parent / "flow.py"
START_LIMIT, TURN_LIMIT = 6000, 900
MACHINE = re.compile(r"\s*<(task-notification|agent-message|coordinator-relay|system-|wake|event|command-|local-command)")


def flow() -> str:
    name = "python" if os.name == "nt" else "python3"
    return f'{name} "{FLOW.as_posix()}"'


def clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit - 20].rsplit("\n", 1)[0] + "\n(cut short)"


def context(event: str, text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def plan_view(project: Project, tasks: int = 0) -> str:
    """The current iteration, from PowerPlan when it is installed and by reading the headings when not."""
    if not project.plan.is_file():
        return f"No {project.config['plan']} yet. Create it with the PowerPlan tools."
    if not tasks:
        try:
            from powerplan.discovery import load_plan
            from powerplan.views import show_current_iteration
            return show_current_iteration(load_plan(plan_path=str(project.plan))).strip()
        except Exception:
            tasks = 12
    text = project.plan.read_text(encoding="utf-8")
    parts = re.split(r"^### ", text.split("\n## Backlog")[0], flags=re.M)[1:]
    here = next((p for p in reversed(parts) if "COMPLETE" not in p.splitlines()[0]), "")
    if not here:
        return "Plan: every iteration is complete. New work needs a new iteration."
    todo = re.findall(r"^- \[ \] (.*)", here, flags=re.M)
    done = len(re.findall(r"^- \[x\] ", here, flags=re.M | re.I))
    lines = [f"Plan: {here.splitlines()[0].strip()} ({done}/{done + len(todo)} done)"]
    lines += [f"- [ ] {t[:110]}" for t in todo[:tasks]]
    if len(todo) > tasks:
        lines.append(f"  and {len(todo) - tasks} more")
    return "\n".join(lines)


def request_line(project: Project, meta: dict, mark: str) -> str:
    done = [p for p in proof.proofs(project, meta["id"]) if p["complete"]]
    state = "not proven yet" if not done else "last proof failed" if not done[-1]["ok"] else \
        "proven" if done[-1]["fingerprint"] == mark else "changed since the last proof"
    return f"Open request {meta['id']} (size {meta['size']}, {meta['crew']}): {meta['title']}. {state.capitalize()}."


# --- events -------------------------------------------------------------------------

def session_start(project: Project, event: dict) -> dict | None:
    session = event.get("session_id", "")
    parts = [f"PowerFlow is on for this project. Its command, written `flow` in the skills: {flow()}"]
    if not project.config["checks"]:
        parts.append("No checks are set in .powerflow/config.json, so nothing can be proven yet. Set the test command first.")
    for name, path in (("Their style", user_home() / "STYLE.md"), ("Project profile", project.home / "PROFILE.md")):
        text = path.read_text(encoding="utf-8").strip() if path.is_file() else ""
        if any(line and not line.startswith("#") for line in text.splitlines()[4 if name != "Their style" else 0:]):
            parts.append(f"{name}:\n{clip(text, 1500)}")
    learned = learning.in_use(project)
    if learned:
        parts.append("Learned here:\n" + "\n".join(f"- {l['id']}: {l['text']}" for l in learned))
    parts.append(learning.mood(project))
    meta = request.current(project, session)
    if meta:
        prompt = request.section(request.body(project, meta["id"]), "Working prompt")
        parts.append(f"{request_line(project, meta, project.fingerprint())} Written {meta['opened']}. "
                     f"Anything the user said later wins over it.\n{clip(prompt, 1600)}")
    others = [m["id"] for m in request.all_open(project) if m["id"] != meta.get("id")]
    if others:
        parts.append(f"Open in other sessions: {', '.join(others[-5:])}.")
    parts.append(plan_view(project))
    return context("SessionStart", clip("\n\n".join(parts), START_LIMIT))


def turn_start(project: Project, event: dict) -> dict:
    session, words = event.get("session_id", ""), event.get("prompt", "")
    state = load_session(session)
    write_json(user_home() / "last.json", {"session": session})
    if words.strip() and not MACHINE.match(words):  # messages from other agents are not the user speaking
        log(project, "said", session, words=words)
    mark = project.fingerprint()
    cut_off = state.get("turn", {}).get("running")
    state["turn"] = {"running": True, "root": str(project.root), "mark": mark, "plan": plan_mark(project), "board": False,
                     "head": git(project.root, "rev-parse", "HEAD", check=False) if project.is_git else ""}
    save_session(session, state)
    meta = request.current(project, session)
    parts = [request_line(project, meta, mark) if meta else
             "No request is open. A question needs none. For work, use the flow skill: understand, open, build, prove, close."]
    if meta:
        parts.append("If this message changes the task, it wins: update the request with flow amend. "
                     "If it corrects you, record it with flow correct.")
    if cut_off:
        parts.append("The last turn was interrupted before its end check. Look at what it left behind.")
    parts.append(plan_view(project, tasks=3))
    return context("UserPromptSubmit", clip("\n".join(parts), TURN_LIMIT))


def plan_mark(project: Project) -> str:
    import hashlib
    return hashlib.sha256(project.plan.read_bytes()).hexdigest() if project.plan.is_file() else ""


def deny(reason: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}


def guard(project: Project, event: dict) -> dict | None:
    data, session = event.get("tool_input", {}), event.get("session_id", "")
    target = data.get("file_path") or data.get("notebook_path")
    if target:
        path = (Path(event.get("cwd") or project.root) / target).resolve()
        own = project.home.resolve()
        if path == project.plan.resolve():
            log(project, "refused", session, what="hand edit of the plan")
            return deny("The plan is written only with the PowerPlan tools: add_tasks, update_task, complete_task.")
        if any((own / part) in path.parents for part in ("lessons", "reflexes", "history", "local")):
            log(project, "refused", session, what=f"hand edit of {path.relative_to(own).parts[0]}")
            return deny("The engine writes this folder. Use flow learn, flow harden, flow undo, or flow amend.")
        engine = FLOW.parent.parent
        if engine in path.parents and project.root != engine and project.root not in engine.parents:
            log(project, "refused", session, what="edit of the engine")
            return deny("The engine can't be changed from a project. Propose it as a change to the PowerFlow repository.")
    command = data.get("command", "")
    if project.config["private_words"] and re.search(r"\bgit\b.*\bcommit\b", command, re.S) and "POWERFLOW_WORDS_OK=1" not in command:
        leaked = own_words(project, command)
        if leaked:
            log(project, "refused", session, what="commit with the user's words")
            return deny(f'This commit contains the user\'s own words: "{leaked}". They stay on this machine unless they were meant '
                        "to be published. Paraphrase, or if they asked for this exact text, put POWERFLOW_WORDS_OK=1 in front.")
    return None


def own_words(project: Project, command: str, run: int = 8) -> str:
    """The first stretch of eight words that is both in the commit and in a saved message."""
    said = [r["words"] for r in ledger(project) if r["event"] == "said"][-200:]
    if not said or not project.is_git:
        return ""
    parts = [command, git(project.root, "diff", "--cached", "--unified=0", check=False)]
    # Read the command loosely. Looking at too much costs nothing, since only the user's own words are refused.
    adds = re.search(r"\bgit\b.*\badd\b", command, re.S)
    rest = re.split(r"\bcommit\b", command, maxsplit=1)[-1]
    paths = any((project.root / word.strip("'\"")).exists() for word in rest.split() if not word.startswith("-"))
    if adds or paths or re.search(r"\s(-[a-zA-Z]*a|--all)", rest):  # what it will stage has not been staged yet
        parts.append(git(project.root, "diff", "--unified=0", check=False))
    if adds:
        for name in git(project.root, "ls-files", "-o", "--exclude-standard").splitlines()[:500]:
            path = project.root / name
            if path.is_file() and path.stat().st_size < 1_000_000:
                parts.append("\n".join("+" + l for l in path.read_text(encoding="utf-8", errors="ignore").splitlines()))
    for name in re.findall(r"(?:-F|--file)[ =]?[\"']?([^\s\"']+)", command):
        path = project.root / name
        if path.is_file():
            parts.append("\n".join("+" + l for l in path.read_text(encoding="utf-8", errors="ignore").splitlines()))
    added = "\n".join(l[1:] for part in parts[1:] for l in part.splitlines() if l.startswith("+") and not l.startswith("+++"))
    split = lambda t: re.findall(r"\w+", t.lower())
    grams = {}
    for text in said:
        w = split(text)
        for i in range(len(w) - run + 1):
            grams[tuple(w[i:i + run])] = " ".join(w[i:i + run])
    w = split(added + "\n" + command)
    return next((grams[tuple(w[i:i + run])] for i in range(len(w) - run + 1) if tuple(w[i:i + run]) in grams), "")


def board(project: Project, event: dict) -> None:
    state = load_session(event.get("session_id", ""))
    if state.get("turn"):
        state["turn"]["board"] = True
        save_session(event.get("session_id", ""), state)


def worker_end(project: Project, event: dict) -> dict | None:
    kind, text = event.get("agent_type") or "", event.get("last_assistant_message") or ""
    session, again = event.get("session_id", ""), event.get("stop_hook_active")
    if kind in ("reviewer", "powerflow:reviewer") and "VERDICT" not in text and any(m.get("review_code") for m in request.all_open(project)):
        return None if again else {"decision": "block", "reason": "End with the VERDICT line from your brief."}
    if "VERDICT RV-" in text:
        try:
            request.verdict(project, session, text, witnessed=True, who=kind or "agent")
        except Refusal as no:
            return None if again else {"decision": "block", "reason": str(no)}
    elif kind.startswith("powerflow:builder") and not re.search(r"^\W*evidence\b", text, re.I | re.M) and not again:
        return {"decision": "block", "reason": "Add an Evidence section: each command you ran, its exit code, and the test counts. "
                                               "If something was not run, say so."}
    log(project, "worker ended", session, kind=kind)
    return None


def turn_end(project: Project, event: dict) -> dict | None:
    session = event.get("session_id", "")
    state = load_session(session)
    turn = state.get("turn")
    if not turn or not turn.get("running"):
        return None
    if turn["root"] != str(project.root):  # the agent moved to another folder during the turn
        project = Project(turn["root"])
    changed = project.fingerprint() != turn["mark"]
    done = {"plan": plan_mark(project) != turn["plan"], "board": turn["board"]}
    track = project.config["track"] if project.plan.is_file() or project.config["track"] in ("board", "both") else "none"
    need = {"plan": ["plan"], "board": ["board"], "both": ["plan", "board"], "none": [],
            "either": [] if any(done.values()) else ["plan or board"]}[track]
    missing = [n for n in need if not done.get(n)] if changed else []
    broken = learning.reflexes_broken(project, touched(project, turn["head"])) if changed else []
    if (missing or broken) and not event.get("stop_hook_active"):  # once per turn, never a loop
        log(project, "sent back", session, missing=missing, reflexes=[b["id"] for b in broken])
        say = []
        if missing:
            say.append(f"Files changed this turn but the {' and the '.join(missing)} did not. Tick what is proven, add what you discovered, then finish.")
        say += [f"{b['file']}:{b['line']}: {b['message']} ({b['id']})" for b in broken[:8]]
        return {"decision": "block", "reason": "\n".join(say)}
    turn["running"] = False
    save_session(session, state)
    meta = request.current(project, session)
    log(project, "turn ended", session, files_changed=changed, updated=[k for k, v in done.items() if v],
        missing=missing, reflexes=[b["id"] for b in broken], request=meta.get("id"))
    return None


def touched(project: Project, head: str) -> list[str] | None:
    if not (project.is_git and head):
        return None
    names = git(project.root, "diff", "--name-only", head, check=False).splitlines()
    return names + git(project.root, "ls-files", "-o", "--exclude-standard").splitlines()


EVENTS = {"session-start": session_start, "turn-start": turn_start, "guard": guard, "board": board,
          "worker-end": worker_end, "turn-end": turn_end}


def main() -> int:
    if os.environ.get("POWERFLOW_OFF"):
        return 0
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        event = json.load(sys.stdin)
        project = Project(event.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".")
        if not project.active and os.environ.get("CLAUDE_PROJECT_DIR"):
            project = Project(os.environ["CLAUDE_PROJECT_DIR"])
        if project.active:
            out = EVENTS[sys.argv[1]](project, event)
            if out:
                print(json.dumps(out))
        return 0
    except Exception as error:  # a broken hook must not stop the work, but it must not hide either
        print(json.dumps({"systemMessage": f"PowerFlow hook {sys.argv[1:]} failed, so its checks did not run: {error}"}))
        return 0


if __name__ == "__main__":
    sys.exit(main())
