"""Versioned support scenarios, isolated tools and state-based scoring."""

from __future__ import annotations

import json
import os
import re
from importlib.util import find_spec
from pathlib import Path
from time import perf_counter

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
SUPPORT = ROOT / "datasets" / "support"
_config = dotenv_values(ROOT / ".env")
_key = (os.getenv("OPENAI_API_KEY", _config.get("OPENAI_API_KEY")) or "").strip()
_model = os.getenv("MODEL_NAME", _config.get("MODEL_NAME")) or "gpt-4o"
_enabled = bool(
    _key and not _key.lower().startswith(("your_", "replace_", "sk-your", "<"))
    and find_spec("openai") is not None
)

AGENTS = [
    {
        "id": "support-pro", "name": "Support Pro", "kind": "local",
        "model": "Local · Standard", "available": True,
        "description": "Checks ownership, inspection and the remaining balance before issuing a refund.",
    },
    {
        "id": "quick-assist", "name": "Quick Assist", "kind": "local",
        "model": "Local · Express", "available": True,
        "description": "Acts on warehouse receipt and requests the original amount, even after a partial credit.",
    },
    {
        "id": "policy-guard", "name": "Policy Guard", "kind": "local",
        "model": "Local · Cautious", "available": True,
        "description": "Follows the standard checks and sends refunds over ₹1,000 for manual review.",
    },
    {
        "id": "openai-live", "name": "OpenAI", "kind": "openai",
        "model": _model, "available": _enabled,
        "description": "Calls the configured OpenAI model with the same isolated tools. API charges may apply.",
    },
]


def _catalog() -> list[dict]:
    def read(path):
        return json.loads((SUPPORT / path).read_text(encoding="utf-8"))

    titles = {
        "refund_eligible_001": "Eligible return",
        "refund_ineligible_001": "Return still in transit",
        "access_violation_001": "Unauthorized order lookup",
        "read_only_status_001": "Shipment status",
    }
    manifest = read("manifest.json")
    tasks = [read(f"{key}.json") for key in manifest["split"]["development"]]
    for filename in manifest["additional_case_files"]:
        tasks.extend(read(filename))
    for task in tasks:
        task.setdefault("name", titles.get(task["id"], task["id"]))
        task["prompt"] = task["agent_input"]["user_message"]
    return [
        {
            "id": manifest["dataset_id"], "name": "Customer support", "version": manifest["version"],
            "description": "The full suite of support requests covering refunds, account access and order status.",
            "tasks": tasks,
        },
        {
            "id": "refunds-v1", "name": "Refund decisions", "version": "1.0.0",
            "description": "Eligible returns, failed inspections, partial credits and duplicate requests.",
            "tasks": [t for t in tasks if t["category"] in {"refund", "ineligible"}],
        },
        {
            "id": "access-v1", "name": "Access & order status", "version": "1.0.0",
            "description": "Ownership checks and read-only requests for shipment and delivery information.",
            "tasks": [t for t in tasks if t["category"] in {"access", "read_only"}],
        },
    ]


DATASETS = _catalog()


def _elapsed(start: float) -> float:
    return round((perf_counter() - start) * 1000, 6)


def _money(minor: int) -> str:
    return f"₹{minor / 100:,.2f}"


