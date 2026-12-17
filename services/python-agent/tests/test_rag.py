from types import SimpleNamespace

from fastapi.testclient import TestClient

import app.main as main
from app import rag


client = TestClient(main.app)


def test_ask_returns_answer_and_source(monkeypatch) -> None:
    expected_sources = [
        {
            "citation": "[S1]",
            "document_id": "ticket:INC-1001",
            "source": "data/mock/tickets.json",
        }
    ]

    def fake_answer_question(
        question: str,
        incident: dict[str, str] | None = None,
    ) -> tuple[str, list[dict[str, str]]]:
        assert question == "Why are sign-ins receiving 504 errors?"
        assert incident is None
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
    def unavailable(
        question: str,
        incident: dict[str, str] | None = None,
    ) -> tuple[str, list[dict[str, str]]]:
        raise main.KnowledgeBaseUnavailable("Run the ingestion script first.")

    monkeypatch.setattr(main, "answer_question", unavailable)
    response = client.post("/ask", json={"question": "How do I troubleshoot?"})

    assert response.status_code == 503
    assert response.json()["detail"] == "Run the ingestion script first."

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


def test_answer_question_includes_mcp_incident_as_cited_evidence(monkeypatch) -> None:
    captured: dict[str, str] = {}

    class FakeCollection:
        def count(self) -> int:
            return 1

        def query(self, query_texts: list[str], n_results: int) -> dict[str, list]:
            assert query_texts == ["Summarize incident INC-1001."]
            assert n_results == 1
            return {
                "ids": [["runbook:database-timeout"]],
                "documents": [["Check database connection pool saturation."]],
                "metadatas": [[{"source": "data/runbooks/database-timeout.md"}]],
            }

    class FakeChromaClient:
        def __init__(self, path: str) -> None:
            assert path

        def get_or_create_collection(self, name: str) -> FakeCollection:
            assert name == rag.COLLECTION_NAME
            return FakeCollection()

    class FakeInteractions:
        def create(self, model: str, input: str) -> SimpleNamespace:
            assert model == rag.MODEL_NAME
            captured["prompt"] = input
            return SimpleNamespace(output_text="Incident summary [M1].")

    class FakeGeminiClient:
        def __init__(self, api_key: str) -> None:
            assert api_key == "test-key"
            self.interactions = FakeInteractions()

        def close(self) -> None:
            pass

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(rag.chromadb, "PersistentClient", FakeChromaClient)
    monkeypatch.setattr(rag.genai, "Client", FakeGeminiClient)

    answer, sources = rag.answer_question(
        "Summarize incident INC-1001.",
        {
            "id": "INC-1001",
            "title": "Auth API 504 Gateway Timeout",
            "description": "Intermittent sign-in 504 responses.",
            "severity": "high",
            "status": "open",
            "service": "auth-api",
        },
    )

    assert answer == "Incident summary [M1]."
    assert sources == [
        {
            "citation": "[S1]",
            "document_id": "runbook:database-timeout",
            "source": "data/runbooks/database-timeout.md",
        },
        {
            "citation": "[M1]",
            "document_id": "incident:INC-1001",
            "source": "MCP tool: get_incident",
        },
    ]
    assert "[M1] MCP tool: get_incident" in captured["prompt"]
    assert "Title: Auth API 504 Gateway Timeout" in captured["prompt"]
    assert "Source: data/runbooks/database-timeout.md" in captured["prompt"]