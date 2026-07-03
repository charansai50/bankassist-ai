"""POST /chat — streams the assistant's answer as Server-Sent Events."""
from __future__ import annotations

import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.db.store import store
from app.rag.pipeline import answer_stream

router = APIRouter()


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=4000)


def sse(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


@router.post("/chat")
async def chat(req: ChatRequest) -> StreamingResponse:
    history = store.history(req.session_id)
    store.append(req.session_id, "user", req.message)

    async def event_source():
        answer_parts: list[str] = []
        try:
            async for event in answer_stream(req.message, history=history):
                if event["type"] == "token":
                    answer_parts.append(event["text"])
                yield sse(event)
        except Exception as exc:
            yield sse({"type": "error", "message": str(exc)})
        finally:
            if answer_parts:
                store.append(req.session_id, "assistant", "".join(answer_parts))

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/history/{session_id}")
def history(session_id: str) -> dict:
    return {"session_id": session_id, "messages": store.history(session_id)}
