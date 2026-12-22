from conftest import HEAD


def row(number, text="The app shall save.", kind="functional", source="D1", criterion="The file exists after the call", method="Test"):
    return f"| SRS-IO-{number:03} | {text} | {kind} | {source} | must | {criterion} | {method} | agreed |  |\n"


def test_srs_proof_001_checks_are_run_by_the_engine(repo):
    repo.open()
    repo.write("app.py", "x = 0\n")
    out = repo.flow("proof", ok=False)
    assert "1 failed" in out and "NOT proven" in out
    assert repo.ledger("proof")[-1]["ok"] is False


def test_srs_proof_002_proof_expires_with_the_code(repo):
    repo.open()
    repo.write("app.py", "x = 2\n")
    repo.flow("proof")
    repo.tick()
    repo.write("app.py", "x = 3\n")
    assert "changed after the last proof" in repo.flow("close", ok=False)
    repo.write("app.py", "x = 2\n")
    assert "closed" in repo.flow("close")


def test_srs_proof_003_the_test_must_fail_without_the_change(repo):
    request = repo.open(size="M", files="app.py,tests/**")
    repo.feature(request)
    good = repo.read("tests/test_io.py")
    repo.write("tests/test_io.py", "def test_srs_io_001_exports():\n    assert True\n")
    repo.flow("proof")
    out = repo.flow("close", ok=False)
    assert "SRS-IO-001" in out and "pass on the old code" in out
    repo.write("tests/test_io.py", good)
    repo.flow("proof")
    assert "closed" in repo.flow("close")
    assert repo.git("worktree", "list").count("\n") == 1


def test_srs_proof_004_lost_tests_are_noticed(repo):
    repo.close_small()
    repo.open()
    repo.write("tests/test_app.py", "import app\ndef test_other():\n    pass\n")
    repo.write("tests/test_two.py", "def test_two():\n    pass\n")
    repo.flow("proof")
    repo.flow("close")
    repo.open()
    (repo.root / "tests/test_two.py").unlink()
    repo.flow("proof")
    assert "1 fewer tests" in repo.flow("close", ok=False)
    assert "closed" in repo.flow("close", "--fewer-tests", "it tested nothing")


def test_srs_proof_005_ids_in_names(repo):
    from core import Project
    from requirements import ids_in
    project = Project(repo.root)
    assert ids_in(project, "tests.test_io test_srs_io_003_saves") == {"SRS-IO-003"}
    assert ids_in(project, "SRS-IO-003 saves, and SRS-IO-004") == {"SRS-IO-003", "SRS-IO-004"}
    assert ids_in(project, "test_other") == set()


def test_srs_proof_006_rows_are_analysed(repo):
    repo.write("docs/srs/SRS-io.md", HEAD + row(1, "The app shall save and shall load.") + row(2, "The app shall be fast.")
               + row(3, source="") + row(4, criterion="It works") + row(5))
    out = repo.flow("req", ok=False)
    assert "SRS-IO-001 needs exactly one 'shall'" in out and "SRS-IO-002 says 'fast'" in out
    assert "SRS-IO-003 has no Source" in out and "SRS-IO-004 has no real Verification" in out
    assert "SRS-IO-005 " not in out.split("problems")[1]


def test_srs_proof_007_only_evidence_is_written(repo):
    request = repo.open(size="M", files="app.py")
    repo.feature(request)
    path = "docs/srs/SRS-io.md"
    repo.write(path, "Intro | with a pipe\n\n" + repo.read(path) + "\n## Analysis\nFine.\n")
    before = repo.read(path)
    repo.flow("proof")
    after = repo.read(path)
    assert "passed: test_srs_io_001_exports" in after
    assert after.replace(" passed: test_srs_io_001_exports ", "  ") == before


def test_srs_proof_008_observations_count_for_other_methods(repo):
    repo.write("docs/srs/SRS-io.md", HEAD + row(1, method="Analysis"))
    assert "0 of 1 verified" in repo.flow("req")
    repo.flow("proof", "--req", "SRS-IO-001", "--note", "read the code path, no write outside the folder")
    assert "1 of 1 verified" in repo.flow("req")
    assert "Analysis, 20" in repo.read("docs/srs/SRS-io.md")


def test_srs_proof_009_stray_ids_are_reported(repo):
    repo.write("docs/srs/SRS-io.md", HEAD + row(1))
    repo.write("tests/test_io.py", "def test_srs_io_999_gone():\n    pass\n")
    repo.flow("proof")
    assert "SRS-IO-999" in repo.flow("req", ok=False)


def test_srs_proof_010_partial_proofs_do_not_close(repo):
    repo.config(checks={"lint": {"run": "exit 0"}, "test": {"run": "exit 0"}})
    repo.open()
    repo.flow("proof", "lint")
    assert "Nothing is proven" in repo.flow("close", ok=False)
    repo.flow("proof")
    assert "closed" in repo.flow("close")


def test_no_checks_is_explained(repo):
    repo.config(checks={})
    assert "No checks are set" in repo.flow("proof", ok=False)


def test_a_check_that_hangs_is_stopped(repo):
    repo.config(checks={"slow": {"run": "sleep 20", "timeout": 1}})
    assert "exit 124" in repo.flow("proof", ok=False)
