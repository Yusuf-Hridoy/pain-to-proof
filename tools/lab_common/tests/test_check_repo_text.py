from tools.lab_common.check_repo_text import main as run_cli


def test_require_words_flag_fails_when_env_missing(monkeypatch, capsys):
    monkeypatch.delenv("FORBIDDEN_WORDS", raising=False)
    assert run_cli(["--require-words"]) == 1
    assert "FORBIDDEN_WORDS secret is not set." in capsys.readouterr().out


import json


def write_case_folder(root, folder, with_page=True):
    case_dir = root / "cases" / folder
    (case_dir / "results").mkdir(parents=True, exist_ok=True)
    (case_dir / "results" / "summary.json").write_text(
        json.dumps(
            {
                "case_id": folder,
                "version": "v0",
                "status": "coming-next",
                "headline": {"value": None, "label": "Results coming soon"},
                "run": {},
            }
        ),
        encoding="utf-8",
    )
    if with_page:
        (case_dir / "case_page.md").write_text(
            "---\n"
            "case_number: 1\n"
            'title: "A case"\n'
            'one_line_pain: "Something hurts."\n'
            "---\n\n"
            "## Pain\n\nText.\n\n"
            "## My fix\n\nText.\n\n"
            "## Proof it works\n\nText.\n\n"
            "## Use it yourself\n\nText.\n\n"
            "## Limits\n\nText.\n\n"
            "## Sources\n\n- https://example.org\n",
            encoding="utf-8",
        )
    return case_dir


def test_case_folder_without_a_case_page_fails(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("FORBIDDEN_WORDS", raising=False)
    write_case_folder(tmp_path, "04-no-page", with_page=False)
    monkeypatch.chdir(tmp_path)
    assert run_cli([]) == 1
    printed = capsys.readouterr().out
    assert "04-no-page" in printed and "case_page.md" in printed


def test_no_case_folders_found_is_an_error(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("FORBIDDEN_WORDS", raising=False)
    monkeypatch.chdir(tmp_path)
    assert run_cli([]) == 1
    assert "No case folders found" in capsys.readouterr().out
