"""Environment and constants for the Kivo Eye MCP server."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from app.core.logger import logger

_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_ENV_PATH)


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        logger.error("Set %s in .env", name)
        raise RuntimeError(f"Set {name} in .env")
    return value


PUBLIC_BASE_URL = require_env("PUBLIC_BASE_URL")
FACE_DETECT_LOGIN_TOKEN = require_env("FACE_DETECT_LOGIN_TOKEN")
PORT = int(os.environ.get("PORT", "8003"))

MCP_PATH = "/face-detect/mcp"
OAUTH_MOUNT = "/face-detect-auth"
SCOPE = "eye:devices:read"
AUTH_CODE_TTL = 5 * 60
PENDING_TTL = 10 * 60

# name, base url, env var that holds the Bearer token
SITES = [
    ("Noida", "https://w3villa-noida-eye.kivo.ai", "EYE_NOIDA_API_KEY"),
    ("Jaincord HQ", "https://jaincord-hq-eye.kivo.ai", "EYE_JAINCORD_HQ_API_KEY"),
    ("Jayanita", "https://jayanita-eye.kivo.ai", "EYE_JAYANITA_API_KEY"),
    ("Kanpur", "https://w3villa-knp-eye.kivo.ai", "EYE_KANPUR_API_KEY"),
    ("Pre-Prod", "https://preprod-w3villa-knp-eye.kivo.ai", "EYE_PREPROD_API_KEY"),
    ("Redleo", "http://redleo-eye.kivo.ai", "EYE_REDLEO_API_KEY"),
    ("Jaincord Kosi", "https://jaincord-kosi-eye.kivo.ai", "EYE_JAINCORD_KOSI_API_KEY"),
]

logger.info("Configuration loaded for Kivo Eye MCP Server")
