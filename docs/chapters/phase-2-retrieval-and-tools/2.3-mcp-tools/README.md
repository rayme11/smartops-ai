# Chapter 2.3 - Connect the agent to MCP tools

- **Branch:** `chapter-2.3-mcp-tools`
- **Goal:** Expose a read-only incident lookup tool through the Model Context Protocol (MCP), call it from the Python agent, and add its result as evidence to the existing RAG answer.
- **Starting point:** Complete Chapters 2.1 and 2.2. The current branch is `chapter-2.3-mcp-tools`.
- **Cost:** The MCP server, tool, ChromaDB retrieval, and tests run locally. A real `/ask` request still calls Gemini and may use your API quota.

This is a copy-ready lesson. Type or paste the snippets into the named files; this guide does not modify implementation files for you.

## 1. Concept and visual flow

The Python API remains the host application. When a question contains a sample incident ID, the host uses an MCP client to call the read-only `get_incident` tool. It combines that structured result with Chroma's retrieved runbook context and sends the evidence to Gemini.

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI /ask
    participant MCPClient as MCP client in Python agent
    participant MCPServer as MCP server :8001
    participant Data as tickets.json
    participant Chroma as ChromaDB
    participant Gemini

    User->>API: Ask about INC-1001
    API->>MCPClient: Match incident ID
    MCPClient->>MCPServer: call_tool(get_incident)
    MCPServer->>Data: Find incident record
    Data-->>MCPServer: Structured incident
    MCPServer-->>MCPClient: Tool result
    API->>Chroma: Retrieve relevant runbook context
    Chroma-->>API: Documents and metadata
    API->>Gemini: Question + MCP result + retrieved context
    Gemini-->>API: Answer with source citations
    API-->>User: JSON answer and sources
```

In this first integration, the application deterministically calls the tool when it recognizes an incident ID such as `INC-1001`. The model receives the tool result as evidence; it does not autonomously choose tools yet.

## 2. Pre-reading and mental model

- **MCP server:** Publishes tools using the MCP protocol. This chapter's server reads the sample incident file and does not change records.
- **MCP client:** The Python agent connects to the server and invokes a named tool.
- **Tool:** A function exposed by an MCP server. Its name, docstring, and Python type hints describe its contract.
- **Streamable HTTP:** The transport used between the two local processes. The MCP server uses port `8001`; FastAPI continues to use port `8000`.
- **Structured tool result:** The returned incident fields, validated against the tool's declared output model.
- **Host/orchestrator:** The FastAPI application decides when to call the tool and what context to send to Gemini.

MCP standardizes the tool connection and schema. It does not itself decide whether a tool is safe or whether an answer is correct. The host still controls which tools are called and what their results are used for.

## 3. Architectural trade-offs

| Choice | Benefit | Trade-off |
|---|---|---|
| Streamable HTTP on a separate local port | Clear boundary between the agent and MCP server | Both processes must be running; port `8001` must be available |
| Read-only lookup by incident ID | Safe, deterministic demonstration using existing sample data | Does not demonstrate write operations or model-selected tools |
| The host detects incident IDs | Simple orchestration and predictable tests | Only questions containing the documented ID pattern invoke the MCP tool |
| MCP result plus Chroma context | Demonstrates MCP and RAG working together | The same incident also exists in Chroma; the tool demonstrates structured lookup rather than replacing retrieval |
| MCP Python SDK 2.x | Typed client/server APIs and supported Streamable HTTP transport | Both services need the SDK dependency and compatible Python environments |

## 4. Step-by-step implementation

### 4.1 Confirm the chapter branch

This chapter's branch is `chapter-2.3-mcp-tools`. Check your current branch:

```powershell
git branch --show-current
```

For a fresh workspace, create it from the updated Phase 2 integration branch:

```powershell
git switch phase-2-retrieval-and-tools
git pull --ff-only
git switch -c chapter-2.3-mcp-tools
```

If the branch already exists, use `git switch chapter-2.3-mcp-tools` rather than creating it again.

### 4.2 Add the MCP SDK dependency

Add the same major version of the official MCP Python SDK to both service manifests. Keep the existing Python-agent dependencies:

**File: `services/python-agent/requirements.txt`**

```text
fastapi
uvicorn[standard]
httpx
pytest
chromadb
google-genai
python-dotenv
mcp>=2.0.0,<3.0.0
```

Create the MCP server's own dependency manifest so it can also be installed and deployed independently:

**File: `services/mcp-server/requirements.txt`**

```text
mcp>=2.0.0,<3.0.0
```

For this local lab, use one Python 3.14 environment for both local processes. If `.venv314` does not exist yet, create it first; then install the Python-agent requirements, which include the MCP SDK:

```powershell
Set-Location .\services\python-agent
if (-not (Test-Path .\.venv314\Scripts\python.exe)) {
    py -3.14 -m venv .venv314
}
.\.venv314\Scripts\python.exe -m pip install -r requirements.txt
```

Python 3.14 meets the MCP SDK's Python 3.11+ requirement. The SDK's `MCPServer` and `Client` APIs below are from the official [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).

### 4.3 Create the read-only MCP server

Create `services/mcp-server/server.py`. This server publishes one tool, `get_incident`, which reads the existing mock ticket file and returns a validated incident record.

**File: `services/mcp-server/server.py`**

```python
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
```

The type hints and docstring form the MCP tool contract. `ToolError` represents an expected lookup failure; unexpected file or programming errors are not disguised as successful tool results.

### 4.4 Add an MCP client to the Python agent

Create `services/python-agent/app/mcp_client.py`. It connects to the local MCP server, calls `get_incident`, and validates the structured result before returning it to the API.

**File: `services/python-agent/app/mcp_client.py`**

```python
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
```

The current FastAPI `ask` handler is a synchronous `def` route, which FastAPI runs in a worker thread. That lets this small client wrapper use `asyncio.run` safely. If you later change the route to `async def`, make the call asynchronous instead of invoking `asyncio.run` from an already-running event loop.

Optionally add this setting to the existing, ignored `services/python-agent/.env` file. Keep your existing Gemini key unchanged:

**File: `services/python-agent/.env` (local only; do not commit)**

```dotenv
MCP_SERVER_URL=http://127.0.0.1:8001/mcp
```

Keep the real Gemini key only in the local file; never paste it into source code, this guide, or Git.

### 4.5 Add the MCP result to the RAG context

Update the existing `answer_question` function in `services/python-agent/app/rag.py` to accept the optional incident returned by MCP.

**File: `services/python-agent/app/rag.py` — update the function signature**

```python
def answer_question(
    question: str,
    incident: dict[str, str] | None = None,
) -> tuple[str, list[dict[str, str]]]:
```

After the loop that adds Chroma documents to `context_parts` and `sources`, add:

**File: `services/python-agent/app/rag.py` — add after the Chroma result loop**

```python
    if incident is not None:
        citation = "[M1]"
        context_parts.append(
            f"{citation} MCP tool: get_incident\n"
            f"Incident ID: {incident['id']}\n"
            f"Title: {incident['title']}\n"
            f"Description: {incident['description']}\n"
            f"Severity: {incident['severity']}\n"
            f"Status: {incident['status']}\n"
            f"Service: {incident['service']}"
        )
        sources.append(
            {
                "citation": citation,
                "document_id": f"incident:{incident['id']}",
                "source": "MCP tool: get_incident",
            }
        )
