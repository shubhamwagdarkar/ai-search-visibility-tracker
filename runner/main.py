import asyncio
import json
import os

from dotenv import load_dotenv
import secrets

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

load_dotenv()

from src.db import Database
from src.runner import execute_run

from src.engines import ENGINES

RUNNER_TOKEN = os.getenv("RUNNER_TOKEN", "")
REQUIRE_TOKEN = os.getenv("REQUIRE_RUNNER_TOKEN", "false").lower() == "true"


def check_token(authorization: str = Header(default="")) -> None:
    """Require `Authorization: Bearer <RUNNER_TOKEN>` whenever RUNNER_TOKEN is set.

    Without this, anyone who can reach a deployed runner could start runs and
    spend the API credit behind its keys.
    """
    if not RUNNER_TOKEN:
        if REQUIRE_TOKEN:
            raise HTTPException(status_code=503, detail="RUNNER_TOKEN is not configured")
        return
    expected = f"Bearer {RUNNER_TOKEN}"
    if not secrets.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Unauthorized")


app = FastAPI(title="AI Visibility Runner", version="1.0.0")


class ExecutePayload(BaseModel):
    engines: list[str] = Field(min_length=1, max_length=len(ENGINES))
    samples_per_question: int = Field(default=3, ge=1, le=5)


async def _run_in_background(run_id: int, engines: list[str], samples: int) -> None:
    await execute_run(run_id, engines, samples)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/runs/{run_id}/execute", status_code=202, dependencies=[Depends(check_token)])
async def start_run(
    run_id: int,
    payload: ExecutePayload,
    background_tasks: BackgroundTasks,
) -> dict:
    """Accept a run job and process it in the background."""
    unknown = [e for e in payload.engines if e not in ENGINES]
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unknown engines: {', '.join(unknown)}")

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


@app.get("/runs/{run_id}/status", dependencies=[Depends(check_token)])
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

    uvicorn.run(
        "main:app",
        host=os.getenv("RUNNER_HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("RUNNER_RELOAD", "false").lower() == "true",
    )
