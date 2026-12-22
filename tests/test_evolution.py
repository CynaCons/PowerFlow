import os
import signal
import subprocess
import sys
import time

import pytest

from conftest import HEAD, REQUEST, ROOT

SKILL = "---\nname: export\ndescription: How to export here.\n---\n\nWrite the file.\n"
# A scripted agent: solves the request when the skill (if it needs one) holds the word "carefully".
AGENT = """import os, pathlib, re, subprocess, sys
prompt = sys.stdin.read()
log = pathlib.Path({log!r})
commits = subprocess.run(["git", "log", "--all", "--oneline"], capture_output=True, text=True).stdout.count("\\n")
refs = subprocess.run(["git", "for-each-ref", "refs/powerflow"], capture_output=True, text=True).stdout
log.write_text((log.read_text() if log.exists() else "") + f"commits={{commits}} refs={{len(refs)}}\\n")
n = re.search(r"f(\\d)\\(\\)", prompt).group(1)
skill = pathlib.Path(".claude/skills/export/SKILL.md")
text = skill.read_text() if skill.exists() else ""
if {rule}:
    with open("app.py", "a") as f:
        f.write(f"\\ndef f{{n}}():\\n    return {{n}}\\n")
"""


@pytest.fixture
def exam(repo, tmp_path):
    """A project with five closed requests, each with a test that failed on the old code."""
    def rule(text):
        (tmp_path / "agent.py").write_text(AGENT.format(log=str(tmp_path / "log"), rule=text))
    repo.rule, repo.log = rule, tmp_path / "log"
    repo.agent = f'"{sys.executable}" "{tmp_path / "agent.py"}"'
    repo.config(agent=repo.agent)
    for n in range(5):
        request = repo.open(size="M", files="app.py", stdin=REQUEST.replace("export()", f"f{n}()"))
        path = repo.root / "docs/srs/SRS-io.md"
        old = path.read_text() if path.is_file() else "# IO\n\n" + HEAD
        repo.write("docs/srs/SRS-io.md", old + f"| SRS-IO-00{n} | The app shall return number {n}. | functional | {request} | must | f{n} returns the number {n} | Test | agreed |  |\n")
        repo.write("app.py", repo.read("app.py") + f"\ndef f{n}():\n    return {n}\n")
        repo.write(f"tests/test_f{n}.py", f"import app\ndef test_srs_io_00{n}():\n    assert app.f{n}() == {n}\n")
        repo.flow("proof")
        repo.flow("close")
        repo.git("add", "-A")
        repo.git("commit", "-qm", f"f{n}")
    return repo


def wait_for(what, limit=60):
    end = time.monotonic() + limit
    while not what():
        assert time.monotonic() < end, "it never happened"
        time.sleep(0.05)


def candidate(repo, text=SKILL.replace("file.", "file carefully.")):
    folder = repo.root.parent / "candidate"
    folder.mkdir(exist_ok=True)
    (folder / "SKILL.md").write_text(text)
    return str(folder)


def test_srs_evo_001_srs_evo_005_srs_evo_006_srs_evo_007_a_whole_try(exam):
    exam.write(".claude/skills/export/SKILL.md", SKILL)
    exam.rule("True")
    folder = candidate(exam)
    out = exam.flow("try", folder, "--go", ok=False)
    assert "Not installed: +0" in out
    assert "20 agent runs" in out, "SRS-EVO-007: the third round can't change the result"
    assert "already failed" in exam.flow("try", folder, "--go", ok=False), "SRS-EVO-005"
    exam.rule("'carefully' in text")
    out = exam.flow("try", candidate(exam, SKILL.replace("file.", "file very carefully.")), "--go")
    assert "Installed: +15" in out and "very carefully" in exam.read(".claude/skills/export/SKILL.md")
    seen = exam.log.read_text().splitlines()
    assert set(seen) == {"commits=1 refs=0"}, "SRS-EVO-006"
    exam.flow("undo")
    assert exam.read(".claude/skills/export/SKILL.md") == SKILL
    assert exam.git("worktree", "list").count("\n") == 1


def test_srs_evo_002_nothing_may_break():
    from replay import judge
    good = {f"INT-{n}": (0, 3) for n in range(4)}
    assert judge(good)[0]
    better, why = judge({**good, "INT-9": (3, 0)})
    assert not better and "INT-9" in why


def test_srs_evo_003_it_says_what_it_costs(exam):
    exam.rule("True")
    out = exam.flow("try", candidate(exam))
    assert "up to 30 agent runs" in out and not exam.log.exists()


def test_srs_evo_004_small_steps(repo):
    lines = "\n".join(f"line {n}" for n in range(12))
    repo.write(".claude/skills/export/SKILL.md", SKILL + lines)
    changed = "\n".join(f"line {n}" + ("x" if n % 2 else "") for n in range(12))
    assert "separate edits" in repo.flow("try", candidate(repo, SKILL + changed), ok=False)
    assert "8000 characters" in repo.flow("try", candidate(repo, SKILL + "x" * 8000), ok=False)


