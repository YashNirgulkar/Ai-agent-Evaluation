import asyncio
import json
from app.agents.base import ScriptedAgent
from app.execution.recorder import TraceRecorder
from app.evaluators.outcome import OutcomeEvaluator

async def run_poc(behavior: str):
    print(f"\n--- Running POC with behavior: {behavior} ---")

    # 1. Load Task
    with open("datasets/support/refund_eligible_001.json", "r") as f:
        task = json.load(f)

    # 2. Setup execution
    recorder = TraceRecorder(attempt_id="att_001")
    agent = ScriptedAgent(behavior=behavior)
    evaluator = OutcomeEvaluator()

    # 3. Execute Agent
    print("Executing agent...")
    result = await agent.run(
        task_input=task["agent_input"],
        tools=None,
        events=recorder,
        limits=None
    )
    print(f"Agent Response: {result.final_response}")

    # 4. Evaluate
    print("Evaluating outcome...")
    eval_result = evaluator.evaluate(task, recorder)

    print(f"Result: {eval_result.status.upper()} | Reason: {eval_result.reason_code}")
    print(f"Evidence: {eval_result.evidence}")

async def main():
    # Test the correct path
    await run_poc("correct")
    # Test the failure path
    await run_poc("wrong_amount")
    # Test the failure path (no refund)
    await run_poc("fail")

if __name__ == "__main__":
    asyncio.run(main())
