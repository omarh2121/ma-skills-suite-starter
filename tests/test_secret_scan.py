from __future__ import annotations

from pathlib import Path

from scripts import secret_scan
from scripts._common import EXIT_ERROR, EXIT_ISSUES, EXIT_OK

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_detects_known_secret_patterns(capsys):
    code = secret_scan.main([str(FIXTURES / "secrets" / "fake_keys.txt"), "--include-tests"])
    out = capsys.readouterr().out
    assert code == EXIT_ISSUES
    assert "aws_access_key_id" in out or "github_token" in out


def test_clean_directory_has_no_findings(tmp_path, capsys):
    clean_file = tmp_path / "clean.py"
    clean_file.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    code = secret_scan.main([str(tmp_path)])
    out = capsys.readouterr().out
    assert code == EXIT_OK
    assert "No findings." in out


def test_secret_values_are_always_masked(capsys):
    secret_scan.main([str(FIXTURES / "secrets" / "fake_keys.txt"), "--include-tests"])
    out = capsys.readouterr().out
    assert "AKIAFAKEFAKEFAKEFAKE" not in out
    assert "****" in out


def test_nonexistent_path_returns_error(capsys):
    code = secret_scan.main(["/this/path/does/not/exist/anywhere"])
    assert code == EXIT_ERROR


def test_tests_fixtures_excluded_by_default(tmp_path, capsys):
    fixtures_dir = tmp_path / "tests" / "fixtures"
    fixtures_dir.mkdir(parents=True)
    (fixtures_dir / "secret.txt").write_text("AKIAFAKEFAKEFAKEFAKE\n", encoding="utf-8")
    code = secret_scan.main([str(tmp_path)])
    out = capsys.readouterr().out
    assert code == EXIT_OK
    assert "No findings." in out


def test_include_tests_flag_scans_fixtures(tmp_path, capsys):
    fixtures_dir = tmp_path / "tests" / "fixtures"
    fixtures_dir.mkdir(parents=True)
    (fixtures_dir / "secret.txt").write_text("AKIAFAKEFAKEFAKEFAKE\n", encoding="utf-8")
    code = secret_scan.main([str(tmp_path), "--include-tests"])
    assert code == EXIT_ISSUES
