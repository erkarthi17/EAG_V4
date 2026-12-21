from typing import Any

from pydantic import BaseModel, Field


class RecoveryEligibility(BaseModel):
    reallocation: bool = False
    reprocessing: bool = False


class InvestigationReport(BaseModel):
    investigation_summary: str
    affected_orders: list[str] = Field(default_factory=list)
    detected_exceptions: list[str] = Field(default_factory=list)
    evidence: dict[str, Any] = Field(default_factory=dict)
    root_cause_assessment: str
    operational_impact: str
    recovery_eligibility: RecoveryEligibility = Field(
        default_factory=RecoveryEligibility
    )
    recommended_actions: list[str] = Field(default_factory=list)
    escalation_recommendation: str
    limitations: list[str] = Field(default_factory=list)
