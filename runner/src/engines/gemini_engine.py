import os
import re
import time

from google import genai
from google.genai import types
from langsmith import traceable

from .base import BaseEngine, EngineResponse

# Grounding with Google Search needs the google-genai SDK and the `google_search` tool.
# The older google-generativeai SDK and `google_search_retrieval` are rejected by Gemini 2.0+.
DEFAULT_MODEL = "gemini-3.5-flash"


_REDIRECT_HOST = "vertexaisearch.cloud.google.com"
_DOMAIN = re.compile(r"^(?:[a-z0-9-]+\.)+[a-z]{2,}$", re.IGNORECASE)


def source_url(uri: str | None, title: str | None) -> str | None:
    """Gemini grounding returns Google redirect links; the source site is in the chunk title."""
    if not uri:
        return None
    if _REDIRECT_HOST in uri and title and _DOMAIN.match(title.strip()):
        return f"https://{title.strip().lower()}/"
    return uri


class GeminiEngine(BaseEngine):
    def __init__(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise EnvironmentError("GEMINI_API_KEY not set")
        self._client = genai.Client(api_key=api_key)
        self._model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
        self._config = types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
        )

    @traceable(name="gemini_query", run_type="llm")
    async def query(self, question: str) -> EngineResponse:
        start = time.monotonic()
        response = await self._client.aio.models.generate_content(
            model=self._model,
            contents=question,
            config=self._config,
        )
        latency_ms = int((time.monotonic() - start) * 1000)

        answer_text = response.text or ""
        citations: list[str] = []

        candidate = response.candidates[0] if response.candidates else None
        grounding = getattr(candidate, "grounding_metadata", None) if candidate else None
        for chunk in (getattr(grounding, "grounding_chunks", None) or []):
            web = getattr(chunk, "web", None)
            url = source_url(getattr(web, "uri", None), getattr(web, "title", None)) if web else None
            if url and url not in citations:
                citations.append(url)

        return EngineResponse(answer_text=answer_text, citations=citations, latency_ms=latency_ms)
