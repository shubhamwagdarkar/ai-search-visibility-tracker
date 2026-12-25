from .base import BaseEngine, EngineResponse
from .openai_engine import OpenAIEngine
from .perplexity_engine import PerplexityEngine
from .gemini_engine import GeminiEngine

ENGINES: dict[str, type[BaseEngine]] = {
    "openai": OpenAIEngine,
    "perplexity": PerplexityEngine,
    "gemini": GeminiEngine,
}


def get_engine(name: str) -> BaseEngine | None:
    cls = ENGINES.get(name)
    if cls is None:
        return None
    try:
        return cls()
    except Exception as e:
        print(f"[engines] Could not initialize {name}: {e}")
        return None
