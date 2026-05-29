"""FastAPI application for the Banking AI Agent API Gateway."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agent.orchestrator import BankingAgentOrchestrator
from app.clients.ollama_client import OllamaClient
from app.core.schemas import AgentResponse, CustomerRequest
from app.core.settings import settings


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "API Gateway for a banking support agent. The gateway receives HTTP "
        "requests, calls the gRPC Intent Service, runs workflow nodes, calls "
        "Ollama for generation, and returns a structured response."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = BankingAgentOrchestrator()


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "message": "POST customer requests to /run-agent or /agent/respond.",
    }


@app.get("/health")
def health() -> dict[str, object]:
    ollama = OllamaClient()
    ollama_ok = ollama.is_available()
    return {
        "status": "ok",
        "ollama_available": ollama_ok,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "intent_service": f"{settings.INTENT_SERVICE_HOST}:{settings.INTENT_SERVICE_PORT}",
        "multilingual": ollama_ok,
    }


@app.get("/config")
def config() -> dict[str, object]:
    """Return runtime configuration that is safe to expose for debugging."""

    return {
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_model": settings.OLLAMA_MODEL,
        "ollama_timeout": settings.OLLAMA_TIMEOUT,
        "intent_service_host": settings.INTENT_SERVICE_HOST,
        "intent_service_port": settings.INTENT_SERVICE_PORT,
        "intent_service_timeout": settings.INTENT_SERVICE_TIMEOUT,
        "intent_confidence_threshold": settings.INTENT_CONFIDENCE_THRESHOLD,
        "debug": settings.DEBUG,
    }


@app.post("/agent/respond", response_model=AgentResponse)
def respond(request: CustomerRequest) -> AgentResponse:
    """Backward-compatible endpoint used by the existing HTML frontend."""

    return orchestrator.process(request)


@app.post("/run-agent", response_model=AgentResponse)
def run_agent(request: CustomerRequest) -> AgentResponse:
    """Lab 04 endpoint that executes the full agentic workflow."""

    return orchestrator.process(request)

