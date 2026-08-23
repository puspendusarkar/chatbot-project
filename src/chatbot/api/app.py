"""
app.py
-----------------
FastAPI application factory: CORS setup + route registration. This is the
only file that assembles the ASGI app - routes.py stays framework-routing
only, config.py stays env-only.
"""

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from chatbot.api.routes import router
from chatbot.config import FRONTEND_ORIGINS


def create_app() -> FastAPI:
    app = FastAPI(title="Chatbot API")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=FRONTEND_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)
    return app


app = create_app()
