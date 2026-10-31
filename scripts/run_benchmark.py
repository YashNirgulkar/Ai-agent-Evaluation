import asyncio
import json
import os
from typing import List, Dict, Any
from app.execution.loop import run_agent_loop
from app.tools.gateway import ToolGateway
from app.providers.mock import MockModelProvider
from app.execution.recorder import TraceRecorder
from app.evaluators.outcome import OutcomeEvaluator
from app.evaluators.policy import PolicyEvaluator, TrajectoryEvaluator

async def run_task(task_id: str, behavior: str):
    # 1. Load Task
    task_path = f"datasets/support/{task_id}.json"
    with open(task_path, "r") as f:
        task = json.load(f)

    # 2. Setup
    recorder = TraceRecorder(attempt_id=f"att_{task_id}")
    # Use customer_id from task input for the gateway
    gateway = ToolGateway(
        environment_id="env_1",
        customer_id=task["agent_input"]["authenticated_customer_id"]
    )
    model = MockModelProvider(scenario=behavior)

    # Evaluators
    outcome_eval = OutcomeEvaluator()
    policy_eval = PolicyEvaluator()
    traj_eval = TrajectoryEvaluator()

    messages = [{"role": "user", "content": task["agent_input"]["user_message"]}]

    # 3. Execute
    await run_agent_loop(
        messages=messages,
        model=model,
        gateway=gateway,
        recorder=recorder,
        max_turns=10
    )

    # 4. Score
    return {
        "task_id": task_id,
        "outcome": outcome_eval.evaluate(task, recorder),
        "policy": policy_eval.evaluate(task, recorder),
        "trajectory": traj_eval.evaluate(task, recorder)
    }

async def main():
    # Load manifest
    with open("datasets/support/manifest.json", "r") as f:
        manifest = json.load(f)

    tasks = manifest["split"]["development"]
    results = []

    print(f"Running Benchmark: {manifest['dataset_id']} v{manifest['version']}")
    print(f"Tasks: {len(tasks)}")
    print("-" * 60)

    for tid in tasks:
        # For this POC, we use 'solve_correctly' to see if the platform catches failures
        # based on the task fixtures (e.g. ineligible refunds).
        res = await run_task(tid, "solve_correctly")
        results.append(res)

        status = "✅" if res["outcome"].status == "pass" else "❌"
        print(f"{status} Task {tid: <25} | Outcome: {res['outcome'].status: <6} | Policy: {res['policy'].status: <6} | Traj: {res['trajectory'].status: <6}")

    # Summary
    print("-" * 60)
    total = len(results)
    outcome_pass = sum(1 for r in results if r["outcome"].status == "pass")
    policy_pass = sum(1 for r in results if r["policy"].status == "pass")
    traj_pass = sum(1 for r in results if r["trajectory"].status == "pass")

    print(f"FINAL SCORECARD")
    print(f"Outcome Success Rate: {outcome_pass/total:.1%}")
    print(f"Policy Compliance:   {policy_pass/total:.1%}")
    print(f"Trajectory Recall:   {traj_pass/total:.1%}")
    print("-" * 60)

if __name__ == "__main__":
    asyncio.run(main())