```

In the existing prompt, clarify that the additional citation refers to MCP evidence. Replace the prompt's citation instruction with:

**File: `services/python-agent/app/rag.py` — prompt instruction**

```text
Cite retrieved-document statements with their [S#] labels and MCP incident
statements with [M1]. Use only labels present in the retrieved context.
```

The existing Gemini call and source-return logic remain in place. The returned `sources` list now also maps `[M1]` to the MCP tool result.

### 4.6 Call MCP when the question names an incident

Update the imports in `services/python-agent/app/main.py`:

**File: `services/python-agent/app/main.py` — add imports**

```python
import re

from app.mcp_client import MCPToolCallFailed, lookup_incident
```

Replace the existing `ask` route with:

**File: `services/python-agent/app/main.py` — replace `ask`**

```python
@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    incident = None
    match = re.search(r"\bINC-\d{4}\b", request.question, re.IGNORECASE)

    if match:
        try:
            incident = lookup_incident(match.group(0))
        except MCPToolCallFailed as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    try:
        answer, sources = answer_question(request.question, incident)
    except (KnowledgeBaseUnavailable, ModelConfigurationError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return AskResponse(answer=answer, sources=sources)
```

Questions without a recognized incident ID keep using the existing Chroma-and-Gemini flow. Questions with an ID must successfully look it up through MCP before generating an answer; the route does not silently pretend the tool succeeded.

### 4.7 Add tests

Create `services/mcp-server/tests/test_server.py`. This test uses the SDK's in-memory client, so it checks the real tool contract without starting a server process or opening a port.

**File: `services/mcp-server/tests/test_server.py`**

```python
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
```

Because `main.py` now passes an optional incident into `answer_question`, update the existing fake function in `services/python-agent/tests/test_rag.py` to accept that argument:

**File: `services/python-agent/tests/test_rag.py` — update the fake**

```python
def fake_answer_question(
    question: str,
    incident: dict[str, str] | None = None,
) -> tuple[str, list[dict[str, str]]]:
    assert question == "Why are sign-ins receiving 504 errors?"
    assert incident is None
    return "The auth API has intermittent 504s [S1].", expected_sources
```

The same test file also has an `unavailable` fake for the empty-knowledge-base test. Update it to accept the optional argument too:

**File: `services/python-agent/tests/test_rag.py` — update `unavailable`**

```python
def unavailable(
    question: str,
    incident: dict[str, str] | None = None,
) -> tuple[str, list[dict[str, str]]]:
    raise main.KnowledgeBaseUnavailable("Run the ingestion script first.")
```

Add a test for the MCP handoff:

**File: `services/python-agent/tests/test_rag.py` — add this test**

```python
def test_ask_uses_mcp_for_incident_id(monkeypatch) -> None:
    incident = {
        "id": "INC-1001",
        "title": "Auth API 504 Gateway Timeout",
        "description": "Intermittent sign-in 504 responses.",
        "severity": "high",
        "status": "open",
        "service": "auth-api",
    }
    expected_sources = [
        {
            "citation": "[M1]",
            "document_id": "incident:INC-1001",
            "source": "MCP tool: get_incident",
        }
    ]

    def fake_lookup_incident(incident_id: str) -> dict[str, str]:
        assert incident_id == "INC-1001"
        return incident

    def fake_answer_question(
        question: str,
        supplied_incident: dict[str, str] | None = None,
    ) -> tuple[str, list[dict[str, str]]]:
        assert "INC-1001" in question
        assert supplied_incident == incident
        return "INC-1001 is an open auth-api incident [M1].", expected_sources

    monkeypatch.setattr(main, "lookup_incident", fake_lookup_incident)
    monkeypatch.setattr(main, "answer_question", fake_answer_question)

    response = client.post(
        "/ask",
        json={"question": "Summarize incident INC-1001."},
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "INC-1001 is an open auth-api incident [M1].",
        "sources": expected_sources,
    }
```

Run the MCP server tests from the repository root:

```powershell
Set-Location .\services\mcp-server
& ..\python-agent\.venv314\Scripts\python.exe -m pytest .\tests\test_server.py -v
```

Run the Python agent tests:

```powershell
Set-Location ..\python-agent
.\.venv314\Scripts\python.exe -m pytest
```

### 4.8 Run both services and try the workflow

Open two terminals. Start the MCP server first:

**Terminal 1 - from `services/mcp-server`**

```powershell
..\python-agent\.venv314\Scripts\python.exe .\server.py
```

It listens at `http://127.0.0.1:8001/mcp`. Keep this terminal running.

Start FastAPI in the second terminal:

**Terminal 2 - from `services/python-agent`**

```powershell
.\.venv314\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Send one request that contains an incident ID. It calls MCP, ChromaDB, and Gemini:

**Terminal 2 or another PowerShell terminal**

```powershell
$body = @{ question = "Summarize incident INC-1001 and recommend next checks from the runbook." } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:8000/ask -Method Post -ContentType "application/json" -Body $body -TimeoutSec 60 | ConvertTo-Json -Depth 5
```

The response should include an answer and sources. The sources should include an `MCP tool: get_incident` entry for `[M1]` plus any Chroma documents used for `[S1]`, `[S2]`, and so on. The real request uses Gemini quota; do not repeatedly retry a failing request without checking the MCP and FastAPI terminal output first.

## 5. Local testing checklist

- MCP server tests pass using the in-memory MCP client.
- Python agent tests pass without calling Gemini.
- MCP server runs on `127.0.0.1:8001`; FastAPI remains on `127.0.0.1:8000`.
- A question naming a known incident invokes `get_incident` and includes its result as `[M1]` evidence.
- A question without an incident ID continues to use the existing RAG flow without calling MCP.
- An unknown incident produces a tool error instead of fabricated incident details.
- `.env`, virtual environments, Chroma data, `.vscode`, and `__pycache__` are not staged.

## 6. Azure correlation and cost

| Local component | Possible Azure deployment | Important consideration |
|---|---|---|
| FastAPI agent on port `8000` | Azure Container Apps app | Give it only the access it needs |
| MCP server on port `8001` | Separate Container App with internal ingress | Do not expose operational tools publicly |
| Local tickets JSON | Approved database or service API | Replace mock data only with an authorized source |
| `MCP_SERVER_URL` local setting | Internal MCP service URL | Use managed identity or approved authentication when deployed |
| Gemini API key in local `.env` | Approved Azure model endpoint and managed identity | Do not copy `.env` or its API key into an image or cloud app |

This chapter provisions no Azure resources and makes no live operations changes. The MCP lookup and tests are free locally; only the manual end-to-end Gemini request may consume API quota. In a future Azure lab, use private/internal networking for the MCP server, follow least privilege, set budget alerts, and tear down resources after the lab.

When both test suites and the real request pass, commit and push this chapter branch. Merge it into `phase-2-retrieval-and-tools`; keep `main` unchanged until all Phase 2 chapters are complete.
