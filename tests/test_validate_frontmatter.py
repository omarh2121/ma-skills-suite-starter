from __future__ import annotations

from pathlib import Path

from scripts import validate_frontmatter
from scripts._common import EXIT_ISSUES, EXIT_OK

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_real_skills_directory_is_valid(capsys):
    code = validate_frontmatter.main([str(REPO_ROOT / "skills")])
    out = capsys.readouterr().out
    assert code == EXIT_OK, out
    assert "No findings." in out


def test_missing_required_fields_detected(capsys):
    code = validate_frontmatter.main([str(FIXTURES / "skills_bad")])
    out = capsys.readouterr().out
    assert code == EXIT_ISSUES
    assert "missing required field" in out


def test_description_too_long_detected(capsys):
    code = validate_frontmatter.main([str(FIXTURES / "skills_bad")])
    out = capsys.readouterr().out
    assert code == EXIT_ISSUES
    assert "max is 200" in out


def test_nonexistent_skills_dir_errors(capsys):
    code = validate_frontmatter.main(["/does/not/exist/skills"])
    assert code == 2


def test_name_mismatch_detected(tmp_path, capsys):
    skill_dir = tmp_path / "my-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: other-name\ndescription: ok\nversion: 1.0.0\n---\n\nbody\n",
        encoding="utf-8",
    )
    code = validate_frontmatter.main([str(tmp_path)])
    out = capsys.readouterr().out
    assert code == EXIT_ISSUES
    assert "does not match folder name" in out
