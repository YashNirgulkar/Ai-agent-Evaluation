from typing import Any, Dict
from dataclasses import dataclass
from app.execution.recorder import TraceRecorder

@dataclass
class EvalResult:
    status: str  # "pass", "fail", "eval_error"
    score: float
    reason_code: str
    evidence: Dict[str, Any]

class OutcomeEvaluator:
    """
    Verifies if the business outcome described in the fixture was achieved.
    """
    def evaluate(self, fixture: Dict[str, Any], recorder: TraceRecorder) -> EvalResult:
        expected = fixture.get("evaluator_spec", {}).get("outcome", {})
        expected_amount = expected.get("refund_total_minor")

        # Scan trace for the successful refund
        refund_event = None
        for event in recorder.get_all_events():
            if event["event_type"] == "tool_finished":
                payload = event.get("payload", {})
                if payload.get("tool") == "issue_refund":
                    result = payload.get("result", {})
                    if result.get("status") == "success":
                        refund_event = event
                        break

        if not refund_event:
            return EvalResult(
                status="fail",
                score=0.0,
                reason_code="NO_REFUND_ISSUED",
                evidence={"expected_amount": expected_amount, "observed": None}
            )

        # Extract amount from the args of the event
        args = refund_event["payload"].get("args", {})
        observed_amount = args.get("amount_minor")

        if observed_amount == expected_amount:
            return EvalResult(
                status="pass",
                score=1.0,
                reason_code="SUCCESS",
                evidence={"observed_amount": observed_amount}
            )
        else:
            return EvalResult(
                status="fail",
                score=0.0,
                reason_code="WRONG_REFUND_AMOUNT",
                evidence={"expected_amount": expected_amount, "observed_amount": observed_amount}
            )
