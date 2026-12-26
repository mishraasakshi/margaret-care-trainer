"""Web server. Conversations are kept in memory only and disappear when the server stops."""
import uuid
from typing import Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import margaret
from llm import LLMError

app = FastAPI(title="Margaret care trainer")
sessions: Dict[str, margaret.Session] = {}
MAX_SESSIONS = 200


class Turn(BaseModel):
    session_id: str
    text: str = Field(min_length=1, max_length=600)
    wpm: Optional[int] = None


class SessionRef(BaseModel):
    session_id: str


def find(session_id):
    if session_id not in sessions:
        raise HTTPException(404, "Session not found. Please start again.")
    return sessions[session_id]


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.post("/api/start")
def start():
    if len(sessions) >= MAX_SESSIONS:
        sessions.pop(next(iter(sessions)))   # forget the oldest one
    sid = uuid.uuid4().hex
    sessions[sid] = margaret.Session()
    return {"session_id": sid, "reply": margaret.OPENING}


@app.post("/api/turn")
def turn(t: Turn):
    s = find(t.session_id)
    if s.paused:
        raise HTTPException(409, "The practice is paused.")
    try:
        return margaret.take_turn(s, t.text.strip(), t.wpm)
    except LLMError as e:
        raise HTTPException(503, str(e))


@app.post("/api/resume")
def resume(r: SessionRef):
    find(r.session_id).paused = False
    return {"ok": True}


@app.post("/api/feedback")
def feedback(r: SessionRef):
    try:
        return margaret.give_feedback(find(r.session_id))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except LLMError as e:
        raise HTTPException(503, str(e))
