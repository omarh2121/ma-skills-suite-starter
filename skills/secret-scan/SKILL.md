---
name: secret-scan
description: Scans a directory for exposed API keys, tokens, and high-entropy secrets using regex and entropy checks, with all matches masked in the output.
version: 1.0.0
---

# secret-scan

## When to use this skill
Use this before every commit, and before marking any task "done", to catch
accidentally committed credentials (API keys, tokens, private keys) before
they leave the working directory.

## Step by step
1. Run the script against the path you're about to commit (usually the repo root).
2. Review any findings — values are always masked (e.g. `ghp_****abcd`), never shown in full.
3. Remove or rotate any real secret found, then re-run until there are no findings (exit code 0).
4. The `tests/` directory is excluded by default (it contains synthetic data
   marked `FAKE`, used to test this very script); pass `--include-tests` to scan it too.

## Command
```
python scripts/secret_scan.py <path> [--json] [--include-tests] [--min-entropy 4.5] [--exclude DIR]
```

## Expected output
A Markdown (or `--json`) report listing `file`, `line`, `type`, and a masked `value`
for each finding. Exit code `0` = no findings, `1` = findings present, `2` = path not found.

## Known limitations
- Entropy-based detection is heuristic and can still produce false positives on
  unusual-but-legitimate strings (hashes, encoded binary blobs, some identifiers);
  always eyeball findings before rotating real credentials.
- Only scans text-decodable files; common binary extensions are skipped.
- No network calls are made — this never verifies whether a key is still valid.
