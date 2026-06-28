"""nl2tableau — natural language to a publishable Tableau Public .twbx.

Pipeline (see pipeline.run):
    [1] intent   : NL + live schema      -> VizSpec        (LLM, structured)
    [2] sql_gen  : VizSpec + schema       -> SQL           (deterministic)
    [3] snowflake: SQL                     -> DataFrame     (read-only)
    [4] extract  : DataFrame               -> data.hyper    (pantab)
    [5] workbook : template .twbx + spec   -> filled .twb
        packager : filled .twb + data.hyper-> dashboard.twbx

Publishing to Tableau Public is intentionally NOT automated here — open the
produced .twbx in Tableau Public Desktop and "Save to Tableau Public".
"""

from .schema import VizSpec, Measure, Filter, ColumnInfo

__all__ = ["VizSpec", "Measure", "Filter", "ColumnInfo"]
