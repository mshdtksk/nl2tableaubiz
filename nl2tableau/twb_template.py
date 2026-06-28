"""Best-effort .twb (Tableau workbook XML) generator for starter templates.

Grounded in the documented .twb structure (workbook > datasources > worksheets
> dashboards). It wires a hyper extract with the pipeline's placeholder columns
(DIM1/DIM2/MEAS1/MEAS2) and bakes in a theme's primary mark color.

⚠️ HONESTY NOTE: a hand-authored .twb is version-sensitive. This output is a
SCAFFOLD, not a guaranteed-valid workbook. Open each generated .twbx once in
Tableau Desktop to validate/repair/beautify and re-save. If Tableau refuses to
open it, connect to templates/_seed/seed.csv and build the sheet by hand — the
placeholder-column contract is the only thing that must hold.

We keep the literal token ``{{TITLE}}`` in the title so the runtime fill
(workbook.fill_twb) can substitute it per request.
"""
from __future__ import annotations

from .theme import Theme

# Stable datasource id so worksheet field references resolve.
DS = "federated.nl2tableau"
# Where packager.py keeps the extract inside the .twbx (must match make_templates).
HYPER_REL = "Data/data.hyper"
HYPER_TABLE = "Extract"     # matches extract.HYPER_TABLE / pantab table name

# Fields each chart type binds (against placeholder columns).
_FIELDS = {
    "bar":  {"dims": [("DIM1", "string")], "meas": [("MEAS1", "real")]},
    "line": {"dims": [("DIM1", "string")], "meas": [("MEAS1", "real")]},
    "kpi":  {"dims": [], "meas": [("MEAS1", "real")]},
}
_MARK = {"bar": "Bar", "line": "Line", "kpi": "Text"}


def _columns_xml(dims, meas) -> str:
    out = []
    for name, dt in dims:
        out.append(f"      <column datatype='{dt}' name='[{name}]' "
                   f"role='dimension' type='nominal' />")
    for name, dt in meas:
        out.append(f"      <column datatype='{dt}' name='[{name}]' "
                   f"role='measure' type='quantitative' />")
    return "\n".join(out)


def _metadata_xml(dims, meas) -> str:
    recs = []
    for name, dt in [*dims, *meas]:
        local = "real" if dt == "real" else "string"
        agg = "Sum" if dt == "real" else "Count"
        recs.append(
            "      <metadata-record class='column'>\n"
            f"        <remote-name>{name}</remote-name>\n"
            f"        <local-name>[{name}]</local-name>\n"
            f"        <parent-name>[{HYPER_TABLE}]</parent-name>\n"
            f"        <remote-alias>{name}</remote-alias>\n"
            f"        <local-type>{local}</local-type>\n"
            f"        <aggregation>{agg}</aggregation>\n"
            "      </metadata-record>")
    return "\n".join(recs)


def _datasource_xml(dims, meas) -> str:
    return f"""  <datasources>
    <datasource caption='Extract' inline='true' name='{DS}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='data' name='hyper.nl2tableau'>
            <connection class='hyper' dbname='{HYPER_REL}' schema='public'
                        tablename='{HYPER_TABLE}' />
          </named-connection>
        </named-connections>
        <relation name='{HYPER_TABLE}' table='[public].[{HYPER_TABLE}]' type='table' />
      </connection>
{_columns_xml(dims, meas)}
      <metadata-records>
{_metadata_xml(dims, meas)}
      </metadata-records>
    </datasource>
  </datasources>"""


def _shelf_dim(name: str) -> str:
    return f"[{DS}].[none:{name}:nk]"


def _shelf_meas(name: str) -> str:
    return f"[{DS}].[sum:{name}:qk]"


def _worksheet_xml(chart_type: str, theme: Theme, dims, meas, sheet: str) -> str:
    deps = []
    for name, dt in dims:
        deps.append(f"          <column datatype='{dt}' name='[{name}]' "
                    f"role='dimension' type='nominal' />")
    for name, dt in meas:
        deps.append(f"          <column datatype='{dt}' name='[{name}]' "
                    f"role='measure' type='quantitative' />")
    deps_xml = "\n".join(deps)

    if chart_type == "kpi":
        rows, cols = "", ""
        encodings = f"            <text column='{_shelf_meas(meas[0][0])}' />"
    elif chart_type == "line":
        rows = f"        <rows>{_shelf_meas(meas[0][0])}</rows>"
        cols = f"        <cols>{_shelf_dim(dims[0][0])}</cols>"
        encodings = ""
    else:  # bar
        rows = f"        <rows>{_shelf_dim(dims[0][0])}</rows>"
        cols = f"        <cols>{_shelf_meas(meas[0][0])}</cols>"
        encodings = ""

    return f"""    <worksheet name='{sheet}'>
      <table>
        <view>
          <datasources>
            <datasource caption='Extract' name='{DS}' />
          </datasources>
          <datasource-dependencies datasource='{DS}'>
{deps_xml}
          </datasource-dependencies>
        </view>
{rows}
{cols}
        <panes>
          <pane>
            <view>
              <breakdown value='auto' />
            </view>
            <mark class='{_MARK[chart_type]}' />
            <encodings>
{encodings}
            </encodings>
            <style>
              <style-rule element='mark'>
                <format attr='mark-color' value='{theme.primary}' />
              </style-rule>
            </style>
          </pane>
        </panes>
      </table>
    </worksheet>"""


def _dashboard_xml(sheet: str) -> str:
    return f"""  <dashboards>
    <dashboard name='Dashboard'>
      <style />
      <size maxheight='800' maxwidth='1000' minheight='800' minwidth='1000' />
      <zones>
        <zone h='100000' w='100000' x='0' y='0' type='layout-basic'>
          <zone h='90000' w='100000' x='0' y='10000' name='{sheet}' type='worksheet' />
          <zone h='10000' w='100000' x='0' y='0' type='title' />
        </zone>
      </zones>
    </dashboard>
  </dashboards>"""


def build_twb(chart_type: str, theme: Theme) -> str:
    """Return a full .twb XML string for one chart type, themed."""
    if chart_type not in _FIELDS:
        raise ValueError(f"Unsupported chart type: {chart_type}")
    spec = _FIELDS[chart_type]
    dims, meas = spec["dims"], spec["meas"]
    # Sheet title carries the runtime token.
    sheet = "{{TITLE}}"

    return (
        "<?xml version='1.0' encoding='utf-8'?>\n"
        "<workbook source-build='2023.1' source-platform='win' version='18.1' "
        "xmlns:user='http://www.tableausoftware.com/xml/user'>\n"
        "  <preferences>\n"
        f"    <color-palette name='nl2tableau {theme.name}' type='regular'>\n"
        + "".join(f"      <color>{c}</color>\n" for c in theme.palette)
        + "    </color-palette>\n"
        "  </preferences>\n"
        f"{_datasource_xml(dims, meas)}\n"
        "  <worksheets>\n"
        f"{_worksheet_xml(chart_type, theme, dims, meas, sheet)}\n"
        "  </worksheets>\n"
        f"{_dashboard_xml(sheet)}\n"
        "</workbook>\n"
    )
