import json

from fastapi.testclient import TestClient

from app.api.investigations import get_llm_provider
from app.llm.base import ProviderError
from app.llm.provider import MockProvider
from app.main import app

client = TestClient(app)
BODY = {"error_text": "psycopg2.OperationalError: connection refused"}


class Fake:
    def __init__(self, raw=None, exc=None):
        self.raw, self.exc, self.last_user = raw, exc, ""

    async def complete_json(self, system, user):
        self.last_user = user
        if self.exc:
            raise self.exc
        return self.raw


def use(provider):
    app.dependency_overrides[get_llm_provider] = lambda: provider


def teardown_function():
    app.dependency_overrides.clear()


def test_success_with_mock():
    use(MockProvider())
    r = client.post("/api/v1/investigations", json=BODY)
    assert r.status_code == 200
    assert r.json()["category"] == "unknown"


def test_provider_failure_is_recoverable():
    use(Fake(exc=ProviderError("down")))
    r = client.post("/api/v1/investigations", json=BODY)
    assert r.status_code == 502
    assert r.json()["retryable"] is True


def test_timeout_maps_to_504():
    use(Fake(exc=ProviderError("slow", timeout=True)))
    assert client.post("/api/v1/investigations", json=BODY).status_code == 504


def test_invalid_json_rejected():
    use(Fake(raw="not json"))
    r = client.post("/api/v1/investigations", json=BODY)
    assert r.status_code == 502
    assert r.json()["error"] == "invalid_model_response"


def test_schema_mismatch_rejected():
    use(Fake(raw=json.dumps({"category": "bogus"})))
    assert client.post("/api/v1/investigations", json=BODY).status_code == 502


def test_prompt_flags_non_incident_input():
    from app.services.investigation_service import SYSTEM_PROMPT

    assert "rather than an incident" in SYSTEM_PROMPT


def test_server_redacts_before_provider():
    fake = Fake(raw=await_mock())
    use(fake)
    client.post("/api/v1/investigations", json={"error_text": "password=hunter2 failed"})
    assert "hunter2" not in fake.last_user


def await_mock():
    import asyncio

    return asyncio.run(MockProvider().complete_json("", ""))
