import asyncio
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, Text, Float, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, relationship

class Base(DeclarativeBase):
    pass

class ExecutionStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    TIMED_OUT = "timed_out"
    BUDGET_EXCEEDED = "budget_exceeded"
    INFRA_ERROR = "infrastructure_error"
    CANCELLED = "cancelled"

class EvalStatus(str, Enum):
    PENDING = "pending"
    PASS = "pass"
    FAIL = "fail"
    PARTIAL = "partial"
    NOT_APPLICABLE = "not_applicable"
    EVAL_ERROR = "evaluation_error"

class Dataset(Base):
    __tablename__ = "datasets"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class DatasetVersion(Base):
    __tablename__ = "dataset_versions"
    id = Column(String, primary_key=True)
    dataset_id = Column(String, ForeignKey("datasets.id"), nullable=False)
    version_tag = Column(String, nullable=False)
    manifest_hash = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

class TaskVersion(Base):
    __tablename__ = "task_versions"
    id = Column(String, primary_key=True)
    version_id = Column(String, ForeignKey("dataset_versions.id"), nullable=False)
    category = Column(String)
    difficulty = Column(String)
    agent_input = Column(JSON, nullable=False) # User message, customer_id
    environment_fixture = Column(JSON, nullable=False) # Initial state
    evaluator_spec = Column(JSON, nullable=False) # Expected outcomes, invariants
    created_at = Column(DateTime, default=datetime.utcnow)

class AgentConfig(Base):
    __tablename__ = "agent_configs"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    model_id = Column(String, nullable=False)
    prompt_id = Column(String)
    tools_config = Column(JSON)
    limits = Column(JSON) # max_turns, timeout
    created_at = Column(DateTime, default=datetime.utcnow)

class Experiment(Base):
    __tablename__ = "experiments"
    id = Column(String, primary_key=True)
    name = Column(String)
    dataset_version_id = Column(String, ForeignKey("dataset_versions.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Run(Base):
    __tablename__ = "runs"
    id = Column(String, primary_key=True)
    experiment_id = Column(String, ForeignKey("experiments.id"), nullable=False)
    agent_config_id = Column(String, ForeignKey("agent_configs.id"), nullable=False)
    task_version_id = Column(String, ForeignKey("task_versions.id"), nullable=False)
    repetition = Column(Integer, default=1)

    __table_args__ = (UniqueConstraint('experiment_id', 'agent_config_id', 'task_version_id', 'repetition'),)

class Attempt(Base):
    __tablename__ = "attempts"
    id = Column(String, primary_key=True)
    run_id = Column(String, ForeignKey("runs.id"), nullable=False)
    attempt_number = Column(Integer, default=1)
    status = Column(String, default=ExecutionStatus.QUEUED)
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    worker_id = Column(String, nullable=True)          # distributed lock: which worker owns this
    lease_expires_at = Column(DateTime, nullable=True) # distributed lock: lease expiry

    __table_args__ = (UniqueConstraint('run_id', 'attempt_number'),)

class TraceEvent(Base):
    __tablename__ = "trace_events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    attempt_id = Column(String, ForeignKey("attempts.id"), nullable=False)
    sequence_number = Column(Integer, nullable=False)
    event_type = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    duration_ms = Column(Float)
    payload = Column(JSON) # Request/Response data
    status = Column(String)

class Score(Base):
    __tablename__ = "scores"
    id = Column(Integer, primary_key=True, autoincrement=True)
    attempt_id = Column(String, ForeignKey("attempts.id"), nullable=False)
    evaluator_name = Column(String, nullable=False)
    evaluator_version = Column(String, nullable=False)
    dimension = Column(String, nullable=False)
    status = Column(String, default=EvalStatus.PENDING)
    score = Column(Float)
    reason_code = Column(String)
    evidence = Column(JSON)

    __table_args__ = (UniqueConstraint('attempt_id', 'evaluator_name', 'evaluator_version', 'dimension'),)
