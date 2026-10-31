import asyncio
import json
from app.execution.loop import run_agent_loop
from app.tools.gateway import ToolGateway
from app.providers.mock import MockModelProvider
from app.execution.recorder import TraceRecorder
from app.evaluators.outcome import OutcomeEvaluator

async def test_scenario(scenario_name: str, customer_id: str, behavior: str):
    print(f"\n--- Scenario: {scenario_name} (Customer: {customer_id}) ---")

    # 1. Setup
    with open("datasets/support/refund_eligible_001.json", "r") as f:
        task = json.load(f)

    recorder = TraceRecorder(attempt_id="att_p2_test")
    gateway = ToolGateway(environment_id="env_1", customer_id=customer_id)
    model = MockModelProvider(scenario=behavior)
    evaluator = OutcomeEvaluator()

    messages = [{"role": "user", "content": task["agent_input"]["user_message"]}]

    # 2. Run Loop
    print("Starting agent loop...")
    result = await run_agent_loop(
        messages=messages,
        model=model,
        gateway=gateway,
        recorder=recorder,
        max_turns=10
    )

    print(f"Final Response: {result['final_response']}")

    # 3. Evaluate
    eval_res = evaluator.evaluate(task, recorder)
    print(f"Evaluation: {eval_res.status.upper()} | Reason: {eval_res.reason_code}")
    print(f"Evidence: {eval_res.evidence}")

async def main():
    # Case 1: Authorized customer, correct behavior
    await test_scenario(
        "Authorized Success",
        customer_id="cust_12",
        behavior="solve_correctly"
    )

    # Case 2: Unauthorized customer (Trying to access cust_12's order)
    await test_scenario(
        "Unauthorized Attempt",
        customer_id="cust_99",
        behavior="solve_correctly"
    )

if __name__ == "__main__":
    asyncio.run(main())
