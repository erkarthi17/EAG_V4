from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.agents.base import AgentInvestigationResult, AgentTraceEvent
from app.tools import ToolRegistry


class InterfaceRequest(BaseModel):
    interface_header_id: str = Field(
        min_length=1,
        max_length=40,
        pattern=r"^[A-Za-z0-9_-]+$",
    )


class InterfaceMonitoringAgent:
    name = "INTERFACE_MONITORING_AGENT"
    description = "Investigates interface failures and reprocessing eligibility."

    def __init__(self, tools: ToolRegistry) -> None:
        self.tools = tools

    def investigate(
        self,
        interface_header_id: str,
        investigation_id: str,
        timeout_seconds: float = 10.0,
    ) -> AgentInvestigationResult:
        trace: list[AgentTraceEvent] = [
            AgentTraceEvent(
                investigation_id=investigation_id,
                agent_name=self.name,
                activity="AGENT_STARTED",
                status="SUCCESS",
                result_summary={"interface_header_id": interface_header_id},
            )
        ]

        try:
            request = InterfaceRequest(interface_header_id=interface_header_id)
        except ValidationError:
            trace.append(
                AgentTraceEvent(
                    investigation_id=investigation_id,
                    agent_name=self.name,
                    activity="AGENT_COMPLETED",
                    status="ERROR",
                    result_summary={"reason": "invalid_interface_header_id"},
                )
            )
            return AgentInvestigationResult(
                investigation_id=investigation_id,
                agent_name=self.name,
                status="FAILED",
                trace=trace,
                error="invalid_interface_header_id",
            )

        arguments = {"interface_header_id": request.interface_header_id.upper()}
        evidence: list[dict[str, Any]] = []
        tool_count = 0

        for tool_name in (
            "get_interface_order_details",
            "check_reprocessing_eligibility",
        ):
            tool_count += 1
            tool_result = self.tools.execute(
                tool_name,
                arguments,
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
                    arguments=arguments,
                    status=tool_result.status,
                    result_summary={
                        "record_count": len(tool_result.records),
                        "error": tool_result.error,
                    },
                )
            )
            if tool_result.status == "SUCCESS":
                evidence.extend(tool_result.records)

        error_code: str | None = None
        reprocessing_eligible = False
        failed_attempts: int | None = None
        for record in evidence:
            if record.get("error_code"):
                error_code = str(record["error_code"])
            if record.get("eligible") == "Y":
                reprocessing_eligible = True
            if record.get("failed_attempts") is not None:
                failed_attempts = int(record["failed_attempts"])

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
                "interface_header_id": arguments["interface_header_id"],
                "error_code": error_code,
                "reprocessing_eligible": reprocessing_eligible,
                "failed_attempts": failed_attempts,
            },
            evidence=evidence,
            trace=trace,
        )
