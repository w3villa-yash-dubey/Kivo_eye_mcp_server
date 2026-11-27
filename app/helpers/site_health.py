"""Health checks for Kivo Eye sites."""

from __future__ import annotations

import os

import httpx

from app.core.config import SITES
from app.core.logger import logger


async def check_site_health(
    client: httpx.AsyncClient,
    name: str,
    base: str,
    env_name: str,
) -> dict:
    key = os.environ.get(env_name, "").strip()
    if not key:
        logger.warning("No API key configured for %s (%s)", name, env_name)
        return {"name": name, "status": "NO_KEY"}

    url = base.rstrip("/") + "/monitoring/services-health"
    logger.info("Checking health for %s", name)
    try:
        response = await client.get(
            url,
            headers={"Accept": "application/json", "Authorization": f"Bearer {key}"},
        )
        data = response.json()
    except Exception as exc:
        logger.error("Health check unreachable for %s: %s", name, exc)
        return {"name": name, "status": "UNREACHABLE", "error": str(exc)}

    result = {"name": name, "status": data.get("status", "UNKNOWN")}
    if data.get("messages"):
        result["messages"] = data["messages"]
    logger.info("Health for %s is %s", name, result["status"])
    return result


async def collect_devices_status() -> dict:
    """Check each site one by one and summarize up and down names."""
    sites = []
    async with httpx.AsyncClient(timeout=15) as client:
        for name, base, env_name in SITES:
            sites.append(await check_site_health(client, name, base, env_name))

    up = [site["name"] for site in sites if site["status"] == "UP"]
    down = [site["name"] for site in sites if site["status"] == "DOWN"]
    summary = {
        "total": len(sites),
        "up_count": len(up),
        "down_count": len(down),
        "up": up,
        "down": down,
        "sites": sites,
    }
    logger.info(
        "Device status summary total=%s up=%s down=%s",
        summary["total"],
        summary["up_count"],
        summary["down_count"],
    )
    return summary
