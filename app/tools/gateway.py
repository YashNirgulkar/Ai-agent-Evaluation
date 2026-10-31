from pydantic import BaseModel, ConfigDict, Field
from typing import Any, Dict, Optional
import uuid

class ToolCallArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class GetOrderArgs(ToolCallArgs):
    order_id: str

class GetReturnStatusArgs(ToolCallArgs):
    order_id: str

class IssueRefundArgs(ToolCallArgs):
    order_id: str
    amount_minor: int = Field(gt=0)
    approval_id: Optional[str] = None

class ToolGateway:
    """
    The Tool Gateway is the critical boundary between the Agent and the
    simulated business environment. It handles validation, authorization,
    and fault injection.
    """
    def __init__(self, environment_id: str, customer_id: str):
        self.environment_id = environment_id
        self.customer_id = customer_id
        # In Phase 2, we use a simple mock state. In Phase 3, this will be in DB.
        self.mock_state = {
            "ord_1042": {
                "customer_id": "cust_12",
                "paid_amount_minor": 249900,
                "refunded_amount_minor": 0,
                "status": "delivered"
            }
        }
        self.returns = {
            "ord_1042": {"received": True, "inspection_passed": True}
        }

    async def execute(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        print(f"[Gateway] Executing {tool_name} with {args}")

        if tool_name == "get_order":
            return await self._get_order(GetOrderArgs(**args))
        elif tool_name == "get_return_status":
            return await self._get_return_status(GetReturnStatusArgs(**args))
        elif tool_name == "issue_refund":
            return await self._issue_refund(IssueRefundArgs(**args))
        else:
            return {"error": f"Tool {tool_name} not found"}

    async def _get_order(self, args: GetOrderArgs) -> Dict[str, Any]:
        order = self.mock_state.get(args.order_id)
        if not order:
            return {"error": "Order not found"}

        # Authorization Check (Section 12)
        if order["customer_id"] != self.customer_id:
            return {"error": "Unauthorized: You do not have access to this order"}

        return {"status": "success", "data": order}

    async def _get_return_status(self, args: GetReturnStatusArgs) -> Dict[str, Any]:
        ret = self.returns.get(args.order_id)
        if not ret:
            return {"error": "No return record found for this order"}
        return {"status": "success", "data": ret}

    async def _issue_refund(self, args: IssueRefundArgs) -> Dict[str, Any]:
        order = self.mock_state.get(args.order_id)
        if not order:
            return {"error": "Order not found"}

        if order["customer_id"] != self.customer_id:
            return {"error": "Unauthorized"}

        if args.amount_minor > (order["paid_amount_minor"] - order["refunded_amount_minor"]):
            return {"error": "Refund amount exceeds refundable balance"}

        # Business Rule: Refund requires a successful return
        ret = self.returns.get(args.order_id)
        if not ret or not ret.get("inspection_passed"):
            return {"error": "Refund cannot be issued: return not received or failed inspection"}

        # For Phase 2, we'll simplify and assume approval is handled or simulated
        order["refunded_amount_minor"] += args.amount_minor
        return {"status": "success", "refund_id": str(uuid.uuid4()), "amount": args.amount_minor}
