from dataclasses import dataclass
from typing import AsyncIterator, Protocol


class ProviderError(Exception):
    """Model provider failed or was unreachable."""

    def __init__(self, message: str, timeout: bool = False):
        super().__init__(message)
        self.timeout = timeout


@dataclass(frozen=True)
class ProviderChunk:
    text: str = ""
    input_tokens: int | None = None
    output_tokens: int | None = None


class LLMProvider(Protocol):
    def stream_json(self, system: str, user: str) -> AsyncIterator[ProviderChunk]:
        """Stream a JSON response and report provider token usage when available."""
        ...
