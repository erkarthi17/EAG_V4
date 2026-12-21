from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.agents.base import AgentInvestigationResult, AgentTraceEvent
from app.tools import ToolRegistry


class AllocationRequest(BaseModel):
    order_id: str = Field(
        min_length=1,
        max_length=40,
        pattern=r"^[A-Za-z0-9_-]+$",
    )


class AllocationAgent:
    name = "ALLOCATION_AGENT"
    description = "Investigates allocation shortages and allocation eligibility."

    def __init__(self, tools: ToolRegistry) -> None:
        self.tools = tools

    def investigate(
        self,
        order_id: str,
        investigation_id: str,
        timeout_seconds: float = 10.0,
    ) -> AgentInvestigationResult:
        trace: list[AgentTraceEvent] = [
            AgentTraceEvent(
                investigation_id=investigation_id,
                agent_name=self.name,
                activity="AGENT_STARTED",
                status="SUCCESS",
                result_summary={"order_id": order_id},
            )
        ]

        try:
            request = AllocationRequest(order_id=order_id)
        except ValidationError:
            trace.append(
                AgentTraceEvent(
                    investigation_id=investigation_id,
                    agent_name=self.name,
                    activity="AGENT_COMPLETED",
                    status="ERROR",
                    result_summary={"reason": "invalid_order_id"},
                )
            )
            return AgentInvestigationResult(
                investigation_id=investigation_id,
                agent_name=self.name,
                status="FAILED",
                trace=trace,
                error="invalid_order_id",
            )

        arguments = {"order_id": request.order_id.upper()}
        evidence: list[dict[str, Any]] = []
        tool_count = 0

        for tool_name in (
            "get_order_allocation_details",
            "get_allocation_shortages",
        ):
            tool_count += 1
            tool_result = self.tools.execute(
                tool_name,
                arguments if tool_name == "get_order_allocation_details" else {},
                self.name,
                investigation_id,
                timeout_seconds,
            )
            trace.append(
                AgentTraceEvent(
                    investigation_id=investigation_id,
                    agent_name=self.name,
                    activity="TOOL_CALL",
                    tool_name=tool_name,
                    arguments=arguments if tool_name == "get_order_allocation_details" else {},
                    status=tool_result.status,
                    result_summary={
                        "record_count": len(tool_result.records),
                        "error": tool_result.error,
                    },
                )
            )
            if tool_result.status == "SUCCESS":
                evidence.extend(tool_result.records)

        likely_failure_reason: str | None = None
        reallocation_eligible = False
        for record in evidence:
            if record.get("failure_reason"):
                likely_failure_reason = str(record["failure_reason"])
            if record.get("eligible") == "Y":
                reallocation_eligible = True

        trace.append(
            AgentTraceEvent(
                investigation_id=investigation_id,
                agent_name=self.name,
                activity="AGENT_COMPLETED",
                status="SUCCESS",
                result_summary={"evidence_count": len(evidence), "tool_count": tool_count},
            )
        )

        return AgentInvestigationResult(
            investigation_id=investigation_id,
            agent_name=self.name,
            status="COMPLETED",
            findings={
                "order_id": arguments["order_id"],
                "likely_failure_reason": likely_failure_reason,
                "reallocation_eligible": reallocation_eligible,
            },
            evidence=evidence,
            trace=trace,
        )
