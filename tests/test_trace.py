import re


def test_srs_view_001_trace_of_a_request(repo):
    request = repo.open(size="L", files="app.py,docs/**")
    repo.feature(request)
    repo.flow("proof")
    line = next(l for l in repo.flow("brief").splitlines() if l.endswith(" PASS"))
    repo.hook("worker-end", agent_type="powerflow:reviewer", last_assistant_message="ok\n" + line)
    repo.flow("close")
    out = repo.flow("trace", request)
    for part in ("CSV only.", "app.py, docs/**; first proof 90%", "passed, 2 tests", "PASS by powerflow:reviewer", "surprise"):
        assert part in out
    assert request in repo.flow("trace")


def test_srs_view_002_page_stands_alone(repo):
    request = repo.open(size="M")
    repo.feature(request)
    repo.flow("proof")
    repo.flow("learn", "When the app changes, run the demo too")
    path = repo.flow("page").strip()
    text = open(path, encoding="utf-8").read()
    assert not re.search(r"https?://", text)
    assert all(part in text for part in (request, "SRS-IO-001", "run the demo"))


def test_srs_view_003_page_escapes_text(repo):
    repo.said("<script>alert(1)</script> please")
    repo.open()
    text = open(repo.flow("page").strip(), encoding="utf-8").read()
    assert "<script>" not in text and "&lt;script&gt;" in text
