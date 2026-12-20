"""Check every case folder's results/summary.json.

Run it from the repo root:

    python -m tools.lab_common.validate_all_summaries [cases_dir]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from tools.lab_common.summary_schema import SummaryError, load_summary

CASE_FOLDER_PATTERN = re.compile(r"^\d\d-[a-z0-9]+(-[a-z0-9]+)*$")


def find_case_folders(cases_dir: Path) -> list[Path]:
    """Folders named NN-name inside cases_dir, sorted by name."""
    cases_dir = Path(cases_dir)
    if not cases_dir.is_dir():
        return []
    folders = [
        child
        for child in cases_dir.iterdir()
        if child.is_dir() and CASE_FOLDER_PATTERN.match(child.name)
    ]
    return sorted(folders, key=lambda folder: folder.name)


def find_badly_named_folders(cases_dir: Path) -> list[Path]:
    """Folders inside cases_dir that are not named NN-name."""
    cases_dir = Path(cases_dir)
    if not cases_dir.is_dir():
        return []
    return sorted(
        (
            child
            for child in cases_dir.iterdir()
            if child.is_dir() and not CASE_FOLDER_PATTERN.match(child.name)
        ),
        key=lambda folder: folder.name,
    )


def validate_all(cases_dir: Path) -> list[str]:
    """One plain-English line per problem. An empty list means all is well."""
    errors: list[str] = []
    for folder in find_badly_named_folders(cases_dir):
        errors.append(
            f"{folder.name}: a case folder must be named like 01-short-name, "
            "using lower case letters, numbers and single dashes."
        )
    for folder in find_case_folders(cases_dir):
        summary_path = folder / "results" / "summary.json"
        if not summary_path.is_file():
            errors.append(
                f"{folder.name}: results/summary.json is missing. "
                "Every case folder needs one."
            )
            continue
        try:
            summary = load_summary(summary_path)
        except SummaryError as problem:
            errors.append(str(problem))
            continue
        if summary.case_id != folder.name:
            errors.append(
                f"{folder.name}: case_id is '{summary.case_id}' but the folder "
                f"is named '{folder.name}'. They must match."
            )
    return errors


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    cases_dir = Path(args[0]) if args else Path("cases")
    errors = validate_all(cases_dir)
    if errors:
        for error in errors:
            print(error)
        return 1
    print(f"All {len(find_case_folders(cases_dir))} case summaries are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
