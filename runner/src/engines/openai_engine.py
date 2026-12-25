import os
import time

from langsmith import traceable
from openai import AsyncOpenAI

from .base import BaseEngine, EngineResponse

DEFAULT_MODEL = "gpt-4o-search-preview"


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
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": question}],
            max_tokens=1024,
        )
        latency_ms = int((time.monotonic() - start) * 1000)

        answer_text = response.choices[0].message.content or ""
        citations: list[str] = []

        # Extract URL citations from annotations if present
        message = response.choices[0].message
        annotations = getattr(message, "annotations", None) or []
        for ann in annotations:
            ann_type = getattr(ann, "type", None)
            if ann_type == "url_citation":
                url_citation = getattr(ann, "url_citation", None)
                if url_citation:
                    url = getattr(url_citation, "url", None)
                    if url:
                        citations.append(url)

        return EngineResponse(answer_text=answer_text, citations=citations, latency_ms=latency_ms)
