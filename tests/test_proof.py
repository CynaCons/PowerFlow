import pytest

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
    repo.config(checks={"slow": {"run": "{python} -c \"import time; time.sleep(20)\"", "timeout": 1}})
    assert "exit 124" in repo.flow("proof", ok=False)


def test_srs_proof_002_code_that_moves_during_the_checks(repo):
    repo.config(checks={"test": {"run": "echo y = 1 >> app.py"}})
    repo.open()
    assert "changed while the checks ran" in repo.flow("proof", ok=False)
    assert "about neither version" in repo.flow("close", ok=False)


def test_srs_proof_003_a_copy_that_cannot_run_proves_nothing(repo):
    repo.write(".gitignore", repo.read(".gitignore") + ".env\n")
    repo.write(".env", "x")
    repo.write("tests/conftest.py", "import pathlib\npathlib.Path('.env').read_text()\n")
    request = repo.open(size="M", files="app.py")
    repo.feature(request)
    repo.write("tests/test_io.py", "def test_srs_io_001_exports():\n    assert True\n")
    repo.flow("proof")
    assert "not even with the new code" in repo.flow("close", ok=False)
    assert "closed" in repo.flow("close", "--untried", "needs a local .env")


def test_srs_proof_003_odd_places_and_names(repo):
    request = repo.open(size="M", files="app.py")
    repo.feature(request)
    (repo.root / "tests/test_io.py").unlink()
    for name in ("tests/test_ío.py", "pkg/a/tests/test_deep.py"):
        repo.write(name, "def test_srs_io_001_exports():\n    assert True\n")
        repo.flow("proof")
        assert "pass on the old code" in repo.flow("close", ok=False), name
        (repo.root / name).unlink()


def test_srs_proof_003_only_named_rows_are_excused(repo):
    request = repo.open(size="M", files="app.py")
    repo.feature(request)
    path = "docs/srs/SRS-io.md"
    repo.write(path, repo.read(path) + f"| SRS-IO-002 | The app shall keep x. | functional | {request} | must | x is still one after the change | Test | agreed |  |\n")
    repo.write("tests/test_keep.py", "import app\ndef test_srs_io_002_keeps():\n    assert app.x == 1\n")
    repo.flow("proof")
    assert "SRS-IO-002" in repo.flow("close", "--already-there", "SRS-IO-001 no", ok=False)
    assert "closed" in repo.flow("close", "--already-there", "SRS-IO-002 it worked before")


def test_srs_proof_003_workspace_packages_are_the_old_ones(repo):
    """node_modules/lib that links into the project has to lead to the old code in the old copy."""
    from core import Project
    from proof import copy_at
    repo.write(".gitignore", "node_modules\n")
    repo.write("packages/lib/index.js", "old")
    repo.write("node_modules/other/index.js", "dep")
    (repo.root / "node_modules/@me").mkdir()
    (repo.root / "node_modules/@me/lib").symlink_to(repo.root / "packages/lib", target_is_directory=True)
    project = Project(repo.root)
    commit = project.snapshot("x")
    repo.write("packages/lib/index.js", "new")
    with copy_at(project, commit) as where:
        assert (where / "node_modules/@me/lib/index.js").read_text() == "old"
        assert (where / "node_modules/other/index.js").read_text() == "dep"
    assert repo.read("node_modules/other/index.js") == "dep" and repo.read("packages/lib/index.js") == "new"


def test_a_failing_git_hook_does_not_matter(repo):
    hook = repo.root / ".git/hooks/post-checkout"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    request = repo.open(size="M", files="app.py")
    repo.feature(request)
    repo.flow("proof")
    assert "closed" in repo.flow("close")


def test_no_report_is_explained(repo):
    repo.config(checks={"test": {"run": "exit 0"}})
    request = repo.open(size="M", files="app.py")
    repo.feature(request)
    repo.flow("proof")
    out = repo.flow("close", ok=False)
    assert "no test report" in out and "in the name of the test" not in out


def test_a_skipped_twin_does_not_block(repo):
    request = repo.open(size="M", files="app.py")
    repo.feature(request)
    repo.write("tests/test_win.py", "import pytest\n@pytest.mark.skip\ndef test_srs_io_001_windows():\n    pass\n")
    repo.flow("proof")
    assert "closed" in repo.flow("close")


def test_rows_that_are_fine_and_rows_that_are_not_seen(repo):
    repo.write("docs/srs/SRS-io.md", HEAD + row(1, "The app shall read /etc/app.conf and fast-forward.") + row(2).replace("|  |", "||")
               + row(3, method="Test (unit)") + row(4).replace("SRS-IO-004", "SRS-USER-AUTH-004"))
    out = repo.flow("req", ok=False).split("problems")[1]
    assert "SRS-IO-001" not in out and "SRS-IO-002" not in out
    assert "SRS-IO-003: Method" in out and "SRS-USER-AUTH-004" in out


