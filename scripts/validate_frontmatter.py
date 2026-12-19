#!/usr/bin/env python3
"""frontmatter-validator: validates SKILL.md YAML-lite frontmatter.

Checks every skills/<skill-name>/SKILL.md for a frontmatter block delimited
by `---` lines containing at least: name, description, version. Validates:
- name is present, non-empty, kebab-case, and matches the parent folder name.
- description is present, non-empty, and <= 200 characters.
- version is present and looks like semver (X.Y.Z).

No network. Read-only (never writes files). Exit 1 if any skill is invalid.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import EXIT_ERROR, EXIT_ISSUES, EXIT_OK, Report, add_json_argument, read_text

MAX_DESCRIPTION_LEN = 200
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
REQUIRED_FIELDS = ("name", "description", "version")


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str]:
    """Return (fields, error). fields is None if no valid block was found."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "missing opening '---' frontmatter delimiter"
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None, "missing closing '---' frontmatter delimiter"
    fields: dict[str, str] = {}
    for line in lines[1:end_idx]:
        if not line.strip():
            continue
        if ":" not in line:
            return None, f"malformed frontmatter line (no ':'): {line!r}"
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields, ""


def validate_skill(skill_dir: Path) -> list[str]:
    """Return a list of human-readable error strings for one skill dir."""
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return [f"{skill_dir.name}: missing SKILL.md"]

    text = read_text(skill_md)
    fields, parse_error = parse_frontmatter(text)
    if fields is None:
        return [f"{skill_dir.name}: {parse_error}"]

    for required in REQUIRED_FIELDS:
        if required not in fields or not fields[required]:
            errors.append(f"{skill_dir.name}: missing required field '{required}'")

    name = fields.get("name", "")
    if name:
        if not NAME_RE.match(name):
            errors.append(
                f"{skill_dir.name}: 'name' must be kebab-case (lowercase, digits, hyphens): {name!r}"
            )
        if name != skill_dir.name:
            errors.append(
                f"{skill_dir.name}: 'name' field ({name!r}) does not match folder name ({skill_dir.name!r})"
            )

    description = fields.get("description", "")
    if description and len(description) > MAX_DESCRIPTION_LEN:
        errors.append(
            f"{skill_dir.name}: 'description' is {len(description)} chars, max is {MAX_DESCRIPTION_LEN}"
        )

    version = fields.get("version", "")
    if version and not VERSION_RE.match(version):
        errors.append(f"{skill_dir.name}: 'version' is not semver (X.Y.Z): {version!r}")

    return errors


def validate_all(skills_root: Path) -> Report:
    report = Report(title="Frontmatter validation report", meta={"skills_root": str(skills_root)})
    if not skills_root.exists():
        report.add(skill="<root>", error=f"skills root not found: {skills_root}")
        return report
    skill_dirs = sorted(p for p in skills_root.iterdir() if p.is_dir())
    report.meta["skills_checked"] = len(skill_dirs)
    for skill_dir in skill_dirs:
        for error in validate_skill(skill_dir):
            report.add(skill=skill_dir.name, error=error)
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate SKILL.md frontmatter.")
    parser.add_argument("skills_dir", nargs="?", default="skills", help="Path to the skills/ directory.")
    add_json_argument(parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    skills_root = Path(args.skills_dir)

    if not skills_root.exists():
        print(f"error: skills directory not found: {skills_root}", file=sys.stderr)
        return EXIT_ERROR

    report = validate_all(skills_root)
    if args.json:
        print(report.to_json())
    else:
        print(report.to_markdown())

    return EXIT_ISSUES if report.findings else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
