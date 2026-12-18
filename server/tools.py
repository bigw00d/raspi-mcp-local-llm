"""Shared folder tools for the Raspberry Pi MCP server.

Independent of OAuth / secrets.env / state/. Call register_tools(mcp) on any MCPServer.
"""
import os
from datetime import datetime
from pathlib import Path

from mcp.server.mcpserver.exceptions import ToolError

# Override with the MCP_SHARED_DIR environment variable if needed.
SHARED_DIR = Path(os.environ.get("MCP_SHARED_DIR", Path.home() / "shared")).resolve()
ALLOWED_EXT = {".txt", ".md", ".csv", ".log", ".json"}
MAX_BYTES = 1024 * 1024  # 1 MB


class SharedFolderError(ToolError, ValueError):
    """An expected failure. The SDK shows a ToolError's message to the AI; any other
    exception reaches the AI only as "Error executing tool ..." and is logged as a crash."""


def _safe_path(rel: str) -> Path:
    """Resolve a path and make sure it stays inside SHARED_DIR."""
    p = (SHARED_DIR / rel).resolve()
    if p != SHARED_DIR and not p.is_relative_to(SHARED_DIR):
        raise SharedFolderError("Access outside the shared folder is not allowed.")
    if any(part.startswith(".") for part in p.relative_to(SHARED_DIR).parts):
        raise SharedFolderError("Hidden files are not allowed.")
    return p


def list_shared_files(subdir: str = "") -> str:
    """List files in the shared folder (or a subfolder of it). Returns name, size and modified time."""
    base = _safe_path(subdir)
    if not base.is_dir():
        raise SharedFolderError(f"Not a folder: {subdir!r}")
    lines = []
    for p in sorted(base.iterdir()):
        if p.name.startswith("."):
            continue
        if not p.resolve().is_relative_to(SHARED_DIR):
            continue  # symlink that points outside
        rel = p.relative_to(SHARED_DIR).as_posix()
        if p.is_dir():
            lines.append(f"[DIR]  {rel}/")
        elif p.is_file():
            st = p.stat()
            mtime = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
            lines.append(f"[FILE] {rel}  ({st.st_size} bytes, {mtime})")
    return "\n".join(lines) if lines else "(empty)"


def read_shared_file(path: str) -> str:
    """Read a text file (.txt .md .csv .log .json, up to 1 MB) from the shared folder. `path` is relative to the shared folder."""
    p = _safe_path(path)
    if not p.is_file():
        raise SharedFolderError(f"File not found: {path!r}")
    if p.suffix.lower() not in ALLOWED_EXT:
        raise SharedFolderError(f"File type not allowed: {p.suffix}")
    if p.stat().st_size > MAX_BYTES:
        raise SharedFolderError("File is larger than 1 MB.")
    data = p.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp932", errors="replace")
    return text.replace("\r\n", "\n")


def register_tools(mcp) -> None:
    """Register the shared folder tools on the given MCPServer."""
    mcp.tool()(list_shared_files)
    mcp.tool()(read_shared_file)
