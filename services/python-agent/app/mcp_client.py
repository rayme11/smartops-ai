import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from mcp import Client
from mcp.types import TextContent


SERVICE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(SERVICE_DIR / ".env")

MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://127.0.0.1:8001/mcp",
)
INCIDENT_FIELDS = (
    "id",
    "title",
    "description",
    "severity",
    "status",
    "service",
)


class MCPToolCallFailed(RuntimeError):
    pass


async def _lookup_incident(incident_id: str) -> dict[str, str]:
    async with Client(MCP_SERVER_URL) as client:
        result = await client.call_tool(
            "get_incident",
            {"incident_id": incident_id},
        )

    if result.is_error:
        messages = [
            item.text
            for item in result.content
            if isinstance(item, TextContent)
        ]
        raise MCPToolCallFailed(
            "\n".join(messages) or "The MCP incident lookup failed."
        )

    data = result.structured_content
    if not isinstance(data, dict):
        raise RuntimeError("MCP returned no structured incident data")

    if any(not isinstance(data.get(field), str) for field in INCIDENT_FIELDS):
        raise RuntimeError("MCP returned an incomplete incident record")

    if data["id"] != incident_id.strip().upper():
        raise RuntimeError("MCP returned a different incident than requested")

    return {field: data[field] for field in INCIDENT_FIELDS}


def lookup_incident(incident_id: str) -> dict[str, str]:
    return asyncio.run(_lookup_incident(incident_id))