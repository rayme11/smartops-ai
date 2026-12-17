import json
import re
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
TICKETS_FILE = REPOSITORY_ROOT / "data" / "mock" / "tickets.json"

mcp = MCPServer(
    "SmartOps Operations",
    instructions="This server is read-only. Use get_incident to look up a sample incident by ID.",
)


class Incident(BaseModel):
    id: str
    title: str
    description: str
    severity: str
    status: str
    service: str


@mcp.tool()
def get_incident(incident_id: str) -> Incident:
    """Look up one sample incident by its ID, such as INC-1001."""
    normalized_id = incident_id.strip().upper()
    if not re.fullmatch(r"INC-\d{4}", normalized_id):
        raise ToolError("incident_id must match the format INC-1001.")

    tickets = json.loads(TICKETS_FILE.read_text(encoding="utf-8"))
    for ticket in tickets:
        if ticket["id"] == normalized_id:
            return Incident(
                id=ticket["id"],
                title=ticket["title"],
                description=ticket["description"],
                severity=ticket["severity"],
                status=ticket["status"],
                service=ticket["service"],
            )

    raise ToolError(f"No incident found for {normalized_id}.")


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8001)