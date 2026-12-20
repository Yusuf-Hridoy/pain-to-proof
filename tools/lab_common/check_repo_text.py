"""Run every text check on the repo.

    python -m tools.lab_common.check_repo_text [--require-words]

With --require-words, an unset FORBIDDEN_WORDS is an error. CI always
passes the flag, so a missing secret cannot let a leak through.
"""

from __future__ import annotations

import sys
from pathlib import Path

from tools.lab_common.case_page_rules import check_case_page
from tools.lab_common.forbidden_words import find_forbidden_words, words_from_env
from tools.lab_common.validate_all_summaries import find_case_folders, validate_all

CASES_DIR = Path("cases")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    require_words = "--require-words" in args

    errors: list[str] = []

    folders = find_case_folders(CASES_DIR)
    if not folders:
        # Checking nothing must never look like a pass.
        print("No case folders found in cases/. Run this from the repo root.")
        return 1

    for folder in folders:
        page = folder / "case_page.md"
        if not page.is_file():
            errors.append(
                f"{folder.name}: case_page.md is missing. "
                "Every case folder needs one."
            )
            continue
        errors.extend(check_case_page(page))

    errors.extend(validate_all(CASES_DIR))

    words = words_from_env()
    if words:
        errors.extend(find_forbidden_words(Path("."), words))
    elif require_words:
        print("FORBIDDEN_WORDS secret is not set.")
        return 1
    else:
        print("Forbidden-words check skipped: FORBIDDEN_WORDS not set.")

    if errors:
        for error in errors:
            print(error)
        return 1

    print(f"All {len(folders)} case summaries are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
