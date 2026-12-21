from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import OracleSettings
from app.database import OracleDatabase
from app.services.wms_service import WmsService
from app.tools import ToolRegistry
from app.agents.supervisor_agent import (
    InvestigationRequest,
    InvestigationsStore,
    SupervisingAgent,
)
from app.config import LlmSettings
from app.llm.provider import create_llm_provider
from app.llm.gemini_provider import GeminiConfigurationError
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware

settings = OracleSettings()
llm_settings = LlmSettings()
database = OracleDatabase(settings)
wms = WmsService(database)
tool_registry = ToolRegistry(wms)
try:
    llm_provider = create_llm_provider(llm_settings)
except GeminiConfigurationError:
    llm_settings.llm_provider = "mock"
    llm_provider = create_llm_provider(llm_settings)
investigations = InvestigationsStore()
supervisor = SupervisingAgent(tool_registry, llm_provider=llm_provider)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    database.close()


app = FastAPI(title="AIPWMS", version="0.8.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/api/health/database")
def database_health() -> dict[str, str]:
    return database.health_check()


@app.get("/api/dashboard/summary")
def dashboard_summary() -> dict:
    try:
        recent_orders = wms.recent_order_activity(1440)
        shortages = wms.allocation_shortages()
        interface_errors = wms.interface_order_errors()
    except Exception:
        recent_orders = []
        shortages = []
        interface_errors = []

    states = investigations.all()
    return {
        "monitored_orders": len(recent_orders),
        "allocation_exceptions": len({
            record.get("order_id")
            for record in shortages
            if record.get("order_id")
        }),
        "generation_shortages": len(shortages),
        "interface_failures": len(interface_errors),
        "delayed_processing": len([
            record for record in interface_errors
            if record.get("message_status") == "PENDING"
        ]),
        "active_investigations": len([
            state for state in states
            if state.status == "RUNNING"
        ]),
        "recent_investigations": [
            {
                "investigation_id": state.investigation_id,
                "status": state.status,
                "objective": state.objective,
            }
            for state in states[:10]
        ],
    }


@app.get("/api/orders/{order_id}")
def get_order(order_id: str) -> dict:
    upper_order_id = order_id.upper()
    try:
        details = wms.order_allocation_details(upper_order_id)
        analysis = wms.allocation_failure_analysis(upper_order_id)
        history = wms.allocation_history(upper_order_id)
        eligibility = wms.reallocation_eligibility(upper_order_id)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Oracle order data is unavailable",
        ) from exc
    if not details and not analysis:
        raise HTTPException(status_code=404, detail="Order not found")
    return {
        "order_id": upper_order_id,
        "details": details,
        "analysis": analysis,
        "history": history,
        "eligibility": eligibility,
    }


@app.post("/api/investigations", status_code=202)
def create_investigation(request: InvestigationRequest) -> dict:
    state = supervisor.investigate(request)
    investigations.save(state)
    return {
        "investigation_id": state.investigation_id,
        "status": state.status,
    }


@app.get("/api/investigations/{investigation_id}")
def get_investigation(investigation_id: str) -> dict:
    state = investigations.get(investigation_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return state.model_dump()


@app.get("/api/investigations/{investigation_id}/trace")
def get_investigation_trace(investigation_id: str) -> dict:
    state = investigations.get(investigation_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return {
        "investigation_id": investigation_id,
        "trace": [event.model_dump() for event in state.trace],
    }


@app.get("/api/investigations/{investigation_id}/report")
def get_investigation_report(investigation_id: str) -> dict:
    state = investigations.get(investigation_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return state.report
