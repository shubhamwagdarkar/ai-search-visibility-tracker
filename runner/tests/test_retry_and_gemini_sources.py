import asyncio

import pytest

from src.engines.base import BaseEngine, EngineResponse
from src.engines.gemini_engine import source_url
from src.runner import query_with_retry


class HTTPError(Exception):
    def __init__(self, code):
        super().__init__(f"{code}")
        self.code = code


class Flaky(BaseEngine):
    def __init__(self, failures, code=429):
        self.calls, self.failures, self.code = 0, failures, code

    async def query(self, question):
        self.calls += 1
        if self.calls <= self.failures:
            raise HTTPError(self.code)
        return EngineResponse(answer_text="ok", citations=[], latency_ms=1)


async def _no_sleep(_):
    return None


def test_retries_rate_limits_then_succeeds():
    engine = Flaky(failures=2)
    result = asyncio.run(query_with_retry(engine, "q", sleep=_no_sleep))
    assert result.answer_text == "ok" and engine.calls == 3


def test_does_not_retry_auth_errors():
    engine = Flaky(failures=1, code=401)
    with pytest.raises(HTTPError):
        asyncio.run(query_with_retry(engine, "q", sleep=_no_sleep))
    assert engine.calls == 1


def test_gives_up_after_max_attempts():
    engine = Flaky(failures=99)
    with pytest.raises(HTTPError):
        asyncio.run(query_with_retry(engine, "q", sleep=_no_sleep))
    assert engine.calls == 5


def test_gemini_redirect_uses_title_domain():
    redirect = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AbC123"
    assert source_url(redirect, "zapier.com") == "https://zapier.com/"
    assert source_url(redirect, "Some Article Title") == redirect
    assert source_url("https://www.pcmag.com/x", "pcmag.com") == "https://www.pcmag.com/x"
    assert source_url(None, "x.com") is None
