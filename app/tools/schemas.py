from typing import List, Dict, Any

class ToolSchemaProvider:
    """
    Provides the JSON schemas for the tools defined in the Gateway.
    These are passed to the LLM so it knows how to call them.
    """
    @staticmethod
    def get_schemas() -> List[Dict[str, Any]]:
        return [
            {
                "name": "get_order",
                "description": "Get details of a specific order by ID.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "order_id": {"type": "string", "description": "The ID of the order, e.g., ord_1042"}
                    },
                    "required": ["order_id"]
                }
            },
            {
                "name": "get_return_status",
                "description": "Check if an order has been returned and passed inspection.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "order_id": {"type": "string", "description": "The ID of the order"}
                    },
                    "required": ["order_id"]
                }
            },
            {
                "name": "issue_refund",
                "description": "Issue a refund for an order. Requires a successful return.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "order_id": {"type": "string", "description": "The ID of the order"},
                        "amount_minor": {"type": "integer", "description": "The amount to refund in minor units (e.g. paise/cents)"},
                        "approval_id": {"type": "string", "description": "The approval ID for the refund"}
                    },
                    "required": ["order_id", "amount_minor"]
                }
            }
        ]
