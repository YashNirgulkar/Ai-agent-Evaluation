import asyncio
import json
import os
from dotenv import load_dotenv
from app.execution.loop import run_agent_loop
from app.tools.gateway import ToolGateway
from app.providers.real import RealModelProvider
from app.execution.recorder import TraceRecorder
from app.evaluators.outcome import OutcomeEvaluator
from app.tools.schemas import ToolSchemaProvider

async def run_real_test():
    print("--- Starting Real-World Integration Test (OpenAI) ---")

    load_dotenv()

    # 1. Load Task
    with open("datasets/support/refund_eligible_001.json", "r") as f:
        task = json.load(f)

    # 2. Setup
    # Ensure API key is loaded from .env or environment
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or "your_openai" in api_key:
        print("❌ ERROR: Please set your OPENAI_API_KEY in the .env file first!")
        return

    recorder = TraceRecorder(attempt_id="att_real_001")
    gateway = ToolGateway(
        environment_id="env_1",
        customer_id=task["agent_input"]["authenticated_customer_id"]
    )
    model = RealModelProvider()
    evaluator = OutcomeEvaluator()

    # Get the official tool schemas
    schemas = ToolSchemaProvider.get_schemas()

    # Prepare messages for OpenAI (System prompt + User message)
    messages = [
        {
            "role": "system",
            "content": "You are a helpful customer support agent. You have access to tools to check orders, returns, and issue refunds. Always verify the return status before issuing a refund."
        },
        {"role": "user", "content": task["agent_input"]["user_message"]}
    ]

    # 3. Execute Loop
    print("Executing real agent loop (this may take a few seconds)...")
    try:
        result = await run_agent_loop(
            messages=messages,
            model=model,
            gateway=gateway,
            recorder=recorder,
            tools_schemas=schemas,
            max_turns=10
        )
        print(f"\nAgent Final Response: {result['final_response']}")
    except Exception as e:
        print(f"❌ Execution Error: {e}")
        return

    # 4. Evaluate
    print("\nEvaluating outcome...")
    eval_res = evaluator.evaluate(task, recorder)

    print(f"RESULT: {eval_res.status.upper()}")
    print(f"REASON: {eval_res.reason_code}")
    print(f"EVIDENCE: {eval_res.evidence}")

if __name__ == "__main__":
    asyncio.run(run_real_test())
