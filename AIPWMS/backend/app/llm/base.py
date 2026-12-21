from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class LlmToolCall(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class LlmResponse(BaseModel):
    text: str
    tool_calls: list[LlmToolCall] = Field(default_factory=list)
    provider: str
    model: str


class LlmProvider(ABC):
    @abstractmethod
    def generate(
        self,
        messages: list[dict[str, str]],
        *,
        system_instruction: str | None = None,
        response_schema: dict[str, Any] | None = None,
    ) -> LlmResponse:
        raise NotImplementedError
