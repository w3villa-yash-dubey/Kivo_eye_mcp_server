"""One tool: which Kivo Eye sites are up or down."""

from app.core.logger import logger
from app.core.mcp_instance import mcp
from app.helpers.site_health import collect_devices_status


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
    logger.info("get_devices_status tool called")
    return await collect_devices_status()
