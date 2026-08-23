"""
schemas.py
-----------------
Pydantic request/response models for the chat API. Pure data shapes -
no logic lives here.
"""

from pydantic import BaseModel

from chatbot.config import DEFAULT_TEMPERATURE


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    persona: str | None = None
    temperature: float = DEFAULT_TEMPERATURE


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    persona: str


class ResetRequest(BaseModel):
    session_id: str


class ResetResponse(BaseModel):
    status: str


class PersonaInfo(BaseModel):
    key: str
    name: str
    description: str


class HealthResponse(BaseModel):
    status: str
    provider: str
