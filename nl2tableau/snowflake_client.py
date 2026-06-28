"""[2] Snowflake access: schema introspection + read-only query execution.

Safety: connect with a read-only role (config), and only ever run the SELECT
produced by sql_gen. Nothing here issues DML/DDL.
"""
from __future__ import annotations

import pandas as pd

from .schema import ColumnInfo


class SnowflakeClient:
    def __init__(self, cfg: dict):
        self._cfg = cfg

    def _connect(self):
        import snowflake.connector  # lazy: demo mode doesn't need the connector
        return snowflake.connector.connect(
            account=self._cfg["account"],
            user=self._cfg["user"],
            password=self._cfg.get("password"),
            authenticator=self._cfg.get("authenticator", "snowflake"),
            role=self._cfg["role"],
            warehouse=self._cfg["warehouse"],
            database=self._cfg["database"],
            schema=self._cfg["schema"],
        )

    def list_columns(self, table: str) -> list[ColumnInfo]:
        sql = (
            "SELECT column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position"
        )
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(sql, (self._cfg["schema"].upper(), table.upper()))
            return [ColumnInfo(name=r[0], data_type=r[1]) for r in cur.fetchall()]

    def run_query(self, sql: str) -> pd.DataFrame:
        if not sql.lstrip().upper().startswith("SELECT"):
            raise ValueError("Refusing to run non-SELECT statement.")
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetch_pandas_all()
