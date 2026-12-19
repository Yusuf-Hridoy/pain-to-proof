"""Find words that must never appear in the repo.

The words themselves are never stored here. They come from the
FORBIDDEN_WORDS environment variable, which is a GitHub secret in CI.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path


def words_from_env() -> list[str]:
    """Split FORBIDDEN_WORDS on commas, trim spaces, drop empty items."""
    raw = os.environ.get("FORBIDDEN_WORDS", "")
    return [piece.strip() for piece in raw.split(",") if piece.strip()]


def _tracked_files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return [line for line in result.stdout.splitlines() if line]


def find_forbidden_words(root: Path, words: list[str]) -> list[str]:
    """Lines like "path:line: found a forbidden word" for every whole-word hit.

    The word itself is never printed. CI logs on a public repo are public, so
    naming the word there would leak the very thing this check protects.
    """
    if not words:
        return []
    root = Path(root)
    patterns = [
        re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE) for word in words
    ]
    hits: list[str] = []
    for relative in _tracked_files(root):
        try:
            text = (root / relative).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if any(pattern.search(line) for pattern in patterns):
                hits.append(f"{relative}:{number}: found a forbidden word")
    return hits
