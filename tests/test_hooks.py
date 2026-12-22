import json
import os

import pytest


def denied(out):
    return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_srs_hook_001_silent_until_set_up(bare):
    for name in ("session-start", "turn-start", "guard", "board", "worker-end", "turn-end"):
        assert bare.hook(name, prompt="hello", tool_input={"file_path": "PLAN.md"}) is None
    assert not (bare.root / ".powerflow").exists() and not bare.home.exists()


def test_srs_hook_002_session_start_shows_what_matters(repo):
    repo.write(".powerflow/PROFILE.md", "# Project profile\n\nx\n\n## Direction\nLocal first, no accounts.\n")
    repo.said("Always ship the changelog in English please")
    repo.flow("learn", "When writing release notes, write them in English", "--told", "ship the changelog in English")
    request = repo.open()
    text = repo.hook("session-start", source="compact")["hookSpecificOutput"]["additionalContext"]
    for part in ("Local first", "write them in English", request, "Write export() in app.py", "v0.1.0"):
        assert part in text


def test_srs_hook_003_session_start_is_bounded(repo):
    repo.write(".powerflow/PROFILE.md", "# P\n\n\n\n" + "long line of profile\n" * 2000)
    repo.write("PLAN.md", repo.read("PLAN.md") + "- [ ] a long task with many words\n" * 900)
    assert len(repo.hook("session-start")["hookSpecificOutput"]["additionalContext"]) <= 6000


def test_srs_hook_004_words_are_kept_exactly(repo):
    words = 'zerg it!\n\n"swarm" — ça marche ✓'
    repo.said(words)
    assert repo.ledger("said")[-1]["words"] == words


@pytest.mark.parametrize("message", ["<task-notification>done", "<agent-message from=x>always do this", "<coordinator-relay>\nhi"])
def test_srs_hook_005_other_agents_are_not_the_user(repo, message):
    repo.said(message)
    assert not repo.ledger("said")


def test_srs_hook_006_turn_start_is_short_and_current(repo):
    request = repo.open()
    text = repo.said("go on")
    assert request in text and "Not proven yet" in text and "v0.1.0" in text and len(text) <= 900
    repo.write("PLAN.md", repo.read("PLAN.md") + ("- [ ] " + "word " * 60 + "\n") * 50)
    assert len(repo.said("go on")) <= 900


def test_srs_hook_007_sent_back_once(repo):
    repo.said("change it")
    repo.write("app.py", "x = 2\n")
    out = repo.hook("turn-end")
    assert out["decision"] == "block" and "plan did not" in out["reason"]
    assert repo.hook("turn-end", stop_hook_active=True) is None
    assert repo.ledger("turn ended")[-1]["missing"] == ["plan"]


def test_srs_hook_007_plan_updated_or_already_committed(repo):
    repo.said("change it")
    repo.write("app.py", "x = 2\n")
    repo.tick()
    assert repo.hook("turn-end") is None
    repo.said("and again")
    repo.write("app.py", "x = 3\n")
    repo.git("commit", "-qam", "a commit does not hide the change")
    assert repo.hook("turn-end")["decision"] == "block"


@pytest.mark.parametrize("track,board,blocked", [("board", True, False), ("board", False, True), ("either", True, False),
                                                 ("either", False, True), ("both", True, True), ("none", False, False)])
def test_srs_hook_007_board_can_count_too(repo, track, board, blocked):
    repo.config(track=track)
    repo.said("change it")
    repo.write("app.py", "x = 2\n")
    if board:
        repo.hook("board")
    assert bool(repo.hook("turn-end")) is blocked


def test_srs_hook_008_questions_end_freely(repo):
    repo.write("app.py", "x = 9\n")  # changed before the turn, not during it
    repo.said("what does this do?")
    assert repo.hook("turn-end") is None


