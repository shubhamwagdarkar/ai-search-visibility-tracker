import asyncio
import json

from langsmith import traceable

from .db import Database
from .engines import get_engine
from .extractor import extract_citations, extract_mentions


@traceable(name="execute_visibility_run")
async def execute_run(
    run_id: int,
    engines: list[str],
    samples_per_question: int,
    db_url: str | None = None,
) -> None:
    """
    Orchestrate a full visibility run:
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

                    except Exception as e:
                        print(
                            f"[runner] prompt={prompt['id']} engine={engine_name} "
                            f"sample={sample_no} error: {e}"
                        )

        db.update_run_status(run_id, "done")

    except Exception as e:
        db.update_run_status(run_id, "error")
        print(f"[runner] Run {run_id} failed: {e}")
        raise
