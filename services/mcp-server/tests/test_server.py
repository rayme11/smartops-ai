import pytest
from mcp import Client
from mcp.types import TextContent

from server import mcp


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_get_incident_returns_structured_record() -> None:
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool(
            "get_incident",
            {"incident_id": "INC-1001"},
        )

    assert result.is_error is False
    assert result.structured_content == {
        "id": "INC-1001",
        "title": "Auth API 504 Gateway Timeout",
        "description": (
            "Users intermittently receive HTTP 504 responses when signing in. "
            "The issue began after a rise in authentication traffic."
        ),
        "severity": "high",
        "status": "open",
        "service": "auth-api",
    }


@pytest.mark.anyio
async def test_get_incident_reports_unknown_id_as_tool_error() -> None:
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool(
            "get_incident",
            {"incident_id": "INC-9999"},
        )

    messages = [
        item.text
        for item in result.content
        if isinstance(item, TextContent)
    ]
    assert result.is_error is True
    assert any("No incident found" in message for message in messages)


@pytest.mark.anyio
async def test_get_incident_rejects_malformed_id() -> None:
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool(
            "get_incident",
            {"incident_id": "incident-one"},
        )

    messages = [
        item.text
        for item in result.content
        if isinstance(item, TextContent)
    ]
    assert result.is_error is True
    assert any("must match the format INC-1001" in message for message in messages)
