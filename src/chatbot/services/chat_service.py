"""
chat_service.py
-----------------
Business logic for the chat API: session lifecycle, conversation memory,
and invoking the LLM. Deliberately has no knowledge of HTTP/FastAPI - the
api package depends on this, not the other way around - so the same
service could sit behind a websocket or another transport unchanged.
"""

import uuid
from dataclasses import dataclass

from langchain_core.messages import HumanMessage, SystemMessage

from chatbot.config import DEFAULT_MAX_TURNS, DEFAULT_PERSONA, DEFAULT_TEMPERATURE
from chatbot.llm_provider import current_provider_label, get_llm
from chatbot.memory import ConversationMemory
from chatbot.prompts import PERSONAS, build_system_prompt


class UnknownPersonaError(ValueError):
    """Raised when a caller asks for a persona key that doesn't exist."""


class UnknownSessionError(ValueError):
    """Raised when a caller references a session_id the service doesn't know."""


@dataclass
class ChatResult:
    session_id: str
    reply: str
    persona: str


@dataclass
class PersonaSummary:
    key: str
    name: str
    description: str


class _Session:
    def __init__(self, persona: str = DEFAULT_PERSONA):
        self.persona = persona
        self.memory = ConversationMemory(max_turns=DEFAULT_MAX_TURNS)


class ChatService:
    """Owns conversation sessions (in-memory) and talks to the LLM."""

    def __init__(self) -> None:
        self._sessions: dict[str, _Session] = {}

    def _get_or_create_session(self, session_id: str | None) -> tuple[str, _Session]:
        if session_id and session_id in self._sessions:
            return session_id, self._sessions[session_id]
        new_id = session_id or str(uuid.uuid4())
        session = _Session()
        self._sessions[new_id] = session
        return new_id, session

    def send_message(
        self,
        message: str,
        session_id: str | None = None,
        persona: str | None = None,
        temperature: float = DEFAULT_TEMPERATURE,
    ) -> ChatResult:
        session_id, session = self._get_or_create_session(session_id)

        if persona is not None:
            if persona not in PERSONAS:
                raise UnknownPersonaError(persona)
            session.persona = persona

        system_prompt = build_system_prompt(session.persona)
        messages = [
            SystemMessage(content=system_prompt),
            *session.memory.as_messages(),
            HumanMessage(content=message),
        ]

        llm = get_llm(temperature=temperature)
        response = llm.invoke(messages)
        reply = response.content

        session.memory.add_user(message)
        session.memory.add_assistant(reply)

        return ChatResult(session_id=session_id, reply=reply, persona=session.persona)

    def reset_session(self, session_id: str) -> None:
        if session_id not in self._sessions:
            raise UnknownSessionError(session_id)
        self._sessions[session_id].memory.clear()

    @staticmethod
    def list_personas() -> list[PersonaSummary]:
        return [
            PersonaSummary(key=key, name=persona.name, description=persona.description)
            for key, persona in PERSONAS.items()
        ]

    @staticmethod
    def provider_label() -> str:
        return current_provider_label()


chat_service = ChatService()
