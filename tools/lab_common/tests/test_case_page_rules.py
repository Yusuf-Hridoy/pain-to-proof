from pathlib import Path

from tools.lab_common.case_page_rules import (
    REQUIRED_SECTIONS,
    RESULTS_MARKER,
    check_case_page,
)

GOOD_FRONT_MATTER = {
    "case_number": 1,
    "title": "Green checks that prove nothing",
    "one_line_pain": "The tests pass but prove nothing.",
}


def write_page(tmp_path: Path, sections=None, front_matter=None) -> Path:
    sections = REQUIRED_SECTIONS if sections is None else sections
    front_matter = GOOD_FRONT_MATTER if front_matter is None else front_matter
    lines = ["---"]
    for key, value in front_matter.items():
        if isinstance(value, str):
            lines.append(f'{key}: "{value}"')
        else:
            lines.append(f"{key}: {value}")
    lines.append("---")
    lines.append("")
    for section in sections:
        lines.append(f"## {section}")
        lines.append("")
        lines.append("Some short text.")
        lines.append("")
        if section == "Proof it works":
            lines.append(RESULTS_MARKER)
            lines.append("")
    path = tmp_path / "case_page.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_sections_out_of_order_are_reported(tmp_path):
    p = write_page(
        tmp_path,
        sections=[
            "Pain",
            "Proof it works",
            "My fix",
            "Use it yourself",
            "Limits",
            "Sources",
        ],
    )
    errors = check_case_page(p)
    assert any("order" in e for e in errors)


def test_missing_section_is_named(tmp_path):
    p = write_page(
        tmp_path,
        sections=["Pain", "My fix", "Proof it works", "Use it yourself", "Sources"],
    )
    errors = check_case_page(p)
    assert any("Limits" in e for e in errors)


def test_missing_front_matter_key_is_named(tmp_path):
    p = write_page(
        tmp_path,
        front_matter={"case_number": 1, "title": "Green checks that prove nothing"},
    )
    errors = check_case_page(p)
    assert any("one_line_pain" in e for e in errors)


def test_good_page_has_no_errors(tmp_path):
    assert check_case_page(write_page(tmp_path)) == []


def test_errors_name_the_case_folder_not_just_the_file(tmp_path):
    case_dir = tmp_path / "02-ai-sites-accessibility"
    case_dir.mkdir()
    p = write_page(
        case_dir,
        sections=["Pain", "My fix", "Proof it works", "Use it yourself", "Sources"],
    )
    errors = check_case_page(p)
    assert any("02-ai-sites-accessibility/case_page.md" in e for e in errors)


def write_page_with_marker_at(tmp_path: Path, marker_sections: list[str]) -> Path:
    """Write a good page, putting the marker after each named section."""
    lines = ["---"]
    for key, value in GOOD_FRONT_MATTER.items():
        lines.append(f'{key}: "{value}"' if isinstance(value, str) else f"{key}: {value}")
    lines += ["---", ""]
    for section in REQUIRED_SECTIONS:
        lines += [f"## {section}", "", "Some short text.", ""]
        if section in marker_sections:
            lines += [RESULTS_MARKER, ""]
    path = tmp_path / "case_page.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_results_marker_missing_is_reported(tmp_path):
    p = write_page_with_marker_at(tmp_path, [])
    errors = check_case_page(p)
    assert any("results marker" in e and "case_page.md" in e for e in errors)


def test_results_marker_outside_proof_section_is_reported(tmp_path):
    p = write_page_with_marker_at(tmp_path, ["Limits"])
    errors = check_case_page(p)
    assert any("results marker" in e for e in errors)


def test_results_marker_twice_is_reported(tmp_path):
    p = write_page_with_marker_at(tmp_path, ["Proof it works", "Limits"])
    errors = check_case_page(p)
    assert any("results marker" in e and "once" in e for e in errors)


def test_page_with_the_marker_in_the_right_place_is_clean(tmp_path):
    p = write_page_with_marker_at(tmp_path, ["Proof it works"])
    assert check_case_page(p) == []
