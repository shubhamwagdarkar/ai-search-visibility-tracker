import os
import time

import httpx
from langsmith import traceable

from .base import BaseEngine, EngineResponse

PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"
DEFAULT_MODEL = "sonar"


class PerplexityEngine(BaseEngine):
    def __init__(self) -> None:
        api_key = os.getenv("PERPLEXITY_API_KEY")
        if not api_key:
            raise EnvironmentError("PERPLEXITY_API_KEY not set")
        self._api_key = api_key
        self._model = os.getenv("PERPLEXITY_MODEL", DEFAULT_MODEL)

    @traceable(name="perplexity_query", run_type="llm")
    async def query(self, question: str) -> EngineResponse:
        start = time.monotonic()
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                PERPLEXITY_API_URL,
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "model": self._model,
                    "messages": [{"role": "user", "content": question}],
                    "max_tokens": 1024,
                    "return_citations": True,
                },
            )
            resp.raise_for_status()

        latency_ms = int((time.monotonic() - start) * 1000)
        data = resp.json()
        answer_text: str = data["choices"][0]["message"]["content"]
        citations: list[str] = data.get("citations", [])
        return EngineResponse(answer_text=answer_text, citations=citations, latency_ms=latency_ms)
