from datetime import datetime, timezone
import json
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator

from app.agents.agent_registry import AgentRegistry
from app.agents.allocation_agent import AllocationAgent
from app.agents.interface_agent import InterfaceMonitoringAgent
from app.agents.base import AgentTraceEvent
from app.tools import ToolRegistry
from app.llm.base import LlmProvider
from app.llm.mock_provider import MockLlmProvider
from app.llm.report import InvestigationReport


class InvestigationRequest(BaseModel):
    objective: str = Field(
        min_length=3,
        max_length=120,
        pattern=r"^[A-Za-z0-9 ._-]+$",
    )
    order_id: str | None = Field(default=None, min_length=1, max_length=40)
    interface_header_id: str | None = Field(default=None, min_length=1, max_length=40)
    max_iterations: int = Field(default=6, ge=1, le=10)
    max_tool_calls: int = Field(default=12, ge=1, le=30)
    tool_timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)

    @model_validator(mode="after")
    def validate_scope(self) -> "InvestigationRequest":
        objective = self.objective.lower()
        if objective not in {"allocation", "interface", "cross-module"}:
            raise ValueError("objective must be allocation, interface, or cross-module")
        if objective in {"allocation", "cross-module"} and not self.order_id:
            raise ValueError("order_id is required for allocation or cross-module investigation")
        if objective in {"interface", "cross-module"} and not self.interface_header_id:
            raise ValueError("interface_header_id is required for interface or cross-module investigation")
        return self


class SupervisorState(BaseModel):
    investigation_id: str
    status: str
    objective: str
    iteration: int = 0
    tool_calls: int = 0
    tool_timeout_seconds: float = 10.0
    history: list[dict[str, Any]] = Field(default_factory=list)
    trace: list[AgentTraceEvent] = Field(default_factory=list)
    agent_results: dict[str, Any] = Field(default_factory=dict)
    report: dict[str, Any] = Field(default_factory=dict)
    llm_calls: list[dict[str, Any]] = Field(default_factory=list)


class InvestigationsStore:
    def __init__(self) -> None:
        self._investigations: dict[str, SupervisorState] = {}

    def save(self, state: SupervisorState) -> None:
        self._investigations[state.investigation_id] = state

    def get(self, investigation_id: str) -> SupervisorState | None:
        return self._investigations.get(investigation_id)

    def all(self) -> list[SupervisorState]:
        return sorted(
            self._investigations.values(),
            key=lambda state: state.investigation_id,
            reverse=True,
        )


