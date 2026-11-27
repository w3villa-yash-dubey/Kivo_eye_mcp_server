"""One tool: which Kivo Eye sites are up or down."""

from __future__ import annotations

import os

import httpx
from fastmcp import FastMCP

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


async def _check(client: httpx.AsyncClient, name: str, base: str, env_name: str) -> dict:
    key = os.environ.get(env_name, "").strip()
    if not key:
        return {"name": name, "status": "NO_KEY"}

    try:
        response = await client.get(
            base.rstrip("/") + "/monitoring/services-health",
            headers={"Accept": "application/json", "Authorization": f"Bearer {key}"},
        )
        data = response.json()
    except Exception as exc:
        return {"name": name, "status": "UNREACHABLE", "error": str(exc)}

    result = {"name": name, "status": data.get("status", "UNKNOWN")}
    if data.get("messages"):
        result["messages"] = data["messages"]
    return result


def build_mcp(auth) -> FastMCP:
    mcp = FastMCP("kivo-eye-devices", auth=auth)

    @mcp.tool()
    async def get_devices_status() -> dict:
        """Check health of every Kivo Eye site and report which ones are up or down.

        Use this tool for questions like:
        - How many devices are up right now?
        - Which devices are working?
        - Which devices are off, down, or not working?
        - Give me the status of all eye sites / cameras / locations.

        This tool takes no arguments. It calls each site one by one:
        Noida, Jaincord HQ, Jayanita, Kanpur, Pre-Prod, Redleo, Jaincord Kosi.
        Pre-Prod is a test site, so mention it separately from the live sites.

        Each site comes back with a status:
        - UP: the site is healthy and working.
        - DOWN: the site is reachable but something is off. Read "messages" for what failed.
        - UNREACHABLE: the health API could not be reached. Do not call this down.
        - NO_KEY: the API key is missing on the server. Do not call this down.
        - UNKNOWN: the API replied but did not send a status.

        Answer with up_count, down_count, the names in "up" and "down", and any
        messages for sites that are DOWN. Do not invent device names that are not
        in the result.
        """
        sites = []
        async with httpx.AsyncClient(timeout=15) as client:
            for name, base, env_name in SITES:
                sites.append(await _check(client, name, base, env_name))

        up = [site["name"] for site in sites if site["status"] == "UP"]
        down = [site["name"] for site in sites if site["status"] == "DOWN"]
        return {
            "total": len(sites),
            "up_count": len(up),
            "down_count": len(down),
            "up": up,
            "down": down,
            "sites": sites,
        }

    return mcp
