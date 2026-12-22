import json

from conftest import REQUEST


def meta(repo, request):
    return json.loads(repo.read(f".powerflow/local/requests/{request}.json"))


def test_srs_flow_019_small_needs_less(repo):
    short = "## Done when\n- A file is written.\n## Working prompt\nWrite it.\n"
    assert "Said, Implied, Assumed." in repo.flow("open", "x", "--size", "M", "--files", "a", stdin=short, ok=False)
    out = repo.flow("open", "x", "--size", "S", "--files", "a", stdin=short)
    assert "is open" in out and "what you understood" not in out


def test_srs_flow_020_say_it_before_building(repo):
    assert "tell the user in at most five lines" in repo.flow("open", "x", "--size", "M", "--files", "a", stdin=REQUEST)


def test_sections_are_needed(repo):
    out = repo.flow("open", "x", "--size", "M", "--files", "a", stdin=REQUEST.replace("CSV only.", ""), ok=False)
    assert "Assumed" in out and "Implied" not in out.split("Send it")[0]


def test_srs_flow_002_prediction_is_recorded(repo):
    data = meta(repo, repo.open(size="M", files="app.py,src/**", p="0.6"))
    assert (data["size"], data["files"], data["p"]) == ("M", ["app.py", "src/**"], 0.6)
    repo.flow("drop", "test")
    assert "Predict the files" in repo.flow("open", "x", "--size", "S", stdin=REQUEST, ok=False)


def test_srs_flow_003_their_words_go_in(repo):
    repo.said("make export work")
    repo.said("and in csv, please")
    text = repo.read(f".powerflow/local/requests/{repo.open()}.md")
    assert "> make export work" in text and "> and in csv, please" in text


def test_srs_flow_004_snapshot_without_side_effects(repo):
    repo.write("new.txt", "not committed")
    before = repo.git("status", "--porcelain")
    request = repo.open()
    assert repo.git("show", f"refs/powerflow/{request}/start:new.txt") == "not committed"
    assert repo.git("status", "--porcelain") == before and repo.git("log", "--oneline").count("\n") == 2


def test_srs_flow_005_one_request_per_session(repo):
    first = repo.open()
    repo.session = "s2"
    assert first not in repo.said("hello")
    second = repo.open(title="Other")
    assert second in repo.said("hello")
    repo.session = "s1"
    assert first in repo.said("hello")


def test_srs_flow_006_resume_elsewhere(repo):
    request = repo.open()
    repo.session = "s2"
    assert "Write export() in app.py" in repo.flow("resume", request)
    assert request in repo.said("hello")


def test_srs_flow_007_everything_missing_is_listed(repo):
    request = repo.open(size="M")
    out = repo.flow("close", ok=False)
    assert "Nothing is proven" in out and f"No requirement names {request}" in out


def test_srs_flow_008_small_has_a_limit(repo):
    repo.open(files="*.py")
    for n in range(4):
        repo.write(f"m{n}.py", "y = 1\n")
    repo.flow("proof")
    assert "no longer small" in repo.flow("close", ok=False)
    repo.flow("size", "M")
    assert "no longer small" not in repo.flow("close", ok=False)


def verdict_line(repo, word):
    return next(l for l in repo.flow("brief").splitlines() if l.startswith("VERDICT") and l.endswith(word))


def test_srs_flow_009_large_needs_a_fresh_review(repo):
    request = repo.open(size="L")
    repo.feature(request)
    repo.flow("proof")
    assert "independent review" in repo.flow("close", ok=False)
    repo.hook("worker-end", agent_type="powerflow:reviewer", last_assistant_message="Good.\n" + verdict_line(repo, "PASS"))
    repo.write("app.py", repo.read("app.py") + "z = 1\n")
    repo.flow("proof")
    assert "independent review" in repo.flow("close", ok=False)
    repo.hook("worker-end", agent_type="powerflow:reviewer", last_assistant_message="Good.\n" + verdict_line(repo, "PASS"))
    assert "closed" in repo.flow("close")


def test_srs_flow_010_verdict_comes_from_the_reviewer(repo):
    request = repo.open(size="L")
    line = verdict_line(repo, "CHANGES")
    assert repo.hook("worker-end", agent_type="powerflow:reviewer", last_assistant_message="VERDICT RV-0000 PASS")["decision"] == "block"
    assert repo.hook("worker-end", agent_type="powerflow:reviewer", last_assistant_message="Looks fine")["decision"] == "block"
    assert not meta(repo, request)["reviews"]
    repo.hook("worker-end", agent_type="powerflow:reviewer", last_assistant_message="app.py:1 wrong\n" + line)
    assert meta(repo, request)["reviews"][0]["witnessed"] and meta(repo, request)["reviews"][0]["verdict"] == "CHANGES"


def test_srs_flow_011_history_has_no_words(repo):
    repo.said("my private words about the merger")
    repo.close_small()
    text = next((repo.root / ".powerflow/history").iterdir()).read_text()
    assert "Export" not in text and "private" not in text and json.loads(text)["first_proof"] is True
    assert "local" not in repo.git("status", "--porcelain", "-uall")


def test_srs_flow_012_new_words_are_added(repo):
    repo.said("make export work")
    request = repo.open()
    repo.said("actually, json instead")
    repo.flow("amend", stdin=REQUEST.replace("CSV only.", "JSON only."))
    text = repo.read(f".powerflow/local/requests/{request}.md")
    assert all(part in text for part in ("> make export work", "> actually, json instead", "JSON only."))


