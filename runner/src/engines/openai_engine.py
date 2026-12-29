import os
import time

from langsmith import traceable
from openai import AsyncOpenAI

from .base import BaseEngine, EngineResponse

# gpt-4o-search-preview was shut down on 2026-07-23. Web search now runs through the
# Responses API with the built-in `web_search` tool on a current model.
DEFAULT_MODEL = "gpt-5.4-mini"


def extract_citations(response) -> list[str]:
    """Collect url_citation annotations from a Responses API result, in order, without duplicates."""
    urls: list[str] = []
    for item in getattr(response, "output", None) or []:
        if getattr(item, "type", None) != "message":
            continue
        for part in getattr(item, "content", None) or []:
            for ann in getattr(part, "annotations", None) or []:
                if getattr(ann, "type", None) == "url_citation":
                    url = getattr(ann, "url", None)
                    if url and url not in urls:
                        urls.append(url)
    return urls


class OpenAIEngine(BaseEngine):
    def __init__(self) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise EnvironmentError("OPENAI_API_KEY not set")
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = os.getenv("OPENAI_MODEL", DEFAULT_MODEL)

    @traceable(name="openai_query", run_type="llm")
    async def query(self, question: str) -> EngineResponse:
        start = time.monotonic()
        response = await self._client.responses.create(
            model=self._model,
            input=question,
            tools=[{"type": "web_search"}],
            max_output_tokens=1024,
        )
        latency_ms = int((time.monotonic() - start) * 1000)
        return EngineResponse(
            answer_text=response.output_text or "",
            citations=extract_citations(response),
            latency_ms=latency_ms,
        )
