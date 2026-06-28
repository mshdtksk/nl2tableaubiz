"""Structured representation of a requested visualization.

The LLM only ever produces a VizSpec (step 1). Everything downstream is
deterministic, which keeps the risky/free-form part small and auditable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

ChartType = Literal["bar", "line", "kpi"]
Agg = Literal["SUM", "AVG", "MIN", "MAX", "COUNT", "COUNT_DISTINCT"]
FilterOp = Literal["in", "not_in", "between", "gte", "lte", "eq"]


@dataclass
class ColumnInfo:
    """One column as reported by Snowflake INFORMATION_SCHEMA."""
    name: str
    data_type: str

    @property
    def is_numeric(self) -> bool:
        t = self.data_type.upper()
        return any(k in t for k in ("INT", "NUMBER", "DECIMAL", "FLOAT", "REAL", "DOUBLE"))


@dataclass
class Measure:
    column: str
    agg: Agg = "SUM"

    @property
    def alias(self) -> str:
        return f"{self.agg}_{self.column}".upper()


@dataclass
class Filter:
    column: str
    op: FilterOp
    values: list = field(default_factory=list)


@dataclass
class VizSpec:
    """The full, validated description of one dashboard sheet."""
    chart_type: ChartType
    title: str
    table: str
    dimensions: list[str] = field(default_factory=list)   # group-by columns
    measures: list[Measure] = field(default_factory=list)  # aggregated columns
    filters: list[Filter] = field(default_factory=list)
    limit: int | None = None

    def validate(self, columns: list[ColumnInfo]) -> None:
        """Fail fast if the LLM referenced columns that don't exist."""
        known = {c.name.upper() for c in columns}
        referenced = (
            [*self.dimensions]
            + [m.column for m in self.measures]
            + [f.column for f in self.filters]
        )
        unknown = [c for c in referenced if c.upper() not in known]
        if unknown:
            raise ValueError(f"VizSpec references unknown columns: {unknown}")
        if self.chart_type in ("bar", "line") and not self.dimensions:
            raise ValueError(f"{self.chart_type} chart requires at least one dimension")
        if not self.measures:
            raise ValueError("VizSpec requires at least one measure")
