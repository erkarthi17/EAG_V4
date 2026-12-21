from app.agents.allocation_agent import AllocationAgent
from app.agents.interface_agent import InterfaceMonitoringAgent
from app.agents.agent_registry import AgentRegistry
from app.tools import ToolRegistry
from app.services.wms_service import WmsService


class FakeWmsService(WmsService):
    def __init__(self) -> None:
        pass

    def recent_order_activity(self, minutes: int = 60):
        return [{"order_id": "SYN-ALLOC-001"}]

    def allocation_shortages(self):
        return [{
            "order_id": "SYN-ALLOC-001",
            "sku": "SKU-LOW-STOCK",
            "shortage_qty": 10,
            "shortage_status": "OPEN",
        }]

    def order_allocation_details(self, order_id: str):
        return [{"order_id": order_id, "order_status": "SHORTAGE", "sku": "SKU-LOW-STOCK"}]

    def allocation_failure_analysis(self, order_id: str):
        return [{"order_id": order_id, "failure_reason": "INSUFFICIENT_AVAILABLE_STOCK"}]

    def allocation_history(self, order_id: str):
        return [{"order_id": order_id, "attempt_number": 2, "allocation_status": "FAILED"}]

    def reallocation_eligibility(self, order_id: str):
        return [{"order_id": order_id, "eligible": "Y", "eligibility_reason": "RETRY_SUBJECT_TO_AVAILABLE_STOCK"}]

    def interface_order_errors(self):
        return [{"interface_header_id": "IF-SYN-002", "message_status": "PROCESSING_ERROR"}]

    def interface_order_details(self, interface_header_id: str):
        return [{"interface_header_id": interface_header_id, "message_status": "PROCESSING_ERROR", "error_code": "CONN_TIMEOUT"}]

    def interface_process_history(self, interface_header_id: str):
        return [{"interface_header_id": interface_header_id, "process_status": "FAILED", "process_name": "SEND_TO_WMS"}]

    def reprocessing_eligibility(self, interface_header_id: str):
        return [{"interface_header_id": interface_header_id, "eligible": "Y", "failed_attempts": 1}]

    def last_successful_interface_time(self, source_system: str):
        return [{"source_system": source_system, "last_successful_time": "2026-12-20"}]


def test_agent_registry_lists_specialist_agents():
    registry = ToolRegistry(FakeWmsService())
    agents = AgentRegistry()
    agents.register(AllocationAgent(registry))
    agents.register(InterfaceMonitoringAgent(registry))

    assert agents.names() == ["ALLOCATION_AGENT", "INTERFACE_MONITORING_AGENT"]
    assert agents.get("ALLOCATION_AGENT").name == "ALLOCATION_AGENT"


def test_allocation_agent_identifies_shortage_and_returns_trace():
    agent = AllocationAgent(ToolRegistry(FakeWmsService()))
    result = agent.investigate("SYN-ALLOC-001", "INV-TEST")

    assert result.status == "COMPLETED"
    assert result.findings["likely_failure_reason"] == "INSUFFICIENT_AVAILABLE_STOCK"
    assert result.findings["reallocation_eligible"] is True
    assert [event.activity for event in result.trace] == [
        "AGENT_STARTED",
        "TOOL_CALL",
        "TOOL_CALL",
        "AGENT_COMPLETED",
    ]


def test_interface_agent_identifies_transient_failure_and_returns_trace():
    agent = InterfaceMonitoringAgent(ToolRegistry(FakeWmsService()))
    result = agent.investigate("IF-SYN-002", "INV-TEST")

    assert result.status == "COMPLETED"
    assert result.findings["error_code"] == "CONN_TIMEOUT"
    assert result.findings["reprocessing_eligible"] is True
    assert [event.activity for event in result.trace] == [
        "AGENT_STARTED",
        "TOOL_CALL",
        "TOOL_CALL",
        "AGENT_COMPLETED",
    ]


def test_allocation_agent_rejects_invalid_order_id():
    agent = AllocationAgent(ToolRegistry(FakeWmsService()))
    result = agent.investigate("", "INV-INVALID")

    assert result.status == "FAILED"
    assert result.error == "invalid_order_id"
