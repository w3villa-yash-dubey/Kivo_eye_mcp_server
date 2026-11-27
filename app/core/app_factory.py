"""Starlette app that serves MCP and the face-detect OAuth mount."""

from __future__ import annotations

from starlette.applications import Starlette
from starlette.routing import Mount, Route

from app.core.config import MCP_PATH, OAUTH_MOUNT
from app.core.logger import logger
from app.core.mcp_instance import mcp
from app.core.oauth import auth


def create_app() -> Starlette:
    # Import registers get_devices_status on the shared FastMCP instance.
    import app.tools.devices_status  # noqa: F401

    logger.info("Building Kivo Eye MCP application")
    mcp_app = mcp.http_app(path=MCP_PATH, transport="streamable-http")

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

    application = Starlette(
        routes=[
            *well_known,
            *mcp_routes,
            Mount(OAUTH_MOUNT, app=Starlette(routes=oauth_routes)),
        ],
        middleware=mcp_app.user_middleware,
        lifespan=mcp_app.lifespan,
    )
    logger.info("Kivo Eye MCP application ready at %s", MCP_PATH)
    return application


app = create_app()
