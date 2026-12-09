import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schemas.investigation import MAX_ERROR_TEXT, InvestigationRequest

client = TestClient(app)


def test_schema_accepts_valid():
    assert InvestigationRequest(error_text="  boom ").error_text == "boom"


@pytest.mark.parametrize("text", ["", "   \n"])
def test_schema_rejects_empty(text):
    with pytest.raises(ValidationError):
        InvestigationRequest(error_text=text)


def test_schema_rejects_too_long():
    with pytest.raises(ValidationError):
        InvestigationRequest(error_text="x" * (MAX_ERROR_TEXT + 1))


def test_api_rejects_empty():
    assert client.post("/api/v1/investigations", json={"error_text": ""}).status_code == 422


def test_api_rejects_oversized_body():
    r = client.post("/api/v1/investigations", json={"error_text": "x" * 70_000})
    assert r.status_code == 413
