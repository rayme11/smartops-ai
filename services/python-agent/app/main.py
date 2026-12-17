import re

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.mcp_client import MCPToolCallFailed, lookup_incident

from app.rag import (
    KnowledgeBaseUnavailable,
    ModelConfigurationError,
    answer_question,
)


app = FastAPI(title="SmartOps Python Agent")


class HealthResponse(BaseModel):
    status: str
    service: str


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


class SourceResponse(BaseModel):
    citation: str
    document_id: str
    source: str


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceResponse]


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="UP", service="smartops-python-agent")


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