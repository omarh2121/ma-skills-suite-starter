"""Shared helpers for all ma-skills-suite verification scripts.

Rules enforced by convention across every script that imports this module:
- No network calls (no requests / urllib.request / http.client anywhere).
- Mutating actions default to dry-run; require --apply to write anything.
- Secrets are always masked before being printed or written to a report.
- All file I/O uses pathlib.Path and explicit encoding="utf-8".
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator

EXIT_OK = 0
EXIT_ISSUES = 1
EXIT_ERROR = 2

DEFAULT_EXCLUDE_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
    ".tox",
    "dist",
    "build",
}


def mask_secret(value: str, keep: int = 4) -> str:
    """Mask a secret value, keeping only a few leading/trailing characters.

    Never returns the full original value. Short values are fully masked.
    """
    if value is None:
        return ""
    value = str(value)
    if len(value) <= keep * 2:
        return "*" * max(len(value), 4)
    return f"{value[:keep]}{'*' * 4}{value[-keep:]}"


def shannon_entropy(s: str) -> float:
    """Shannon entropy (bits per character) of a string."""
    if not s:
        return 0.0
    freq: dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    length = len(s)
    entropy = 0.0
    for count in freq.values():
        p = count / length
        entropy -= p * math.log2(p)
    return entropy


def is_excluded(path: Path, root: Path, extra_exclude: Iterable[str] = ()) -> bool:
    """Return True if path falls under a default- or caller-excluded dir name."""
    try:
        rel_parts = path.relative_to(root).parts
    except ValueError:
        rel_parts = path.parts
    exclude_names = set(DEFAULT_EXCLUDE_DIRS) | set(extra_exclude)
    rel_posix = "/".join(rel_parts)
    for excl in exclude_names:
        excl_norm = excl.replace("\\", "/").strip("/")
        if rel_posix == excl_norm or rel_posix.startswith(excl_norm + "/"):
            return True
        if excl_norm in rel_parts:
            return True
    return False


def iter_files(
    root: Path,
    extra_exclude: Iterable[str] = (),
    extensions: Iterable[str] | None = None,
) -> Iterator[Path]:
    """Yield files under root, skipping default-excluded directories.

    extensions, if given, is a set like {".py", ".html"} (lowercase, with dot).
    """
    root = Path(root)
    if root.is_file():
        yield root
        return
    exts = {e.lower() for e in extensions} if extensions else None
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if is_excluded(path, root, extra_exclude):
            continue
        if exts is not None and path.suffix.lower() not in exts:
            continue
        yield path


def read_text(path: Path, default: str = "") -> str:
    path = Path(path)
    if not path.exists():
        return default
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return default


def write_text(path: Path, content: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def backup_file(path: Path) -> Path | None:
    """Copy path to path.bak (overwriting any previous .bak). Returns bak path."""
    path = Path(path)
    if not path.exists():
        return None
    bak = path.with_suffix(path.suffix + ".bak") if path.suffix else Path(str(path) + ".bak")
    bak = Path(str(path) + ".bak")
    bak.write_text(read_text(path), encoding="utf-8")
    return bak


def add_apply_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually write changes. Default is dry-run (no files modified).",
    )


def add_json_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of a text report.",
    )


@dataclass
class Report:
    """A simple structured report: a title, a list of finding dicts, and
    free-form metadata. Rendered as text/Markdown or JSON."""

    title: str
    findings: list[dict] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def add(self, **kwargs) -> None:
        self.findings.append(kwargs)

    def to_dict(self) -> dict:
        return {"title": self.title, "meta": self.meta, "findings": self.findings}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

    def to_markdown(self) -> str:
        lines = [f"# {self.title}", ""]
        for key, value in self.meta.items():
            lines.append(f"- **{key}**: {value}")
        if self.meta:
            lines.append("")
        if not self.findings:
            lines.append("No findings.")
        else:
            for i, finding in enumerate(self.findings, start=1):
                lines.append(f"## Finding {i}")
                for key, value in finding.items():
                    lines.append(f"- **{key}**: {value}")
                lines.append("")
        return "\n".join(lines).rstrip() + "\n"

    def to_text(self) -> str:
        return self.to_markdown()


SECRET_PATTERNS: dict[str, str] = {
    "aws_access_key_id": r"AKIA[0-9A-Z]{16}",
    "github_token": r"gh[pousr]_[A-Za-z0-9]{36,}",
    "slack_token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
    "generic_private_key": r"-----BEGIN (?:RSA|EC|DSA|OPENSSH|PGP) PRIVATE KEY-----",
    "google_api_key": r"AIza[0-9A-Za-z_-]{35}",
    "generic_assignment": (
        r"(?i)\b(api[_-]?key|secret|token|password|passwd|access[_-]?key)"
        r"\s*[:=]\s*['\"]?([A-Za-z0-9/+=_\-]{8,})['\"]?"
    ),
}


def print_stderr(message: str) -> None:
    print(message, file=sys.stderr)


def project_root_from(start: Path) -> Path:
    """Walk upward from start looking for a .git directory; fall back to start."""
    current = Path(start).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / ".git").exists():
            return candidate
    return current