def test_line_endings_are_kept(repo):
    path = repo.root / "docs/srs/SRS-io.md"
    path.parent.mkdir(parents=True)
    path.write_bytes((HEAD + row(1)).replace("\n", "\r\n").encode())
    repo.write("tests/test_io.py", "def test_srs_io_001_saves():\n    pass\n")
    repo.flow("proof")
    data = path.read_bytes()
    assert b"passed: test_srs_io_001_saves" in data and data.count(b"\n") == data.count(b"\r\n")


def test_a_stopped_check_takes_its_children_along(repo):
    import sys
    import time
    child = "import time, pathlib; time.sleep(3); pathlib.Path('late.txt').write_text('x')"
    repo.write("slow.py", f"import subprocess, sys\nsubprocess.run([sys.executable, '-c', {child!r}])\n")
    repo.config(checks={"slow": {"run": f'"{sys.executable}" slow.py', "timeout": 1}})
    repo.flow("proof", ok=False)
    time.sleep(3)
    assert not (repo.root / "late.txt").exists()


def test_srs_proof_003_an_unchanged_test_of_the_same_row_does_not_help(repo):
    repo.write("tests/test_old.py", "def test_srs_io_001_old():\n    assert True\n")
    request = repo.open(size="M", files="app.py")
    repo.feature(request)
    repo.write("tests/test_io.py", "def test_srs_io_001_exports():\n    assert True\n")
    repo.flow("proof")
    assert "pass on the old code" in repo.flow("close", ok=False)


def test_srs_proof_002_another_worktree_has_its_own_proof(repo, tmp_path):
    request = repo.open(size="M", files="app.py")
    repo.feature(request)
    repo.flow("proof")
    repo.git("worktree", "add", "-q", str(tmp_path / "b"), "-b", "other")
    other = type(repo)(tmp_path / "b", repo.home)
    other.session = "s2"
    other.flow("proof")
    assert "1 of 1 verified" in repo.flow("req")
    assert "closed" in repo.flow("close")


def test_srs_proof_002_leftovers_of_tools_are_not_source(repo):
    usual = repo.env()
    repo.env = lambda: {**usual, "PYTHONDONTWRITEBYTECODE": ""}  # here the leftovers are the point
    (repo.root / ".gitignore").unlink()
    repo.git("commit", "-qam", "no ignore file")
    repo.open()
    repo.write("app.py", "x = 2\n")
    assert "proven" in repo.flow("proof") and (repo.root / "__pycache__").is_dir()
    assert "closed" in repo.flow("close")


def test_srs_proof_002_without_git(repo):
    (repo.root / ".git").rename(repo.root.parent / "gone")
    repo.open()
    assert "NOT proven" not in repo.flow("proof")


def test_srs_proof_002_edits_in_a_submodule(repo, tmp_path):
    lib = type(repo)(tmp_path / "lib", repo.home)
    lib.write("lib.py", "y = 1\n")
    lib.git("init", "-q")
    lib.git("add", "-A")
    lib.git("commit", "-qm", "lib")
    repo.git("-c", "protocol.file.allow=always", "submodule", "add", "-q", str(lib.root), "lib")
    repo.open()
    repo.flow("proof")
    repo.write("lib/lib.py", "y = broken\n")
    assert "changed after the last proof" in repo.flow("close", ok=False)


def test_srs_proof_002_an_observation_expires_with_the_code(repo):
    request = repo.open(size="M", files="app.py")
    repo.write("docs/srs/SRS-io.md", "# IO\n\n" + HEAD + row(1, source=request, method="Demo"))
    repo.write("app.py", "x = 2\n")
    repo.flow("proof", "--req", "SRS-IO-001", "--note", "started it and saw two")
    repo.write("app.py", "x = 999\n")
    repo.flow("proof")
    assert "observed before the code changed" in repo.flow("close", "--untried", "nothing to test", ok=False)


def test_srs_proof_003_names_from_other_languages(repo):
    import proof
    from core import Project
    project = Project(repo.root)
    names = ["src/__tests__/two.js", "src/SaveTest.java", "src/SaveTests.cs", "tests/helper.py", "src/Latest.java"]
    assert [proof.runnable(project, n) for n in names] == [True, True, True, False, False]


def test_srs_proof_004_tests_lost_after_a_red_start(repo):
    repo.write("tests/test_app.py", "def test_a():\n    pass\ndef test_b():\n    pass\ndef test_c():\n    assert 0\n")
    repo.flow("proof", ok=False)
    repo.open()
    repo.write("tests/test_app.py", "def test_a():\n    pass\n")
    repo.flow("proof")
    assert "1 fewer tests" in repo.flow("close", ok=False)


