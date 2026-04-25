"""
FastAPI application exposing a /chat endpoint.

Start via:  python main.py --api
or:         uvicorn app.api:app --reload
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agents.orchestrator import run_pipeline
from logger.logger import get_logger

logger = get_logger(__name__)


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    total_events: int = 0
    total_fatalities: int = 0


def create_app() -> FastAPI:
    application = FastAPI(
        title="ACLED Multi-Agent Analytics Chat",
        description="Query ACLED conflict data in natural language via a multi-agent pipeline.",
        version="0.1.0",
    )

    @application.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @application.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        logger.info("API /chat: %s", request.question[:120])
        if not request.question.strip():
            raise HTTPException(status_code=400, detail="question must not be empty")
        state = run_pipeline(request.question)
        summary = (state.get("analysis") or {}).get("summary", {})
        return ChatResponse(
            answer=state.get("answer", ""),
            total_events=summary.get("total_events", 0),
            total_fatalities=summary.get("total_fatalities", 0),
        )

    return application


# Allow `uvicorn app.api:app` directly
app = create_app()
