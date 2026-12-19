from pydantic import BaseModel, ConfigDict, Field
from typing import Literal
from datetime import datetime
import re

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class Sheet(Strict):
    spreadsheet_id: str = Field(min_length=1, max_length=200, pattern=r"^[a-zA-Z0-9_-]+$")
    range: str = Field(min_length=1, max_length=150)

class Search(Strict):
    query: str = Field(max_length=500)

class Availability(Strict):
    start: str
    end: str

class Draft(Strict):
    to: str = Field(pattern=r"^[^\s@,;]+@[^\s@,;]+\.[^\s@,;]+$")
    subject: str = Field(max_length=200)
    body: str = Field(max_length=10000)

class Event(Strict):
    title: str = Field(max_length=200)
    start: str
    end: str
    attendees: list[str] = Field(default_factory=list, max_length=50)

class Action(Strict):
    tool: Literal["create_email_draft", "create_calendar_event"]
    params: dict
    reason: str = Field(max_length=1000)

def validate_action(action):
    model = Draft if action.tool == "create_email_draft" else Event
    params=model.model_validate(action.params)
    if isinstance(params,Draft):
        if "\n" in params.subject or "\r" in params.subject:
            raise ValueError("Invalid subject")
    else:
        a=datetime.fromisoformat(params.start.replace("Z","+00:00"))
        b=datetime.fromisoformat(params.end.replace("Z","+00:00"))
        if not a.tzinfo or not b.tzinfo or b<=a:
            raise ValueError("Invalid event interval")
        if any(not re.fullmatch(r"[^\s@,;]+@[^\s@,;]+\.[^\s@,;]+",email) for email in params.attendees):
            raise ValueError("Invalid attendee")
    return params.model_dump()