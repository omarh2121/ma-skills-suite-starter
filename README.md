# MA Claude Code & Cursor Skills — Free Starter

Two production-tested Agent Skills for [Claude Code](https://claude.com/claude-code) and [Cursor](https://cursor.com), backed by deterministic, offline Python standard-library scripts.

Most "agent skills" are loose Markdown prompts asking the model to *please check for secrets* or *remember to validate YAML*. That drifts from run to run. Here, each `SKILL.md` tells the agent **when** and **how** to invoke a real Python script that parses files, enforces concrete rules, and returns a deterministic exit code (`0` clean, `1` findings, `2` error).

- **Pure Python 3.10+ stdlib** — zero third-party runtime dependencies, no API keys required.
- **100% local, 0 network calls** — enforced both statically (AST check) and dynamically (monkeypatched `socket.socket.connect`) in `pytest`.
- **Cross-platform** — verified on Windows 11 and Linux.
- **MIT licensed** — free to inspect, run, and adapt in your own projects.

---

## Included in this Free Starter

| Skill | Script | What it does |
|---|---|---|
| `secret-scan` | `scripts/secret_scan.py` | Scans a directory for exposed API keys, tokens, private keys, and high-entropy strings. Always masks matched values (e.g. `ghp_****abcd`). |
| `frontmatter-validator` | `scripts/validate_frontmatter.py` | Validates `skills/<name>/SKILL.md` frontmatter (`---` delimiters, required `name`/`description`/`version`, kebab-case folder match, description <= 200 chars, semver `X.Y.Z`) without needing PyYAML. |

---

## 60-Second Quickstart

### macOS / Linux (bash)

```bash
git clone https://github.com/omarh2121/ma-skills-suite-starter.git
cd ma-skills-suite-starter

# 1. Validate the included SKILL.md files
python3 scripts/validate_frontmatter.py skills

# 2. Scan the repo for accidentally exposed secrets
python3 scripts/secret_scan.py .

# 3. Install into Claude Code (global skills directory)
mkdir -p ~/.claude/skills
cp -R skills/secret-scan skills/frontmatter-validator ~/.claude/skills/

# 4. Run the test suite (requires pytest)
pip install pytest
pytest
```

### Windows (PowerShell)

```powershell
git clone https://github.com/omarh2121/ma-skills-suite-starter.git
cd ma-skills-suite-starter

# 1. Validate the included SKILL.md files (use `py` if `python` is not on PATH)
python scripts\validate_frontmatter.py skills

# 2. Scan the repo for accidentally exposed secrets
python scripts\secret_scan.py .

# 3. Install into Claude Code (global skills directory)
New-Item -ItemType Directory -Force -Path "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force skills\secret-scan, skills\frontmatter-validator "$HOME\.claude\skills\"

# 4. Run the test suite (requires pytest)
python -m pip install pytest
pytest
```

Restart your Claude Code or Cursor session after copying `SKILL.md` files so the agent picks them up.

---

## Usage Examples

### 1. `secret-scan` (`scripts/secret_scan.py`)

Scan a project directory before committing (read-only; `tests/` is excluded by default so synthetic test fixtures do not trigger false positives):

```bash
# Markdown report (default)
python3 scripts/secret_scan.py .

# Machine-readable JSON output
python3 scripts/secret_scan.py . --json

# Tune entropy threshold or exclude extra folders
python3 scripts/secret_scan.py . --min-entropy 5.0 --exclude vendor --exclude fixtures

# Explicitly scan tests/ as well (will catch the synthetic FAKE fixtures in this repo)
python3 scripts/secret_scan.py tests/fixtures/secrets/fake_keys.txt --include-tests
```

**Exit codes:** `0` = no findings, `1` = findings detected (values always masked), `2` = path not found.

### 2. `frontmatter-validator` (`scripts/validate_frontmatter.py`)

Validate every `SKILL.md` under a skills directory:

```bash
# Validate this repo's skills/
python3 scripts/validate_frontmatter.py skills

# Machine-readable JSON output
python3 scripts/validate_frontmatter.py skills --json

# See how it flags broken frontmatter (using the included test fixtures)
python3 scripts/validate_frontmatter.py tests/fixtures/skills_bad
```

**Exit codes:** `0` = all skills valid, `1` = validation errors found, `2` = skills directory not found.

---

## Free Starter vs. Full Production Suite

This repository contains 2 standalone skills from the **MA Claude Code & Cursor Production Skills Suite** by Ma Web Agency.

| Feature | Free Starter (this repo) | Full Production Suite ([Gumroad — $19 intro](https://omarhajimohamed.gumroad.com/l/lfpbyt)) |
|---|---|---|
| **Skills & Python stdlib scripts** | 2 (`secret-scan`, `frontmatter-validator`) | **15 production skills** (adds `safe-shell-runner`, `mcp-config-lint`, `release-readiness`, `test-gate`, `code-audit`, `git-commit-hygiene`, `env-example-sync`, `dependency-license-check`, `context-budget-check`, `pr-review-checklist`, `changelog-writer`, `project-bootstrap-rules`, `seo-metadata-check`) |
| **Automated pytest suite** | 17 tests (for the 2 starter skills + no-network proof) | **121 passing tests** verified on Windows 11 & Linux |
| **Runtime dependencies** | Pure Python 3.10+ stdlib (no API keys) | Pure Python 3.10+ stdlib (no API keys) |
| **Cross-platform installers** | Manual copy | `install.sh` / `uninstall.sh` + `install.ps1` / `uninstall.ps1` (dry-run by default, manifest-based uninstall) |
| **Hooks & rule templates** | — | Claude Code `settings.json` hooks example, git `pre-commit` sample, `CLAUDE.md` & `.cursorrules` templates |
| **Documentation** | Quickstart README | Full onboarding, troubleshooting, and worked examples per skill |
| **License** | MIT | Commercial license (Ma Web Agency) |
| **Price** | Free | **$19 intro** on [Gumroad](https://omarhajimohamed.gumroad.com/l/lfpbyt) |

---

## License

This 2-skill starter repository is released under the [MIT License](LICENSE) — Copyright (c) 2026 Ma Web Agency.
