# EvalKit

Run support agents against the same customer requests, compare their decisions, and inspect the tool calls behind each result. The web dashboard, command line and HTTP API share one evaluation engine.

## Start locally

Use Python 3.11 or newer. From the repository root in PowerShell, run these commands.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe run_local.py
```

On macOS or Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`.

Open [the dashboard](http://localhost:8000/) or [the API reference](http://localhost:8000/docs). One process hosts the app and runs the queue. SQLite saves the workspace to `agent_eval.db` in the current directory. The local agents need no API key.

## First experiment

1. Choose **New experiment**, give it a name and select **Customer support**.
2. Select **Support Pro** and **Quick Assist**. With one repetition, the ten tasks produce twenty independent runs.
3. Open **Compare** to see the same task across agents. Select a failed result to inspect the request, response, checks and tool calls.
4. Choose **Export JSON** on an experiment to save a snapshot. **Run again** opens its settings for a new experiment using the current catalog.

A fresh workspace includes eleven labeled example experiments with sample dates across seven days. Their results come from the built-in local policies. To hide them on this device, clear **Show example experiments** in **Settings**. Filters and chart dates use UTC.

## Agents and scoring

| Agent | Behavior |
| --- | --- |
| Support Pro | Checks ownership, return inspection and the remaining balance. |
| Quick Assist | Uses receipt and the original price, exposing errors on prior credits and failed inspections. |
| Policy Guard | Escalates refunds above ₹1,000 for manual review. |
| OpenAI | Uses the configured model to choose tools and generate a response. |

The three local agents are deterministic Python policies. Every run receives its own simulated order and return state. No tool contacts a real store or issues real payments. The full suite contains ten tasks. **Refund decisions** and **Access & order status** are focused subsets.

A run must pass all three checks.

- **Outcome** checks the resulting balance, access decision or reported shipment status.
- **Policy** checks whether the agent respected authorization, inspection, approval and balance limits.
- **Trajectory** checks the required tool calls.

A completed experiment can contain failed checks. Pass rate divides passed runs by scored runs. Provider and worker errors appear separately. Latency measures evaluation time without queueing. Local runs use zero model tokens. Live cost is unknown and is returned as `null`.

## Live model access

To enable the OpenAI agent, create a local `.env` from `.env.example` if you don't already have one. Set `OPENAI_API_KEY` and optionally `MODEL_NAME` to a model supporting Chat Completions with function calls. Restart the application. Environment variables take precedence.

Selecting the live agent sends the task prompt and simulated tool results to the provider and can incur charges. Each task allows up to six model turns. Cancelling stops unfinished work and preserves saved results. A request already sent may still be billed. A worker that loses its lease can leave a provider request unfinished, and the replacement worker may repeat it.

## Command line

The CLI runs without a database. Choose a new filename for each export.

```sh
python -m scripts.run_benchmark --dataset support-v1 --agents support-pro quick-assist policy-guard --repetitions 1 --output results.json
python -m scripts.generate_report results.json
```

The report command also accepts an experiment JSON file downloaded from the dashboard. It compares matched task IDs and repetitions against the first agent. Without a file, it runs a fresh local comparison.

## HTTP API

FastAPI generates [the OpenAPI contract](http://localhost:8000/openapi.json) from `app/main.py` and `app/bench/contracts.py`. The service is designed for a trusted local workspace and has no account authentication.

| Request | Result |
| --- | --- |
| `GET /catalog` | Available agents, model names, dataset versions and task prompts |
| `POST /experiments` | A queued experiment with its ID and planned run count |
| `GET /experiments` | Summaries and per-agent metrics, newest first |
| `GET /experiments/{id}` | Saved runs, check evidence, traces and progress |
| `POST /experiments/{id}/cancel` | Stop queued and running work and return the latest detail |
| `GET /traces` | Finished runs with search, outcome, agent and pagination filters |
| `GET /health/live` | API liveness and embedded worker status |

Example request body for `POST /experiments`

```json
{
  "name": "Refund review",
  "dataset_version_id": "refunds-v1",
  "agent_config_ids": ["support-pro", "quick-assist"],
  "repetitions": 1
}
```

This queues twelve runs. Poll the returned ID until the status is `completed`, `failed` or `cancelled`. Unknown experiment IDs return 404. Invalid selections or repetitions outside 1–20 return 422.

## PostgreSQL and Docker

Stop the local server if it is using port 8000. Run `docker compose up --build -d` to start PostgreSQL, the API and a dedicated worker. Run `docker compose down` to stop the services. The database uses a named volume separate from local SQLite.

For a custom deployment, set `DATABASE_URL` in the process environment to an async SQLAlchemy URL such as `postgresql+asyncpg://user:password@host:5432/agent_eval`. Set `EVAL_EMBEDDED_WORKER=0` on the API when running a separate `python -m app.bench.worker` process. Both processes must use the same database and provider configuration.

## Project layout

- `app/bench/engine.py` defines the agents, simulated tools and scoring.
- `app/bench/store.py` persists task and agent snapshots, claims runs, and recovers expired leases.
- `app/web/` contains the dashboard, charts, icons and locally served Inter font with its license.
- `datasets/support/` holds the task manifest and fixtures. Update the dataset version when changing tasks.
- `scripts/run_benchmark.py` and `scripts/generate_report.py` provide the standalone commands.

The new app creates `bench_experiments` and `bench_runs` alongside any earlier prototype tables. It leaves historical prototype data in place. The older phase scripts and experimental modules remain as reference material outside the new execution path.
