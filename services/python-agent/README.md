# SmartOps Python Agent Service

This folder hosts the Python FastAPI service. The hands-on implementation lessons are the [Chapter 1.3 guide](../../docs/chapters/phase-1-local-foundations/1.3-fastapi-java/README.md), [Chapter 2.1 guide](../../docs/chapters/phase-2-retrieval-and-tools/2.1-local-retrieval/README.md), and [Chapter 2.2 guide](../../docs/chapters/phase-2-retrieval-and-tools/2.2-grounded-rag/README.md).

## Current API

The Python application currently defines one route:

- `GET /health` returns `{"status":"UP","service":"smartops-python-agent"}`.

FastAPI also generates the interactive documentation at `/docs` and its OpenAPI schema at `/openapi.json`; these are framework-generated routes, not additional application endpoints.

## Request flow

Uvicorn receives the HTTP request and serves the FastAPI route. The `health()` function in `app/main.py` creates the response values. Java's relay calls this same `GET /health` endpoint from its separate process on port `8080`.

```mermaid
flowchart LR
    Caller[PowerShell or Java client] -->|GET /health :8000| Uvicorn[Uvicorn ASGI server]
    Uvicorn --> App[FastAPI app: app/main.py]
    App --> Handler[health() returns HealthResponse]
    Handler --> JSON[HTTP 200 JSON<br/>status: UP<br/>service: smartops-python-agent]
```

For the full Java-to-Python request path, see the [Java Core service guide](../java-core/README.md) and [Chapter 1.3 guide](../../docs/chapters/phase-1-local-foundations/1.3-fastapi-java/README.md).

## Files

Current Python service files:

```text
services/python-agent/
  app/
    __init__.py
    main.py
  tests/
    test_main.py
  requirements.txt
```

The test file `tests/test_main.py` checks the health endpoint. Chapter 2.1 adds a separate ingestion test and instructions for loading the repository's sample tickets and runbooks into local ChromaDB.

## Chapter 2.1: local retrieval

Follow the [Chapter 2.1 guide](../../docs/chapters/phase-2-retrieval-and-tools/2.1-local-retrieval/README.md) to create the ingestion script, install ChromaDB in the Python 3.14 `.venv314` environment, and load local knowledge into the ignored `.chroma` data folder.

## Chapter 2.2: grounded RAG

Follow the [Chapter 2.2 guide](../../docs/chapters/phase-2-retrieval-and-tools/2.2-grounded-rag/README.md) to add a `POST /ask` endpoint that retrieves local ChromaDB records, generates an evidence-based answer with Gemini, and returns source citations. The guide keeps the API key in an ignored local `.env` file and tests the endpoint with a mocked answer function.

## Install dependencies

From the repository root, change into this service directory and create a virtual environment. On Windows, use its `python.exe` directly for each command; this avoids PowerShell activation-policy errors and ensures packages install in `.venv`.

**PowerShell**

```powershell
Set-Location services\python-agent
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Bash (macOS/Linux)**

```bash
cd services/python-agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run and test the API

Start the development server from `services/python-agent`:

**PowerShell**

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Bash (macOS/Linux)**

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

With the server running, use a second terminal to call `/health`:

**PowerShell**

```powershell
Invoke-RestMethod http://localhost:8000/health | ConvertTo-Json
```

Or, to use curl from PowerShell:

```powershell
curl.exe --fail http://localhost:8000/health
```

Use `curl.exe` rather than `curl` in Windows PowerShell because `curl` may resolve to a PowerShell alias that does not accept curl's `--fail` option. The `curl --fail` command below is for Bash or macOS/Linux terminals. Keep Uvicorn running in another terminal while making the request.

**Bash (macOS/Linux)**

```bash
curl --fail http://localhost:8000/health
```

After you create `tests/test_main.py` as described in the chapter guide, run the tests from this service directory. If your terminal is at the repository root, these commands first change into `services/python-agent`.

**PowerShell**

```powershell
Set-Location .\services\python-agent
.\.venv\Scripts\python.exe -m pytest
```

**Bash (macOS/Linux)**

```bash
cd services/python-agent
python -m pytest
```

- Health endpoint: `GET http://localhost:8000/health`
- Interactive API documentation: `http://localhost:8000/docs`

Do not commit `.venv` or API credentials. This service does not call an LLM in Chapter 1.3.
