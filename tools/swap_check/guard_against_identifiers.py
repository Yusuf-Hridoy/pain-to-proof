"""Stop anything that could name a real repo, person or pull request.

The published results are about test quality, not about people. This is the
last gate before a result file is written.
"""

from __future__ import annotations

import re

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
