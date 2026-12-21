from typing import Any

from app.llm.base import LlmProvider, LlmResponse


class GeminiConfigurationError(RuntimeError):
    pass


class GeminiProvider(LlmProvider):
    provider = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash") -> None:
        if not api_key:
            raise GeminiConfigurationError("GEMINI_API_KEY is not configured")
        try:
            from google import genai
        except ImportError as exc:
            raise GeminiConfigurationError(
                "google-genai is not installed"
            ) from exc
        self.model = model
        self._client = genai.Client(api_key=api_key)

    def generate(
        self,
        messages: list[dict[str, str]],
        *,
        system_instruction: str | None = None,
        response_schema: dict[str, Any] | None = None,
    ) -> LlmResponse:
        prompt = "\n\n".join(
            f"{message['role'].upper()}: {message['content']}"
            for message in messages
        )
        config: dict[str, Any] = {}
        if system_instruction:
            config["system_instruction"] = system_instruction
        if response_schema:
            config["response_mime_type"] = "application/json"
            config["response_json_schema"] = response_schema

        try:
            result = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config or None,
            )
        except Exception as exc:
            raise RuntimeError("Gemini generation failed") from exc

        return LlmResponse(
            text=result.text or "",
            provider=self.provider,
            model=self.model,
        )
