"""EvalKit web application and experiment API."""

import asyncio
import os
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.bench import store
from app.bench.contracts import Catalog, Created, Detail, ExperimentCreate, Summary
from app.bench.engine import AGENTS, DATASETS
from app.db.session import engine

WEB = Path(__file__).resolve().parent / "web"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await store.initialize()
    embedded = os.getenv("EVAL_EMBEDDED_WORKER", "1") != "0"
    task = asyncio.create_task(store.worker()) if embedded else None
    app.state.worker = task
    try:
        yield
    finally:
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await engine.dispose()


app = FastAPI(
    title="EvalKit · AI Agent Evaluation", version="1.0.0", lifespan=lifespan,
    description="Use the catalog IDs to queue experiments. Poll the experiment for scores and traces.",
)
app.mount("/assets", StaticFiles(directory=WEB), name="assets")


@app.get("/", include_in_schema=False)
async def dashboard():
    return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/health/live", tags=["System"])
async def health_live():
    task = app.state.worker
    if task and task.done():
        raise HTTPException(503, "The evaluation worker stopped.")
    return {"status": "ok"}


@app.get("/catalog", response_model=Catalog, tags=["Library"])
async def catalog():
    """List available models and versioned test cases without credentials or internal fixtures."""
    return {"datasets": DATASETS, "agents": AGENTS}


@app.get("/experiments", response_model=list[Summary], tags=["Experiments"])
async def experiments():
    """Show newest first. Only scored runs count towards the pass rate."""
    return await store.list_experiments()


@app.get("/traces", tags=["Experiments"])
async def traces(
    limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
    result: Literal["all", "passed", "failed", "error"] = "all",
    agent_id: str | None = None, search: str = Query("", max_length=120),
    include_examples: bool = True,
):
    """Find finished runs by agent, outcome, experiment or task name."""
    return await store.list_traces(limit, offset, result, agent_id, search, include_examples)


@app.post("/experiments", status_code=201, response_model=Created, tags=["Experiments"])
async def create_experiment(payload: ExperimentCreate):
    """Queue one run per task, agent and repetition. Live agents can incur provider charges."""
    try:
        exp = await store.create_experiment(
            payload.name, payload.dataset_version_id, payload.agent_config_ids, payload.repetitions,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return {**exp, "experiment_id": exp["id"], "planned_runs": exp["total"]}


@app.get("/experiments/{exp_id}", response_model=Detail, tags=["Experiments"])
async def get_experiment(exp_id: str):
    """Return execution progress, individual checks, responses and ordered model/tool events."""
    exp = await store.get_experiment(exp_id)
    if exp is None:
        raise HTTPException(404, "Experiment not found.")
    return {**exp, "experiment_id": exp_id, "progress": f"{exp['finished'] / exp['total']:.0%}"}


@app.post("/experiments/{exp_id}/cancel", response_model=Detail, tags=["Experiments"])
async def cancel_experiment(exp_id: str):
    """Stop unfinished work and keep earlier results. A finished experiment is unchanged."""
    await store.cancel_experiment(exp_id)
    return await get_experiment(exp_id)
