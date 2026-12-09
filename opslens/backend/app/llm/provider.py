import asyncio
import json
import logging

import httpx

from app.config import Settings
from app.llm.base import LLMProvider, ProviderError
from app.request_id import request_id_var

logger = logging.getLogger(__name__)

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
TRANSIENT_STATUSES = {429, 503}


async def _post(client: httpx.AsyncClient, url: str, **kwargs) -> httpx.Response:
    # Free-tier endpoints often return brief overload errors; retry once.
    r = await client.post(url, **kwargs)
    if r.status_code in TRANSIENT_STATUSES:
        await asyncio.sleep(1.5)
        r = await client.post(url, **kwargs)
    return r


class MockProvider:
    """Deterministic response for demos and tests; no network."""

    async def complete_json(self, system: str, user: str) -> str:
        return json.dumps(
            {
                "category": "unknown",
                "summary": "Mock report: the supplied text was received but not analysed by a real model.",
                "evidence": ["Input text was provided (mock provider active)."],
                "hypotheses": [
                    {
                        "description": "Configure a real provider to get an actual analysis.",
                        "confidence": "low",
                        "reasoning": "LLM_PROVIDER is set to 'mock'.",
                    }
                ],
                "missing_information": ["Set LLM_PROVIDER=openai and LLM_API_KEY in backend/.env."],
                "diagnostic_steps": ["Check backend/.env configuration."],
                "remediation_options": [],
                "limitations": ["This is canned output, not an investigation."],
            }
        )


class OpenAICompatibleProvider:
    def __init__(self, settings: Settings):
        self._s = settings

    async def complete_json(self, system: str, user: str) -> str:
        s = self._s
        if not s.llm_api_key:
            raise ProviderError("LLM_API_KEY is not configured on the server.")
        payload = {
            "model": s.llm_model,
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=s.llm_timeout_seconds) as client:
                r = await _post(
                    client,
                    f"{s.llm_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {s.llm_api_key}"},
                    json=payload,
                )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except httpx.TimeoutException as e:
            raise ProviderError("The model provider timed out.", timeout=True) from e
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            _log_failure(e)
            raise ProviderError("The model provider request failed.") from e


class AnthropicProvider:
    def __init__(self, settings: Settings):
        self._s = settings

    async def complete_json(self, system: str, user: str) -> str:
        s = self._s
        if not s.llm_api_key:
            raise ProviderError("LLM_API_KEY is not configured on the server.")
        payload = {
            "model": s.llm_model,
            "max_tokens": 2048,
            "temperature": 0.2,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
        headers = {"x-api-key": s.llm_api_key, "anthropic-version": "2023-06-01"}
        try:
            async with httpx.AsyncClient(timeout=s.llm_timeout_seconds) as client:
                r = await _post(client, ANTHROPIC_URL, headers=headers, json=payload)
            r.raise_for_status()
            return _extract_json(r.json()["content"][0]["text"])
        except httpx.TimeoutException as e:
            raise ProviderError("The model provider timed out.", timeout=True) from e
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            _log_failure(e)
            raise ProviderError("The model provider request failed.") from e


def _extract_json(text: str) -> str:
    # Claude may wrap JSON in prose or code fences; take the outermost object.
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end > start else text


def _log_failure(e: Exception) -> None:
    # Status/type only; never log bodies, which may echo incident text.
    status = e.response.status_code if isinstance(e, httpx.HTTPStatusError) else None
    logger.warning("LLM provider failure: %s status=%s request_id=%s", type(e).__name__, status, request_id_var.get())


def build_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "openai":
        return OpenAICompatibleProvider(settings)
    if settings.llm_provider == "anthropic":
        return AnthropicProvider(settings)
    return MockProvider()
