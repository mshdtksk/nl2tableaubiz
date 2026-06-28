"""Pluggable data sources behind a tiny common interface.

    list_columns(table) -> list[ColumnInfo]
    run_query(sql)      -> pandas.DataFrame

SnowflakeClient (snowflake_client.py) already satisfies this. CsvSource adds a
zero-credentials demo path that still exercises the real generated SQL by
executing it with DuckDB over an in-memory table.
"""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

import pandas as pd

from .schema import ColumnInfo


class DataSource(Protocol):
    def list_columns(self, table: str) -> list[ColumnInfo]: ...
    def run_query(self, sql: str) -> pd.DataFrame: ...


def _dtype_to_sql(dtype) -> str:
    s = str(dtype).lower()
    if "int" in s or "float" in s or "decimal" in s:
        return "NUMBER"
    if "date" in s or "time" in s:
        return "DATE"
    return "TEXT"


class CsvSource:
    """Demo source: a single CSV exposed under one table name, queried by DuckDB."""

    def __init__(self, csv_path: str | Path, table: str = "SALES"):
        self.table = table.upper()
        self.df = pd.read_csv(csv_path)
        self.df.columns = [c.upper() for c in self.df.columns]
        # Best-effort: turn obvious date columns into real dates.
        for col in self.df.columns:
            if "DATE" in col:
                self.df[col] = pd.to_datetime(self.df[col], errors="ignore")

    def list_columns(self, table: str) -> list[ColumnInfo]:
        return [ColumnInfo(name=c, data_type=_dtype_to_sql(dt))
                for c, dt in self.df.dtypes.items()]

    def run_query(self, sql: str) -> pd.DataFrame:
        import duckdb  # lazy: only needed for the demo path
        con = duckdb.connect()
        con.register(self.table, self.df)
        try:
            return con.execute(sql).fetch_df()
        finally:
            con.close()
