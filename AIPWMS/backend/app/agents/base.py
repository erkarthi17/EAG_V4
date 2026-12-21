from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class AgentTraceEvent(BaseModel):
    investigation_id: str
    agent_name: str
    activity: str
    tool_name: str | None = None
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: str
    result_summary: dict[str, Any] = Field(default_factory=dict)
    iteration: int | None = None
    duration_ms: int | None = None
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class AgentInvestigationResult(BaseModel):
    investigation_id: str
    agent_name: str
    status: str
    findings: dict[str, Any] = Field(default_factory=dict)
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    trace: list[AgentTraceEvent] = Field(default_factory=list)
    error: str | None = None
