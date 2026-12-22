import shutil

from conftest import ROOT


def test_steps_reach_the_page(repo):
    shutil.copy(ROOT / "extras/testcase/testcase.py", repo.root / "tests/testcase.py")
    repo.write("tests/conftest.py", "import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).parent))\nfrom testcase import step\n")
    repo.write("tests/test_steps.py", '''def test_counter(step):
    """The counter goes up."""
    seen = []
    step("Press plus", lambda: seen.append(1), "It shows 1", lambda: len(seen) == 1)
    step("Press plus again", lambda: seen.append(1), "It shows 2", lambda: len(seen) == 2)
''')
    repo.open()
    repo.flow("proof")
    text = open(repo.flow("page").strip(), encoding="utf-8").read()
    assert "The counter goes up." in text and "Press plus again" in text and "It shows 2" in text


def test_a_failed_step_is_named(repo):
    shutil.copy(ROOT / "extras/testcase/testcase.py", repo.root / "tests/testcase.py")
    repo.write("tests/conftest.py", "import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).parent))\nfrom testcase import step\n")
    repo.write("tests/test_steps.py", 'def test_c(step):\n    step("Press plus", lambda: None, "It shows 1", lambda: False)\n')
    assert "Step 1: Press plus. Expected: It shows 1" in repo.flow("proof", ok=False)
