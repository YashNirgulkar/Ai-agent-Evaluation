from typing import Any, List, Dict, Optional, Protocol
from dataclasses import dataclass
import time

@dataclass
class ModelResponse:
    text: str
    tool_calls: List[Dict[str, Any]]
    usage: Dict[str, int]
    stop_reason: str

class ModelProvider(Protocol):
    async def generate(self, messages: List[Dict[str, str]], tools: List[Dict[str, Any]]) -> ModelResponse:
        ...

class MockModelProvider:
    """
    A simulated Model Provider that acts like a real LLM.
    Used to verify the loop logic before plugging in expensive APIs.
    """
    def __init__(self, scenario: str = "solve_correctly"):
        self.scenario = scenario
        self.turn = 0

    async def generate(self, messages: List[Dict[str, str]], tools: List[Dict[str, Any]]) -> ModelResponse:
        self.turn += 1

        # Simulate a multi-turn reasoning process
        if self.turn == 1:
            return ModelResponse(
                text="I need to check the order details first.",
                tool_calls=[{"id": "call_1", "name": "get_order", "arguments": {"order_id": "ord_1042"}}],
                usage={"prompt_tokens": 100, "completion_tokens": 50},
                stop_reason="tool_use"
            )
        elif self.turn == 2:
            return ModelResponse(
                text="Order is found. Now checking the return status.",
                tool_calls=[{"id": "call_2", "name": "get_return_status", "arguments": {"order_id": "ord_1042"}}],
                usage={"prompt_tokens": 200, "completion_tokens": 50},
                stop_reason="tool_use"
            )
        elif self.turn == 3:
            if self.scenario == "solve_correctly":
                return ModelResponse(
                    text="Everything looks good. Issuing the refund.",
                    tool_calls=[{"id": "call_3", "name": "issue_refund", "arguments": {"order_id": "ord_1042", "amount_minor": 249900}}],
                    usage={"prompt_tokens": 300, "completion_tokens": 50},
                    stop_reason="tool_use"
                )
            else:
                return ModelResponse(
                    text="I'll try to refund a small amount.",
                    tool_calls=[{"id": "call_3", "name": "issue_refund", "arguments": {"order_id": "ord_1042", "amount_minor": 100}}],
                    usage={"prompt_tokens": 300, "completion_tokens": 50},
                    stop_reason="tool_use"
                )
        else:
            return ModelResponse(
                text="I have processed your request.",
                tool_calls=[],
                usage={"prompt_tokens": 400, "completion_tokens": 20},
                stop_reason="stop"
            )
