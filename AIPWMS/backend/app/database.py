from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from typing import Any

try:
    import oracledb
except ImportError:  # pragma: no cover - handled with a safe configuration error
    oracledb = None

from app.config import OracleSettings

logger = logging.getLogger(__name__)


class OracleDatabaseError(RuntimeError):
    pass


class OracleDatabase:
    def __init__(self, settings: OracleSettings) -> None:
        self.settings = settings
        self._pool: oracledb.ConnectionPool | None = None

    def initialize(self) -> None:
        if self._pool is not None:
            return
        if oracledb is None:
            raise OracleDatabaseError(
                "python-oracledb is not installed"
            )
        if not self.settings.oracle_password:
            raise OracleDatabaseError("ORACLE_PASSWORD is not configured")

        oracledb.defaults.thick_mode = False
        self._pool = oracledb.create_pool(
            user=self.settings.oracle_user,
            password=self.settings.oracle_password,
            dsn=self.settings.dsn,
            min=self.settings.oracle_pool_min,
            max=self.settings.oracle_pool_max,
            increment=self.settings.oracle_pool_increment,
        )

    def close(self) -> None:
        if self._pool is not None:
            self._pool.close()
            self._pool = None

    @contextmanager
    def connection(self) -> Iterator[oracledb.Connection]:
        if self._pool is None:
            self.initialize()
        try:
            with self._pool.acquire() as connection:
                yield connection
        except Exception as exc:
            logger.exception("Oracle database operation failed")
            raise OracleDatabaseError("Oracle database operation failed") from exc

    def health_check(self) -> dict[str, Any]:
        try:
            with self.connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1 FROM DUAL")
                    cursor.fetchone()
            return {"status": "healthy", "database": "available"}
        except OracleDatabaseError:
            return {"status": "unhealthy", "database": "unavailable"}

    def call_refcursor(
        self,
        package: str,
        procedure: str,
        *bind_values: Any,
    ) -> list[dict[str, Any]]:
        with self.connection() as connection:
            with connection.cursor() as cursor:
                with connection.cursor() as ref_cursor:
                    cursor.callproc(
                        f"{package}.{procedure}",
                        [*bind_values, ref_cursor],
                    )
                    if ref_cursor.description is None:
                        return []
                    columns = [item[0].lower() for item in ref_cursor.description]
                    return [
                        {
                            column: self._serialize(value)
                            for column, value in zip(columns, row)
                        }
                        for row in ref_cursor.fetchall()
                    ]

    def call_refcursor_no_args(
        self,
        package: str,
        procedure: str,
    ) -> list[dict[str, Any]]:
        return self.call_refcursor(package, procedure)

    @staticmethod
    def _serialize(value: Any) -> Any:
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, bytes):
            return value.decode("utf-8", errors="replace")
        return value
