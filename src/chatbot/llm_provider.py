"""
llm_provider.py
-----------------
Single place that decides which LLM backend the chatbot uses, based on
the LLM_PROVIDER env var. Supports:

  - Anthropic's Claude (paid API, best instruction-following/quality)
  - Groq (free tier, no credit card, very fast, open-source models)

Set in your .env:
    LLM_PROVIDER=anthropic     (default if unset)
    LLM_PROVIDER=groq
"""

import os

PROVIDER = os.environ.get("LLM_PROVIDER", "anthropic").lower()

ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")


def get_llm(temperature: float = 0.7):
    """Returns a LangChain chat model instance for whichever provider is configured."""
    if PROVIDER == "groq":
        from langchain_groq import ChatGroq
        if not os.environ.get("GROQ_API_KEY"):
            raise ValueError(
                "LLM_PROVIDER=groq but GROQ_API_KEY is not set. "
                "Get a free key at https://console.groq.com and add it to .env"
            )
        return ChatGroq(model=GROQ_MODEL, temperature=temperature)

    elif PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise ValueError(
                "LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is not set. "
                "Add it to .env"
            )
        return ChatAnthropic(model=ANTHROPIC_MODEL, temperature=temperature)

    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER '{PROVIDER}'. Use 'anthropic' or 'groq'."
        )


def current_provider_label() -> str:
    if PROVIDER == "groq":
        return f"Groq ({GROQ_MODEL})"
    return f"Anthropic ({ANTHROPIC_MODEL})"
