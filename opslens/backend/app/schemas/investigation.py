from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_ERROR_TEXT = 8000
MAX_CONTEXT = 1000

Category = Literal["database", "network", "application", "configuration", "unknown"]
Confidence = Literal["low", "medium", "high"]


class InvestigationRequest(BaseModel):
    error_text: str = Field(max_length=MAX_ERROR_TEXT)
    context: str = Field(default="", max_length=MAX_CONTEXT)
    environment: str = Field(default="", max_length=100)
    include_diagnostics: bool = True

    @field_validator("error_text")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("error_text must not be empty")
        return v


class Hypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str
    confidence: Confidence
    reasoning: str


class InvestigationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Category
    summary: str
    evidence: list[str]
    hypotheses: list[Hypothesis]
    missing_information: list[str]
    diagnostic_steps: list[str]
    remediation_options: list[str]
    limitations: list[str]


class ErrorResponse(BaseModel):
    error: str
    message: str
    retryable: bool = False
