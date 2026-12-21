from app.config import LlmSettings
from app.llm.base import LlmProvider
from app.llm.gemini_provider import GeminiProvider
from app.llm.mock_provider import MockLlmProvider


def create_llm_provider(settings: LlmSettings | None = None) -> LlmProvider:
    settings = settings or LlmSettings()
    if settings.llm_provider.lower() == "gemini":
        return GeminiProvider(settings.gemini_api_key, settings.gemini_model)
    return MockLlmProvider()
