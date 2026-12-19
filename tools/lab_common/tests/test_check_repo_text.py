from tools.lab_common.check_repo_text import main as run_cli


def test_require_words_flag_fails_when_env_missing(monkeypatch, capsys):
    monkeypatch.delenv("FORBIDDEN_WORDS", raising=False)
    assert run_cli(["--require-words"]) == 1
    assert "FORBIDDEN_WORDS secret is not set." in capsys.readouterr().out
