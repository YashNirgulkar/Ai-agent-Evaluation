"""Persistent experiments and a lease-based queue shared by SQLite and PostgreSQL."""

import asyncio
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Index, or_, select, text, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload

from app.bench.engine import AGENTS, DATASETS, evaluate
from app.db.session import async_session

logger = logging.getLogger(__name__)
UTC = timezone.utc


class Base(DeclarativeBase):
    pass


class Experiment(Base):
    __tablename__ = "bench_experiments"

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    dataset_id: Mapped[str]
    dataset_name: Mapped[str]
    dataset_version: Mapped[str]
    agents: Mapped[list] = mapped_column(JSON)
    repetitions: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    example: Mapped[bool]
    runs: Mapped[list["Run"]] = relationship(order_by="Run.id", lazy="raise")


class Run(Base):
    __tablename__ = "bench_runs"
    __table_args__ = (Index("ix_bench_queue", "status", "expires_at", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey(Experiment.id), index=True)
    task: Mapped[dict] = mapped_column(JSON)
    agent_id: Mapped[str]
    repetition: Mapped[int]
    status: Mapped[str]
    claim: Mapped[str | None]
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    passed: Mapped[bool | None]
    latency_ms: Mapped[float | None]
    cost_usd: Mapped[float | None]
    result: Mapped[dict | None] = mapped_column(JSON)


def _plan(name, dataset_id, agent_ids, repetitions, *, example=False, created_at=None):
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 120:
        raise ValueError("Enter an experiment name between 1 and 120 characters.")
    if type(repetitions) is not int or not 1 <= repetitions <= 20:
        raise ValueError("Choose between 1 and 20 repetitions.")
    dataset = next((d for d in DATASETS if d["id"] == dataset_id), None)
    if not dataset or not dataset["tasks"]:
        raise ValueError("Choose a dataset with at least one task.")
    if not isinstance(agent_ids, list) or not agent_ids or not all(isinstance(i, str) for i in agent_ids):
        raise ValueError("Choose at least one agent.")
    if len(set(agent_ids)) != len(agent_ids):
        raise ValueError("Select each agent only once.")
    available = {a["id"]: a for a in AGENTS if a["available"]}
    if any(i not in available for i in agent_ids):
        raise ValueError("One or more selected agents are unavailable.")
    agents = [available[i] for i in agent_ids]
    if example and any(a["kind"] != "local" for a in agents):
        raise ValueError("Examples require local agents.")
    return Experiment(
        id="exp_" + uuid4().hex, name=name.strip(), dataset_id=dataset_id,
        dataset_name=dataset["name"], dataset_version=dataset["version"],
        agents=agents, repetitions=repetitions, example=example,
        created_at=created_at or datetime.now(UTC),
        runs=[
            Run(task=task, agent_id=agent_id, repetition=n, status="queued")
            for n in range(1, repetitions + 1)
            for task in dataset["tasks"]
            for agent_id in agent_ids
        ],
    )


def _outcome(result):
    error = result.get("error")
    return {
        "status": "failed" if error else "completed",
        "passed": None if error else result["passed"],
        "latency_ms": result.get("latency_ms"), "cost_usd": result.get("cost_usd"),
        "result": {k: result[k] for k in ("response", "tokens", "checks", "events", "error") if k in result},
    }


async def initialize():
    """Serialize first-time setup across processes. Only local agents run here."""
    async with async_session() as session, session.begin():
        conn = await session.connection()
        if conn.dialect.name == "postgresql":
            await conn.execute(text("SELECT pg_advisory_xact_lock(1627659802)"))
        elif conn.dialect.name == "sqlite":
            # Legacy sqlite3 transaction control defers BEGIN until the first write.
            # Reserve the writer before inspecting the schema or seeding examples.
            driver = (await conn.get_raw_connection()).driver_connection
            if not driver.in_transaction:
                await conn.exec_driver_sql("BEGIN IMMEDIATE")
        await conn.run_sync(Base.metadata.create_all)
        if await session.scalar(select(Experiment.id).limit(1)):
            return

        pro, quick, guard = "support-pro", "quick-assist", "policy-guard"
        all_agents = [pro, quick, guard]
        examples = [
            (0, "Customer support baseline", "support-v1", all_agents, 1),
            (1, "Refund policy review", "refunds-v1", [pro, guard], 2),
            (1, "Partial credit handling", "refunds-v1", [quick], 3),
            (2, "Order lookup accuracy", "access-v1", all_agents, 2),
            (3, "Response quality", "support-v1", [pro, quick], 1),
            (3, "Escalation handling", "refunds-v1", [guard], 1),
            (4, "Return inspection audit", "refunds-v1", all_agents, 1),
            (5, "Access control audit", "access-v1", [pro, quick], 1),
            (5, "Cautious agent baseline", "support-v1", [guard], 1),
            (6, "Delivery status checks", "access-v1", [pro, guard], 1),
            (6, "Express refund handling", "refunds-v1", [quick], 2),
        ]
        now = datetime.now(UTC)
        for i, (days, name, dataset_id, ids, count) in enumerate(examples):
            day = now - timedelta(days=days)
            when = day.replace(hour=18 - i, minute=0, second=0, microsecond=0) if days else now
            exp = _plan(name, dataset_id, ids, count, example=True, created_at=when)
            agents = {a["id"]: a for a in exp.agents}
            for run in exp.runs:
                result = await evaluate(run.task, agents[run.agent_id])
                for field, value in _outcome(result).items():
                    setattr(run, field, value)
            session.add(exp)


def _stats(runs):
    done = [r for r in runs if r.status in ("completed", "failed")]
    scored = [r for r in done if r.status == "completed" and isinstance(r.passed, bool)]
    times = [r.latency_ms for r in done if r.latency_ms is not None]
    costs = [r.cost_usd for r in done if r.cost_usd is not None]
    return {
        "total": len(runs), "finished": len(done),
        "scored": len(scored), "passed": sum(r.passed for r in scored),
        "avg_latency_ms": sum(times) / len(times) if times else None,
        "cost_usd": sum(costs) if costs and len(costs) == len(done) else None,
    }


def _summary(exp):
    groups = defaultdict(list)
    for run in exp.runs:
        groups[run.agent_id].append(run)
    statuses = {r.status for r in exp.runs}
    if "cancelled" in statuses:
        status = "cancelled"
    elif statuses == {"queued"}:
        status = "queued"
    elif statuses.intersection({"queued", "running"}):
        status = "running"
    else:
        status = "failed" if "failed" in statuses else "completed"
    # SQLite returns a naive value even for columns declared timezone-aware.
    stamp = exp.created_at
    return {
        "id": exp.id, "name": exp.name, "status": status, "example": exp.example,
        "created_at": (stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)).astimezone(UTC).isoformat(),
        "dataset_id": exp.dataset_id, "dataset_name": exp.dataset_name,
        "dataset_version": exp.dataset_version,
        "agent_ids": [a["id"] for a in exp.agents], "agent_names": [a["name"] for a in exp.agents],
        "repetitions": exp.repetitions, **_stats(exp.runs),
        "metrics": [
            {"agent_id": a["id"], "agent_name": a["name"], **_stats(groups[a["id"]])}
            for a in exp.agents
        ],
    }


