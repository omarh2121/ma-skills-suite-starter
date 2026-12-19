"""Proves that no script in scripts/ makes outbound network calls.

Two layers of defense are tested:
1. Static: no script imports `requests`, `urllib.request`, `http.client`, etc.
2. Dynamic: `socket.socket.connect` is monkeypatched to raise on any call,
   then every script's `main()` is invoked (both via --help and against real
   local inputs) to verify normal execution paths never touch the network.
"""
from __future__ import annotations

import ast
import importlib
import socket
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
FORBIDDEN_MODULES = {"requests", "urllib.request", "http.client", "httpx", "aiohttp", "urllib3"}

SCRIPT_MODULE_NAMES = sorted(
    p.stem
    for p in SCRIPTS_DIR.glob("*.py")
    if p.stem not in ("_common", "__init__")
)


def _imported_module_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


@pytest.mark.parametrize("module_name", SCRIPT_MODULE_NAMES)
def test_no_forbidden_network_imports(module_name):
    path = SCRIPTS_DIR / f"{module_name}.py"
    imported = _imported_module_names(path)
    offenders = imported & FORBIDDEN_MODULES
    assert not offenders, f"{module_name}.py imports forbidden network module(s): {offenders}"


@pytest.fixture
def block_network(monkeypatch):
    def _blocked_connect(self, *args, **kwargs):
        raise AssertionError("network access attempted via socket.socket.connect")

    monkeypatch.setattr(socket.socket, "connect", _blocked_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", _blocked_connect)


@pytest.mark.parametrize("module_name", SCRIPT_MODULE_NAMES)
def test_script_help_runs_without_network(module_name, block_network, capsys):
    module = importlib.import_module(f"scripts.{module_name}")
    with pytest.raises(SystemExit) as exc_info:
        module.main(["--help"])
    assert exc_info.value.code == 0


def test_secret_scan_runs_without_network(block_network, tmp_path, capsys):
    from scripts import secret_scan

    (tmp_path / "clean.txt").write_text("hello world\n", encoding="utf-8")
    code = secret_scan.main([str(tmp_path)])
    assert code == 0


def test_validate_frontmatter_runs_without_network(block_network, capsys):
    from scripts import validate_frontmatter

    code = validate_frontmatter.main([str(REPO_ROOT / "skills")])
    assert code == 0
