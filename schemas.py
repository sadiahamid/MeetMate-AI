"""Pydantic schemas and shared state."""
from typing import TypedDict

from pydantic import BaseModel, Field


# ---------- 1. Pydantic schemas: the format Gemini must follow ----------
class Analysis(BaseModel):
    is_meeting: bool = Field(description="False if the text is not a meeting transcript")
    summary: str = Field(description="Short meeting summary")
    minutes: list[str] = Field(description="Minutes of meeting, point by point")
    decisions: list[str] = Field(description="Decisions taken")


class Task(BaseModel):
    task: str
    owner: str = Field(description="Person responsible, or 'Not mentioned'")
    deadline: str = Field(description="Deadline, or 'Not mentioned'")


class ActionItems(BaseModel):
    tasks: list[Task]


class Email(BaseModel):
    subject: str
    body: str


class Validation(BaseModel):
    approved: bool
    feedback: str = Field(description="What must be fixed, empty if approved")


# ---------- 2. State: shared memory of all agents ----------
class MeetingState(TypedDict, total=False):
    transcript: str
    analysis: dict
    tasks: list
    email: dict
    validation: dict
    revisions: int
    status: str
