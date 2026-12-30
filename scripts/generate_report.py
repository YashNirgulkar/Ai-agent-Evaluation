"""Compare an exported experiment, or run a local benchmark if no file is supplied."""

import argparse
import asyncio
import json
from pathlib import Path
from statistics import fmean

from scripts.run_benchmark import add_options, benchmark, select_inputs


def group_runs(data):
    if not isinstance(data, dict) or not isinstance(data.get("runs"), list) or not data["runs"]:
        raise ValueError("Expected an experiment containing a non-empty runs array.")
    groups = {agent_id: {} for agent_id in data.get("agent_ids", [])}
    for run in data["runs"]:
        runs = groups.setdefault(run["agent_id"], {})
        key = (run["task_id"], run["repetition"])
        if key in runs:
            raise ValueError(f"Duplicate task and repetition for {run['agent_id']}: {key}")
        runs[key] = run
    return [runs for runs in groups.values() if runs]


def completed(run):
    return run["status"] == "completed" and isinstance(run["passed"], bool)


def describe(runs):
    name = next(iter(runs.values()))["agent_name"]
    scored = [run for run in runs.values() if completed(run)]
    errors = sum(r["status"] == "failed" for r in runs.values())
    passed = sum(r["passed"] for r in scored)
    rate = f"{passed / len(scored):.1%}" if scored else "n/a"
    timings = [r["latency_ms"] for r in scored if r.get("latency_ms") is not None]
    latency = f"{fmean(timings):.3f} ms" if timings else "n/a"
    costs = [r.get("cost_usd") for r in scored]
    cost = f"${sum(costs):.5f}" if costs and None not in costs else "n/a"
    print(f"\n{name} | {passed}/{len(scored)} scored runs passed ({rate})")
    print(f"  Mean latency {latency} | Scored cost {cost} | Execution errors {errors}"
          f" | Unscored {len(runs) - len(scored)}")
    checks = {}
    for run in scored:
        for check in run["checks"]:
            checks.setdefault(check["name"], []).append(check["passed"])
    if checks:
        print("  " + " | ".join(f"{key} {sum(values) / len(values):.1%}" for key, values in checks.items()))


def compare(baseline, candidate):
    first = next(iter(baseline.values()))["agent_name"]
    second = next(iter(candidate.values()))["agent_name"]
    pairs = [key for key, run in baseline.items()
             if completed(run) and key in candidate and completed(candidate[key])]
    print(f"\n{second} vs {first} | {len(pairs)} matched, scored runs")
    if not pairs:
        return
    improved, regressed = [], []
    for key in pairs:
        before, after = baseline[key], candidate[key]
        if before["passed"] != after["passed"]:
            changes = improved if after["passed"] else regressed
            changes.append(f"{after['task_name']} #{key[1]}")
    delta = 100 * (len(improved) - len(regressed)) / len(pairs)
    print(f"  Pass rate change {delta:+.1f} percentage points")
    print(f"  Improvements ({len(improved)}) - {', '.join(improved) or 'none'}")
    print(f"  Regressions ({len(regressed)}) - {', '.join(regressed) or 'none'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="JSON from the benchmark or experiment detail API")
    add_options(parser)
    args = parser.parse_args()
    if args.file:
        if args.agents or args.dataset != "support-v1" or args.repetitions != 1:
            parser.error("Dataset, agent and repetition options only apply to a new benchmark.")
        try:
            data = json.loads(args.file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            parser.error(f"Cannot read {args.file}: {exc}")
    else:
        dataset, agents = select_inputs(parser, args)
        data = asyncio.run(benchmark(dataset, agents, args.repetitions))

    try:
        groups = group_runs(data)
        print(f"{data['dataset_name']} | {len(groups)} agents | {len(data['runs'])} runs")
        for group in groups:
            describe(group)
        for candidate in groups[1:]:
            compare(groups[0], candidate)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(f"Invalid experiment data: {exc}")
    return int(any(run["status"] == "failed" for run in data["runs"]))


if __name__ == "__main__":
    raise SystemExit(main())
