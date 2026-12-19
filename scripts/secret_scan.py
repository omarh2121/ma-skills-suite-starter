#!/usr/bin/env python3
"""secret-scan: finds exposed keys/tokens (regex + entropy) in a directory.

Read-only — never modifies files. No network. All matched values are masked
before being printed or written to the report. Exit 1 if any findings
(outside of default-excluded directories, see _common.DEFAULT_EXCLUDE_DIRS).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (
    EXIT_ERROR,
    EXIT_ISSUES,
    EXIT_OK,
    SECRET_PATTERNS,
    Report,
    add_json_argument,
    is_excluded,
    iter_files,
    mask_secret,
    read_text,
    shannon_entropy,
)

COMPILED_PATTERNS = {name: re.compile(pattern) for name, pattern in SECRET_PATTERNS.items()}
ENTROPY_CANDIDATE_RE = re.compile(r"[A-Za-z0-9/+_-]{24,}")
DEFAULT_MIN_ENTROPY = 4.5
TEXT_LIKE_SUFFIXES_TO_SKIP = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".gz", ".tar",
    ".woff", ".woff2", ".ttf", ".eot", ".exe", ".dll", ".so", ".pyc",
}


def scan_text(text: str, min_entropy: float) -> list[tuple[int, str, str]]:
    """Return list of (line_number, pattern_name, matched_value)."""
    findings: list[tuple[int, str, str]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for name, regex in COMPILED_PATTERNS.items():
            for match in regex.finditer(line):
                value = match.group(2) if match.groups() and len(match.groups()) >= 2 else match.group(0)
                findings.append((lineno, name, value))
        for candidate in ENTROPY_CANDIDATE_RE.findall(line):
            if _looks_like_path(candidate):
                continue
            if shannon_entropy(candidate) >= min_entropy:
                findings.append((lineno, "high_entropy_string", candidate))
    return findings


def _looks_like_path(candidate: str) -> bool:
    """Filesystem paths (e.g. /workspace/foo/bar.md) are a common source of
    false positives for entropy-based scanning; two or more '/' is a strong
    signal this is a path, not a secret token."""
    return candidate.count("/") >= 2


def scan_path(
    root: Path,
    extra_exclude: list[str] | None = None,
    include_tests: bool = False,
    min_entropy: float = DEFAULT_MIN_ENTROPY,
) -> Report:
    extra_exclude = list(extra_exclude or [])
    if not include_tests:
        extra_exclude.append("tests")
    report = Report(
        title="Secret scan report",
        meta={"root": str(root), "min_entropy": min_entropy, "include_tests": include_tests},
    )
    files_scanned = 0
    for path in iter_files(root, extra_exclude=extra_exclude):
        if path.suffix.lower() in TEXT_LIKE_SUFFIXES_TO_SKIP:
            continue
        text = read_text(path, default=None)
        if text is None:
            continue
        files_scanned += 1
        for lineno, kind, value in scan_text(text, min_entropy):
            try:
                rel = path.relative_to(Path.cwd())
            except ValueError:
                rel = path
            report.add(file=str(rel), line=lineno, type=kind, value=mask_secret(value))
    report.meta["files_scanned"] = files_scanned
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Scan a directory for exposed secrets (masked output).")
    parser.add_argument("path", nargs="?", default=".", help="Path/directory to scan.")
    parser.add_argument(
        "--exclude", action="append", default=[], help="Additional directory name/relpath to exclude (repeatable)."
    )
    parser.add_argument(
        "--include-tests",
        action="store_true",
        help="Also scan the tests/ directory (excluded by default since test files/fixtures hold intentional fake secrets).",
    )
    parser.add_argument(
        "--min-entropy",
        type=float,
        default=DEFAULT_MIN_ENTROPY,
        help="Minimum Shannon entropy (bits/char) for a candidate string to be flagged.",
    )
    add_json_argument(parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.path)

    if not root.exists():
        print(f"error: path not found: {root}", file=sys.stderr)
        return EXIT_ERROR

    report = scan_path(
        root,
        extra_exclude=args.exclude,
        include_tests=args.include_tests,
        min_entropy=args.min_entropy,
    )
    if args.json:
        print(report.to_json())
    else:
        print(report.to_markdown())

    return EXIT_ISSUES if report.findings else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