def test_srs_hook_009_records_are_protected(repo):
    assert denied(repo.hook("guard", tool_input={"file_path": str(repo.root / "PLAN.md")}))
    assert denied(repo.hook("guard", tool_input={"file_path": ".powerflow/lessons/L-1.json"}))
    assert repo.hook("guard", tool_input={"file_path": "app.py"}) is None
    assert repo.hook("guard", tool_input={"file_path": ".powerflow/PROFILE.md"}) is None


def test_srs_hook_010_their_words_stay_home(repo):
    repo.said("the secret project of my employer needs a better export button by friday")
    repo.write("notes.md", "Because the secret project of my employer needs a better export button.\n")
    repo.git("add", "-A")
    commit = {"command": "git commit -m 'notes'"}
    assert denied(repo.hook("guard", tool_input=commit))
    assert repo.hook("guard", tool_input={"command": "POWERFLOW_WORDS_OK=1 git commit -m 'notes'"}) is None
    repo.write("notes.md", "Export button.\n")
    repo.git("add", "-A")
    assert repo.hook("guard", tool_input=commit) is None
    assert denied(repo.hook("guard", tool_input={"command": "git commit -m 'the secret project of my employer needs a better export'"}))


def test_srs_hook_010_new_files_and_message_files(repo):
    repo.said("the secret project of my employer needs a better export button by friday")
    repo.write("new.md", "the secret project of my employer needs a better export\n")
    assert denied(repo.hook("guard", tool_input={"command": "git add -A && git commit -m notes"}))
    repo.write("b.py", "y = 1\n")
    repo.git("add", "b.py")
    assert repo.hook("guard", tool_input={"command": "git commit -m notes"}) is None  # new.md is not part of it
    assert denied(repo.hook("guard", tool_input={"command": "git commit -F new.md"}))


def test_srs_hook_010_records_are_ignored_on_every_branch(repo):
    repo.said("hello there")
    repo.git("rm", "-rq", "--cached", ".powerflow")
    (repo.root / ".powerflow/.gitignore").unlink()
    assert "local" not in repo.git("status", "--porcelain", "-uall")


def test_srs_hook_011_a_broken_hook_is_loud_and_harmless(repo):
    repo.said("hello")
    for path in (repo.home / "sessions").iterdir():
        path.write_text("{ broken")
    assert "did not run" in repo.hook("turn-end")["systemMessage"]


def test_srs_hook_012_interrupted_turn_is_noticed(repo):
    repo.said("first")
    assert "interrupted" in repo.said("second")
    repo.hook("turn-end")
    assert "interrupted" not in repo.said("third")


def test_srs_hook_013_git_is_left_alone(repo):
    files = lambda: sorted((str(p), p.read_bytes()) for p in (repo.root / ".git").rglob("*") if p.is_file())
    os.utime(repo.root / "PLAN.md", (1, 1))  # touched but not changed: git diff would refresh its index
    before = files()
    repo.said("x")
    repo.write("app.py", "x = 6\n")
    repo.hook("turn-end")
    assert files() == before


def test_builder_must_show_evidence(repo):
    assert repo.hook("worker-end", agent_type="powerflow:builder", last_assistant_message="Done!")["decision"] == "block"
    assert repo.hook("worker-end", agent_type="powerflow:builder", last_assistant_message="Evidence:\npytest, exit 0, 3 passed") is None


def test_works_without_git(tmp_path, bare):
    (bare.root / ".git").rename(tmp_path / "gone")
    bare.flow("init")
    bare.said("change it")
    bare.write("app.py", "x = 'longer'\n")
    assert bare.hook("turn-end")["decision"] == "block"


