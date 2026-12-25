from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class EngineResponse:
    answer_text: str
    citations: list[str] = field(default_factory=list)
    latency_ms: int = 0


class BaseEngine(ABC):
    @abstractmethod
    async def query(self, question: str) -> EngineResponse:
        """Query the AI engine and return a structured response."""
