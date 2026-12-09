from typing import Protocol


class ProviderError(Exception):
    """Model provider failed or was unreachable."""

    def __init__(self, message: str, timeout: bool = False):
        super().__init__(message)
        self.timeout = timeout


class LLMProvider(Protocol):
    async def complete_json(self, system: str, user: str) -> str:
        """Return the raw model text, expected to be a JSON object."""
        ...
