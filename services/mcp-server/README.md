# SmartOps MCP Server

This service exposes SmartOps operations tools through the Model Context Protocol (MCP). The Chapter 2.3 implementation is described in the [MCP tools chapter guide](../../docs/chapters/phase-2-retrieval-and-tools/2.3-mcp-tools/README.md).

## Chapter 2.3 scope

The first tool is a read-only `get_incident` lookup backed by `data/mock/tickets.json`. The server uses Streamable HTTP at `http://127.0.0.1:8001/mcp`, separately from the Python agent's FastAPI service on port `8000`.

No live ticket system or write operation is connected in this chapter.

## Install and test

From `services/mcp-server`, install the service and test dependencies into the Python 3.14 environment used by the local lab, then run the in-memory MCP tests:

```powershell
..\python-agent\.venv314\Scripts\python.exe -m pip install -r requirements-dev.txt
..\python-agent\.venv314\Scripts\python.exe -m pytest
```

The tests exercise the server's `get_incident` tool directly through an in-memory MCP client; they do not start the HTTP server or call Gemini.
