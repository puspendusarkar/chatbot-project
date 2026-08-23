"""
cli.py
-----------------
CLI entry point. Wires together an LLM (llm_provider), a system prompt
built from the chosen persona (prompts), and a sliding-window memory
(memory) into an interactive chat loop.

Usage:
    chatbot                      # default "assistant" persona
    chatbot --persona tutor
    chatbot --persona reviewer --temperature 0.2
    chatbot --list-personas

In-chat commands:
    /persona <name>   switch persona mid-conversation
    /reset            clear conversation memory
    /exit             quit
"""

import argparse
import sys

from dotenv import load_dotenv

load_dotenv()

from langchain_core.messages import SystemMessage, HumanMessage

from chatbot.config import DEFAULT_MAX_TURNS, DEFAULT_PERSONA, DEFAULT_TEMPERATURE
from chatbot.llm_provider import get_llm, current_provider_label
from chatbot.memory import ConversationMemory
from chatbot.prompts import build_system_prompt, list_personas, PERSONAS


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LLM chatbot with prompt-engineered personas.")
    parser.add_argument(
        "--persona", default=DEFAULT_PERSONA, choices=list(PERSONAS.keys()),
        help=f"Persona/prompt style to use (default: {DEFAULT_PERSONA}).",
    )
    parser.add_argument(
        "--temperature", type=float, default=DEFAULT_TEMPERATURE,
        help=f"Sampling temperature, 0.0-1.0 (default: {DEFAULT_TEMPERATURE}).",
    )
    parser.add_argument(
        "--max-turns", type=int, default=DEFAULT_MAX_TURNS,
        help=f"Number of past user/assistant turns to keep in memory (default: {DEFAULT_MAX_TURNS}).",
    )
    parser.add_argument(
        "--list-personas", action="store_true",
        help="List available personas and exit.",
    )
    return parser.parse_args()


def chat_loop(persona_key: str, temperature: float, max_turns: int) -> None:
    llm = get_llm(temperature=temperature)
    memory = ConversationMemory(max_turns=max_turns)

    print(f"Chatbot ready. Provider: {current_provider_label()} | Persona: {persona_key}")
    print("Type /exit to quit, /reset to clear memory, /persona <name> to switch persona.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        if user_input == "/exit":
            print("Goodbye!")
            break

        if user_input == "/reset":
            memory.clear()
            print("(memory cleared)\n")
            continue

        if user_input.startswith("/persona"):
            parts = user_input.split(maxsplit=1)
            if len(parts) == 2 and parts[1] in PERSONAS:
                persona_key = parts[1]
                print(f"(persona switched to '{persona_key}')\n")
            else:
                print(f"(unknown persona; available: {', '.join(PERSONAS)})\n")
            continue

        system_prompt = build_system_prompt(persona_key)
        messages = [SystemMessage(content=system_prompt), *memory.as_messages(),
                    HumanMessage(content=user_input)]

        try:
            response = llm.invoke(messages)
        except Exception as exc:
            print(f"(error calling LLM: {exc})\n")
            continue

        answer = response.content
        print(f"Bot: {answer}\n")

        memory.add_user(user_input)
        memory.add_assistant(answer)


def main() -> None:
    args = parse_args()

    if args.list_personas:
        print("Available personas:")
        print(list_personas())
        sys.exit(0)

    chat_loop(args.persona, args.temperature, args.max_turns)


if __name__ == "__main__":
    main()