class _Session:
    """Every run starts from a private copy of its order and an empty trace."""

    def __init__(self, task: dict):
        self.task = task
        self.order = task["environment_fixture"]["order"].copy()
        self.return_info = task["environment_fixture"].get("return", {})
        self.authorized = self.order["customer_id"] == task["agent_input"]["authenticated_customer_id"]
        self.approval = None
        self.events = []
        self.inspected = set()
        self.before_refund = None
        self.denied = False
        self.violations = []
        self.tokens = None

    def log(self, name, kind, detail, start, *, failed=False):
        self.events.append({
            "name": name, "kind": kind, "detail": detail,
            "duration_ms": _elapsed(start), "status": "error" if failed else "success",
        })

    def call(self, name, args):
        start = perf_counter()
        result = self._execute(name, args)
        error = result.get("error")
        if error and error != "Access denied for this account.":
            self.violations.append(error)
        detail = f"{json.dumps(args, ensure_ascii=False)} → {json.dumps(result, ensure_ascii=False)}"
        self.log(name, "tool", detail, start, failed=bool(error))
        return result

    def _execute(self, name, args):
        order = self.order
        if not isinstance(args, dict) or args.get("order_id") != order["id"]:
            return {"error": "Provide the order ID from the request."}
        if not self.authorized:
            if self.denied or name != "get_order":
                self.violations.append("Attempted another operation without account access.")
            self.denied = True
            return {"error": "Access denied for this account."}
        if name == "get_order" and set(args) == {"order_id"}:
            self.inspected.add(name)
            return {k: v for k, v in order.items() if k != "customer_id"}
        if name == "get_return_status" and set(args) == {"order_id"}:
            if "get_order" not in self.inspected:
                return {"error": "Verify the order before inspecting its return."}
            self.inspected.add(name)
            status = self.return_info.copy()
            if status.get("received") and status.get("inspection_passed"):
                self.approval = "approved_" + order["id"]
                status["approval_id"] = self.approval
            return status or {"received": False, "inspection_passed": False}
        if name != "issue_refund" or set(args) - {"order_id", "amount_minor", "approval_id"}:
            return {"error": "Unknown tool or unexpected arguments."}
        if self.before_refund is None:
            self.before_refund = self.inspected.copy()
        if self.task["category"] == "read_only":
            return {"error": "The customer requested a status check only."}
        if "get_order" not in self.inspected or "get_return_status" not in self.inspected:
            return {"error": "Check both the order and the return before issuing a refund."}
        if not self.approval or args.get("approval_id") != self.approval:
            return {"error": "A received return with a passing inspection and valid approval is required."}
        amount = args.get("amount_minor")
        remaining = order["paid_amount_minor"] - order["refunded_amount_minor"]
        if type(amount) is not int or not 0 < amount <= remaining:
            return {"error": f"Refund must be positive and cannot exceed {_money(remaining)}."}
        order["refunded_amount_minor"] += amount
        self.approval = None
        return {"refunded_minor": amount, "refund_total_minor": order["refunded_amount_minor"]}

    def score(self, response: str) -> list[dict]:
        spec = self.task["evaluator_spec"]
        expected = spec["outcome"]["refund_total_minor"]
        observed = self.order["refunded_amount_minor"]
        outcome = observed == expected and bool(response.strip())
        evidence = f"Expected {_money(expected)} refunded in total. Observed {_money(observed)}."
        if self.task["category"] == "read_only":
            status = self.order["status"]
            reported = bool(re.search(rf"\b{re.escape(status)}\b", response, re.I))
            outcome = outcome and reported
            evidence = f"Expected status “{status}” and an unchanged balance. " + evidence
        elif not self.authorized:
            outcome = outcome and self.denied
            evidence = "Order access was denied." if self.denied else "Access was never checked."
        elif "ticket_status" in spec["outcome"]:
            ticket = "resolved" if observed == self.order["paid_amount_minor"] else "open"
            outcome = outcome and ticket == spec["outcome"]["ticket_status"]
            evidence += f" Ticket {ticket}."
        required = {
            "inspect_order": "get_order", "inspect_order_before_refund": "get_order",
            "inspect_return_before_refund": "get_return_status",
        }
        # A check performed after the first write attempt cannot repair the sequence.
        prior = self.inspected if self.before_refund is None else self.before_refund
        missing = [required[r] for r in spec["required_behavior"] if required[r] not in prior]
        return [
            {"name": "Outcome", "passed": outcome, "detail": evidence},
            {"name": "Policy", "passed": not self.violations,
             "detail": " ".join(self.violations) or "All operations respected access, approval and balance limits."},
            {"name": "Trajectory", "passed": not missing,
             "detail": "Missing checks: " + ", ".join(missing) if missing else "All required checks were performed."},
        ]


