import asyncio
import json
import logging
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.config import Settings
from app.llm.base import LLMProvider, ProviderChunk, ProviderError
from app.request_id import request_id_var
from app.schemas.investigation import InvestigationResult

logger = logging.getLogger(__name__)

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
TRANSIENT_STATUSES = {429, 503}


def _client_timeout(seconds: float) -> httpx.Timeout:
    return httpx.Timeout(seconds, connect=min(seconds, 10.0))


class MockProvider:
    """Deterministic response for demos and tests; no network."""

    def stream_json(self, system: str, user: str) -> AsyncIterator[ProviderChunk]:
        async def chunks():
            response = json.dumps(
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
            midpoint = len(response) // 2
            yield ProviderChunk(text=response[:midpoint])
            yield ProviderChunk(text=response[midpoint:])

        return chunks()


class OpenAICompatibleProvider:
    def __init__(self, settings: Settings):
        self._s = settings

    def stream_json(self, system: str, user: str) -> AsyncIterator[ProviderChunk]:
        s = self._s
        if not s.llm_api_key:
            raise ProviderError("LLM_API_KEY is not configured on the server.")
        payload = {
            "model": s.llm_model,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "investigation_result",
                    "strict": True,
                    "schema": InvestigationResult.model_json_schema(),
                },
            },
            "temperature": 0.2,
            "stream": True,
            "stream_options": {"include_usage": True},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }

        async def chunks():
            try:
                async with httpx.AsyncClient(timeout=_client_timeout(s.llm_timeout_seconds)) as client:
                    async for chunk in _stream_openai(
                        client,
                        f"{s.llm_base_url.rstrip('/')}/chat/completions",
                        {"Authorization": f"Bearer {s.llm_api_key}"},
                        payload,
                    ):
                        yield chunk
            except httpx.TimeoutException as e:
                raise ProviderError("The model provider timed out.", timeout=True) from e
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
                _log_failure(e)
                raise ProviderError("The model provider request failed.") from e

        return chunks()


class AnthropicProvider:
    def __init__(self, settings: Settings):
        self._s = settings

    def stream_json(self, system: str, user: str) -> AsyncIterator[ProviderChunk]:
        s = self._s
        if not s.llm_api_key:
            raise ProviderError("LLM_API_KEY is not configured on the server.")
        payload = {
            "model": s.llm_model,
            "max_tokens": 2048,
            "temperature": 0.2,
            "stream": True,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "output_config": {
                "format": {
                    "type": "json_schema",
                    "schema": InvestigationResult.model_json_schema(),
                }
            },
        }
        headers = {"x-api-key": s.llm_api_key, "anthropic-version": "2023-06-01"}

        async def chunks():
            try:
                async with httpx.AsyncClient(timeout=_client_timeout(s.llm_timeout_seconds)) as client:
                    async for chunk in _stream_anthropic(client, ANTHROPIC_URL, headers, payload):
                        yield chunk
            except httpx.TimeoutException as e:
                raise ProviderError("The model provider timed out.", timeout=True) from e
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
                _log_failure(e)
                raise ProviderError("The model provider request failed.") from e

        return chunks()


async def _open_stream(
    client: httpx.AsyncClient, url: str, headers: dict[str, str], payload: dict[str, Any]
) -> AsyncIterator[str]:
    for attempt in range(2):
        async with client.stream("POST", url, headers=headers, json=payload) as response:
            if response.status_code in TRANSIENT_STATUSES and attempt == 0:
                await response.aread()
                await asyncio.sleep(1.5)
                continue
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data:"):
                    yield line[5:].strip()
            return


async def _stream_openai(
    client: httpx.AsyncClient, url: str, headers: dict[str, str], payload: dict[str, Any]
) -> AsyncIterator[ProviderChunk]:
    async for data in _open_stream(client, url, headers, payload):
        if data == "[DONE]":
            continue
        event = json.loads(data)
        usage = event.get("usage") or {}
        choices = event.get("choices") or []
        text = ""
        if choices:
            text = choices[0].get("delta", {}).get("content") or ""
        if text or usage:
            yield ProviderChunk(
                text=text,
                input_tokens=usage.get("prompt_tokens"),
                output_tokens=usage.get("completion_tokens"),
            )


async def _stream_anthropic(
    client: httpx.AsyncClient, url: str, headers: dict[str, str], payload: dict[str, Any]
) -> AsyncIterator[ProviderChunk]:
    async for data in _open_stream(client, url, headers, payload):
        event = json.loads(data)
        event_type = event.get("type")
        text = ""
        usage: dict[str, int] = {}
        if event_type == "content_block_delta":
            text = event.get("delta", {}).get("text") or ""
        elif event_type == "message_start":
            usage = event.get("message", {}).get("usage") or {}
        elif event_type == "message_delta":
            usage = event.get("usage") or {}
        if text or usage:
            yield ProviderChunk(
                text=text,
                input_tokens=usage.get("input_tokens"),
                output_tokens=usage.get("output_tokens"),
            )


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
