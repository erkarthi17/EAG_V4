import asyncio
import json

from scripts import baseline


def test_baseline_returns_failure_when_a_model_misses_tasks(monkeypatch, tmp_path):
    tasks = [{"id": "one"}, {"id": "two"}]
    tasks_path = tmp_path / "tasks.json"
    tasks_path.write_text(json.dumps(tasks), encoding="utf-8")
    models = [
        {"name": "model-a", "provider": object()},
        {"name": "model-b", "provider": object()},
    ]

    async def run_model(model, tasks):
        success_count = 2 if model["name"] == "model-a" else 1
        return {
            "name": model["name"],
            "successful_tasks": success_count,
            "success": f"{success_count}/{len(tasks)}",
            "valid_json": "n/a",
            "latency": "1s avg/task",
            "tokens": "0 in / 0 out",
            "cost": "n/a",
        }

    monkeypatch.setattr(baseline, "TASKS_PATH", tasks_path)
    monkeypatch.setattr(baseline, "_models", lambda: models)
    monkeypatch.setattr(baseline, "_run_model", run_model)

    assert asyncio.run(baseline.main()) == 1