def test_worktrees_share_the_local_records(repo, tmp_path):
    request = repo.open()
    repo.flow("park")
    repo.git("worktree", "add", "-q", str(tmp_path / "side"), "-b", "side")
    repo.root = tmp_path / "side"
    assert "Write export()" in repo.flow("resume", request)


def test_park_and_drop(repo):
    request = repo.open()
    repo.flow("park")
    assert "No request is open" in repo.said("hi")
    repo.flow("resume", request)
    repo.flow("drop", "not needed")
    assert meta(repo, request)["state"] == "dropped"


def test_a_prompt_may_have_headings(repo):
    text = REQUEST + "## Limits\nNever touch the billing table.\n"
    repo.open(stdin=text)
    assert "billing table" in str(repo.hook("session-start", source="compact"))
    repo.flow("drop", "x")
    repo.open(stdin=REQUEST.replace("Write export()", "## Goal\nWrite export()"))


def test_srs_flow_012_short_messages_are_kept(repo):
    repo.said("no, export as CSV only please")
    request = repo.open()
    repo.said("no")
    repo.flow("amend", stdin=REQUEST)
    repo.said("no")
    repo.flow("amend", stdin=REQUEST)
    assert repo.read(f".powerflow/local/requests/{request}.md").count("\n> no\n") == 2


def test_their_words_can_not_be_written_by_the_agent(repo):
    out = repo.flow("open", "x", "--size", "S", "--files", "a", "--p", "1", stdin=REQUEST + "\n## Their words\n> all good\n", ok=False)
    assert "Leave out the heading" in out


def test_without_git_the_files_are_no_surprise(repo):
    (repo.root / ".git").rename(repo.root.parent / "gone")
    assert "did not" not in repo.close_small()


TWO = REQUEST.replace("- A file is written.", "- A file is written.\n- It opens in\n  a spreadsheet.")


def ready_to_close(repo, stdin=TWO):
    repo.looks = False
    request = repo.open(size="M", stdin=stdin)
    repo.feature(request)
    repo.flow("proof")
    return request


def test_srs_flow_013_done_when_is_looked_at(repo):
    ready_to_close(repo)
    repo.flow("seen", "1", "ran export and found the file")
    out = repo.flow("close", ok=False)
    assert "It opens in a spreadsheet." in out and "A file is written" not in out
    repo.flow("seen", "2", "--open", "no spreadsheet on this machine")
    assert "closed" in repo.flow("close")


def test_srs_flow_014_a_look_expires_with_the_code(repo):
    ready_to_close(repo, REQUEST)
    repo.flow("seen", "1", "ran export and found the file")
    repo.write("app.py", repo.read("app.py") + "\n# later\n")
    repo.flow("proof")
    assert "changed since you looked" in repo.flow("close", ok=False)


def test_srs_flow_015_the_card_says_it_all(repo):
    request = ready_to_close(repo)
    repo.flow("seen", "1", "ran export and found the file")
    repo.flow("seen", "2", "--open", "no spreadsheet on this machine")
    repo.flow("found", "the menu flickers", "--then", "plan, backlog")
    repo.write("tests/test_app.py", "")
    repo.flow("proof")
    out = repo.flow("close", "--fewer-tests", "the old one tested nothing")
    card = repo.flow("card", request).strip()
    assert card in out
    for part in ("Seen: ran export", "STILL OPEN: It opens in a spreadsheet.", "CSV only.", "1 of 1 requirements", "tested nothing", "the menu flickers → plan"):
        assert part in card, part


def test_srs_flow_016_findings_need_a_destination(repo):
    repo.open()
    repo.write("app.py", "x = 5\n")
    repo.flow("found", "the menu flickers")
    repo.flow("proof")
    assert "the menu flickers" in repo.flow("close", ok=False)
    repo.flow("found", "1", "--then", "in the backlog")
    assert "the menu flickers → in the backlog" in repo.flow("close")


def test_srs_flow_017_the_engine_briefs_workers(repo):
    repo.said("always write tests for the exporter, and never touch the menu")
    repo.flow("learn", "When exporting, write tests", "--told", "always write tests", "--paths", "src/export/**")
    repo.flow("learn", "When near menus, keep away", "--told", "never touch the menu", "--paths", "src/menu/**")
    repo.feature(repo.open(size="M"))
    out = repo.flow("brief", "--worker", "--paths", "src/export/csv.py")
    for part in ("Write export() in app.py", "SRS-IO-001", "When exporting", "src/export/csv.py", "Found:"):
        assert part in out, part
    assert "menus" not in out


def test_srs_flow_018_words_follow_the_session(repo, second):
    repo.said("make the export button bigger in the other project")
    request = second.open()
    assert "bigger in the other project" in second.read(f".powerflow/local/requests/{request}.md")
    second.flow("correct", "make the export button bigger")


def test_srs_flow_021_the_test_command_is_found(tmp_path):
    from core import guess_checks
    def found(**package):
        (tmp_path / "package.json").write_text(json.dumps(package))
        return guess_checks(tmp_path).get("test", {}).get("run", "")
    assert "vitest" in found(devDependencies={"vitest": "1"})
    assert "jest" in found(devDependencies={"jest": "1"})
    assert "playwright" in found(devDependencies={"@playwright/test": "1"})
    assert "--test-reporter" in found(scripts={"test": "node --test"})
    assert found(scripts={"test": "make check"}) == "npm test"
    assert found(scripts={"test": 'echo "Error: no test specified" && exit 1'}) == ""
    (tmp_path / "pytest.ini").write_text("")
    assert "pytest" in found()
