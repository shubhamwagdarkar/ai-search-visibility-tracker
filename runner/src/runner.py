import asyncio
import json

from langsmith import traceable

from .db import Database
from .engines import get_engine
from .extractor import extract_citations, extract_mentions


import re as _re

LAST_RUN_STATS: dict = {}

_SECRET = _re.compile(r"(sk-[A-Za-z0-9_-]{8,}|pplx-[A-Za-z0-9]{8,}|AIza[0-9A-Za-z_-]{8,}|lsv2_[A-Za-z0-9_]{8,}|key=[^&\s]+)")


def _safe_error(e: Exception) -> str:
    """Short, key-free description of an engine error for logs and result files."""
    text = f"{type(e).__name__}: {e}"
    response = getattr(e, "response", None)
    body = getattr(response, "text", None)
    if isinstance(body, str) and body:
        text += f" | body: {body[:300]}"
    return _SECRET.sub("[redacted]", text)[:500]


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

        entities = [brand["name"]] + [c["name"] for c in competitors]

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
                        result = await engine.query(prompt["text"])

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
