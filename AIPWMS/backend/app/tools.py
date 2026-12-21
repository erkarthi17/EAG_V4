from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from typing import Any

from pydantic import BaseModel, Field

from app.database import OracleDatabaseError
from app.services.wms_service import WmsService


class ToolResult(BaseModel):
    status: str
    records: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None


class MinutesInput(BaseModel):
    minutes: int = Field(default=60, ge=1, le=1440)


class OrderIdInput(BaseModel):
    order_id: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")


class InterfaceIdInput(BaseModel):
    interface_header_id: str = Field(
        min_length=1,
        max_length=40,
        pattern=r"^[A-Za-z0-9_-]+$",
    )


class SourceSystemInput(BaseModel):
    source_system: str = Field(
        min_length=1,
        max_length=40,
        pattern=r"^[A-Za-z0-9_-]+$",
    )


class EmptyInput(BaseModel):
    pass


class AgentTool:
    def __init__(
        self,
        name: str,
        description: str,
        input_model: type[BaseModel],
        handler: Callable[[dict[str, Any]], list[dict[str, Any]]],
        allowed_agents: tuple[str, ...],
    ) -> None:
        self.name = name
        self.description = description
        self.input_model = input_model
        self.handler = handler
        self.allowed_agents = frozenset(allowed_agents)

    def execute(self, arguments: dict[str, Any], agent_name: str) -> ToolResult:
        if agent_name not in self.allowed_agents:
            return ToolResult(status="ERROR", error="tool_not_allowed")
        try:
            validated = self.input_model.model_validate(arguments)
            records = self.handler(validated.model_dump())
            return ToolResult(status="SUCCESS", records=records)
        except OracleDatabaseError:
            return ToolResult(status="ERROR", error="database_operation_failed")
        except Exception:
            return ToolResult(status="ERROR", error="invalid_tool_arguments")


class ToolRegistry:
    def __init__(self, wms: WmsService) -> None:
        self.tools: dict[str, AgentTool] = {}
        self._repeat_calls: defaultdict[tuple[str, str, str, str], int] = defaultdict(int)

        self.register(
            AgentTool(
                "get_recent_order_activity",
                "Retrieve order activity updated within a configurable window.",
                MinutesInput,
                lambda args: wms.recent_order_activity(args["minutes"]),
                ("SUPERVISOR", "ALLOCATION_AGENT", "INTERFACE_MONITORING_AGENT"),
            )
        )
        self.register(
            AgentTool(
                "get_allocation_shortages",
                "Retrieve open allocation shortages from Oracle.",
                EmptyInput,
                lambda _args: wms.allocation_shortages(),
                ("SUPERVISOR", "ALLOCATION_AGENT"),
            )
        )
        self.register(
            AgentTool(
                "get_order_allocation_details",
                "Retrieve order, line, stock-failure, and reallocation evidence.",
                OrderIdInput,
                lambda args: wms.order_allocation_details(args["order_id"])
                + wms.allocation_failure_analysis(args["order_id"])
                + wms.allocation_history(args["order_id"])
                + wms.reallocation_eligibility(args["order_id"]),
                ("SUPERVISOR", "ALLOCATION_AGENT"),
            )
        )
        self.register(
            AgentTool(
                "get_interface_order_details",
                "Retrieve interface header, line, and error evidence.",
                InterfaceIdInput,
                lambda args: wms.interface_order_details(args["interface_header_id"])
                + wms.interface_process_history(args["interface_header_id"]),
                ("SUPERVISOR", "INTERFACE_MONITORING_AGENT"),
            )
        )
        self.register(
            AgentTool(
                "get_interface_order_errors",
                "Retrieve failed interface orders and process errors.",
                EmptyInput,
                lambda _args: wms.interface_order_errors(),
                ("SUPERVISOR", "INTERFACE_MONITORING_AGENT"),
            )
        )
        self.register(
            AgentTool(
                "get_last_successful_interface_time",
                "Retrieve the latest successful interface time for a source system.",
                SourceSystemInput,
                lambda args: wms.last_successful_interface_time(args["source_system"]),
                ("SUPERVISOR", "INTERFACE_MONITORING_AGENT"),
            )
        )
        self.register(
            AgentTool(
                "calculate_order_impact",
                "Combine allocation details and open shortages for an order.",
                OrderIdInput,
                lambda args: wms.order_allocation_details(args["order_id"])
                + wms.allocation_failure_analysis(args["order_id"])
                + wms.operational_exceptions(),
                ("SUPERVISOR", "ALLOCATION_AGENT"),
            )
        )
        self.register(
            AgentTool(
                "check_reprocessing_eligibility",
                "Check PL/SQL-controlled reprocessing eligibility for an interface message.",
                InterfaceIdInput,
                lambda args: wms.reprocessing_eligibility(args["interface_header_id"]),
                ("SUPERVISOR", "INTERFACE_MONITORING_AGENT"),
            )
        )

    def register(self, tool: AgentTool) -> None:
        self.tools[tool.name] = tool

    def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        agent_name: str,
        investigation_id: str = "NONE",
        timeout_seconds: float = 10.0,
    ) -> ToolResult:
        tool = self.tools.get(tool_name)
        if tool is None:
            return ToolResult(status="ERROR", error="unknown_tool")

        canonical_arguments = str(sorted(arguments.items()))
        repeat_key = (investigation_id, agent_name, tool_name, canonical_arguments)
        self._repeat_calls[repeat_key] += 1
        if self._repeat_calls[repeat_key] > 2:
            return ToolResult(status="ERROR", error="repeat_tool_call_limit")

        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(tool.execute, arguments, agent_name)
        try:
            return future.result(timeout=timeout_seconds)
        except TimeoutError:
            return ToolResult(status="ERROR", error="tool_execution_timeout")
        finally:
            executor.shutdown(wait=False, cancel_futures=True)