class SupervisingAgent:
    name = "SUPERVISOR"

    def __init__(
        self,
        tools: ToolRegistry,
        max_iterations: int = 6,
        max_tool_calls: int = 12,
        llm_provider: LlmProvider | None = None,
    ) -> None:
        self.tools = tools
        self.max_iterations = max_iterations
        self.max_tool_calls = max_tool_calls
        self.llm_provider = llm_provider or MockLlmProvider()
        self.registry = AgentRegistry()
        self.registry.register(AllocationAgent(tools))
        self.registry.register(InterfaceMonitoringAgent(tools))

    def investigate(self, request: InvestigationRequest) -> SupervisorState:
        investigation_id = f"INV-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8]}"
        state = SupervisorState(
            investigation_id=investigation_id,
            status="RUNNING",
            objective=request.objective,
            tool_timeout_seconds=request.tool_timeout_seconds,
        )
        effective_max_iterations = min(request.max_iterations, self.max_iterations)
        effective_max_tool_calls = min(request.max_tool_calls, self.max_tool_calls)

        state.history.append({
            "event": "INVESTIGATION_STARTED",
            "agent": self.name,
            "payload": request.model_dump(),
        })
        state.trace.append(AgentTraceEvent(
            investigation_id=investigation_id,
            agent_name=self.name,
            activity="INVESTIGATION_STARTED",
            status="RUNNING",
            iteration=0,
            result_summary={"objective": request.objective},
        ))

        planning_messages = [
            {"role": "user", "content": (
                "Plan the evidence-gathering objective. "
                f"Objective={request.objective}; order_id={request.order_id or 'none'}; "
                f"interface_header_id={request.interface_header_id or 'none'}."
            )}
        ]
        try:
            planning_response = self.llm_provider.generate(
                planning_messages,
                system_instruction=(
                    "Use only the structured request. Do not invent WMS evidence. "
                    "Return an evidence-gathering summary."
                ),
            )
            planning_status = "SUCCESS"
            planning_text = planning_response.text
        except Exception as exc:
            planning_status = "ERROR"
            planning_text = "LLM planning unavailable."
            state.history.append({
                "event": "LLM_ERROR",
                "agent": self.name,
                "payload": {"stage": "planning", "error": str(exc)},
            })

        state.llm_calls.append({
            "stage": "planning",
            "provider": getattr(self.llm_provider, "provider", "unknown"),
            "model": getattr(self.llm_provider, "model", "unknown"),
            "status": planning_status,
            "response": planning_text,
        })
        state.history.append({
            "event": "LLM_REQUEST",
            "agent": self.name,
            "payload": {"stage": "planning", "response": planning_text},
        })
        state.trace.append(AgentTraceEvent(
            investigation_id=investigation_id,
            agent_name=self.name,
            activity="LLM_REQUEST",
            status=planning_status,
            iteration=1,
            result_summary={"stage": "planning"},
        ))

        objective = request.objective.lower()
        selected: list[str] = []
        if objective in {"allocation", "cross-module"}:
            selected.append("ALLOCATION_AGENT")
        if objective in {"interface", "cross-module"}:
            selected.append("INTERFACE_MONITORING_AGENT")

        for agent_name in selected:
            if state.iteration >= effective_max_iterations:
                state.status = "LIMIT_REACHED"
                break
            if state.tool_calls >= effective_max_tool_calls:
                state.status = "LIMIT_REACHED"
                break

            state.iteration += 1
            state.history.append({
                "event": "AGENT_SELECTED",
                "agent": self.name,
                "payload": {"selected_agent": agent_name, "iteration": state.iteration},
            })
            state.trace.append(AgentTraceEvent(
                investigation_id=investigation_id,
                agent_name=self.name,
                activity="AGENT_SELECTED",
                status="SUCCESS",
                iteration=state.iteration,
                result_summary={"selected_agent": agent_name},
            ))

            agent = self.registry.get(agent_name)
            if agent is None:
                continue

            if agent_name == "ALLOCATION_AGENT":
                result = agent.investigate(
                    request.order_id or "",
                    investigation_id,
                    request.tool_timeout_seconds,
                )
            else:
                result = agent.investigate(
                    request.interface_header_id or "",
                    investigation_id,
                    request.tool_timeout_seconds,
                )

            state.tool_calls += sum(
                1 for event in result.trace if event.activity == "TOOL_CALL"
            )
            state.agent_results[agent_name] = result.model_dump()
            state.trace.extend(result.trace)
            state.history.extend([
                {
                    "event": "AGENT_RESULT",
                    "agent": agent_name,
                    "payload": result.model_dump(),
                }
            ])

            if state.tool_calls >= effective_max_tool_calls:
                state.status = "LIMIT_REACHED"
                break

        if state.status == "RUNNING":
            state.status = "COMPLETED"

        allocation = state.agent_results.get("ALLOCATION_AGENT", {})
        interface = state.agent_results.get("INTERFACE_MONITORING_AGENT", {})
        state.report = {
            "investigation_id": investigation_id,
            "status": state.status,
            "summary": self._summarize(objective, allocation, interface),
            "affected_order": allocation.get("findings", {}).get("order_id"),
            "affected_interface": interface.get("findings", {}).get("interface_header_id"),
            "evidence": {
                "allocation": allocation.get("evidence", []),
                "interface": interface.get("evidence", []),
            },
            "root_cause_assessment": self._root_cause(allocation, interface),
            "operational_impact": "Human review required; no operational state was changed.",
            "recovery_eligibility": {
                "reallocation": allocation.get("findings", {}).get("reallocation_eligible", False),
                "reprocessing": interface.get("findings", {}).get("reprocessing_eligible", False),
            },
            "recommendations": self._recommendations(allocation, interface),
        }

        evidence_payload = {
            "evidence": state.report["evidence"],
            "operational_impact": state.report["operational_impact"],
            "reallocation_eligible": state.report["recovery_eligibility"]["reallocation"],
            "reprocessing_eligible": state.report["recovery_eligibility"]["reprocessing"],
        }
        final_messages = [
            {"role": "assistant", "content": planning_text},
            {"role": "user", "content": (
                "Generate final report from this database-derived evidence only. "
                "EVIDENCE_JSON:\n"
                + json.dumps(evidence_payload, ensure_ascii=True)
            )},
        ]
        try:
            final_response = self.llm_provider.generate(
                final_messages,
                system_instruction=(
                    "Distinguish confirmed findings, rule-based results, probable causes, "
                    "and unknown information. Never invent order IDs, SKUs, quantities, "
                    "timestamps, or error codes. Return valid structured JSON."
                ),
            )
            try:
                parsed = InvestigationReport.model_validate_json(final_response.text)
                state.report = {
                    **state.report,
                    "llm_report": parsed.model_dump(),
                    "investigation_summary": parsed.investigation_summary,
                    "root_cause_assessment": parsed.root_cause_assessment,
                    "limitations": parsed.limitations,
                }
                final_status = "SUCCESS"
            except Exception:
                final_status = "ERROR"
                state.report["llm_report_error"] = "invalid_llm_report"
        except Exception as exc:
            final_status = "ERROR"
            state.report["llm_report_error"] = str(exc)

        state.llm_calls.append({
            "stage": "final_report",
            "provider": getattr(self.llm_provider, "provider", "unknown"),
            "model": getattr(self.llm_provider, "model", "unknown"),
            "status": final_status,
            "response": (
                final_response.text
                if "final_response" in locals()
                else "LLM final report unavailable."
            ),
        })
        state.history.append({
            "event": "LLM_REQUEST",
            "agent": self.name,
            "payload": {
                "stage": "final_report",
                "status": final_status,
            },
        })
        state.trace.append(AgentTraceEvent(
            investigation_id=investigation_id,
            agent_name=self.name,
            activity="LLM_REQUEST",
            status=final_status,
            iteration=state.iteration + 1,
            result_summary={"stage": "final_report"},
        ))

        state.history.append({
            "event": "REPORT_GENERATED",
            "agent": self.name,
            "payload": state.report,
        })
        state.trace.append(AgentTraceEvent(
            investigation_id=investigation_id,
            agent_name=self.name,
            activity="INVESTIGATION_COMPLETED",
            status=state.status,
            iteration=state.iteration,
            result_summary={"tool_calls": state.tool_calls},
        ))
        return state

    @staticmethod
    def _summarize(
        objective: str,
        allocation: dict[str, Any],
        interface: dict[str, Any],
    ) -> str:
        if objective == "allocation":
            return "Allocation investigation completed using specialist evidence."
        if objective == "interface":
            return "Interface investigation completed using specialist evidence."
        return "Cross-module allocation and interface investigations completed using specialist evidence."

    @staticmethod
    def _root_cause(
        allocation: dict[str, Any],
        interface: dict[str, Any],
    ) -> str:
        allocation_reason = allocation.get("findings", {}).get("likely_failure_reason")
        error_code = interface.get("findings", {}).get("error_code")
        causes = []
        if allocation_reason:
            causes.append(f"Allocation: {allocation_reason}")
        if error_code:
            causes.append(f"Interface: {error_code}")
        return "; ".join(causes) if causes else "No definite database failure identified."

    @staticmethod
    def _recommendations(
        allocation: dict[str, Any],
        interface: dict[str, Any],
    ) -> list[str]:
        recommendations: list[str] = []
        if allocation.get("findings", {}).get("reallocation_eligible"):
            recommendations.append("Review stock availability before a controlled reallocation attempt.")
        if interface.get("findings", {}).get("reprocessing_eligible"):
            recommendations.append("Correct transient conditions and evaluate reprocessing under existing retry controls.")
        if not recommendations:
            recommendations.append("Continue manual investigation; no automatic recovery action is approved.")
        return recommendations
