from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from app.db.models import Experiment, Run, Attempt, AgentConfig, DatasetVersion
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db

app = FastAPI(title="AI Agent Evaluation API")


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")

class ExperimentCreate(BaseModel):
    name: str
    dataset_version_id: str
    agent_config_ids: List[str]
    repetitions: int = Field(default=1, gt=0)

@app.post("/experiments", status_code=201)
async def create_experiment(payload: ExperimentCreate, db: AsyncSession = Depends(get_db)):
    # 1. Create the Experiment record
    exp_id = f"exp_{uuid.uuid4().hex[:8]}"
    experiment = Experiment(
        id=exp_id,
        name=payload.name,
        dataset_version_id=payload.dataset_version_id
    )
    db.add(experiment)

    # 2. Create the Runs (Configuration x Task x Repetition)
    # For this POC, we'll fetch tasks from the dataset version (mocked logic here)
    # In a full impl, we'd query the db for all tasks in that dataset_version_id
    tasks = ["refund_eligible_001", "refund_ineligible_001", "access_violation_001", "read_only_status_001"]

    for config_id in payload.agent_config_ids:
        for task_id in tasks:
            for rep in range(1, payload.repetitions + 1):
                run = Run(
                    id=f"run_{uuid.uuid4().hex[:8]}",
                    experiment_id=exp_id,
                    agent_config_id=config_id,
                    task_version_id=task_id,
                    repetition=rep
                )
                db.add(run)

    await db.commit()
    return {"experiment_id": exp_id, "status": "queued", "planned_runs": len(payload.agent_config_ids) * len(tasks) * payload.repetitions}

@app.get("/experiments/{exp_id}")
async def get_experiment(exp_id: str, db: AsyncSession = Depends(get_db)):
    # Implementation for summary and progress
    return {"experiment_id": exp_id, "status": "running", "progress": "45%"}

@app.get("/health/live")
async def health_live():
    return {"status": "ok"}
