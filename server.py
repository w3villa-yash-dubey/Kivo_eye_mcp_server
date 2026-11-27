"""Entry point for the Kivo Eye face-detect MCP server."""

from app.core.app_factory import app
from app.core.config import PORT
from app.core.logger import logger

__all__ = ["app"]


if __name__ == "__main__":
    import uvicorn

    logger.info("Starting Kivo Eye MCP server on port %s", PORT)
    try:
        uvicorn.run(app, host="0.0.0.0", port=PORT)
    except Exception as exc:
        logger.critical("Kivo Eye MCP server failed to start: %s", exc)
        raise
    finally:
        logger.info("Kivo Eye MCP server stopped")