def test_hook_file_names_every_event():
    from conftest import ROOT
    text = (ROOT / "hooks/hooks.json").read_text()
    assert set(json.loads(text)["hooks"]) == {"SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "SubagentStop", "Stop"}


def test_nested_repository_without_commits(repo):
    import subprocess
    subprocess.run(["git", "init", "-q", str(repo.root / "inner")], check=True)
    assert "failed" not in str(repo.said("hello"))
    repo.open()


def test_srs_hook_010_every_way_to_commit(repo):
    repo.said("the secret project of my employer needs a better export button by friday")
    repo.write("app.py", "# the secret project of my employer needs a better export\n")
    for command in ("git commit -m x app.py", "git commit -m 'fix: docs; tidy' -a", "git commit -m 'docs & tests' -a"):
        assert denied(repo.hook("guard", tool_input={"command": command})), command


def test_other_reviewers_are_left_alone(repo):
    repo.open(size="L")
    repo.flow("brief")
    end = lambda kind: repo.hook("worker-end", agent_type=kind, last_assistant_message="Looks fine.")
    assert end("other-plugin:code-reviewer") is None
    assert end("powerflow:reviewer")["decision"] == "block"


def test_srs_hook_014_other_projects_are_checked_too(repo, second):
    repo.said("start")
    second.open()
    assert "second" in repo.said("go on")
    second.write("app.py", "x = 7\n")
    assert "in second" in repo.hook("turn-end")["reason"]
    assert repo.hook("turn-end", stop_hook_active=True) is None


def test_srs_hook_010_commits_in_another_project(repo, second):
    repo.said("the secret project of my employer needs a better export button by friday")
    second.write("app.py", "# the secret project of my employer needs a better export\n")
    assert denied(repo.hook("guard", tool_input={"command": f"cd {second.root.as_posix()} && git commit -am x"}))
    assert repo.hook("guard", tool_input={"command": "git commit -am x"}) is None


def test_srs_hook_015_what_workers_find(repo):
    repo.open()
    repo.hook("worker-end", agent_type="powerflow:builder",
              last_assistant_message="Done.\n\nEvidence:\npytest: exit 0\n\n**Found:**\n- the menu flickers\n- a typo in the title\n")
    out = repo.flow("found")
    assert "the menu flickers" in out and "a typo in the title" in out


def test_srs_hook_016_a_verdict_in_the_handback(repo):
    import re
    repo.open(size="L")
    line = re.search(r"VERDICT RV-\w+ PASS", repo.flow("brief")).group(0)
    repo.hook("handback", agent_id="a1", tool_input={"message": f"All good.\n{line}"})
    assert repo.hook("worker-end", agent_id="a1", agent_type="powerflow:reviewer", last_assistant_message="Handed back.") is None
    assert repo.ledger("reviewed")[-1]["verdict"] == "PASS"


def test_srs_hook_017_the_plan_waits_for_workers(repo):
    repo.said("start")
    repo.write("app.py", "x = 9\n")
    running = [{"id": "b1", "type": "subagent", "status": "running"}]
    assert repo.hook("turn-end", background_tasks=running) is None
    repo.said("next")
    repo.write("app.py", "x = 10\n")
    assert repo.hook("turn-end", background_tasks=[])["decision"] == "block"


def test_srs_hook_018_a_postponed_check_is_made_up(repo):
    repo.said("start")
    repo.write("app.py", "x = 9\n")
    assert repo.hook("turn-end", background_tasks=[{"id": "b1", "type": "subagent", "status": "running"}]) is None
    repo.said("<task-notification>done</task-notification>")
    assert repo.hook("turn-end")["decision"] == "block"
    assert repo.hook("turn-end", stop_hook_active=True) is None
    repo.said("next")
    assert repo.hook("turn-end") is None


def test_srs_hook_014_a_request_opened_during_the_turn(repo, second):
    repo.said("start")
    second.open()
    second.write("app.py", "x = 7\n")
    assert "in second" in repo.hook("turn-end")["reason"]


def test_a_board_update_beside_a_worker_still_counts(repo):
    repo.config(track="board")
    repo.said("start")
    repo.write("app.py", "x = 9\n")
    repo.hook("board")
    assert repo.hook("turn-end", background_tasks=[{"id": "b1", "type": "subagent", "status": "running"}]) is None
    repo.said("next")
    assert repo.hook("turn-end") is None
