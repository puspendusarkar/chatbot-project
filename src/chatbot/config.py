"""
config.py
-----------------
Centralized, environment-driven configuration shared by the CLI, the API
layer, and the chat service. Reads env vars once so nothing else in the
package touches os.environ directly.
"""

import os

DEFAULT_PERSONA = "assistant"
DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TURNS = 10

FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173").split(",")
    if origin.strip()
]

API_HOST = os.environ.get("API_HOST", "0.0.0.0")
API_PORT = int(os.environ.get("API_PORT", "8000"))
API_RELOAD = bool(os.environ.get("API_RELOAD"))
