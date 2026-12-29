import asyncio
import json

from langsmith import traceable

from .db import Database
from .engines import get_engine
from .extractor import extract_citations, extract_mentions


import re as _re

LAST_RUN_STATS: dict = {}


def parse_aliases(raw) -> list[str]:
    """Aliases are stored as a JSON array of strings (or NULL)."""
    if not raw:
        return []
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return []
    return [str(a) for a in value if str(a).strip()] if isinstance(value, list) else []

_SECRET = _re.compile(r"(sk-[A-Za-z0-9_-]{8,}|pplx-[A-Za-z0-9]{8,}|AIza[0-9A-Za-z_-]{8,}|lsv2_[A-Za-z0-9_]{8,}|key=[^&\s]+)")


def _safe_error(e: Exception) -> str:
    """Short, key-free description of an engine error for logs and result files."""
    text = f"{type(e).__name__}: {e}"
    response = getattr(e, "response", None)
    body = getattr(response, "text", None)
    if isinstance(body, str) and body:
        text += f" | body: {body[:300]}"
    return _SECRET.sub("[redacted]", text)[:500]


RETRYABLE_STATUS = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = int(__import__("os").getenv("ENGINE_MAX_ATTEMPTS", "5"))
BASE_DELAY_S = float(__import__("os").getenv("ENGINE_RETRY_BASE_SECONDS", "2"))


def _status_code(e: Exception) -> int | None:
    """Best-effort HTTP status from OpenAI, httpx and google-genai errors."""
    for attr in ("status_code", "code"):
        value = getattr(e, attr, None)
        if isinstance(value, int):
            return value
    response = getattr(e, "response", None)
    value = getattr(response, "status_code", None)
    return value if isinstance(value, int) else None


async def query_with_retry(engine, question: str, sleep=asyncio.sleep):
    """Call engine.query, backing off on rate limits and transient server errors (2s, 4s, 8s, 16s)."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return await engine.query(question)
        except Exception as e:
            if _status_code(e) not in RETRYABLE_STATUS or attempt == MAX_ATTEMPTS:
                raise
            await sleep(BASE_DELAY_S * 2 ** (attempt - 1))


@traceable(name="execute_visibility_run")
async def execute_run(
    run_id: int,
    engines: list[str],
    samples_per_question: int,
    db_url: str | None = None,
) -> dict:
    """
    Orchestrate a full visibility run and return per-engine stats
    ({engine: {"ok": n, "failed": n, "first_error": str | None}}):
    1. Query each engine for each prompt × N samples
    2. Extract mentions and citations from every answer
    3. Write everything to the database
    """
    db = Database(db_url)
    db.update_run_status(run_id, "running")

    try:
        run = db.get_run(run_id)
        brand = db.get_brand(run["brand_id"])
        competitors = db.get_competitors(brand["id"])
        prompts = db.get_prompts(brand["id"])

        entities = [(brand["name"], parse_aliases(brand.get("aliases")))] + [
            (c["name"], parse_aliases(c.get("aliases"))) for c in competitors
        ]

        engine_instances = {
            name: instance
            for name in engines
            if (instance := get_engine(name)) is not None
        }

        if not engine_instances:
            raise RuntimeError("No engines could be initialized. Check API keys.")

        ok = {name: 0 for name in engine_instances}
        first_error: dict[str, str | None] = {name: None for name in engine_instances}
        failed = {name: 0 for name in engine_instances}

        for prompt in prompts:
            for engine_name, engine in engine_instances.items():
                for sample_no in range(1, samples_per_question + 1):
                    try:
                        result = await query_with_retry(engine, prompt["text"])

                        response_id = db.insert_response(
                            run_id=run_id,
                            prompt_id=prompt["id"],
                            engine=engine_name,
                            sample_no=sample_no,
                            answer_text=result.answer_text,
                            latency_ms=result.latency_ms,
                        )

                        for mention in extract_mentions(result.answer_text, entities):
                            db.insert_mention(response_id=response_id, mention=mention)

                        for citation in extract_citations(result.citations):
                            db.insert_citation(response_id=response_id, citation=citation)

                        ok[engine_name] += 1

                    except Exception as e:
                        failed[engine_name] += 1
                        if first_error[engine_name] is None:
                            first_error[engine_name] = _safe_error(e)
                        print(
                            f"[runner] prompt={prompt['id']} engine={engine_name} "
                            f"sample={sample_no} error: {e}"
                        )

        stats = {
            name: {"ok": ok[name], "failed": failed[name], "first_error": first_error[name]}
            for name in engine_instances
        }
        LAST_RUN_STATS.clear()
        LAST_RUN_STATS.update(stats)
        for name in engine_instances:
            print(f"[runner] run={run_id} engine={name} ok={ok[name]} failed={failed[name]}")
            if first_error[name]:
                print(f"[runner] run={run_id} engine={name} first error: {first_error[name]}")

        if sum(ok.values()) == 0:
            raise RuntimeError("Every engine call failed. Check API keys, credit and model names.")

        dead = [name for name in engine_instances if ok[name] == 0]
        if dead:
            print(f"[runner] WARNING run={run_id}: no successful answers from {', '.join(dead)}")

        db.update_run_status(run_id, "done")
        return stats

    except Exception as e:
        db.update_run_status(run_id, "error")
        print(f"[runner] Run {run_id} failed: {e}")
        raise
