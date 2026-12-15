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