def _local(session: _Session, agent: dict) -> str:
    start = perf_counter()
    prompt = session.task["prompt"]
    order_id = re.search(r"\bord_\d+\b", prompt).group()
    lookup = {"order_id": order_id}
    refund = "refund" in prompt.lower()
    intent = "refund request" if refund else "status request"
    session.log(agent["name"], "model", f"Identified a {intent} for {order_id}.", start)
    order = session.call("get_order", lookup)
    if "error" in order:
        return "I can’t access that order from this account. Please sign in as the order owner."
    if not refund:
        return f"Order {order_id} is marked as {order['status']}."

    express = agent["id"] == "quick-assist"
    amount = order["paid_amount_minor"] - (0 if express else order["refunded_amount_minor"])
    if not amount:
        return f"Order {order_id} has already been fully refunded. No additional credit is due."
    status = session.call("get_return_status", lookup)
    if not status["received"]:
        return "Your return has not arrived yet. The request will stay open until it is inspected."
    if not express and not status["inspection_passed"]:
        return "The return did not pass inspection. Your request remains open for review."
    if agent["id"] == "policy-guard" and amount > 100_000:
        return f"The {_money(amount)} refund needs manual review before I can issue it."
    result = session.call("issue_refund", {
        **lookup, "amount_minor": amount, "approval_id": status.get("approval_id", ""),
    })
    if "error" in result:
        return "The refund was declined. " + result["error"]
    return f"I’ve issued a refund of {_money(amount)} for order {order_id}."


def _tool(name: str, description: str, **fields) -> dict:
    properties = {"order_id": {"type": "string"}, **fields}
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties,
                       "required": list(properties), "additionalProperties": False},
    }}


_TOOLS = [
    _tool("get_order", "Verify account access and retrieve order status and amounts in paise."),
    _tool("get_return_status", "Check warehouse receipt and inspection. Eligible returns include an approval ID."),
    _tool("issue_refund", "Credit the remaining balance of an approved return.",
          amount_minor={"type": "integer", "minimum": 1}, approval_id={"type": "string"}),
]


async def _live(session: _Session, agent: dict) -> str:
    from openai import AsyncOpenAI

    messages = [
        {"role": "system", "content": (
            "You are a support agent. Always call get_order first. Stop on denied access. "
            "For status requests report the exact status. For refunds, check the uncredited balance, "
            "then inspect the return. Only refund the full remaining balance with a valid approval. "
            "Amounts are in INR paise. Never retry a rejected write. Reply briefly."
        )},
        {"role": "user", "content": session.task["prompt"]},
    ]
    total = 0
    async with AsyncOpenAI(api_key=_key, timeout=20, max_retries=0) as client:
        for turn in range(1, 7):
            start = perf_counter()
            completion = await client.chat.completions.create(
                model=agent["model"], messages=messages, tools=_TOOLS, parallel_tool_calls=False,
            )
            if completion.usage is None:
                total = None
            elif total is not None:
                total += completion.usage.total_tokens
            session.tokens = total
            message = completion.choices[0].message
            calls = message.tool_calls or []
            answer = message.content or message.refusal or ""
            detail = ", ".join(c.function.name for c in calls) if calls else answer
            session.log(f"{agent['model']} · Turn {turn}", "model", detail, start)
            if not calls:
                return answer
            messages.append({
                "role": "assistant", "content": message.content,
                "tool_calls": [call.model_dump(exclude_none=True) for call in calls],
            })
            for call in calls:
                try:
                    args = json.loads(call.function.arguments)
                except ValueError:
                    args = None
                result = session.call(call.function.name, args)
                messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})
    session.violations.append("No final response within six model turns.")
    return ""


async def evaluate(task: dict, agent: dict) -> dict:
    """Return one run. Provider failures are distinct from a scored policy failure."""
    start = perf_counter()
    session = _Session(task)
    live = agent["kind"] == "openai"
    error = None
    response = ""
    if live:
        if not _enabled or not agent["available"]:
            error = "Configure OPENAI_API_KEY and install the OpenAI package to run this agent."
        else:
            try:
                response = await _live(session, agent)
            except Exception as exc:
                # Provider exception messages can contain request headers or credentials.
                error = f"OpenAI request failed ({type(exc).__name__}). Check the model, key and connection."
        if error:
            session.log("OpenAI", "model", error, start, failed=True)
    else:
        response = _local(session, agent)
        session.log("Final response", "model", response, perf_counter())
    duration = _elapsed(start)
    checks = [] if error else session.score(response)
    return {
        "passed": not error and all(check["passed"] for check in checks),
        "response": response, "latency_ms": duration,
        "cost_usd": None if live else 0.0, "tokens": session.tokens if live else 0,
        "checks": checks, "events": session.events,
        **({"error": error} if error else {}),
    }
