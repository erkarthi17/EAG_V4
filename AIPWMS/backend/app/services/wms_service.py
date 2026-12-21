from typing import Any

from app.database import OracleDatabase


class WmsService:
    def __init__(self, database: OracleDatabase) -> None:
        self.database = database

    def recent_order_activity(self, minutes: int = 60) -> list[dict[str, Any]]:
        return self.database.call_refcursor(
            "PKG_AIPWMS_MONITORING",
            "GET_RECENT_ORDER_ACTIVITY",
            minutes,
        )

    def allocation_shortages(self) -> list[dict[str, Any]]:
        return self.database.call_refcursor_no_args(
            "PKG_AIPWMS_MONITORING",
            "GET_ORDERS_WITH_ALLOCATION_SHORTAGES",
        )

    def order_allocation_details(self, order_id: str) -> list[dict[str, Any]]:
        return self.database.call_refcursor(
            "PKG_AIPWMS_ALLOCATION",
            "GET_ORDER_ALLOCATION_DETAILS",
            order_id.upper(),
        )

    def allocation_failure_analysis(self, order_id: str) -> list[dict[str, Any]]:
        return self.database.call_refcursor(
            "PKG_AIPWMS_ALLOCATION",
            "ANALYSE_ALLOCATION_FAILURE",
            order_id.upper(),
        )

    def allocation_history(self, order_id: str) -> list[dict[str, Any]]:
        return self.database.call_refcursor(
            "PKG_AIPWMS_ALLOCATION",
            "GET_ALLOCATION_HISTORY",
            order_id.upper(),
        )

    def reallocation_eligibility(self, order_id: str) -> list[dict[str, Any]]:
        return self.database.call_refcursor(
            "PKG_AIPWMS_ALLOCATION",
            "CHECK_REALLOCATION_ELIGIBILITY",
            order_id.upper(),
        )

    def interface_order_errors(self) -> list[dict[str, Any]]:
        return self.database.call_refcursor_no_args(
            "PKG_AIPWMS_INTERFACE",
            "GET_INTERFACE_FAILURES",
        )

    def interface_order_details(self, interface_header_id: str) -> list[dict[str, Any]]:
        return self.database.call_refcursor(
            "PKG_AIPWMS_INTERFACE",
            "GET_INTERFACE_ORDER_DETAILS",
            interface_header_id.upper(),
        )

    def interface_process_history(self, interface_header_id: str) -> list[dict[str, Any]]:
        return self.database.call_refcursor(
            "PKG_AIPWMS_INTERFACE",
            "GET_INTERFACE_PROCESS_HISTORY",
            interface_header_id.upper(),
        )

    def last_successful_interface_time(self, source_system: str) -> list[dict[str, Any]]:
        return self.database.call_refcursor(
            "PKG_AIPWMS_INTERFACE",
            "GET_LAST_SUCCESSFUL_INTERFACE_TIME",
            source_system.upper(),
        )

    def reprocessing_eligibility(self, interface_header_id: str) -> list[dict[str, Any]]:
        return self.database.call_refcursor(
            "PKG_AIPWMS_INTERFACE",
            "CHECK_REPROCESS_ELIGIBILITY",
            interface_header_id.upper(),
        )

    def operational_exceptions(self) -> list[dict[str, Any]]:
        return self.database.call_refcursor_no_args(
            "PKG_AIPWMS_MONITORING",
            "GET_OPERATIONAL_EXCEPTIONS",
        )
