"""Rules every case_page.md must follow.

A case page tells one story in a fixed order, so readers always find the
same things in the same places.
"""

from __future__ import annotations

from pathlib import Path

import yaml

REQUIRED_SECTIONS: list[str] = [
    "Pain",
    "My fix",
    "Proof it works",
    "Use it yourself",
    "Limits",
    "Sources",
]

REQUIRED_FRONT_MATTER = {
    "case_number": int,
    "title": str,
    "one_line_pain": str,
}

TYPE_NAMES = {int: "a whole number", str: "a line of text"}


def _split_front_matter(text: str) -> tuple[str | None, str]:
    """Return (front matter text, body). Front matter is None when missing."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    for number, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return "\n".join(lines[1:number]), "\n".join(lines[number + 1 :])
    return None, text


def check_case_page(path: Path) -> list[str]:
    """One plain-English line per problem. An empty list means all is well."""
    path = Path(path)
    # Every case page is called case_page.md, so the folder is what tells
    # the reader which case has the problem.
    name = f"{path.parent.name}/{path.name}"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as problem:
        return [f"{name}: the file could not be read: {problem}"]

    errors: list[str] = []
    front_matter_text, body = _split_front_matter(text)

    if front_matter_text is None:
        errors.append(
            f"{name}: the front matter block is missing. "
            "The file must start with a line of three dashes."
        )
        front_matter: dict = {}
    else:
        try:
            loaded = yaml.safe_load(front_matter_text)
        except yaml.YAMLError as problem:
            errors.append(f"{name}: the front matter is not valid YAML: {problem}")
            loaded = None
        front_matter = loaded if isinstance(loaded, dict) else {}
        if loaded is not None and not isinstance(loaded, dict):
            errors.append(f"{name}: the front matter must be a list of keys.")

    for key, wanted_type in REQUIRED_FRONT_MATTER.items():
        if key not in front_matter:
            errors.append(f"{name}: the front matter is missing {key}.")
        elif not isinstance(front_matter[key], wanted_type) or isinstance(
            front_matter[key], bool
        ):
            errors.append(f"{name}: {key} must be {TYPE_NAMES[wanted_type]}.")

    found = [
        line[3:].strip() for line in body.splitlines() if line.startswith("## ")
    ]

    missing = [s for s in REQUIRED_SECTIONS if s not in found]
    extra = [s for s in found if s not in REQUIRED_SECTIONS]
    for section in missing:
        errors.append(f"{name}: the section '{section}' is missing.")
    for section in extra:
        errors.append(f"{name}: the section '{section}' is not allowed.")

    if not missing and not extra and found != REQUIRED_SECTIONS:
        errors.append(
            f"{name}: the sections are in the wrong order. "
            f"Expected {' -> '.join(REQUIRED_SECTIONS)}, "
            f"found {' -> '.join(found)}."
        )

    return errors
