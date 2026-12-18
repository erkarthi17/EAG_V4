import asyncio
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from app.config import Settings
from app.llm.base import ProviderError
from app.llm.provider import OpenAICompatibleProvider
from app.schemas.investigation import InvestigationRequest
from app.services.investigation_service import InvalidModelResponse, investigate_events

TASKS_PATH = Path(__file__).resolve().parents[1] / "evaluation" / "baseline_tasks.json"
STANDARD_RATES_USD_PER_MILLION = {
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "gemini-flash-lite-latest": (0.30, 2.50),
}


def _rate(name: str) -> float | None:
    value = os.getenv(name)
    return float(value) if value else None


def _models():
    current = Settings()
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    gemini_base_url = "https://generativelanguage.googleapis.com/v1beta/openai"
    current_is_gemini = (
        current.llm_provider == "openai"
        and "generativelanguage.googleapis.com" in current.llm_base_url
    )
    if not gemini_key and current_is_gemini:
        gemini_key = current.llm_api_key
        gemini_base_url = current.llm_base_url
    first_model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    second_model = os.getenv("GEMINI_COMPARE_MODEL", "gemini-flash-lite-latest")
    if second_model == first_model:
        raise ValueError("GEMINI_COMPARE_MODEL must differ from GEMINI_MODEL.")

    models = []
    for model_name in (first_model, second_model):
        default_rates = STANDARD_RATES_USD_PER_MILLION.get(model_name, (None, None))
        rate_prefix = "GEMINI_" + model_name.upper().replace(".", "_").replace("-", "_")
        input_rate = _rate(f"{rate_prefix}_INPUT_USD_PER_MILLION")
        output_rate = _rate(f"{rate_prefix}_OUTPUT_USD_PER_MILLION")
        models.append({
            "name": model_name,
            "provider": OpenAICompatibleProvider(Settings(
                llm_provider="openai",
                llm_api_key=gemini_key,
                llm_model=model_name,
                llm_base_url=gemini_base_url,
                llm_timeout_seconds=float(os.getenv("GEMINI_TIMEOUT_SECONDS", "90")),
            )) if gemini_key else None,
            "input_rate": input_rate if input_rate is not None else default_rates[0],
            "output_rate": output_rate if output_rate is not None else default_rates[1],
        })
    return models


async def _run_model(model: dict, tasks: list[dict]) -> dict:
    successes = 0
    initially_valid = 0
    total_input_tokens = 0
    total_output_tokens = 0
    elapsed_seconds = 0.0

    for task in tasks:
        started = time.perf_counter()
        first_attempt_valid = None
        try:
            async for event in investigate_events(
                InvestigationRequest(
                    error_text=task["error_text"],
                    context=task.get("context", ""),
                    environment=task.get("environment", ""),
                ),
                model["provider"],
            ):
                if event["type"] == "attempt":
                    if first_attempt_valid is None:
                        first_attempt_valid = event["valid"]
                    total_input_tokens += event["input_tokens"]
                    total_output_tokens += event["output_tokens"]
                elif event["type"] == "result":
                    successes += 1
        except (ProviderError, InvalidModelResponse) as error:
            print(f"{model['name']} / {task['id']}: failed ({error})", file=sys.stderr)
        finally:
            elapsed_seconds += time.perf_counter() - started
            if first_attempt_valid:
                initially_valid += 1

    if model["input_rate"] is None or model["output_rate"] is None:
        cost = "n/a (set price env vars)"
    else:
        total_cost = (
            total_input_tokens * model["input_rate"]
            + total_output_tokens * model["output_rate"]
        ) / 1_000_000
        cost = f"${total_cost:.6f}"

    return {
        "name": model["name"],
        "successful_tasks": successes,
        "success": f"{successes}/{len(tasks)} ({successes / len(tasks):.0%})",
        "valid_json": f"{initially_valid}/{len(tasks)} ({initially_valid / len(tasks):.0%})",
        "latency": f"{elapsed_seconds / len(tasks):.2f}s avg/task",
        "tokens": f"{total_input_tokens:,} in / {total_output_tokens:,} out",
        "cost": cost,
    }


async def main():
    tasks = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    models = _models()
    if all(model["provider"] is None for model in models):
        print("Baseline not run: configure GEMINI_API_KEY or a Gemini LLM_API_KEY in backend/.env.")
        return 2
    results = []
    for model in models:
        if model["provider"] is None:
            results.append({
                "name": model["name"],
                "success": "not run (API key missing)",
                "valid_json": "not run",
                "latency": "n/a",
                "tokens": "n/a",
                "cost": "n/a",
            })
        else:
            results.append(await _run_model(model, tasks))
    headers = (
        "Model",
        "Success",
        "Valid JSON (first pass)",
        "Latency",
        "Tokens (input / output)",
        "Est. cost (Standard)",
    )
    rows = [
        (
            r["name"],
            r["success"],
            r["valid_json"],
            r["latency"],
            r["tokens"],
            r["cost"],
        )
        for r in results
    ]
    widths = [
        max(len(header), *(len(row[index]) for row in rows))
        for index, header in enumerate(headers)
    ]
    print(" | ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("-+-".join("-" * width for width in widths))
    for row in rows:
        print(" | ".join(value.ljust(widths[index]) for index, value in enumerate(row)))
    if any(model["provider"] is None for model in models):
        return 2
    if any(result["successful_tasks"] < len(tasks) for result in results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
