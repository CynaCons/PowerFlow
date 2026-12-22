import json
import re


def surprise(out):
    return float(re.search(r"Surprise ([\d.]+)", out).group(1))


def lesson_files(repo):
    folder = repo.root / ".powerflow/lessons"
    return {p.name: p.read_text() for p in folder.iterdir()} if folder.is_dir() else {}


def past(repo, *scores):
    """Closed requests with these surprises, oldest first."""
    for n, score in enumerate(scores):
        repo.write(f".powerflow/history/INT-{n:04x}.json", json.dumps({"id": f"INT-{n:04x}", "closed": f"2026-01-01T00:00:{n:02}Z",
                   "surprise": score, "first_proof": True, "builder": "solo", "size": "S"}))


def test_srs_learn_001_surprise(repo):
    assert surprise(repo.close_small(p="0.95")) < 0.2
    out = repo.close_small(files="other.py", p="0.95")
    assert surprise(out) > 0.4 and "not predicted (app.py)" in out


def test_srs_learn_001_correction_is_a_surprise(repo):
    repo.said("no, the button goes on the left side")
    repo.open()
    repo.flow("correct", "the button goes on the left")
    repo.write("app.py", "x = 5\n")
    repo.flow("proof")
    assert surprise(repo.flow("close")) >= 0.7


def test_srs_learn_002_only_real_quotes_make_rules(repo):
    repo.said("Never use em dashes in the docs, I hate them")
    assert "not in the user's saved messages" in repo.flow(
        "learn", "When writing docs, use short words", "--told", "always use short words", ok=False)
    assert "active" in repo.flow("learn", "When writing docs, avoid em dashes", "--told", "never use em dashes in the docs")


def test_srs_learn_003_a_guess_needs_a_second_sighting(repo):
    repo.close_small()
    lesson = repo.flow("learn", "When the app changes, run the demo too").split()[0]
    assert "waiting" in repo.flow("lessons") and "run the demo" not in str(repo.hook("session-start"))
    assert "different request" in repo.flow("learn", "--again", lesson, ok=False)
    repo.close_small()
    repo.flow("learn", "--again", lesson)
    assert "run the demo" in str(repo.hook("session-start"))


def test_srs_learn_004_near_duplicates_are_shown(repo):
    first = repo.flow("learn", "When exporting files, write csv with a header row").split()[0]
    assert first in repo.flow("learn", "When exporting files, always write a csv header row", ok=False)


def test_srs_learn_005_reflex_must_catch_its_mistake(repo):
    base = ("harden", "No em dashes in docs.", "--in", "*.md")
    assert "does not catch" in repo.flow(*base, "--forbid", "–", "--bad", "a — b", ok=False)
    repo.write("old.md", "one\ntwo — three\n")
    assert "old.md:2" in repo.flow(*base, "--forbid", "—", "--bad", "a — b", ok=False)
    repo.write("old.md", "one\n")
    assert "is a reflex" in repo.flow(*base, "--forbid", "—", "--bad", "a — b")


def test_srs_learn_006_reflex_speaks_up(repo):
    repo.flow("harden", "No em dashes in docs.", "--in", "*.md", "--forbid", "—", "--bad", "a — b")
    repo.said("write docs")
    repo.write("doc.md", "fine\nnot — fine\n")
    repo.tick()
    out = repo.hook("turn-end")
    assert out["decision"] == "block" and "doc.md:2: No em dashes" in out["reason"]
    assert "doc.md:2: No em dashes" in repo.flow("proof", ok=False)


def test_srs_learn_007_sleep_spares_what_was_said(repo):
    repo.said("Never use em dashes in the docs")
    told = repo.flow("learn", "When writing docs, avoid em dashes", "--told", "never use em dashes").split()[0]
    repo.close_small()
    guess = repo.flow("learn", "When the app changes, run the demo too").split()[0]
    repo.close_small()
    repo.flow("learn", "--again", guess)
    repo.close_small()
    repo.flow("learn", "--again", guess)
    waiting = repo.flow("learn", "When tests hang, look at the port").split()[0]
    before = lesson_files(repo)
    past(repo, *[0.1] * 40)
    repo.flow("sleep")
    after = lesson_files(repo)
    assert after[f"{told}.json"] == before[f"{told}.json"]
    assert json.loads(after[f"{guess}.json"])["strength"] == 2.7
    assert f"{waiting}.json" not in after


def test_srs_learn_008_lessons_fit_their_space(repo):
    for n in range(30):
        repo.write(f".powerflow/lessons/L-{n:04x}.json", json.dumps({"id": f"L-{n:04x}", "text": f"When {n}, " + "x" * 150,
                   "kind": "inferred", "strength": 2 + n / 10, "sources": [], "paths": "", "born": 0}))
    text = repo.hook("session-start")["hookSpecificOutput"]["additionalContext"]
    shown = re.findall(r"- L-[0-9a-f]{4}: .*", text)
    assert sum(len(x) for x in shown) <= 2400 and "L-001d" in shown[0]


def test_srs_learn_009_everything_can_be_undone(repo):
    start = lesson_files(repo)
    lesson = repo.flow("learn", "When the app changes, run the demo too").split()[0]
    learned = lesson_files(repo)
    repo.flow("harden", "No em dashes.", "--in", "*.md", "--forbid", "—", "--bad", "—", "--lesson", lesson)
    assert lesson_files(repo) == start
    repo.flow("undo")
    assert lesson_files(repo) == learned and not list((repo.root / ".powerflow/reflexes").iterdir())
    past(repo, *[0.1] * 40)
    repo.flow("sleep")
    assert lesson_files(repo) != learned
    repo.flow("undo")
    assert lesson_files(repo) == learned
    repo.flow("undo")
    assert lesson_files(repo) == start


def test_srs_learn_010_temperature(repo):
    from core import Project
    from learning import temperature
    project = Project(repo.root)
    assert temperature(project) == 0.5
    past(repo, 0, 0, 0, 0)
    assert temperature(project) <= 0.25
    past(repo, 1, 1, 1, 1)
    assert temperature(project) >= 0.75


def test_helpful_lessons_get_stronger(repo):
    repo.said("always keep the export simple")
    lesson = repo.flow("learn", "When touching app.py, keep it simple", "--told", "keep the export simple", "--paths", "app.py").split()[0]
    repo.close_small()
    assert json.loads(lesson_files(repo)[f"{lesson}.json"])["strength"] == 4


def test_merge_is_limited(repo):
    a = repo.flow("learn", "When exporting, write a header").split()[0]
    b = repo.flow("learn", "When importing, expect a header", "--new").split()[0]
    assert "At most" in repo.flow("merge", a, b, "When moving csv, use a header", ok=False)
    repo.flow("sleep")
    repo.flow("merge", a, b, "When moving csv, use a header")
    assert len(lesson_files(repo)) == 1


def test_sleep_comes_by_itself(repo):
    past(repo, *[0.1] * 9)
    assert "Slept" in repo.close_small()
    assert "Slept" not in repo.close_small()
