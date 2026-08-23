"""
routes.py
-----------------
HTTP route handlers for the chat API. Kept thin on purpose: validate
input, delegate to ChatService, translate service exceptions into HTTP
responses. No conversation/LLM logic lives here - see services/chat_service.py.
"""

from fastapi import APIRouter, Depends, HTTPException

from chatbot.api.deps import get_chat_service
from chatbot.api.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    PersonaInfo,
    ResetRequest,
    ResetResponse,
)
from chatbot.services.chat_service import ChatService, UnknownPersonaError, UnknownSessionError

router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse)
def health(service: ChatService = Depends(get_chat_service)) -> HealthResponse:
    return HealthResponse(status="ok", provider=service.provider_label())


@router.get("/personas", response_model=list[PersonaInfo])
def personas(service: ChatService = Depends(get_chat_service)) -> list[PersonaInfo]:
    return [
        PersonaInfo(key=p.key, name=p.name, description=p.description) for p in service.list_personas()
    ]


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, service: ChatService = Depends(get_chat_service)) -> ChatResponse:
    message = req.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="message must not be empty")

    try:
        result = service.send_message(
            message=message,
            session_id=req.session_id,
            persona=req.persona,
            temperature=req.temperature,
        )
    except UnknownPersonaError as exc:
        raise HTTPException(status_code=400, detail=f"unknown persona '{exc}'") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"error calling LLM: {exc}") from exc

    return ChatResponse(session_id=result.session_id, reply=result.reply, persona=result.persona)


@router.post("/reset", response_model=ResetResponse)
def reset(req: ResetRequest, service: ChatService = Depends(get_chat_service)) -> ResetResponse:
    try:
        service.reset_session(req.session_id)
    except UnknownSessionError as exc:
        raise HTTPException(status_code=404, detail="unknown session_id") from exc

    return ResetResponse(status="ok")
