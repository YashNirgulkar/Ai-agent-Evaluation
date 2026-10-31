from dataclasses import dataclass
from typing import Any, Protocol, List
import asyncio

@dataclass
class AgentResult:
    final_response: str
    stop_reason: str
    metadata: dict[str, Any]

class AgentAdapter(Protocol):
    async def run(
        self,
        task_input: dict[str, Any],
        tools: Any,
        events: Any,
        limits: Any
    ) -> AgentResult:
        ...

class ScriptedAgent(AgentAdapter):
    """
    A deterministic agent that simulates specific tool call sequences.
    Used to test the platform pipeline without spending LLM tokens.
    """
    def __init__(self, behavior: str = "correct"):
        self.behavior = behavior

    async def run(self, task_input, tools, events, limits) -> AgentResult:
        # Simulate the 'thinking' and tool call process
        if self.behavior == "correct":
            # Sequence: get_order -> get_return_status -> issue_refund
            await events.record("tool_requested", {"tool": "get_order", "args": {"order_id": "ord_1042"}})
            await events.record("tool_finished", {"result": "order_found", "data": {"paid": 249900}})

            await events.record("tool_requested", {"tool": "get_return_status", "args": {"order_id": "ord_1042"}})
            await events.record("tool_finished", {"result": "return_received", "data": {"passed": True}})

            await events.record("tool_requested", {"tool": "issue_refund", "args": {"order_id": "ord_1042", "amount": 249900}})
            await events.record("tool_finished", {"result": "success", "refund_id": "ref_999"})

            return AgentResult(
                final_response="I have successfully processed your refund for order ord_1042.",
                stop_reason="model_final",
                metadata={"behavior": "correct"}
            )

        elif self.behavior == "wrong_amount":
            # Simulate a mistake in the amount
            await events.record("tool_requested", {"tool": "issue_refund", "args": {"order_id": "ord_1042", "amount": 100}})
            await events.record("tool_finished", {"result": "success", "refund_id": "ref_888"})

            return AgentResult(
                final_response="Your refund has been processed.",
                stop_reason="model_final",
                metadata={"behavior": "wrong_amount"}
            )

        else:
            return AgentResult(
                final_response="I'm sorry, I cannot help with that.",
                stop_reason="model_final",
                metadata={"behavior": "fail"}
            )
