# Chapter 2.1 - Load local operational knowledge

- **Branch:** `chapter-2.1-local-retrieval`
- **Goal:** Load the sample incident tickets and runbooks into a persistent local ChromaDB collection and verify a semantic search.
- **Cloud cost:** $0 locally; no Azure resources or hosted model API are used in this chapter.

The branch `chapter-2.1-local-retrieval` already exists in this workspace. The source data is in `data/mock/tickets.json` and `data/runbooks/database-timeout.md`. This chapter creates an ingestion script; it does not yet add RAG responses to the FastAPI endpoint. That is Chapter 2.2.

## 1. Concept and visual flow

The ingestion script turns each source file into a document plus metadata. Chroma creates local embeddings, stores the documents, and can retrieve documents that are semantically similar to a query.

```mermaid
flowchart LR
    Tickets[data/mock/tickets.json] --> Loader[app/ingest.py]
    Runbooks[data/runbooks/*.md] --> Loader
    Loader --> Chroma[ChromaDB collection]
    Chroma --> Disk[services/python-agent/.chroma]
    Query[Sample search query] --> Chroma
    Chroma --> Results[Matching documents and source metadata]
```

## 2. Pre-reading and mental model

- **Document:** Text that can be retrieved, such as one incident or one runbook.
- **Metadata:** Structured labels stored with a document, such as its kind, source path, service, and severity.
- **Embedding:** A numeric representation of text used to find semantically similar documents.
- **Collection:** A named group of documents in ChromaDB; this chapter uses `smartops-operations`.
- **Persistence:** ChromaDB writes its local database under `services/python-agent/.chroma`, so the collection remains available between runs.
- **Upsert:** Insert a document or update it if its ID already exists. Stable IDs make ingestion safe to repeat.

This chapter uses ChromaDB's default local embedding function. On the first ingestion or query, ChromaDB downloads its small embedding model; it does not call an LLM API or require an API key.

## 3. Architectural trade-offs

| Choice | Benefit | Trade-off |
|---|---|---|
| Local persistent ChromaDB | Semantic search without a cloud database or API key | First use downloads an embedding model and local index files consume disk space |
| One document per ticket or runbook | Search results can point to their source and metadata | Large runbooks may later need to be split into smaller chunks |
| Keep ingestion separate from FastAPI | Easy to run, inspect, and test before adding an API | Run the ingestion command again when source data changes |
| Python 3.14 for this environment | Compatible with ChromaDB's ONNX Runtime dependency | Requires a second virtual environment while the existing Python 3.15 environment is preserved |

## 4. Step-by-step implementation

### 4.1 Confirm the chapter branch

You are already on `chapter-2.1-local-retrieval`. Use this command to return to it later:

**PowerShell**

```powershell
git switch chapter-2.1-local-retrieval
```

For a fresh Phase 2 setup, create the integration branch from `main`, then create the chapter branch from it:

```powershell
git switch main
git pull --ff-only
git switch -c phase-2-retrieval-and-tools
git switch -c chapter-2.1-local-retrieval
```

In this workspace, the chapter branch already exists and is the current branch; do not run `git switch -c` again.

### 4.2 Install Python 3.14 and create a separate environment

This machine currently has Python 3.15, so `py -3.14` cannot find a runtime yet. The launcher's automatic winget attempt returned "No package found"; use the package ID explicitly instead:

**PowerShell**

```powershell
winget install --id Python.Python.3.14 --exact --source winget
```

The winget catalog currently lists this package as Python 3.14.11. If winget cannot install it, use the official [Python 3.14.11 Windows 64-bit installer](https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe). The legacy `py.exe` on this machine does not support the `py install` subcommand.

Open a new PowerShell terminal after installation.

Confirm that the launcher can find Python 3.14:

```powershell
py -0p
py -3.14 --version
```

Keep the existing `.venv` untouched. From the repository root, create a Python 3.14 environment named `.venv314`:

```powershell
Set-Location .\services\python-agent
py -3.14 -m venv .venv314
.\.venv314\Scripts\python.exe -m pip install --upgrade pip
```

The root `.gitignore` excludes this local environment and the generated `.chroma` database. Neither should be committed.

### 4.3 Install ChromaDB

Add `chromadb` as a new line in `services/python-agent/requirements.txt`, preserving the existing dependencies:

**File: `services/python-agent/requirements.txt`**

```text
fastapi
uvicorn[standard]
httpx
pytest
chromadb
```

Install the requirements into the new environment from `services/python-agent`:

```powershell
.\.venv314\Scripts\python.exe -m pip install -r requirements.txt
```

ChromaDB depends on ONNX Runtime, which currently provides Windows wheels for Python 3.14 but not Python 3.15. Do not install ChromaDB into the existing Python 3.15 `.venv`.

