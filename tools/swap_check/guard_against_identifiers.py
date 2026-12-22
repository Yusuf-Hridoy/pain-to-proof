"""Stop anything that could name a real repo, person or pull request.

The published results are about test quality, not about people. This is the
last gate before a result file is written.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

from tools.aidev_selection.select_aidev_prs import Candidate

# Short words would match ordinary English, so they are not worth hunting.
SHORTEST_NAME = 3


def _whole_word(needle: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![0-9A-Za-z_-]){re.escape(needle)}(?![0-9A-Za-z_-])", re.IGNORECASE)


def find_identifiers(text: str, candidate: Candidate, extra: list[str]) -> list[str]:
    """Every identifying string found in the text, as plain hit labels."""
    owner, _, repo = candidate.repo_full_name.partition("/")

    needles: list[str] = [candidate.repo_full_name]
    needles += [piece for piece in (owner, repo) if len(piece) >= SHORTEST_NAME]
    needles += [f"#{candidate.pr_number}", str(candidate.pr_number)]
    needles += [piece for piece in extra if piece and len(piece) >= SHORTEST_NAME]

    found: list[str] = []
    for needle in needles:
        if _whole_word(needle).search(text):
            label = "the pull request number" if needle.lstrip("#").isdigit() else "a name or path"
            if label not in found:
                found.append(label)
    return found


def _strings_in(value: Any) -> Iterator[str]:
    """Every string inside a decoded JSON value, keys included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if isinstance(key, str):
                yield key
            yield from _strings_in(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings_in(item)


def find_identifiers_in_record(
    record: Any, candidate: Candidate, extra: list[str]
) -> list[str]:
    """Check the record's text only. Numbers are counts, never identifiers."""
    found: list[str] = []
    for text in _strings_in(record):
        for label in find_identifiers(text, candidate, extra):
            if label not in found:
                found.append(label)
    return found
