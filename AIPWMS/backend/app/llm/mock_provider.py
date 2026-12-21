import json
from typing import Any

from app.llm.base import LlmProvider, LlmResponse


class MockLlmProvider(LlmProvider):
    provider = "mock"
    model = "mock-deterministic-v1"

    def generate(
        self,
        messages: list[dict[str, str]],
        *,
        system_instruction: str | None = None,
        response_schema: dict[str, Any] | None = None,
    ) -> LlmResponse:
        user_text = " ".join(
            message["content"] for message in messages if message["role"] == "user"
        )
        final_request = "final report" in user_text.lower()
        if final_request:
            evidence_payload: dict[str, Any] = {}
            for marker in ("EVIDENCE_JSON:", '"evidence":'):
                if marker in user_text:
                    start = user_text.find(marker)
                    remainder = user_text[start + len(marker):]
                    decoder = json.JSONDecoder()
                    candidate = remainder.strip()
                    if candidate.startswith("{"):
                        try:
                            evidence_payload, _ = decoder.raw_decode(candidate)
                        except json.JSONDecodeError:
                            pass
                    break
            evidence = evidence_payload.get("evidence", {})
            allocation_evidence = evidence.get("allocation", [])
            interface_evidence = evidence.get("interface", [])
            exceptions: list[str] = []
            affected_orders: list[str] = []
            for record in allocation_evidence:
                if record.get("order_id"):
                    affected_orders.append(str(record["order_id"]))
                if record.get("failure_reason"):
                    exceptions.append(str(record["failure_reason"]))
            for record in interface_evidence:
                if record.get("error_code"):
                    exceptions.append(str(record["error_code"]))
            text = json.dumps({
                "investigation_summary": "Deterministic mock report generated only from supplied evidence.",
                "affected_orders": sorted(set(affected_orders)),
                "detected_exceptions": sorted(set(exceptions)),
                "evidence": evidence_payload,
                "root_cause_assessment": (
                    "; ".join(sorted(set(exceptions)))
                    if exceptions
                    else "No definite database failure identified."
                ),
                "operational_impact": evidence_payload.get(
                    "operational_impact",
                    "Human review required; no operational state was changed.",
                ),
                "recovery_eligibility": {
                    "reallocation": evidence_payload.get("reallocation_eligible", False),
                    "reprocessing": evidence_payload.get("reprocessing_eligible", False),
                },
                "recommended_actions": [
                    "Review the database evidence and specialist findings.",
                ],
                "escalation_recommendation": "Manual review.",
                "limitations": [
                    "Mock provider does not perform independent database analysis.",
                ],
            })
        else:
            text = "I will evaluate the supplied specialist evidence and retain the database-derived findings."
        return LlmResponse(
            text=text,
            provider=self.provider,
            model=self.model,
        )
