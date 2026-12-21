import json

import pytest

from app.llm.base import LlmProvider, LlmResponse
from app.llm.mock_provider import MockLlmProvider
from app.llm.report import InvestigationReport
from app.llm.provider import create_llm_provider
from app.config import LlmSettings


def test_mock_provider_is_deterministic():
    provider = MockLlmProvider()
    first = provider.generate([{
        "role": "user",
        "content": "Plan allocation evidence",
    }])
    second = provider.generate([{
        "role": "user",
        "content": "Plan allocation evidence",
    }])
    assert first.text == second.text
    assert first.provider == "mock"


def test_mock_provider_generates_valid_structured_report():
    provider = MockLlmProvider()
    response = provider.generate([{
        "role": "user",
        "content": (
            "Generate final report from evidence. EVIDENCE_JSON:"
            '{"evidence":{"allocation":[{"order_id":"SYN-ALLOC-001","failure_reason":"INSUFFICIENT_AVAILABLE_STOCK"}],"interface":[]},'
            '"operational_impact":"Human review required.","reallocation_eligible":true,"reprocessing_eligible":false}'
        ),
    }])
    report = InvestigationReport.model_validate_json(response.text)
    assert report.affected_orders == ["SYN-ALLOC-001"]
    assert "INSUFFICIENT_AVAILABLE_STOCK" in report.detected_exceptions
    assert report.recovery_eligibility.reallocation is True


def test_provider_factory_defaults_to_mock():
    provider = create_llm_provider(LlmSettings(llm_provider="mock"))
    assert isinstance(provider, MockLlmProvider)


def test_report_rejects_missing_required_fields():
    with pytest.raises(Exception):
        InvestigationReport.model_validate({"evidence": []})
