"""Raspberry Pi MCP server for LAN use (no OAuth).

Reached only through an SSH tunnel (http://127.0.0.1:8001/mcp); SSH handles
authentication. Listens on 127.0.0.1:8001 only; this is fixed in code and not
read from the environment. Does not use auth_provider.py, secrets.env or
state/, and writes no files.
"""
import uvicorn

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from tools import register_tools

HOST = "127.0.0.1"
PORT = 8001
MCP_PATH = "/mcp"

mcp = MCPServer(
    "raspi-mcp-lan",
    instructions="Tools on the user's Raspberry Pi: read text files in the shared folder.",
    version="0.2.0",
)


register_tools(mcp)


app = mcp.streamable_http_app(
    streamable_http_path=MCP_PATH,
    stateless_http=True,
    host=HOST,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[f"127.0.0.1:{PORT}", f"localhost:{PORT}"],
        allowed_origins=[f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"],
    ),
)

if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT, proxy_headers=False, server_header=False)
