from fastapi.testclient import TestClient

import app.main as main


client = TestClient(main.app)


def test_ask_returns_answer_and_source(monkeypatch) -> None:
    expected_sources = [
        {
            "citation": "[S1]",
            "document_id": "ticket:INC-1001",
            "source": "data/mock/tickets.json",
        }
    ]

    def fake_answer_question(question: str) -> tuple[str, list[dict[str, str]]]:
        assert question == "Why are sign-ins receiving 504 errors?"
        return "The auth API has intermittent 504s [S1].", expected_sources

    monkeypatch.setattr(main, "answer_question", fake_answer_question)
    response = client.post(
        "/ask",
        json={"question": "Why are sign-ins receiving 504 errors?"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "The auth API has intermittent 504s [S1].",
        "sources": expected_sources,
    }


def test_ask_rejects_empty_question() -> None:
    response = client.post("/ask", json={"question": ""})

    assert response.status_code == 422


def test_ask_reports_empty_knowledge_base(monkeypatch) -> None:
    def unavailable(question: str) -> tuple[str, list[dict[str, str]]]:
        raise main.KnowledgeBaseUnavailable("Run the ingestion script first.")

    monkeypatch.setattr(main, "answer_question", unavailable)
    response = client.post("/ask", json={"question": "How do I troubleshoot?"})

    assert response.status_code == 503
    assert response.json()["detail"] == "Run the ingestion script first."