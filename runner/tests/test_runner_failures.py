import asyncio
from unittest.mock import MagicMock, patch

import pytest

from src.engines.base import BaseEngine, EngineResponse
from src.runner import execute_run


class AlwaysFails(BaseEngine):
    async def query(self, question: str) -> EngineResponse:
        raise RuntimeError("401 invalid api key")


class AlwaysWorks(BaseEngine):
    async def query(self, question: str) -> EngineResponse:
        return EngineResponse(answer_text="Notion is good.", citations=[], latency_ms=1)


def _fake_db():
    db = MagicMock()
    db.get_run.return_value = {"brand_id": 1}
    db.get_brand.return_value = {"id": 1, "name": "Notion"}
    db.get_competitors.return_value = [{"name": "Obsidian"}]
    db.get_prompts.return_value = [{"id": 1, "text": "best notes app"}]
    db.insert_response.return_value = 1
    return db


def _engines(mapping):
    return lambda name: mapping[name]()


def test_run_marked_error_when_every_call_fails():
    db = _fake_db()
    with patch("src.runner.Database", return_value=db), patch(
        "src.runner.get_engine", side_effect=_engines({"openai": AlwaysFails})
    ):
        with pytest.raises(RuntimeError, match="Every engine call failed"):
            asyncio.run(execute_run(1, ["openai"], 2))
    db.update_run_status.assert_called_with(1, "error")


def test_run_done_when_some_engines_succeed():
    db = _fake_db()
    with patch("src.runner.Database", return_value=db), patch(
        "src.runner.get_engine",
        side_effect=_engines({"openai": AlwaysWorks, "gemini": AlwaysFails}),
    ):
        asyncio.run(execute_run(1, ["openai", "gemini"], 1))
    db.update_run_status.assert_called_with(1, "done")
