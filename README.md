# Chatbot

A small CLI chatbot built to demonstrate practical **prompt engineering**
techniques on top of an LLM (Claude via Anthropic, or an open-source model
via Groq). Same conversation loop, same code — the *persona* you pick swaps
in a different prompting strategy so you can see how each one changes the
model's behavior.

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
    chatbot/             # the installable package
      __init__.py
      __main__.py         # enables `python -m chatbot`
      cli.py               # CLI entry point / chat loop
      prompts.py           # Personas, few-shot examples, system prompt builder
      llm_provider.py      # Picks Anthropic or Groq based on LLM_PROVIDER env var
      memory.py            # Sliding-window conversation memory
  pyproject.toml         # Poetry build config, dependencies, console script entry point
  poetry.lock            # pinned dependency versions (commit this)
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

## Running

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

## Extending it

- Add a new persona by adding an entry to `PERSONAS` in `prompts.py` —
  no changes needed anywhere else.
- Add a new LLM provider by extending `get_llm()` in `llm_provider.py`.
- Swap the sliding-window `memory.py` for summarized/long-term memory if
  conversations need to exceed the context window.
