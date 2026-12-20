"""Run pytest once, in another process, and never let it run away.

The tests we run belong to strangers, so this module assumes they may hang,
fork children, or print a great deal. It kills the whole process group at the
time limit and reads the result from a junit XML file.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

TestResult = Literal["passed", "failed", "crashed", "skipped"]

# Worse results win when one test reports more than once.
RESULT_ORDER: dict[str, int] = {"passed": 0, "skipped": 1, "failed": 2, "crashed": 3}

CRASH_WORDS = (
    "ImportError",
    "ModuleNotFoundError",
    "AttributeError",
    "NameError",
    "CollectError",
    "CollectionError",
    "collection failure",
    "errors during collection",
)

LOG_TAIL_CHARS = 2000


@dataclass
class RunResult:
    outcomes: dict[str, TestResult] = field(default_factory=dict)
    timed_out: bool = False
    collection_error: bool = False
    log_tail: str = ""


def _worse(left: TestResult, right: TestResult) -> TestResult:
    return left if RESULT_ORDER[left] >= RESULT_ORDER[right] else right


def _test_id(classname: str, name: str) -> str:
    """Fold "tests.test_calc.TestCart" + "test_total[1]" into "TestCart::test_total"."""
    function = name.split("[", 1)[0]
    last_part = classname.rsplit(".", 1)[-1] if classname else ""
    if last_part.startswith("Test"):
        return f"{last_part}::{function}"
    return function


def _looks_like_a_crash(text: str) -> bool:
    return any(word in text for word in CRASH_WORDS)


def _start(
    command: list[str], cwd: Path, env: dict[str, str] | None = None
) -> subprocess.Popen:
    if sys.platform == "win32":
        return subprocess.Popen(
            command,
            cwd=str(cwd),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    return subprocess.Popen(
        command,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        start_new_session=True,
    )


def _kill_group(process: subprocess.Popen) -> None:
    """Kill the process and everything it started."""
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(process.pid)],
            capture_output=True,
        )
    else:
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    try:
        process.kill()
    except OSError:
        pass


def _read_junit(path: Path) -> tuple[dict[str, TestResult], bool]:
    outcomes: dict[str, TestResult] = {}
    collection_error = False
    if not path.is_file() or path.stat().st_size == 0:
        return outcomes, collection_error
    try:
        tree = ElementTree.parse(path)
    except ElementTree.ParseError:
        return outcomes, collection_error

    for case in tree.iter("testcase"):
        test_id = _test_id(case.get("classname", ""), case.get("name", ""))
        result: TestResult = "passed"
        for child in case:
            tag = child.tag
            text = " ".join(
                piece
                for piece in (child.get("type", ""), child.get("message", ""), child.text or "")
                if piece
            )
            if tag == "skipped":
                result = _worse(result, "skipped")
            elif tag == "error":
                collection_error = True
                result = _worse(result, "crashed")
            elif tag == "failure":
                result = _worse(result, "crashed" if _looks_like_a_crash(text) else "failed")
        outcomes[test_id] = _worse(outcomes.get(test_id, "passed"), result)
    return outcomes, collection_error


def run_pytest_safely(
    tree: Path,
    test_files: list[str],
    python: str,
    timeout_s: int,
    env: dict[str, str] | None = None,
) -> RunResult:
    """Run the named test files inside `tree` and report what happened.

    `env` replaces the whole environment of the pytest process, so the caller
    can keep secrets away from code it does not trust.
    """
    tree = Path(tree)
    if not test_files:
        return RunResult()

    with tempfile.TemporaryDirectory() as hold:
        report = Path(hold) / "report.xml"
        command = [
            python,
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-q",
            f"--junitxml={report}",
            *test_files,
        ]
        process = _start(command, tree, env)
        timed_out = False
        try:
            output, _ = process.communicate(timeout=max(1, timeout_s))
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_group(process)
            try:
                output, _ = process.communicate(timeout=30)
            except subprocess.TimeoutExpired:
                output = ""

        outcomes, collection_error = _read_junit(report)

    if timed_out:
        for test_id in outcomes:
            outcomes[test_id] = "crashed"

    return RunResult(
        outcomes=outcomes,
        timed_out=timed_out,
        collection_error=collection_error,
        log_tail=(output or "")[-LOG_TAIL_CHARS:],
    )
