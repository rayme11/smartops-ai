from app.ingest import load_documents


def test_load_documents_includes_tickets_and_runbook() -> None:
    documents, metadatas, ids = load_documents()

    assert len(documents) == len(metadatas) == len(ids)
    assert {
        "ticket:INC-1001",
        "ticket:INC-1002",
        "runbook:database-timeout",
    }.issubset(ids)
    print(f"Loaded {len(ids)} documents into test collection")