"""
api package
-----------------
FastAPI HTTP layer for the chatbot.

    app.py     - application factory (CORS, router registration)
    routes.py  - endpoint handlers, thin: HTTP <-> ChatService translation
    schemas.py - Pydantic request/response models
    deps.py    - FastAPI dependency providers
    server.py  - uvicorn entry point used by the `chatbot-api` script

`app` is re-exported here so `uvicorn chatbot.api:app` and
`from chatbot.api import app` both work.
"""

from chatbot.api.app import app
from chatbot.api.server import run

__all__ = ["app", "run"]
