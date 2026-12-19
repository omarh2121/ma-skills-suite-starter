---
name: frontmatter-validator
description: Validates SKILL.md frontmatter across a skills directory, checking required fields, description length, kebab-case naming, and semver version format.
version: 1.0.0
---

# frontmatter-validator

## When to use this skill
Use whenever you add or edit a `SKILL.md` file, to make sure Claude Code and
Cursor can parse it correctly and that it meets this suite's own conventions.

## Step by step
1. Run the script against your `skills/` directory.
2. Fix any reported error: missing `---` delimiters, missing required field,
   `name` not matching the folder name, `description` over 200 characters, or
   `version` not in `X.Y.Z` form.
3. Re-run until there are no findings (exit code `0`).

## Command
```
python scripts/validate_frontmatter.py <skills_dir> [--json]
```

## Expected output
A Markdown (or `--json`) report listing one finding per skill/error, e.g.
`secret-scan: 'description' is 210 chars, max is 200`. Exit `1` if any
findings, `0` if every `SKILL.md` is valid.

## Known limitations
- Uses a minimal line-based frontmatter parser (no PyYAML dependency); it only
  supports flat `key: value` pairs, not nested YAML structures.
- Does not validate the Markdown body content below the frontmatter, only the
  frontmatter block itself.
