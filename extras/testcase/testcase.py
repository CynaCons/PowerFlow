"""Test cases written as steps: an action and the result you expect.

Copy into your test folder and import the fixture in conftest.py:
    from testcase import step
"""
import json
import os

import pytest


@pytest.fixture
def step(request):
    done = []

    def run(action, act, expected, check=lambda: True):
        row = {"test": request.node.name, "objective": (request.node.function.__doc__ or "").strip(),
               "action": action, "expected": expected, "result": "failed"}
        done.append(row)
        act()
        assert check() is not False, f"Step {len(done)}: {action}. Expected: {expected}"
        row["result"] = "passed"

    yield run
    path = os.environ.get("POWERFLOW_STEPS")
    if path and done:
        with open(path, "a", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in done)
