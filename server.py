"""Face-detect MCP with a dummy-token OAuth login."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from starlette.applications import Starlette
from starlette.routing import Mount, Route

load_dotenv(Path(__file__).with_name(".env"))

from auth import OAUTH_MOUNT, FaceOAuthProvider
from devices_mcp import build_mcp

MCP_PATH = "/face-detect/mcp"


def _require(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Set {name} in .env")
    return value


auth = FaceOAuthProvider(
    public_base_url=_require("PUBLIC_BASE_URL"),
    login_token=_require("FACE_DETECT_LOGIN_TOKEN"),
)
mcp_app = build_mcp(auth).http_app(path=MCP_PATH, transport="streamable-http")

oauth_routes = []
mcp_routes = []
for route in mcp_app.routes:
    if isinstance(route, Route) and route.path == MCP_PATH:
        mcp_routes.append(route)
    elif isinstance(route, Route) and route.path.startswith("/.well-known/"):
        continue
    else:
        oauth_routes.append(route)

well_known = [
    route
    for route in auth.get_well_known_routes(MCP_PATH)
    if "oauth-authorization-server" not in route.path
]
well_known.append(auth.authorization_server_route())

app = Starlette(
    routes=[
        *well_known,
        *mcp_routes,
        Mount(OAUTH_MOUNT, app=Starlette(routes=oauth_routes)),
    ],
    middleware=mcp_app.user_middleware,
    lifespan=mcp_app.lifespan,
)


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8003"))
    uvicorn.run(app, host="0.0.0.0", port=port)
