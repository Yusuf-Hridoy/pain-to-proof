import subprocess
from pathlib import Path

from tools.lab_common.forbidden_words import find_forbidden_words, words_from_env


def make_repo(tmp_path: Path, file_name: str, text: str) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / file_name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", file_name], cwd=tmp_path, check=True)
    return tmp_path


def test_forbidden_word_found_case_insensitive_with_line(tmp_path):
    root = make_repo(
        tmp_path, "file.md", "line one\nline two\nwe use AcmeCorp tools\n"
    )
    assert find_forbidden_words(root, ["acmecorp"]) == [
        "file.md:3: found a forbidden word"
    ]


def test_forbidden_word_inside_other_word_is_not_flagged(tmp_path):
    root = make_repo(tmp_path, "file.md", "we visited acmeville last year\n")
    assert find_forbidden_words(root, ["acme"]) == []


def test_empty_word_list_finds_nothing(tmp_path):
    root = make_repo(tmp_path, "file.md", "we use AcmeCorp tools\n")
    assert find_forbidden_words(root, []) == []


def test_words_from_env_splits_and_trims(monkeypatch):
    monkeypatch.setenv("FORBIDDEN_WORDS", " acme , ,acmecorp ")
    assert words_from_env() == ["acme", "acmecorp"]


def test_words_from_env_without_the_variable_is_empty(monkeypatch):
    monkeypatch.delenv("FORBIDDEN_WORDS", raising=False)
    assert words_from_env() == []


def test_the_forbidden_word_itself_is_never_printed(tmp_path):
    root = make_repo(tmp_path, "file.md", "line one\nwe use AcmeCorp tools\n")
    found = find_forbidden_words(root, ["acmecorp"])
    assert found == ["file.md:2: found a forbidden word"]
    assert "acmecorp" not in " ".join(found).lower()


def test_one_line_per_place_even_with_several_matching_words(tmp_path):
    root = make_repo(tmp_path, "file.md", "we use AcmeCorp tools\n")
    assert find_forbidden_words(root, ["acmecorp", "AcmeCorp", "ACMECORP"]) == [
        "file.md:1: found a forbidden word"
    ]
