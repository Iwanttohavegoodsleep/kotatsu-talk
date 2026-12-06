"""The avatar's mood for one tutor reply (pure functions, no I/O)."""

from tutor.schemas import Message

MOODS = ("happy", "surprised", "sad", "relaxed", "angry", "neutral")

MOOD_SCHEMA: dict = {
    "type": "object",
    "properties": {"mood": {"type": "string", "enum": list(MOODS)}},
    "required": ["mood"],
}


def pick_mood(raw: object) -> str:
    if isinstance(raw, dict) and raw.get("mood") in MOODS:
        return raw["mood"]
    return "neutral"


def format_mood_input(messages: list[Message], reply: str) -> str:
    lines = [f"{'Tutor' if m.role == 'assistant' else 'Learner'}: {m.content}" for m in messages[-6:]]
    lines.append(f"Tutor's new reply: {reply}")
    return "\n".join(lines)
