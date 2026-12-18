import json

from fastapi.testclient import TestClient

from app.api.investigations import get_llm_provider
from app.llm.base import ProviderChunk, ProviderError
from app.llm.provider import MockProvider
from app.main import app

client = TestClient(app)
BODY = {"error_text": "psycopg2.OperationalError: connection refused"}


class Fake:
    def __init__(self, raw=None, exc=None):
        self.responses = raw if isinstance(raw, list) else [raw]
        self.exc, self.users = exc, []

    def stream_json(self, system, user):
        self.users.append(user)
        if self.exc:
            raise self.exc
        response = self.responses.pop(0)

        async def chunks():
            midpoint = len(response) // 2
            yield ProviderChunk(text=response[:midpoint])
            yield ProviderChunk(text=response[midpoint:])

        return chunks()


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
    use(Fake(raw=["not json", "still not json"]))
    r = client.post("/api/v1/investigations", json=BODY)
    assert r.status_code == 502
    assert r.json()["error"] == "invalid_model_response"


def test_schema_mismatch_retried():
    fake = Fake(raw=[json.dumps({"category": "bogus"}), await_mock()])
    use(fake)
    r = client.post("/api/v1/investigations", json=BODY)
    assert r.status_code == 200
    assert len(fake.users) == 2
    assert "Schema validation failed" in fake.users[1]


def test_extra_response_fields_rejected_and_retried():
    bad = json.loads(await_mock())
    bad["unexpected"] = True
    fake = Fake(raw=[json.dumps(bad), await_mock()])
    use(fake)
    assert client.post("/api/v1/investigations", json=BODY).status_code == 200
    assert "extra_forbidden" in fake.users[1]


def test_stream_endpoint_emits_tokens_then_validated_result():
    use(Fake(raw=await_mock()))
    response = client.post("/api/v1/investigations/stream", json=BODY)
    events = [json.loads(line) for line in response.text.splitlines()]
    assert response.status_code == 200
    assert any(event["type"] == "token" for event in events)
    assert events[-1]["type"] == "result"
    assert events[-1]["report"]["category"] == "unknown"


def test_stream_endpoint_retries_schema_failure_with_error():
    fake = Fake(raw=[json.dumps({"category": "bogus"}), await_mock()])
    use(fake)
    response = client.post("/api/v1/investigations/stream", json=BODY)
    events = [json.loads(line) for line in response.text.splitlines()]
    assert any(event["type"] == "retry" and "Schema validation failed" in event["message"] for event in events)
    assert len(fake.users) == 2
    assert events[-1]["type"] == "result"


def test_prompt_flags_non_incident_input():
    from app.services.investigation_service import SYSTEM_PROMPT

    assert "rather than an incident" in SYSTEM_PROMPT


def test_server_redacts_before_provider():
    fake = Fake(raw=await_mock())
    use(fake)
    client.post("/api/v1/investigations", json={"error_text": "password=hunter2 failed"})
    assert "hunter2" not in fake.users[0]


def await_mock():
    import asyncio

    async def get_response():
        chunks = [chunk.text async for chunk in MockProvider().stream_json("", "")]
        return "".join(chunks)

    return asyncio.run(get_response())
