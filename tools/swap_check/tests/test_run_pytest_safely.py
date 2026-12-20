import subprocess
import sys
import time
from pathlib import Path

from tools.swap_check.run_pytest_safely import run_pytest_safely


def is_alive(pid: int) -> bool:
    if sys.platform == "win32":
        output = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True,
            text=True,
        ).stdout
        return str(pid) in output
    try:
        import os

        os.kill(pid, 0)
    except OSError:
        return False
    return True


def write_tree(tmp_path: Path, test_source: str) -> Path:
    tree = tmp_path / "tree"
    (tree / "tests").mkdir(parents=True)
    (tree / "conftest.py").write_text("", encoding="utf-8")
    (tree / "tests" / "test_thing.py").write_text(test_source, encoding="utf-8")
    return tree


def test_a_passing_test_is_reported_as_passed(tmp_path):
    tree = write_tree(tmp_path, "def test_ok():\n    assert 1 + 1 == 2\n")
    result = run_pytest_safely(tree, ["tests/test_thing.py"], sys.executable, 60)
    assert result.outcomes == {"test_ok": "passed"}
    assert not result.timed_out


def test_parametrized_cases_fold_into_one_test_id(tmp_path):
    source = (
        "import pytest\n"
        "@pytest.mark.parametrize('n', [1, 2])\n"
        "def test_n(n):\n    assert n == 1\n"
    )
    tree = write_tree(tmp_path, source)
    result = run_pytest_safely(tree, ["tests/test_thing.py"], sys.executable, 60)
    assert result.outcomes == {"test_n": "failed"}


def test_an_import_error_is_a_crash(tmp_path):
    tree = write_tree(tmp_path, "from nowhere_at_all import thing\n\ndef test_x():\n    assert thing\n")
    result = run_pytest_safely(tree, ["tests/test_thing.py"], sys.executable, 60)
    assert result.collection_error
    assert set(result.outcomes.values()) == {"crashed"}


def test_timeout_kills_child_processes(tmp_path):
    source = (
        "import subprocess, sys, time, pathlib\n"
        "def test_forks():\n"
        "    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(300)'])\n"
        "    pathlib.Path('child_pid.txt').write_text(str(child.pid))\n"
        "    time.sleep(300)\n"
    )
    tree = write_tree(tmp_path, source)
    result = run_pytest_safely(tree, ["tests/test_thing.py"], sys.executable, 10)
    assert result.timed_out
    pid = int((tree / "child_pid.txt").read_text())
    time.sleep(2)
    assert not is_alive(pid)


def test_the_tests_cannot_see_a_variable_we_removed(tmp_path):
    import os

    source = (
        "import os\n"
        "def test_no_token():\n"
        "    assert 'GITHUB_TOKEN' not in os.environ\n"
    )
    tree = write_tree(tmp_path, source)
    clean = {k: v for k, v in os.environ.items() if k != "GITHUB_TOKEN"}
    result = run_pytest_safely(
        tree, ["tests/test_thing.py"], sys.executable, 60, env=clean
    )
    assert result.outcomes == {"test_no_token": "passed"}