def test_a_broken_table_line_is_no_crash(repo):
    repo.write("docs/srs/SRS-io.md", HEAD + "|\n" + row(1))
    assert "0 of 1 verified" in repo.flow("req")


def test_srs_proof_003_an_editable_install_is_the_old_one(repo, monkeypatch, tmp_path):
    import proof
    packages = tmp_path / "site-packages"
    packages.mkdir()
    (packages / "__editable___demo_finder.py").write_text(f"MAPPING: dict[str, str] = {{'demo': {str(repo.root)!r}}}\n")
    monkeypatch.setattr("site.getsitepackages", lambda: [str(packages)])
    copy = tmp_path / "copy" / "demo"
    copy.mkdir(parents=True)
    try:
        (tmp_path / "try").symlink_to(copy)
    except OSError:
        return
    shims = proof.installed_here(repo.root, copy, [])
    assert (copy.parent / "packages" / "demo").resolve() == copy.resolve() and shims == [str(copy.parent / "packages")]


def test_srs_proof_004_another_branch_is_no_baseline(repo):
    repo.git("checkout", "-qb", "feat")
    repo.write("tests/test_more.py", "def test_a():\n    pass\ndef test_b():\n    pass\n")
    repo.git("add", "-A")
    repo.git("commit", "-qm", "more")
    repo.flow("proof")
    repo.git("checkout", "-q", "main")
    assert "closed" in repo.close_small()


OLD = "def test_flaky_old_thing():\n    assert 0\n"


def old_red(repo):
    repo.write("tests/test_old.py", OLD)
    repo.git("add", "-A")
    repo.git("commit", "-qm", "an old failure")


def test_srs_proof_011_old_failures_do_not_block(repo):
    old_red(repo)
    repo.open()
    repo.write("other.py", "y = 1\n")
    repo.flow("proof", ok=False)
    repo.flow("park")  # unrelated work that saw the same failure changes nothing
    repo.open()
    repo.write("app.py", "x = 0\n")  # breaks test_x too
    repo.flow("proof", ok=False)
    assert "last proof failed" in repo.flow("close", ok=False)
    repo.write("app.py", "x = 3\n")
    repo.flow("proof", ok=False)
    out = repo.flow("close")
    assert "failed before and still fails" in out and "test_flaky_old_thing" in out


@pytest.mark.parametrize("proved", [True, False])
@pytest.mark.parametrize("way", ["park", "drop"])
def test_srs_proof_012_setting_work_aside_hides_nothing(repo, way, proved):
    repo.open()
    repo.write("app.py", "x = 0\n")
    if proved:
        repo.flow("proof", ok=False)
    repo.flow(*{"park": ["park"], "drop": ["drop", "not needed"]}[way])
    repo.open()
    repo.write("tests/test_more.py", "def test_more():\n    assert 1\n")
    repo.flow("proof", ok=False)
    assert "last proof failed" in repo.flow("close", ok=False)


def test_srs_proof_012_breaking_an_uncommitted_fix_again(repo):
    old_red(repo)
    repo.open()
    repo.write("tests/test_old.py", OLD.replace("0", "1"))
    repo.flow("proof")
    repo.flow("close")
    repo.open()
    repo.write("tests/test_old.py", OLD)
    repo.write("tests/test_more.py", "def test_more():\n    assert 1\n")
    repo.flow("proof", ok=False)
    assert "last proof failed" in repo.flow("close", ok=False)


def test_srs_proof_012_a_test_that_only_works_in_the_project(repo):
    repo.write(".gitignore", "local.txt\n")
    repo.write("local.txt", "fine")
    repo.write("tests/test_local.py", "def test_local():\n    assert open('local.txt').read() == 'fine'\n")
    repo.git("add", "-A")
    repo.git("commit", "-qm", "a local file")
    repo.flow("proof")
    repo.open()
    repo.write("local.txt", "broken")
    repo.write("app.py", "x = 3\n")
    repo.flow("proof", ok=False)
    assert "last proof failed" in repo.flow("close", ok=False)


def test_srs_proof_013_an_old_run_that_was_cut_off_shows_nothing(repo):
    repo.feature(repo.open(size="M", files="app.py,tests/*"))
    name = next((repo.root / "tests").glob("test_*io*.py"), repo.root / "tests/test_export.py")
    name.write_text("import time\nimport app\nwhile not hasattr(app, 'export'):\n    time.sleep(0.1)\n" + name.read_text())
    repo.config(timeout=8)
    repo.flow("proof")
    assert "did not finish on the old code" in repo.flow("close", ok=False)