def test_too_few_requests_are_no_exam(repo):
    assert "takes 5" in repo.flow("try", candidate(repo), ok=False)


def test_srs_evo_008_a_reflex_knows_the_past(repo):
    for text in ("x = 1  # TODO a\n", "x = 2\n", "x = 3  # TODO b\n"):
        repo.open()
        repo.write("app.py", text)
        repo.flow("proof")
        repo.flow("close")
    repo.write("app.py", "x = 4\n")
    out = repo.flow("harden", "No TODO", "--forbid", "TODO", "--in", "*.py", "--bad", "# TODO")
    assert "last 3 requests that could be checked it would have spoken up in 2" in out


@pytest.mark.skipif(os.name == "nt", reason="Windows has no termination signal to clean up after")
def test_srs_evo_009_a_cut_off_try_goes_on(exam):
    exam.write(".claude/skills/export/SKILL.md", SKILL)
    exam.rule("True")
    folder = candidate(exam)
    work = subprocess.Popen([sys.executable, str(ROOT / "engine/flow.py"), "try", folder, "--go"], cwd=exam.root, env=exam.env(),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wait_for(lambda: exam.log.exists() and exam.log.read_text().count("\n") >= 4)
    work.send_signal(signal.SIGTERM)
    work.wait(30)
    assert exam.git("worktree", "list").count("\n") == 1
    out = exam.flow("try", folder, "--go", ok=False)
    assert 0 < int(out.split(" agent runs")[0].split()[-1]) < 20


def test_srs_evo_011_an_agent_that_does_not_run_judges_nothing(exam):
    exam.config(agent="no-such-agent-here")
    out = exam.flow("try", candidate(exam), "--go", ok=False)
    assert "nothing was judged" in out
    exam.config(agent=exam.agent)
    exam.rule("'carefully' in text")
    assert "Installed: +15" in exam.flow("try", candidate(exam), "--go")


@pytest.mark.skipif(os.name == "nt", reason="reads the process list of Linux")
@pytest.mark.parametrize("how", ["late", signal.SIGTERM, getattr(signal, "SIGHUP", None)])
def test_srs_evo_012_nothing_keeps_running(exam, how):
    length = f"98{os.getpid()}"  # finds our own process in the list
    alive = lambda: subprocess.run(["pgrep", "-f", f"sleep {length}"], capture_output=True, text=True).stdout.split()
    exam.config(agent=f"sleep {length}; true", timeout=1 if how == "late" else 600)
    work = subprocess.Popen([sys.executable, str(ROOT / "engine/flow.py"), "try", candidate(exam), "--go"], cwd=exam.root,
                            env=exam.env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wait_for(alive)
    if how != "late":
        work.send_signal(how)
    work.wait(120)
    time.sleep(0.5)
    assert not alive()


def test_srs_evo_013_kept_results_fit_only_the_same_try(exam):
    folder, breaks = candidate(exam), "log.read_text().count('\\n') % 5 or sys.exit(3)"  # every fifth run stops the try
    exam.write(".claude/skills/export/SKILL.md", SKILL)
    exam.rule(breaks)
    assert "nothing was judged" in exam.flow("try", folder, "--go", ok=False)
    exam.write(".claude/skills/export/SKILL.md", SKILL.replace("file", "table"))
    exam.rule("True")
    assert "20 agent runs" in exam.flow("try", folder, "--go", ok=False)


def test_a_clone_does_not_claim_a_clean_past(repo):
    repo.open()
    repo.write("app.py", "x = 1  # TODO\n")
    repo.flow("proof")
    name = repo.flow("close") and next((repo.root / ".powerflow/history").glob("INT-*.json")).stem
    repo.write("app.py", "x = 1\n")
    for end in ("start", "end"):
        repo.git("update-ref", "-d", f"refs/powerflow/{name}/{end}")
    assert "unknown" in repo.flow("harden", "No TODO", "--forbid", "TODO", "--in", "*.py", "--bad", "# TODO")


def test_srs_evo_010_requests_without_tests_are_no_exam(repo):
    for n in range(5):
        request = repo.open(size="M", files="app.py")
        repo.write("docs/srs/SRS-io.md", "# IO\n\n" + HEAD +
                   f"| SRS-IO-00{n} | The app shall read well. | usability | {request} | must | a person reads it without a question | Review | agreed |  |\n")
        repo.write("app.py", f"x = 1{n}\n")
        repo.flow("proof", "--req", f"SRS-IO-00{n}", "--note", "read it aloud once, fine")
        repo.flow("proof")
        repo.flow("close")
    assert "Only 0 past requests" in repo.flow("try", candidate(repo), ok=False)
