"""
FastAPI backend for the Enterprise Data Insights Agent.

Provides a REST API for the Streamlit frontend to communicate
with the LangChain SQL agent.
"""

from __future__ import annotations

import time
import uuid
import logging
from collections import defaultdict
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agent.sql_agent import get_agent
from agent.config import API_HOST, API_PORT, RATE_LIMIT_RPM

logger = logging.getLogger(__name__)

# --- Rate Limiting ---

_request_timestamps: dict[str, list[float]] = defaultdict(list)


def _check_rate_limit(client_id: str) -> None:
    """Enforce per-client rate limiting (requests per minute)."""
    now = time.time()
    window_start = now - 60

    # Clean old timestamps
    _request_timestamps[client_id] = [
        ts for ts in _request_timestamps[client_id] if ts > window_start
    ]

    if len(_request_timestamps[client_id]) >= RATE_LIMIT_RPM:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Maximum {RATE_LIMIT_RPM} requests per minute.",
        )

    _request_timestamps[client_id].append(now)


# --- Models ---

class ChatRequest(BaseModel):
    """Incoming chat message from the frontend."""
    message: str = Field(..., min_length=1, max_length=2000, description="The user's question")
    session_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Session identifier for conversation continuity",
    )


class ChatResponse(BaseModel):
    """Response containing the agent's answer and optional SQL query."""
    response: str
    sql_query: str | None = None
    session_id: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str


# --- App ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the agent on startup."""
    logger.info("Initializing Enterprise Data Agent...")
    get_agent()
    logger.info("Agent ready.")
    yield


app = FastAPI(
    title="Enterprise Data Insights API",
    description="AI-powered natural language interface for enterprise data analytics",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Endpoints ---

@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check API health status."""
    return HealthResponse(status="healthy", version="1.0.0")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, req: Request) -> ChatResponse:
    """
    Process a natural language query about the enterprise database.

    Accepts a message and optional session_id, returns the agent's
    response along with any SQL query that was executed.
    """
    client_ip = req.client.host if req.client else "unknown"
    _check_rate_limit(client_ip)

    agent = get_agent()
    result = agent.query(message=request.message, session_id=request.session_id)

    if result.get("error") and not result.get("response"):
        raise HTTPException(status_code=500, detail="Agent failed to process the query.")

    return ChatResponse(
        response=result["response"],
        sql_query=result.get("sql_query"),
        session_id=request.session_id,
    )


@app.post("/reset")
async def reset_session(session_id: str) -> dict[str, str]:
    """Clear conversation history for a session."""
    agent = get_agent()
    agent.clear_session(session_id)
    return {"status": "session cleared", "session_id": session_id}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api.main:app", host=API_HOST, port=API_PORT, reload=True)
