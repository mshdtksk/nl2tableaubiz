"""[2] VizSpec -> Snowflake SQL (fully deterministic).

Because step 1 already produced a validated structured spec, we never ask the
LLM to write SQL. We emit only SELECT, quote every identifier, and always cap
rows. The data is pre-aggregated here so the Tableau template can stay simple
(one row per group; the sheet just re-SUMs an already-aggregated value).
"""
from __future__ import annotations

from .schema import VizSpec

_AGG_SQL = {
    "SUM": "SUM", "AVG": "AVG", "MIN": "MIN", "MAX": "MAX",
    "COUNT": "COUNT", "COUNT_DISTINCT": "COUNT",
}


def _q(identifier: str) -> str:
    """Quote a Snowflake identifier, escaping embedded quotes."""
    return '"' + identifier.replace('"', '""') + '"'


def _literal(v) -> str:
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def _where(spec: VizSpec) -> str:
    clauses = []
    for f in spec.filters:
        col = _q(f.column)
        if f.op == "in":
            clauses.append(f"{col} IN ({', '.join(_literal(v) for v in f.values)})")
        elif f.op == "not_in":
            clauses.append(f"{col} NOT IN ({', '.join(_literal(v) for v in f.values)})")
        elif f.op == "between":
            clauses.append(f"{col} BETWEEN {_literal(f.values[0])} AND {_literal(f.values[1])}")
        elif f.op == "gte":
            clauses.append(f"{col} >= {_literal(f.values[0])}")
        elif f.op == "lte":
            clauses.append(f"{col} <= {_literal(f.values[0])}")
        elif f.op == "eq":
            clauses.append(f"{col} = {_literal(f.values[0])}")
    return (" WHERE " + " AND ".join(clauses)) if clauses else ""


def build_sql(spec: VizSpec, max_rows: int) -> str:
    select_parts = [f"{_q(d)} AS {_q(d)}" for d in spec.dimensions]
    for m in spec.measures:
        distinct = "DISTINCT " if m.agg == "COUNT_DISTINCT" else ""
        select_parts.append(f"{_AGG_SQL[m.agg]}({distinct}{_q(m.column)}) AS {_q(m.alias)}")

    sql = f"SELECT {', '.join(select_parts)} FROM {_q(spec.table)}"
    sql += _where(spec)
    if spec.dimensions:
        sql += " GROUP BY " + ", ".join(_q(d) for d in spec.dimensions)
        # Line charts read chronologically (axis ascending); bars rank by value.
        if spec.chart_type == "line":
            sql += " ORDER BY " + _q(spec.dimensions[0]) + " ASC"
        else:
            sql += " ORDER BY " + _q(spec.measures[0].alias) + " DESC"

    limit = min(spec.limit or max_rows, max_rows)
    sql += f" LIMIT {int(limit)}"
    return sql
