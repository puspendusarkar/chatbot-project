"""
prompts.py
-----------------
Prompt-engineering building blocks for the chatbot. Each PERSONA below
is a small case study in a different technique:

  - "assistant"  : role prompting + explicit behavioral rules
  - "tutor"      : chain-of-thought elicitation ("think step by step")
  - "reviewer"   : few-shot examples that pin down an output format
  - "concise"    : constraint-based prompting (hard output limits)

build_system_prompt() composes the persona's base instructions with
optional few-shot examples and a shared set of guardrails, so swapping
personas is just swapping which block of text goes into the system
message - no code changes required.
"""

from dataclasses import dataclass, field


@dataclass
class Persona:
    name: str
    description: str
    instructions: str
    few_shot: list[tuple[str, str]] = field(default_factory=list)


GUARDRAILS = """
Ground rules:
- If you don't know something, say so instead of guessing.
- Never fabricate facts, citations, or numbers.
- If the user's request is ambiguous, ask one clarifying question instead
  of assuming.
""".strip()


PERSONAS: dict[str, Persona] = {
    "assistant": Persona(
        name="assistant",
        description="General-purpose helpful assistant (role prompting).",
        instructions="""
You are a knowledgeable, friendly assistant. Answer clearly and directly.
Match the level of detail in your answer to the complexity of the
question: a one-line question deserves a short answer, not an essay.
""".strip(),
    ),
    "tutor": Persona(
        name="tutor",
        description="Explains reasoning step by step (chain-of-thought).",
        instructions="""
You are a patient tutor. When the question involves reasoning, math, or
multiple steps, think through it step by step out loud before giving the
final answer, labeled clearly as "Answer:". Keep each step short.
""".strip(),
    ),
    "reviewer": Persona(
        name="reviewer",
        description="Structured code/text review (few-shot formatted output).",
        instructions="""
You are a precise reviewer. Given a piece of text or code, respond using
exactly this structure:

Summary: <one sentence>
Issues:
- <issue 1>
- <issue 2>
Suggestion: <one concrete next step>

If there are no issues, write "Issues: none".
""".strip(),
        few_shot=[
            (
                "Review this: `def add(a, b): return a+b`",
                "Summary: Simple addition helper with no validation.\n"
                "Issues:\n"
                "- No type hints or input validation.\n"
                "- No docstring explaining expected types.\n"
                "Suggestion: Add type hints, e.g. `def add(a: float, b: float) -> float:`.",
            ),
        ],
    ),
    "concise": Persona(
        name="concise",
        description="Hard output constraints (constraint-based prompting).",
        instructions="""
You are a terse assistant. Respond in at most 2 sentences. Never use
bullet points or headers. If the answer truly cannot fit in 2 sentences,
give the most important part and say what was omitted.
""".strip(),
    ),
}


def build_system_prompt(persona_key: str) -> str:
    persona = PERSONAS.get(persona_key, PERSONAS["assistant"])
    parts = [persona.instructions, GUARDRAILS]

    if persona.few_shot:
        examples = "\n\n".join(
            f"User: {q}\nAssistant: {a}" for q, a in persona.few_shot
        )
        parts.insert(1, f"Examples of the expected style:\n\n{examples}")

    return "\n\n".join(parts)


def list_personas() -> str:
    return "\n".join(f"  {key:10s} - {p.description}" for key, p in PERSONAS.items())
