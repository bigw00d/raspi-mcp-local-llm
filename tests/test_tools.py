"""Run from the repository root: .venv/bin/python -m pytest"""
import sys
from pathlib import Path

import pytest
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
import tools  # noqa: E402


@pytest.fixture
def shared(tmp_path, monkeypatch):
    d = tmp_path / "shared"
    d.mkdir()
    (tmp_path / "secret.txt").write_text("secret")
    monkeypatch.setattr(tools, "SHARED_DIR", d.resolve())
    return d


def test_list(shared):
    assert tools.list_shared_files() == "(empty)"
    (shared / "a.txt").write_text("abc")
    (shared / "sub").mkdir()
    (shared / ".hidden").write_text("x")
    out = tools.list_shared_files()
    assert "[FILE] a.txt  (3 bytes" in out and "[DIR]  sub/" in out and ".hidden" not in out


def test_read_strips_bom_and_crlf(shared):
    (shared / "a.txt").write_bytes("\ufeffテスト\r\n".encode("utf-8"))
    assert tools.read_shared_file("a.txt") == "テスト\n"


def test_read_cp932(shared):
    (shared / "a.txt").write_bytes("日本語テスト".encode("cp932"))
    assert tools.read_shared_file("a.txt") == "日本語テスト"


@pytest.mark.parametrize("path", ["../secret.txt", "/etc/hostname", "sub/../../secret.txt"])
def test_rejects_outside(shared, path):
    with pytest.raises(ValueError, match="outside"):
        tools.read_shared_file(path)


def test_rejects_symlink_to_outside(shared):
    (shared / "link.txt").symlink_to(shared.parent / "secret.txt")
    with pytest.raises(ValueError, match="outside"):
        tools.read_shared_file("link.txt")


def test_list_omits_symlink_to_outside(shared):
    (shared / "link.txt").symlink_to(shared.parent / "secret.txt")
    assert tools.list_shared_files() == "(empty)"


def test_rejects_hidden(shared):
    (shared / ".a.txt").write_text("x")
    with pytest.raises(ValueError, match="Hidden"):
        tools.read_shared_file(".a.txt")


def test_rejects_extension_and_size(shared):
    (shared / "a.py").write_text("x")
    with pytest.raises(ValueError, match="not allowed"):
        tools.read_shared_file("a.py")
    (shared / "big.txt").write_bytes(b"x" * (tools.MAX_BYTES + 1))
    with pytest.raises(ValueError, match="larger"):
        tools.read_shared_file("big.txt")


def test_error_message_reaches_client(shared):
    # Only a ToolError's message is shown to the AI; other exceptions become a generic error.
    import anyio
    from mcp.server.mcpserver import MCPServer

    mcp = MCPServer("test")
    tools.register_tools(mcp)
    with pytest.raises(ToolError, match="File not found") as e:
        anyio.run(mcp.call_tool, "read_shared_file", {"path": "missing.txt"})
    assert not isinstance(e.value, UnexpectedToolError)
