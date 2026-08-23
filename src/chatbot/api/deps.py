"""
deps.py
-----------------
FastAPI dependency providers - the seam between the HTTP layer and the
service layer. Routes ask for a ChatService via Depends(get_chat_service)
instead of importing the singleton directly, so it can be swapped
(e.g. for a test double) via FastAPI's dependency_overrides.
"""

from chatbot.services.chat_service import ChatService, chat_service


def get_chat_service() -> ChatService:
    return chat_service
