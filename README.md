# Chatbot

A small chatbot built to demonstrate practical **prompt engineering**
techniques on top of an LLM (Claude via Anthropic, or an open-source model
via Groq). Same conversation loop, same code — the *persona* you pick swaps
in a different prompting strategy so you can see how each one changes the
model's behavior.

It ships two ways to talk to it:

- **CLI** (`chatbot`) — the original terminal chat loop.
- **API + React UI** — a FastAPI backend (`chatbot-api`) exposing the same
  conversation logic over HTTP, and a separate React app (`frontend/`) that
  talks to it. The two are built and distributed independently: the backend
  as a Python package/wheel, the frontend as a static site.

## Prompt engineering techniques demonstrated

| Persona    | Technique                    | What it does |
|------------|-------------------------------|--------------|
| `assistant`| Role prompting                | Sets a general helpful persona with tone/detail guidance. |
| `tutor`    | Chain-of-thought elicitation  | Asks the model to reason step by step before answering. |
| `reviewer` | Few-shot prompting            | Provides an example Q/A pair to lock in a structured output format (`Summary / Issues / Suggestion`). |
| `concise`  | Constraint-based prompting    | Hard caps the response to 2 sentences, no bullet points. |

All personas share a common **guardrails** block (`prompts.py`) that
discourages fabrication and asks for clarification on ambiguous requests —
showing how shared instructions can be composed with persona-specific ones
rather than duplicated.

## Project structure

```
chatbot-project/
  src/
    chatbot/             # the installable backend package
      __init__.py
      __main__.py         # enables `python -m chatbot`
      cli.py               # CLI entry point / chat loop
      config.py            # env-driven settings shared by cli/api/services
      prompts.py           # Personas, few-shot examples, system prompt builder
      llm_provider.py      # Picks Anthropic or Groq based on LLM_PROVIDER env var
      memory.py            # Sliding-window conversation memory
      services/            # transport-agnostic business logic
        chat_service.py      # session lifecycle + LLM orchestration (no HTTP knowledge)
      api/                 # FastAPI HTTP layer, depends on services/ - not vice versa
        app.py                # application factory (CORS, router registration)
        routes.py             # endpoint handlers (thin: HTTP <-> ChatService)
        schemas.py            # Pydantic request/response models
        deps.py               # FastAPI dependency providers
        server.py             # uvicorn entry point (`chatbot-api` script)
  pyproject.toml         # Poetry build config, dependencies, console script entry points
  poetry.lock            # pinned dependency versions (commit this)
  .env.example
  frontend/              # separate React (Vite + TypeScript) chat UI, own package.json
    src/
      api.ts              # HTTP client for the FastAPI backend
      App.tsx             # top-level chat UI (messages, persona picker, reset)
      components/
    .env.example
```

This project is packaged and built with [Poetry](https://python-poetry.org/).
Install it once per machine: `pip install poetry` (or see Poetry's own
[install docs](https://python-poetry.org/docs/#installation)).

## Setup (development)

Poetry creates and manages a virtualenv for you automatically:

```bash
poetry install
```

Then configure your API key:

```bash
cp .env.example .env
# then edit .env and set ANTHROPIC_API_KEY (or GROQ_API_KEY + LLM_PROVIDER=groq)
```

Code changes take effect immediately — `poetry install` installs the project
in editable mode by default, no reinstall needed as you edit.

## Building

To build a distributable package instead of just installing locally:

```bash
poetry build          # produces dist/chatbot_project-0.1.0-py3-none-any.whl and a .tar.gz sdist
pip install dist/*.whl   # install the built wheel into any environment
```

Bump the `version` field in `pyproject.toml` before rebuilding a new release.

## Running the CLI

```bash
poetry run chatbot                                # default "assistant" persona
poetry run chatbot --persona tutor
poetry run chatbot --persona reviewer --temperature 0.2
poetry run chatbot --list-personas
```

Or activate the Poetry-managed virtualenv first (`poetry env activate`, or
`poetry shell` if you have the shell plugin) and just run `chatbot` directly.

In-chat commands:

- `/persona <name>` — switch persona mid-conversation (e.g. `/persona tutor`)
- `/reset` — clear conversation memory
- `/exit` — quit

### Example

```
$ chatbot --persona tutor
Chatbot ready. Provider: Anthropic (claude-sonnet-5) | Persona: tutor

You: If a train travels 60 miles in 45 minutes, what's its speed in mph?
Bot: Let's work through it step by step:
1. 45 minutes = 0.75 hours.
2. Speed = distance / time = 60 / 0.75.
3. 60 / 0.75 = 80.
Answer: 80 mph.
```

## Running the API + React UI

The backend and frontend are two independent processes/distributions that
talk to each other over HTTP — run each from its own directory.

### Backend (FastAPI)

```bash
poetry install                    # picks up fastapi/uvicorn added to pyproject.toml
cp .env.example .env              # if not already done; set ANTHROPIC_API_KEY etc.
poetry run chatbot-api            # serves on http://localhost:8000
```

`FRONTEND_ORIGIN` in `.env` controls which browser origin(s) are allowed via
CORS (defaults to `http://localhost:5173`, the Vite dev server). Endpoints:

| Method | Path            | Purpose                                   |
|--------|-----------------|--------------------------------------------|
| GET    | `/api/health`   | Liveness + which LLM provider is active   |
| GET    | `/api/personas` | List available personas                   |
| POST   | `/api/chat`     | `{message, session_id?, persona?}` → reply |
| POST   | `/api/reset`    | `{session_id}` → clears that session's memory |

Conversation state is kept in memory per `session_id` (a UUID minted on the
first message and returned to the client to reuse) — simple by design for
this project; it resets if the API process restarts.

### Frontend (React + Vite + TypeScript)

```bash
cd frontend
npm install
cp .env.example .env              # point VITE_API_BASE_URL at the backend if not localhost:8000
npm run dev                       # serves on http://localhost:5173
```

The UI is intentionally simple: a message list, a text input, a persona
dropdown (fetched from `/api/personas`), and a reset button — the same
feature set as the CLI's `/persona` and `/reset` commands.

### Building for separate distribution

```bash
# Backend: build a wheel, ship/install it wherever uvicorn will run
poetry build
pip install dist/*.whl
chatbot-api                       # or: uvicorn chatbot.api:app --host 0.0.0.0 --port 8000

# Frontend: build a static bundle, deploy it to any static host/CDN
cd frontend
npm run build                     # outputs frontend/dist/ — plain static files
```

Because the frontend only needs `VITE_API_BASE_URL` at build time, the same
backend can serve multiple independently-deployed frontend builds (e.g.
different environments) as long as `FRONTEND_ORIGIN` on the backend lists
each one.

## Extending it

- Add a new persona by adding an entry to `PERSONAS` in `prompts.py` —
  no changes needed anywhere else (both the CLI and the API pick it up).
- Add a new LLM provider by extending `get_llm()` in `llm_provider.py`.
- Swap the sliding-window `memory.py` for summarized/long-term memory if
  conversations need to exceed the context window.
- Swap the in-memory session dict in `services/chat_service.py` for a real
  store (Redis, a database) if the API needs to survive restarts or run
  multiple replicas - `api/routes.py` only talks to `ChatService`, so it
  wouldn't need to change.
