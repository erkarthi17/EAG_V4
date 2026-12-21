from app.services.wms_service import WmsService
from app.tools import ToolRegistry
import time
from app.tools import AgentTool, EmptyInput


class FakeWmsService(WmsService):
    def __init__(self) -> None:
        pass

    def recent_order_activity(self, minutes: int = 60):
        return [{"order_id": "SYN-ALLOC-001", "minutes": minutes}]

    def allocation_shortages(self):
        return [{"order_id": "SYN-ALLOC-001", "shortage_qty": 10}]

    def order_allocation_details(self, order_id: str):
        return [{"order_id": order_id}]

    def allocation_failure_analysis(self, order_id: str):
        return [{"order_id": order_id, "failure_reason": "INSUFFICIENT_AVAILABLE_STOCK"}]

    def allocation_history(self, order_id: str):
        return [{"order_id": order_id, "attempt_number": 2}]

    def reallocation_eligibility(self, order_id: str):
        return [{"order_id": order_id, "eligible": "Y"}]

    def interface_order_errors(self):
        return [{"interface_header_id": "IF-SYN-001"}]

    def last_successful_interface_time(self, source_system: str):
        return [{"source_system": source_system, "last_successful_time": "2026-12-20"}]

    def operational_exceptions(self):
        return [{"error_id": "ERR-SYN-001", "severity": "HIGH"}]

    def reprocessing_eligibility(self, interface_header_id: str):
        return [{"interface_header_id": interface_header_id, "eligible": "Y"}]

    def interface_order_details(self, interface_header_id: str):
        return [{"interface_header_id": interface_header_id, "message_status": "PROCESSING_ERROR"}]

    def interface_process_history(self, interface_header_id: str):
        return [{"interface_header_id": interface_header_id, "process_status": "FAILED"}]


def test_registry_contains_required_tools():
    registry = ToolRegistry(FakeWmsService())
    assert set(registry.tools) == {
        "get_recent_order_activity",
        "get_allocation_shortages",
        "get_order_allocation_details",
        "get_interface_order_details",
        "get_interface_order_errors",
        "get_last_successful_interface_time",
        "calculate_order_impact",
        "check_reprocessing_eligibility",
    }


def test_valid_order_tool_returns_combined_records():
    registry = ToolRegistry(FakeWmsService())
    result = registry.execute(
        "get_order_allocation_details",
        {"order_id": "syn-alloc-001"},
        "ALLOCATION_AGENT",
        "INV-TEST",
    )
    assert result.status == "SUCCESS"
    assert result.records[0]["order_id"] == "syn-alloc-001"


def test_invalid_arguments_are_rejected():
    registry = ToolRegistry(FakeWmsService())
    result = registry.execute(
        "get_order_allocation_details",
        {"order_id": ""},
        "ALLOCATION_AGENT",
        "INV-TEST",
    )
    assert result.status == "ERROR"
    assert result.error == "invalid_tool_arguments"


def test_permission_restriction_is_enforced():
    registry = ToolRegistry(FakeWmsService())
    result = registry.execute(
        "get_allocation_shortages",
        {},
        "INTERFACE_MONITORING_AGENT",
        "INV-TEST",
    )
    assert result.status == "ERROR"
    assert result.error == "tool_not_allowed"


def test_repeat_tool_call_limit():
    registry = ToolRegistry(FakeWmsService())
    arguments = {"order_id": "SYN-ALLOC-001"}
    for _ in range(2):
        result = registry.execute(
            "get_order_allocation_details",
            arguments,
            "ALLOCATION_AGENT",
            "INV-REPEAT",
        )
    assert result.status == "SUCCESS"
    result = registry.execute(
        "get_order_allocation_details",
        arguments,
        "ALLOCATION_AGENT",
        "INV-REPEAT",
    )
    assert result.status == "ERROR"
    assert result.error == "repeat_tool_call_limit"


def test_tool_execution_timeout():
    def slow_handler(_args):
        time.sleep(0.2)
        return [{"status": "late"}]

    registry = ToolRegistry(FakeWmsService())
    registry.register(
        AgentTool(
            "slow_tool",
            "Test timeout handling.",
            EmptyInput,
            slow_handler,
            ("ALLOCATION_AGENT",),
        )
    )
    result = registry.execute(
        "slow_tool",
        {},
        "ALLOCATION_AGENT",
        "INV-TIMEOUT",
        timeout_seconds=0.05,
    )
    assert result.status == "ERROR"
    assert result.error == "tool_execution_timeout"
