"""Shared FastMCP instance for the Kivo Eye server."""

from fastmcp import FastMCP

from app.core.logger import logger
from app.core.oauth import auth

mcp = FastMCP("kivo-eye-devices", auth=auth)
logger.info("FastMCP instance created for kivo-eye-devices")
