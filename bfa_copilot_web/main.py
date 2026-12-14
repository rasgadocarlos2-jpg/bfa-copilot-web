"""FastAPI app — /chat endpoint + estáticos."""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

import secrets

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .agent import run_chat
from .mcp_client import BfaMcpClient

load_dotenv()
log = logging.getLogger("bfa_copilot_web")

STATIC_DIR = Path(__file__).resolve().parent.parent / "web"

_mcp = BfaMcpClient()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await _mcp.start()
    try:
        yield
    finally:
        await _mcp.stop()


app = FastAPI(title="BFA Copiloto Web", version="0.1.0", lifespan=lifespan)
_basic = HTTPBasic(auto_error=False)


def _require_auth(creds: HTTPBasicCredentials | None = Depends(_basic)) -> str:
    """HTTP Basic auth. Enforced quando APP_PASSWORD está definido."""
    expected = os.getenv("APP_PASSWORD")
    if not expected:
        return "anonymous"
    if creds is None or not secrets.compare_digest(
        creds.username, os.getenv("APP_USER", "bfa")
    ) or not secrets.compare_digest(creds.password, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Basic"},
        )
    return creds.username


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    reply: str
    tool_calls: list[dict] = []


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True, "profile": os.getenv("BFA_PROFILE", "copilot")}


@app.get("/api/tariff")
async def tariff(_: str = Depends(_require_auth)) -> dict:
    try:
        text = await _mcp.call_tool("bfa_tariff_info", {})
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"info": text}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, _: str = Depends(_require_auth)) -> ChatResponse:
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    key_env = "GROQ_API_KEY" if provider == "groq" else "ANTHROPIC_API_KEY"
    if not os.getenv(key_env):
        raise HTTPException(status_code=500, detail=f"{key_env} não configurada.")
    try:
        result = await run_chat(req.message, mcp=_mcp)
    except Exception as exc:  # noqa: BLE001
        log.exception("chat failed")
        raise HTTPException(status_code=500, detail=f"Erro no agente: {exc}") from exc
    return ChatResponse(**result)


if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/")
    async def index(_: str = Depends(_require_auth)) -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")
