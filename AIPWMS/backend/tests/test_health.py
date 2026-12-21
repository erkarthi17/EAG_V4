from fastapi.testclient import TestClient

from app.main import app
import app.main as main_module
from app.agents.supervisor_agent import SupervisingAgent
from app.tools import ToolRegistry
from app.services.wms_service import WmsService


class ApiFakeWms(WmsService):
    def __init__(self) -> None:
        pass

    def order_allocation_details(self, order_id):
        return [{"order_id": order_id}]

    def allocation_failure_analysis(self, order_id):
        return [{"order_id": order_id, "failure_reason": "INSUFFICIENT_AVAILABLE_STOCK"}]

    def allocation_history(self, order_id):
        return [{"order_id": order_id, "allocation_status": "FAILED"}]

    def reallocation_eligibility(self, order_id):
        return [{"order_id": order_id, "eligible": "Y"}]

    def allocation_shortages(self):
        return [{"order_id": "SYN-ALLOC-001", "shortage_qty": 10}]


def test_application_health(monkeypatch):
    monkeypatch.setattr("app.main.database.health_check", lambda: {
        "status": "healthy",
        "database": "available",
    })
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}

        response = client.get("/api/health/database")
        assert response.status_code == 200
        assert response.json()["database"] == "available"


def test_investigation_endpoints(monkeypatch):
    fake_supervisor = SupervisingAgent(ToolRegistry(ApiFakeWms()))
    monkeypatch.setattr(main_module, "supervisor", fake_supervisor)
    main_module.investigations = __import__(
        "app.agents.supervisor_agent",
        fromlist=["InvestigationsStore"],
    ).InvestigationsStore()

    with TestClient(app) as client:
        response = client.post(
            "/api/investigations",
            json={
                "objective": "allocation",
                "order_id": "SYN-ALLOC-001",
            },
        )
        assert response.status_code == 202
        investigation_id = response.json()["investigation_id"]

        response = client.get(f"/api/investigations/{investigation_id}")
        assert response.status_code == 200
        assert response.json()["objective"] == "allocation"

        response = client.get(f"/api/investigations/{investigation_id}/trace")
        assert response.status_code == 200
        assert response.json()["trace"]

        response = client.get(f"/api/investigations/{investigation_id}/report")
        assert response.status_code == 200
        assert response.json()["status"] in {"COMPLETED", "LIMIT_REACHED"}
