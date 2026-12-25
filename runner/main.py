import asyncio
import json
import os

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel

load_dotenv()

from src.db import Database
from src.runner import execute_run

app = FastAPI(title="AI Visibility Runner", version="1.0.0")


class ExecutePayload(BaseModel):
    engines: list[str]
    samples_per_question: int = 3


async def _run_in_background(run_id: int, engines: list[str], samples: int) -> None:
    await execute_run(run_id, engines, samples)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/runs/{run_id}/execute", status_code=202)
async def start_run(
    run_id: int,
    payload: ExecutePayload,
    background_tasks: BackgroundTasks,
) -> dict:
    """Accept a run job and process it in the background."""
    db = Database()
    try:
        run = db.get_run(run_id)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    if run["status"] in ("running", "done"):
        raise HTTPException(
            status_code=409,
            detail=f"Run {run_id} is already {run['status']}",
        )

    background_tasks.add_task(
        _run_in_background, run_id, payload.engines, payload.samples_per_question
    )
    return {"run_id": run_id, "status": "accepted"}


@app.get("/runs/{run_id}/status")
async def run_status(run_id: int) -> dict:
    """Return run status and per-engine progress."""
    db = Database()
    try:
        run = db.get_run(run_id)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    engines: list[str] = json.loads(run.get("engines", "[]"))
    samples: int = run.get("samples_per_question", 3)
    prompt_count = len(db.get_prompts(run["brand_id"]))
    total_per_engine = prompt_count * samples

    completed = db.count_completed_responses(run_id)
    progress = {
        engine: {
            "completed": completed.get(engine, 0),
            "total": total_per_engine,
        }
        for engine in engines
    }

    return {"status": run["status"], "progress": progress}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
