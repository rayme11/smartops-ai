from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="SmartOps Python Agent")


class HealthResponse(BaseModel):
    status: str
    service: str


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="UP", service="smartops-python-agent")