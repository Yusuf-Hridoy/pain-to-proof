"""Build a throwaway virtual environment and install a project into it.

Real repos install in many different ways, so this tries the common ones in
order and stops at the first that works. Nothing here trusts the project: the
caller decides what the subprocesses are allowed to see.
"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

LOG_TAIL_CHARS = 2000

# Tried in order. The first one that succeeds wins.
PROJECT_INSTALLS: tuple[tuple[str, ...], ...] = (
    ("-e", ".[test]"),
    ("-e", ".[tests]"),
    ("-e", ".[dev]"),
    ("-e", "."),
    ("-r", "requirements-dev.txt"),
    ("-r", "requirements-test.txt"),
    ("-r", "requirements.txt"),
)

PROJECT_FILES = ("pyproject.toml", "setup.py", "setup.cfg")


@dataclass
class InstallResult:
    ok: bool
    python: str
    log_tail: str


def _venv_python(venv_dir: Path) -> str:
    if sys.platform == "win32":
        return str(venv_dir / "Scripts" / "python.exe")
    return str(venv_dir / "bin" / "python")


def _run(
    command: list[str], cwd: Path, timeout_s: int, env: dict[str, str] | None = None
) -> tuple[int, str]:
    try:
        done = subprocess.run(
            command,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=max(1, timeout_s),
        )
    except subprocess.TimeoutExpired:
        return 1, "timed out"
    except OSError as problem:
        return 1, str(problem)
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def _extra_requirement_files(tree: Path) -> list[str]:
    found = []
    for path in sorted(tree.glob("requirements*.txt")):
        name = path.name.lower()
        if "test" in name or "dev" in name:
            found.append(path.name)
    return found


def install_project(
    tree: Path,
    venv_dir: Path,
    timeout_s: int,
    env: dict[str, str] | None = None,
) -> InstallResult:
    """Make a venv for `tree`, install pytest and the project, and report.

    `env` replaces the whole environment of every pip process, so a project's
    own setup code never sees the caller's secrets.
    """
    tree = Path(tree)
    venv_dir = Path(venv_dir)
    log: list[str] = []

    code, output = _run(
        [sys.executable, "-m", "venv", str(venv_dir)], tree, timeout_s, env
    )
    log.append(output)
    if code != 0:
        return InstallResult(False, _venv_python(venv_dir), "".join(log)[-LOG_TAIL_CHARS:])

    python = _venv_python(venv_dir)
    code, output = _run([python, "-m", "pip", "install", "-q", "pytest"], tree, timeout_s, env)
    log.append(output)
    pytest_ok = code == 0

    has_project_file = any((tree / name).is_file() for name in PROJECT_FILES) or any(
        tree.glob("requirements*.txt")
    )

    project_ok = False
    for arguments in PROJECT_INSTALLS:
        if arguments[0] == "-r" and not (tree / arguments[1]).is_file():
            continue
        if arguments[0] == "-e" and not any(
            (tree / name).is_file() for name in PROJECT_FILES
        ):
            continue
        code, output = _run(
            [python, "-m", "pip", "install", "-q", *arguments], tree, timeout_s, env
        )
        log.append(output)
        if code == 0:
            project_ok = True
            break

    for name in _extra_requirement_files(tree):
        code, output = _run(
            [python, "-m", "pip", "install", "-q", "-r", name], tree, timeout_s, env
        )
        log.append(output)

    code, output = _run([python, "-c", "import pytest"], tree, timeout_s, env)
    log.append(output)
    pytest_ok = pytest_ok and code == 0

    # A repo with nothing to install is fine: it is a plain-script project.
    ok = pytest_ok and (project_ok or not has_project_file)
    return InstallResult(ok, python, "".join(log)[-LOG_TAIL_CHARS:])
