"""
server.py
-----------------
Process entry point for `poetry run chatbot-api` (see [project.scripts]
in pyproject.toml). Boots the FastAPI app (app.py) with uvicorn using
host/port/reload settings from config.py.
"""

import uvicorn

from chatbot.config import API_HOST, API_PORT, API_RELOAD


def run() -> None:
    uvicorn.run("chatbot.api.app:app", host=API_HOST, port=API_PORT, reload=API_RELOAD)


if __name__ == "__main__":
    run()
