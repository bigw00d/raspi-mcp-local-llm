"""Raspberry Pi MCP server for Claude (shared folder tools + OAuth login).

Listens on 127.0.0.1:8000 and is published through Tailscale Funnel.
Set MCP_PUBLIC_HOST to the public host name, e.g. raspi-mcp.<tailnet>.ts.net
"""
import os
from pathlib import Path

import uvicorn
from starlette.routing import Route

import mcp.server.auth.routes as auth_routes
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from auth_provider import PiOAuthProvider
from tools import register_tools

BASE_DIR = Path(__file__).resolve().parent
PUBLIC_HOST = os.environ.get("MCP_PUBLIC_HOST", "")
if not PUBLIC_HOST:
    raise SystemExit("Set MCP_PUBLIC_HOST to the public host name (e.g. raspi-mcp.<tailnet>.ts.net).")
PUBLIC_BASE = os.environ.get("MCP_PUBLIC_BASE", f"https://{PUBLIC_HOST}")
RESOURCE_URL = f"{PUBLIC_BASE}/mcp"
SCOPE = "mcp"

# Advertise "none" (public client + PKCE) as a token endpoint auth method as well.
_orig_build_metadata = auth_routes.build_metadata


def _build_metadata(*args, **kwargs):
    md = _orig_build_metadata(*args, **kwargs)
    md.token_endpoint_auth_methods_supported = ["none"]
    return md


auth_routes.build_metadata = _build_metadata

provider = PiOAuthProvider(
    secrets_path=BASE_DIR / "secrets.env",
    state_path=BASE_DIR / "state" / "tokens.json",
    issuer_url=PUBLIC_BASE,
    resource_url=RESOURCE_URL,
    redirect_uris=[
        "https://claude.ai/api/mcp/auth_callback",
        "https://claude.com/api/mcp/auth_callback",
    ],
    scope=SCOPE,
)

mcp = MCPServer(
    "raspi-mcp",
    instructions="Tools on the user's Raspberry Pi: read text files in the shared folder.",
    version="0.2.0",
    auth_server_provider=provider,
    auth=AuthSettings(
        issuer_url=PUBLIC_BASE,
        resource_server_url=RESOURCE_URL,
        required_scopes=[SCOPE],
        client_registration_options=ClientRegistrationOptions(
            enabled=False, valid_scopes=[SCOPE], default_scopes=[SCOPE]
        ),
        revocation_options=RevocationOptions(enabled=True),
        validate_token_resource=True,
    ),
)


register_tools(mcp)


app = mcp.streamable_http_app(
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[PUBLIC_HOST, f"{PUBLIC_HOST}:*", "127.0.0.1", "127.0.0.1:*", "localhost", "localhost:*"],
        allowed_origins=[PUBLIC_BASE, "https://claude.ai", "https://claude.com"],
    ),
)
app.router.routes.insert(0, Route("/login", endpoint=provider.login, methods=["GET", "POST"]))

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, proxy_headers=False, server_header=False)
