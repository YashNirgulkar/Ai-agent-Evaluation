"""Run the same support scenarios as the web app, without a database."""

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from app.bench.engine import AGENTS, DATASETS, evaluate


def add_options(parser):
    parser.add_argument("--dataset", choices=[d["id"] for d in DATASETS], default="support-v1")
    parser.add_argument(
        "--agents", nargs="+", choices=[a["id"] for a in AGENTS],
        help="Agent IDs, starting with the baseline. Defaults to all local agents.",
    )
    parser.add_argument("--repetitions", type=int, default=1, metavar="N", help="1 to 20 per task")


def select_inputs(parser, args):
    dataset = next(d for d in DATASETS if d["id"] == args.dataset)
    catalog = {a["id"]: a for a in AGENTS}
    ids = args.agents or [a["id"] for a in AGENTS if a["kind"] == "local"]
    if len(set(ids)) != len(ids):
        parser.error("Choose each agent only once.")
    if not 1 <= args.repetitions <= 20:
        parser.error("Repetitions must be between 1 and 20.")
    agents = [catalog[key] for key in ids]
    for agent in agents:
        if not agent["available"]:
            parser.error(f"{agent['name']} is unavailable. Check the provider configuration.")
    return dataset, agents


async def benchmark(dataset, agents, repetitions, *, verbose=False):
    runs = []
    result = {
        "dataset_id": dataset["id"], "dataset_name": dataset["name"],
        "dataset_version": dataset["version"],
        "agent_ids": [a["id"] for a in agents], "agent_names": [a["name"] for a in agents],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "repetitions": repetitions, "runs": runs,
    }
    if verbose:
        print(f"{dataset['name']} ({dataset['version']}) | {len(dataset['tasks'])} tasks"
              f" x {len(agents)} agents x {repetitions} repetitions")
    for agent in agents:
        if verbose:
            print(f"\n{agent['name']} ({agent['model']})")
        for task in dataset["tasks"]:
            for repetition in range(1, repetitions + 1):
                outcome = await evaluate(task, agent)
                failed = bool(outcome.get("error"))
                runs.append({
                    "task_id": task["id"], "task_name": task["name"], "prompt": task["prompt"],
                    "agent_id": agent["id"], "agent_name": agent["name"], "repetition": repetition,
                    "status": "failed" if failed else "completed", **outcome,
                })
                if verbose:
                    flag = "ERROR" if failed else "PASS" if outcome["passed"] else "FAIL"
                    reason = outcome.get("error") or ", ".join(
                        check["name"] for check in outcome["checks"] if not check["passed"]
                    )
                    suffix = f" #{repetition}" if repetitions > 1 else ""
                    print(f"  {flag:<6} {task['name']}{suffix}" + (f" - {reason}" if reason else ""))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_options(parser)
    parser.add_argument("--output", "-o", type=Path, help="Save the full trace to a new JSON file")
    args = parser.parse_args()
    dataset, agents = select_inputs(parser, args)
    if args.output and (args.output.exists() or not args.output.parent.is_dir()):
        parser.error("Choose a new output file in an existing directory.")

    data = asyncio.run(benchmark(dataset, agents, args.repetitions, verbose=True))
    runs = data["runs"]
    passed = sum(run["passed"] is True for run in runs)
    errors = sum(run["status"] == "failed" for run in runs)
    scored = len(runs) - errors
    rate = f"{passed / scored:.1%}" if scored else "n/a"
    print(f"\n{passed}/{scored} scored runs passed ({rate}) | {errors} execution errors")
    if args.output:
        try:
            with args.output.open("x", encoding="utf-8") as output:
                json.dump(data, output, indent=2, ensure_ascii=False)
                output.write("\n")
        except OSError as exc:
            parser.error(f"Could not save the results: {exc}")
        print(f"Saved {args.output}")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