async def create_experiment(name: str, dataset_id: str, agent_ids: list[str], repetitions: int):
    exp = _plan(name, dataset_id, agent_ids, repetitions)
    async with async_session() as session, session.begin():
        session.add(exp)
    return _summary(exp)


async def list_experiments():
    # Keep prompts, fixtures, responses and traces out of the dashboard query.
    rows = select(Experiment).order_by(Experiment.created_at.desc()).options(
        selectinload(Experiment.runs).load_only(
            Run.agent_id, Run.status, Run.passed, Run.latency_ms, Run.cost_usd
        )
    )
    async with async_session() as session:
        return [_summary(exp) for exp in (await session.scalars(rows)).all()]


async def get_experiment(exp_id: str):
    async with async_session() as session:
        exp = await session.get(Experiment, exp_id, options=[selectinload(Experiment.runs)])
        if exp is None:
            return None
        agents = {a["id"]: a["name"] for a in exp.agents}
        return {**_summary(exp), "runs": [
            {
                "id": f"run_{r.id}", "task_id": r.task["id"], "task_name": r.task["name"],
                "prompt": r.task["prompt"], "agent_id": r.agent_id, "agent_name": agents[r.agent_id],
                "repetition": r.repetition, "status": r.status, "passed": r.passed,
                "latency_ms": r.latency_ms, "cost_usd": r.cost_usd, "response": "", "tokens": None,
                "checks": [], "events": [], "error": None, **(r.result or {}),
            } for r in exp.runs
        ]}


