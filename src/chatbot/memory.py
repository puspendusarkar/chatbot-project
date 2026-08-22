"""
memory.py
-----------------
Minimal sliding-window conversation memory. Keeps the last N user/assistant
turns so the LLM has context without the prompt growing unbounded.
"""

from langchain_core.messages import AIMessage, HumanMessage


class ConversationMemory:
    def __init__(self, max_turns: int = 10):
        self.max_turns = max_turns
        self._messages: list[HumanMessage | AIMessage] = []

    def add_user(self, text: str) -> None:
        self._messages.append(HumanMessage(content=text))
        self._trim()

    def add_assistant(self, text: str) -> None:
        self._messages.append(AIMessage(content=text))
        self._trim()

    def _trim(self) -> None:
        max_messages = self.max_turns * 2
        if len(self._messages) > max_messages:
            self._messages = self._messages[-max_messages:]

    def as_messages(self) -> list[HumanMessage | AIMessage]:
        return list(self._messages)

    def clear(self) -> None:
        self._messages.clear()
