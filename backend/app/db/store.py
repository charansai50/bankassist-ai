"""Chat history persistence.

Uses MongoDB when MONGODB_URI is set; otherwise falls back to a simple
in-memory store so the app runs locally with zero setup.
"""
from __future__ import annotations

import time
from collections import defaultdict

from app import config


class InMemoryStore:
    def __init__(self) -> None:
        self._sessions: dict[str, list[dict]] = defaultdict(list)

    def append(self, session_id: str, role: str, content: str) -> None:
        self._sessions[session_id].append(
            {"role": role, "content": content, "ts": time.time()}
        )

    def history(self, session_id: str) -> list[dict]:
        return list(self._sessions.get(session_id, []))


class MongoStore:
    def __init__(self, uri: str) -> None:
        from pymongo import MongoClient

        self._col = MongoClient(uri)["bankassist"]["messages"]
        self._col.create_index([("session_id", 1), ("ts", 1)])

    def append(self, session_id: str, role: str, content: str) -> None:
        self._col.insert_one(
            {"session_id": session_id, "role": role, "content": content, "ts": time.time()}
        )

    def history(self, session_id: str) -> list[dict]:
        cursor = self._col.find({"session_id": session_id}, {"_id": 0}).sort("ts", 1)
        return list(cursor)


def make_store():
    if config.MONGODB_URI:
        try:
            store = MongoStore(config.MONGODB_URI)
            print("Chat store: MongoDB")
            return store
        except Exception as exc:  # pragma: no cover
            print(f"MongoDB unavailable ({exc}); falling back to in-memory store.")
    else:
        print("Chat store: in-memory (set MONGODB_URI to persist history)")
    return InMemoryStore()


store = make_store()
