from app.agents.supervisor_agent import InvestigationRequest, InvestigationsStore, SupervisingAgent
from app.services.wms_service import WmsService
from app.tools import ToolRegistry
from app.llm.mock_provider import MockLlmProvider


class FakeWmsService(WmsService):
    def __init__(self) -> None:
        pass

    def order_allocation_details(self, order_id: str):
        return [{"order_id": order_id, "order_status": "SHORTAGE", "sku": "SKU-LOW-STOCK"}]

    def allocation_failure_analysis(self, order_id: str):
        return [{"order_id": order_id, "failure_reason": "INSUFFICIENT_AVAILABLE_STOCK"}]

    def allocation_history(self, order_id: str):
        return [{"order_id": order_id, "allocation_status": "FAILED"}]

    def reallocation_eligibility(self, order_id: str):
        return [{"order_id": order_id, "eligible": "Y"}]

    def allocation_shortages(self):
        return [{"order_id": "SYN-ALLOC-001", "shortage_qty": 10}]

    def interface_order_details(self, interface_header_id: str):
        return [{"interface_header_id": interface_header_id, "error_code": "CONN_TIMEOUT"}]

    def interface_process_history(self, interface_header_id: str):
        return [{"interface_header_id": interface_header_id, "process_status": "FAILED"}]

    def reprocessing_eligibility(self, interface_header_id: str):
        return [{"interface_header_id": interface_header_id, "eligible": "Y", "failed_attempts": 1}]


def test_allocation_investigation_delegates_once():
    supervisor = SupervisingAgent(ToolRegistry(FakeWmsService()))
    request = InvestigationRequest(
        objective="allocation",
        order_id="SYN-ALLOC-001",
    )
    state = supervisor.investigate(request)

    assert state.status == "COMPLETED"
    assert set(state.agent_results) == {"ALLOCATION_AGENT"}
    assert state.report["affected_order"] == "SYN-ALLOC-001"
    assert "INSUFFICIENT_AVAILABLE_STOCK" in state.report["root_cause_assessment"]
    assert any(event.activity == "AGENT_SELECTED" for event in state.trace)
    assert any(event.activity == "INVESTIGATION_COMPLETED" for event in state.trace)


def test_interface_investigation_delegates_once():
    supervisor = SupervisingAgent(ToolRegistry(FakeWmsService()))
    request = InvestigationRequest(
        objective="interface",
        interface_header_id="IF-SYN-002",
    )
    state = supervisor.investigate(request)

    assert state.status == "COMPLETED"
    assert set(state.agent_results) == {"INTERFACE_MONITORING_AGENT"}
    assert state.report["affected_interface"] == "IF-SYN-002"
    assert "CONN_TIMEOUT" in state.report["root_cause_assessment"]


def test_cross_module_investigation_delegates_both_agents():
    supervisor = SupervisingAgent(ToolRegistry(FakeWmsService()))
    request = InvestigationRequest(
        objective="cross-module",
        order_id="SYN-ALLOC-001",
        interface_header_id="IF-SYN-002",
    )
    state = supervisor.investigate(request)

    assert state.status == "COMPLETED"
    assert set(state.agent_results) == {
        "ALLOCATION_AGENT",
        "INTERFACE_MONITORING_AGENT",
    }
    assert state.iteration == 2


def test_iteration_limit_stops_cross_module_at_first_agent():
    supervisor = SupervisingAgent(ToolRegistry(FakeWmsService()))
    request = InvestigationRequest(
        objective="cross-module",
        order_id="SYN-ALLOC-001",
        interface_header_id="IF-SYN-002",
        max_iterations=1,
    )
    state = supervisor.investigate(request)

    assert state.status == "LIMIT_REACHED"
    assert set(state.agent_results) == {"ALLOCATION_AGENT"}
    assert state.iteration == 1


def test_history_and_store_preserve_supervisor_state():
    supervisor = SupervisingAgent(ToolRegistry(FakeWmsService()))
    request = InvestigationRequest(
        objective="allocation",
        order_id="SYN-ALLOC-001",
    )
    state = supervisor.investigate(request)
    store = InvestigationsStore()
    store.save(state)

    assert store.get(state.investigation_id) == state
    assert state.history[0]["event"] == "INVESTIGATION_STARTED"
    assert state.history[-1]["event"] == "REPORT_GENERATED"


def test_supervisor_makes_two_mock_llm_calls_and_preserves_history():
    supervisor = SupervisingAgent(
        ToolRegistry(FakeWmsService()),
        llm_provider=MockLlmProvider(),
    )
    request = InvestigationRequest(
        objective="allocation",
        order_id="SYN-ALLOC-001",
    )
    state = supervisor.investigate(request)

    assert len(state.llm_calls) == 2
    assert [call["stage"] for call in state.llm_calls] == [
        "planning",
        "final_report",
    ]
    assert state.llm_calls[0]["status"] == "SUCCESS"
    assert state.llm_calls[1]["status"] == "SUCCESS"


def test_invalid_cross_module_request_requires_both_ids():
    try:
        InvestigationRequest(
            objective="cross-module",
            order_id="SYN-ALLOC-001",
        )
    except Exception as exc:
        assert "interface_header_id is required" in str(exc)
    else:
        raise AssertionError("cross-module request should require interface_header_id")