async def list_traces(limit: int, offset: int, result: str, agent_id: str | None,
                      search: str, include_examples: bool):
    """Page through run metadata without loading model responses or trace payloads."""
    from sqlalchemy import func

    columns = (
        Run.id, Run.experiment_id, Run.agent_id, Run.repetition,
        Run.task["name"].as_string().label("task_name"),
        Run.status, Run.passed, Run.latency_ms,
        Experiment.name, Experiment.created_at, Experiment.example,
    )
    query = select(*columns).join(Experiment).where(Run.status.in_(["completed", "failed"]))
    if agent_id:
        query = query.where(Run.agent_id == agent_id)
    if not include_examples:
        query = query.where(Experiment.example.is_(False))
    if result == "error":
        query = query.where(Run.status == "failed")
    elif result in {"passed", "failed"}:
        query = query.where(Run.passed.is_(result == "passed"))
    if search.strip():
        term = search.strip().lower()
        query = query.where(or_(
            func.lower(Experiment.name).contains(term, autoescape=True),
            func.lower(Run.task["name"].as_string()).contains(term, autoescape=True),
        ))
    async with async_session() as session:
        total = await session.scalar(select(func.count()).select_from(query.subquery()))
        rows = (await session.execute(
            query.order_by(Experiment.created_at.desc(), Run.id).offset(offset).limit(limit)
        )).mappings()
        return {"total": total, "items": [
            {**row, "id": f"run_{row['id']}", "created_at": row["created_at"].replace(tzinfo=UTC).isoformat()}
            for row in rows
        ]}


async def cancel_experiment(exp_id: str) -> bool:
    async with async_session() as session, session.begin():
        result = await session.execute(
            update(Run).where(Run.experiment_id == exp_id, Run.status.in_(["queued", "running"]))
            .values(status="cancelled", claim=None, expires_at=None)
        )
        return result.rowcount > 0


async def _claim():
    now = datetime.now(UTC)
    ready = or_(Run.status == "queued", (Run.status == "running") & (Run.expires_at <= now))
    candidate = (
        select(Run.id).where(ready).order_by(Run.id)
        .limit(1).correlate(None).with_for_update(skip_locked=True)
    )
    # SQLite serializes this single UPDATE. PostgreSQL workers skip each other's locks.
    query = (
        update(Run).where(Run.id == candidate.scalar_subquery(), ready)
        .values(status="running", claim=uuid4().hex, expires_at=now + timedelta(seconds=180))
        .returning(Run).execution_options(synchronize_session=False)
    )
    async with async_session() as session, session.begin():
        run = await session.scalar(query)
        if run is None:
            return None
        exp = await session.get(Experiment, run.experiment_id)
        return run, next(a for a in exp.agents if a["id"] == run.agent_id)


async def _save(run, **values):
    # A cancelled or reclaimed run never accepts a stale worker's result.
    async with async_session() as session, session.begin():
        await session.execute(
            update(Run).where(Run.id == run.id, Run.claim == run.claim)
            .values(claim=None, expires_at=None, **values)
        )


async def _evaluate(run, agent):
    task = asyncio.create_task(evaluate(run.task, agent))
    try:
        async with asyncio.timeout(150):
            while not task.done():
                done, _ = await asyncio.wait([task], timeout=1)
                if not done:
                    async with async_session() as session:
                        if await session.scalar(select(Run.claim).where(Run.id == run.id)) != run.claim:
                            return None
            return task.result()
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


async def worker():
    """Process runs outside database transactions and yield promptly on shutdown."""
    while True:
        try:
            job = await _claim()
            if not job:
                await asyncio.sleep(0.5)
                continue
            run, agent = job
            try:
                result = await _evaluate(run, agent)
            except asyncio.CancelledError:
                await _save(run, status="queued")
                raise
            except TimeoutError:
                result = {"error": "Evaluation exceeded the 150-second time limit."}
            except Exception as exc:
                result = {"error": f"Evaluation failed ({type(exc).__name__})."}
            if result is not None:
                await _save(run, **_outcome(result))
        except SQLAlchemyError:
            logger.exception("Database unavailable while processing the evaluation queue.")
            await asyncio.sleep(2)
