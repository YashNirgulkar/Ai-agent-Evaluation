import asyncio
import time
from typing import List, Dict, Any
from app.tools.gateway import ToolGateway
from app.providers.mock import ModelProvider, ModelResponse
from app.execution.recorder import TraceRecorder

async def run_agent_loop(
    messages: List[Dict[str, str]],
    model: ModelProvider,
    gateway: ToolGateway,
    recorder: TraceRecorder,
    tools_schemas: List[Dict[str, Any]],
    max_turns: int = 10
):
    for turn in range(max_turns):
        start_time = time.time()

        # 1. Model Generation - Pass the actual tool schemas now
        response = await model.generate(messages=messages, tools=tools_schemas)

        duration = (time.time() - start_time) * 1000
        await recorder.record("model_request_finished", {
            "response": response.text,
            "tool_calls": response.tool_calls,
            "usage": response.usage
        }, status="success")

        messages.append({"role": "assistant", "content": response.text})

        # 2. Check for final response
        if not response.tool_calls:
            return {
                "final_response": response.text,
                "stop_reason": response.stop_reason
            }

        # 3. Execute Tool Calls
        for call in response.tool_calls:
            tool_name = call["name"]
            args = call["arguments"]

            try:
                result = await gateway.execute(tool_name, args)
                status = "success" if "error" not in result else "error"

                await recorder.record("tool_finished", {
                    "tool": tool_name,
                    "args": args,
                    "result": result
                }, status=status)

                messages.append({"role": "tool", "content": str(result), "tool_call_id": call["id"]})
            except Exception as e:
                await recorder.record("tool_finished", {"error": str(e)}, status="exception")
                messages.append({"role": "tool", "content": f"Error: {str(e)}", "tool_call_id": call["id"]})

    return {"final_response": "Max turns reached", "stop_reason": "max_turns"}
