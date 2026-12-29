"""Request and response shapes for the JSON API."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from tutor.furigana import Segment
from tutor.prompts import Level


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class ChatRequest(BaseModel):
    level: Level
    scenario: str = Field(default="", max_length=500)
    messages: list[Message] = Field(default_factory=list, max_length=400)


class TutorReply(BaseModel):
    text: str
    segments: list[Segment]


class ChatResponse(BaseModel):
    reply: TutorReply


class ReviewMessage(Message):
    spoken: bool = False


class ReviewRequest(BaseModel):
    level: Level
    scenario: str = Field(default="", max_length=500)
    messages: list[ReviewMessage] = Field(default_factory=list, max_length=400)


class Fix(BaseModel):
    kind: Literal["wrong", "awkward", "misheard"]
    said: str
    better: TutorReply
    why: str


class Phrase(BaseModel):
    text: TutorReply
    english: str


class Praise(BaseModel):
    said: str
    why: str


class ReviewResponse(BaseModel):
    fixes: list[Fix]
    praise: Praise | None = None
    phrases: list[Phrase]


class MoodRequest(BaseModel):
    level: Level
    scenario: str = Field(default="", max_length=500)
    messages: list[Message] = Field(default_factory=list, max_length=400)
    reply: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class MoodResponse(BaseModel):
    mood: Literal["happy", "surprised", "sad", "relaxed", "angry", "neutral"]


class RoleRequest(BaseModel):
    level: Level
    scenario: str = Field(default="", max_length=500)
    place: str = Field(default="", max_length=40)


class RoleResponse(BaseModel):
    role: str | None


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class TranslateResponse(BaseModel):
    english: str


class SpeakRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    speed: Literal["slow", "normal"]


class VoiceResponse(BaseModel):
    credit: str


class TranscribeResponse(BaseModel):
    text: str