### 4.4 Create the ingestion script

Create `services/python-agent/app/ingest.py`:

**File: `services/python-agent/app/ingest.py`**

```python
import json
from pathlib import Path

import chromadb


SERVICE_DIR = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = SERVICE_DIR.parents[1]
DATA_DIR = REPOSITORY_ROOT / "data"
CHROMA_DIR = SERVICE_DIR / ".chroma"


def load_documents() -> tuple[list[str], list[dict[str, str]], list[str]]:
    documents: list[str] = []
    metadatas: list[dict[str, str]] = []
    ids: list[str] = []

    tickets_path = DATA_DIR / "mock" / "tickets.json"
    tickets = json.loads(tickets_path.read_text(encoding="utf-8"))

    for ticket in tickets:
        documents.append(
            "\n".join(
                [
                    f"Incident ID: {ticket['id']}",
                    f"Title: {ticket['title']}",
                    f"Description: {ticket['description']}",
                    f"Severity: {ticket['severity']}",
                    f"Status: {ticket['status']}",
                    f"Service: {ticket['service']}",
                ]
            )
        )
        metadatas.append(
            {
                "kind": "ticket",
                "source": "data/mock/tickets.json",
                "service": ticket["service"],
                "severity": ticket["severity"],
            }
        )
        ids.append(f"ticket:{ticket['id']}")

    runbooks_dir = DATA_DIR / "runbooks"
    for runbook_path in sorted(runbooks_dir.glob("*.md")):
        documents.append(runbook_path.read_text(encoding="utf-8"))
        metadatas.append(
            {
                "kind": "runbook",
                "source": f"data/runbooks/{runbook_path.name}",
            }
        )
        ids.append(f"runbook:{runbook_path.stem}")

    if not documents:
        raise RuntimeError("No ticket or runbook documents were found")

    return documents, metadatas, ids


def main() -> None:
    documents, metadatas, ids = load_documents()

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(name="smartops-operations")
    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

    print(f"Loaded {len(ids)} documents into {collection.name}")

    results = collection.query(
        query_texts=["Authentication users receive HTTP 504 errors"],
        n_results=min(2, len(ids)),
    )

    result_metadatas = results["metadatas"]
    if result_metadatas is None:
        raise RuntimeError("ChromaDB returned no result metadata")

    for document_id, metadata in zip(results["ids"][0], result_metadatas[0]):
        if metadata is None:
            raise RuntimeError(f"ChromaDB returned no metadata for {document_id}")
        print(f"Match: {document_id} | Source: {metadata['source']}")


if __name__ == "__main__":
    main()
```

The script converts each ticket into readable text, keeps source details in metadata, and loads each runbook as one document. `upsert` uses stable IDs so rerunning the script updates the same records rather than adding duplicates.

### 4.5 Add a focused ingestion test

Create `services/python-agent/tests/test_ingest.py`:

**File: `services/python-agent/tests/test_ingest.py`**

```python
from app.ingest import load_documents


def test_load_documents_includes_tickets_and_runbook() -> None:
    documents, metadatas, ids = load_documents()

    assert len(documents) == len(metadatas) == len(ids)
    assert {
        "ticket:INC-1001",
        "ticket:INC-1002",
        "runbook:database-timeout",
    }.issubset(ids)
```

Run the tests from `services/python-agent`:

```powershell
.\.venv314\Scripts\python.exe -m pytest
```

### 4.6 Ingest and verify a semantic search

From `services/python-agent`, run:

```powershell
.\.venv314\Scripts\python.exe -m app.ingest
```

The current sample data contains two tickets and one runbook, so the script should report three loaded documents and print matching IDs with their source paths. The first run may take longer while ChromaDB downloads its embedding model.

## 5. Local testing checklist

- `py -3.14 --version` confirms the selected interpreter.
- The ingestion test passes using `.venv314`.
- `python -m app.ingest` reports three loaded documents from the current sample data.
- The query prints matching document IDs and source metadata.
- Re-running ingestion does not create duplicate IDs.
- Generated ChromaDB files stay under `services/python-agent/.chroma/` and are excluded from Git.

This chapter does not add a FastAPI retrieval endpoint or call an LLM; those are Chapter 2.2 topics.

## 6. Azure correlation and cost

| Local component | Later Azure equivalent |
|---|---|
| Persistent local ChromaDB collection | Azure AI Search index |
| Mock ticket and runbook files | Blob Storage or another approved source |
| Local embedding model | Embedding deployment selected for the cloud architecture |

No Azure configuration or spend is needed here. Keep this chapter local and tear down resources after future Azure labs.

When the tests and ingestion check pass, commit this chapter branch. Merge it into the Phase 2 integration branch when ready; keep `main` as the demo-ready version until Phase 2 is complete.
