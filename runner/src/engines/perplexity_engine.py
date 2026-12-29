import os
import time

import httpx
from langsmith import traceable

from .base import BaseEngine, EngineResponse

# Perplexity retired Sonar chat completions on 2026-09-27. Its replacement is the Agent API.
# "effort": "fast" is the documented equivalent of the old `sonar` model and enables web search.
PERPLEXITY_API_URL = "https://api.perplexity.ai/v1/agent"
DEFAULT_EFFORT = "fast"


def _result_url(result: dict) -> str | None:
    for key in ("url", "link", "source_url", "source"):
        value = result.get(key)
        if isinstance(value, str) and value.startswith("http"):
            return value
    return None


def parse_agent_response(data: dict) -> tuple[str, list[str]]:
    """Pull the answer text and cited URLs out of an Agent API response."""
    answer = data.get("output_text") or ""
    urls: list[str] = []
    for item in data.get("output", []) or []:
        if not isinstance(item, dict):
            continue
        if not answer and item.get("type") == "message":
            for part in item.get("content", []) or []:
                if isinstance(part, dict) and part.get("text"):
                    answer += part["text"]
        if item.get("type") == "search_results":
            for result in item.get("results", []) or []:
                if isinstance(result, dict):
                    url = _result_url(result)
                    if url and url not in urls:
                        urls.append(url)
    return answer, urls


class PerplexityEngine(BaseEngine):
    def __init__(self) -> None:
        api_key = os.getenv("PERPLEXITY_API_KEY")
        if not api_key:
            raise EnvironmentError("PERPLEXITY_API_KEY not set")
        self._api_key = api_key
        self._effort = os.getenv("PERPLEXITY_EFFORT", DEFAULT_EFFORT)

    @traceable(name="perplexity_query", run_type="llm")
    async def query(self, question: str) -> EngineResponse:
        start = time.monotonic()
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                PERPLEXITY_API_URL,
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "effort": self._effort,
                    "input": question,
                    "tools": [{"type": "web_search"}],
                },
            )
            resp.raise_for_status()

        latency_ms = int((time.monotonic() - start) * 1000)
        answer_text, citations = parse_agent_response(resp.json())
        return EngineResponse(answer_text=answer_text, citations=citations, latency_ms=latency_ms)
