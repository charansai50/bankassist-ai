"""The RAG chain: retrieve -> prompt -> stream LLM answer -> citations.

Supports two LLM providers, chosen via LLM_PROVIDER in .env:
  - "ollama"    (default) — free, runs locally, no API key needed
  - "anthropic" — paid Claude API, higher quality
"""
from __future__ import annotations

import json
from typing import AsyncIterator

import httpx

from app import config
from app.rag import prompts
from app.rag.retriever import RetrievalResult, retrieve

_anthropic_client = None  # lazily constructed, only if LLM_PROVIDER == "anthropic"


def get_anthropic_client():
    global _anthropic_client
    if _anthropic_client is None:
        from anthropic import AsyncAnthropic

        if not config.ANTHROPIC_API_KEY:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Copy backend/.env.example to "
                "backend/.env and add your key, or set LLM_PROVIDER=ollama to "
                "run for free instead."
            )
        _anthropic_client = AsyncAnthropic(api_key=config.ANTHROPIC_API_KEY)
    return _anthropic_client


async def _stream_anthropic(system: str, messages: list[dict]) -> AsyncIterator[str]:
    client = get_anthropic_client()
    async with client.messages.stream(
        model=config.ANTHROPIC_MODEL,
        max_tokens=1024,
        system=system,
        messages=messages,
    ) as stream:
        async for text in stream.text_stream:
            yield text


async def _stream_ollama(system: str, messages: list[dict]) -> AsyncIterator[str]:
    """Stream tokens from a local Ollama server (free, no API key)."""
    payload = {
        "model": config.OLLAMA_MODEL,
        "messages": [{"role": "system", "content": system}, *messages],
        "stream": True,
    }
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST", f"{config.OLLAMA_HOST}/api/chat", json=payload
            ) as resp:
                if resp.status_code != 200:
                    body = await resp.aread()
                    raise RuntimeError(f"Ollama returned {resp.status_code}: {body.decode()[:200]}")
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    chunk = json.loads(line)
                    piece = chunk.get("message", {}).get("content", "")
                    if piece:
                        yield piece
                    if chunk.get("done"):
                        break
    except httpx.ConnectError as exc:
        raise RuntimeError(
            "Could not reach Ollama at "
            f"{config.OLLAMA_HOST}. Is it installed and running? Start it with "
            "'ollama serve', or run 'ollama run "
            f"{config.OLLAMA_MODEL}' once to pull the model first."
        ) from exc


async def _stream_groq(system: str, messages: list[dict]) -> AsyncIterator[str]:
    """Stream tokens from Groq's free, OpenAI-compatible API."""
    if not config.GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Get a free key (no credit card) at "
            "https://console.groq.com/keys and add it to backend/.env."
        )
    payload = {
        "model": config.GROQ_MODEL,
        "messages": [{"role": "system", "content": system}, *messages],
        "stream": True,
    }
    headers = {"Authorization": f"Bearer {config.GROQ_API_KEY}"}
    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream(
            "POST",
            "https://api.groq.com/openai/v1/chat/completions",
            json=payload,
            headers=headers,
        ) as resp:
            if resp.status_code != 200:
                body = await resp.aread()
                raise RuntimeError(f"Groq returned {resp.status_code}: {body.decode()[:300]}")
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data: "):
                    continue
                data = line[len("data: "):]
                if data == "[DONE]":
                    break
                chunk = json.loads(data)
                piece = chunk["choices"][0]["delta"].get("content", "")
                if piece:
                    yield piece


def citations_payload(result: RetrievalResult) -> list[dict]:
    """Citations sent to the frontend alongside the answer."""
    return [
        {
            "n": i,
            "source": c.source,
            "section": c.section,
            "similarity": c.similarity,
            "excerpt": c.text[:400] + ("…" if len(c.text) > 400 else ""),
        }
        for i, c in enumerate(result.chunks, start=1)
    ]


async def answer_stream(
    question: str,
    history: list[dict] | None = None,
) -> AsyncIterator[dict]:
    """Yield events for the SSE stream.

    Event shapes:
      {"type": "token", "text": "..."}                  incremental answer text
      {"type": "done", "citations": [...], "guarded": bool}
    """
    result = retrieve(question)

    # Guardrail: refuse to generate when nothing relevant was retrieved.
    if not result.is_confident:
        yield {"type": "token", "text": prompts.GUARDRAIL_MESSAGE}
        yield {"type": "done", "citations": [], "guarded": True}
        return

    system = prompts.SYSTEM_PROMPT.format(context=prompts.build_context(result.chunks))

    # Include a short window of prior turns so follow-up questions work.
    messages: list[dict] = []
    for turn in (history or [])[-6:]:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": question})

    stream_fns = {
        "ollama": _stream_ollama,
        "groq": _stream_groq,
        "anthropic": _stream_anthropic,
    }
    stream_fn = stream_fns.get(config.LLM_PROVIDER, _stream_ollama)
    async for text in stream_fn(system, messages):
        yield {"type": "token", "text": text}

    yield {"type": "done", "citations": citations_payload(result), "guarded": False}
