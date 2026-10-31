# AI Agent Evaluation Platform

A comprehensive system for engineering students and aspiring Forward Deployed Engineers to evaluate, compare, and debug AI agents.

## Core Objectives
- **Repeatable Experiments:** Run specific agent configurations against versioned datasets.
- **State-Based Verification:** Verify success by checking environment state, not just final text.
- **Trace Inspection:** Record every model call and tool interaction for root-cause analysis.
- **Comparative Analysis:** Measure quality vs. cost/latency tradeoffs.

## Tech Stack
- **Backend:** Python, FastAPI, PostgreSQL
- **ORM/Migrations:** SQLAlchemy, Alembic
- **Validation:** Pydantic
- **Testing:** pytest, HTTPX
- **Infrastructure:** Docker, Docker Compose

## Getting Started
1. Copy `.env.example` to `.env` and fill in your keys.
2. Run `docker compose up -d`.
3. Follow the Phase-by-Phase implementation guide in the documentation.

### Run locally without Docker

Install the project dependencies, then run `python run_local.py`. The development
runner creates a local SQLite database and starts the API at
`http://localhost:8000`. Open `http://localhost:8000/docs` to explore the API.

## Project Structure
- `app/`: Core application logic (API, Worker, Agents, Tools, Evaluators).
- `datasets/`: Versioned task definitions and fixtures.
- `tests/`: Unit, integration, and evaluator tests.
- `docs/`: Architecture and methodology documentation.
