import os
import time

import google.generativeai as genai
from langsmith import traceable

from .base import BaseEngine, EngineResponse

DEFAULT_MODEL = "gemini-2.0-flash"


class GeminiEngine(BaseEngine):
    def __init__(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise EnvironmentError("GEMINI_API_KEY not set")
        genai.configure(api_key=api_key)
        model_name = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
        self._model = genai.GenerativeModel(
            model_name=model_name,
            tools=[{"google_search_retrieval": {}}],
        )

    @traceable(name="gemini_query", run_type="llm")
    async def query(self, question: str) -> EngineResponse:
        start = time.monotonic()
        response = await self._model.generate_content_async(question)
        latency_ms = int((time.monotonic() - start) * 1000)

        answer_text = response.text
        citations: list[str] = []

        candidate = response.candidates[0] if response.candidates else None
        if candidate:
            grounding = getattr(candidate, "grounding_metadata", None)
            if grounding:
                for chunk in getattr(grounding, "grounding_chunks", []):
                    web = getattr(chunk, "web", None)
                    if web:
                        uri = getattr(web, "uri", None)
                        if uri:
                            citations.append(uri)

        return EngineResponse(answer_text=answer_text, citations=citations, latency_ms=latency_ms)
