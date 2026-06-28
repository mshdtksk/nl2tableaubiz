"""nl2tableau — Streamlit UI.

    streamlit run app.py

Two ways to describe a dashboard:
  - Natural language  (needs an LLM key in config.yaml / env)
  - Manual builder    (works fully offline in demo mode)

Both produce the same VizSpec, then: SQL -> data -> themed preview -> .twbx.
Publishing stays manual: open the .twbx in Tableau Public Desktop and
"Save to Tableau Public".
"""
from __future__ import annotations

import os
from pathlib import Path

import streamlit as st

from nl2tableau import pipeline
from nl2tableau.schema import Filter, Measure, VizSpec
from nl2tableau.preview import build_preview
from nl2tableau.theme import DEFAULT_THEME, THEMES, slug

st.set_page_config(page_title="nl2tableau", page_icon="📊", layout="wide")

DEFAULT_CFG = {
    "source": "demo",
    "demo": {"csv_path": "data/sample_sales.csv", "table": "SALES"},
    "guardrails": {"max_rows": 1_000_000, "allowed_tables": []},
    "templates_dir": "templates",
    "output_dir": "dist",
    "llm": {"provider": "anthropic", "model": "claude-opus-4-8",
            "api_key": os.environ.get("ANTHROPIC_API_KEY", "")},
}


@st.cache_data(show_spinner=False)
def get_config() -> dict:
    cfg = dict(DEFAULT_CFG)
    if Path("config.yaml").exists():
        cfg.update(pipeline.load_config("config.yaml"))
    return cfg


@st.cache_resource(show_spinner="データソースに接続中…")
def get_source(_cfg_key: str):
    return pipeline.make_source(get_config())


@st.cache_data(show_spinner=False)
def get_columns(table: str):
    return get_source(table).list_columns(table)


def fmt_number(v: float) -> str:
    for unit in ("", "K", "M", "B"):
        if abs(v) < 1000:
            return f"{v:,.1f}{unit}".replace(".0", "")
        v /= 1000
    return f"{v:,.1f}T"


# --------------------------------------------------------------------------- UI
cfg = get_config()
st.title("📊 nl2tableau")
st.caption("自然言語 → きれいな Tableau ダッシュボード（.twbx）。公開は最後に手動で。")

with st.sidebar:
    st.header("設定")
    st.write(f"**データソース**: `{cfg.get('source')}`")
    table = st.text_input("テーブル名", value=cfg.get("demo", {}).get("table", "SALES"))
    theme_name = st.selectbox("配色テーマ", list(THEMES), index=list(THEMES).index(DEFAULT_THEME))
    theme = THEMES[theme_name]
    st.color_picker("プライマリ色（プレビュー）", theme.primary, disabled=True)
    has_llm = bool(cfg.get("llm", {}).get("api_key"))
    if not has_llm:
        st.info("LLMキー未設定のため自然言語モードは無効です。手動ビルダーをご利用ください。")

try:
    columns = get_columns(table)
except Exception as e:  # noqa: BLE001 — surface connection errors to the user
    st.error(f"テーブル `{table}` の列を取得できませんでした: {e}")
    st.stop()

col_names = [c.name for c in columns]
numeric_cols = [c.name for c in columns if c.is_numeric]

mode = st.radio("入力方法", ["自然言語", "手動ビルダー"],
                horizontal=True, index=0 if has_llm else 1)

spec: VizSpec | None = None

if mode == "自然言語":
    question = st.text_area("分析したいことを書いてください",
                            placeholder="例）地域ごとの売上を棒グラフで。EMEAとAPACだけ。",
                            height=90)
    if st.button("ダッシュボードを生成", type="primary", disabled=not (has_llm and question)):
        with st.spinner("意図を解釈しています…"):
            spec = pipeline.build_spec_from_nl(cfg, get_source(table), question, table)
else:
    c1, c2 = st.columns(2)
    chart_type = c1.selectbox("チャート種別", ["bar", "line", "kpi"])
    dims = []
    if chart_type != "kpi":
        dims = c2.multiselect("ディメンション（軸）", col_names,
                              default=col_names[:1], max_selections=2)
    mc1, mc2 = st.columns(2)
    measure_col = mc1.selectbox("メジャー（数値）", numeric_cols or col_names)
    agg = mc2.selectbox("集計", ["SUM", "AVG", "MIN", "MAX", "COUNT", "COUNT_DISTINCT"])
    title = st.text_input("ダッシュボードのタイトル", value=f"{agg} of {measure_col}")

    filters = []
    with st.expander("フィルタ（任意）"):
        fcol = st.selectbox("列", ["（なし）"] + col_names)
        if fcol != "（なし）":
            fop = st.selectbox("条件", ["in", "not_in", "eq", "gte", "lte", "between"])
            fval = st.text_input("値（カンマ区切り）", placeholder="EMEA, APAC")
            vals = [v.strip() for v in fval.split(",") if v.strip()]
            if vals:
                filters.append(Filter(column=fcol, op=fop, values=vals))

    if st.button("ダッシュボードを生成", type="primary"):
        spec = VizSpec(chart_type=chart_type, title=title, table=table,
                       dimensions=dims, measures=[Measure(measure_col, agg)],
                       filters=filters)

# --------------------------------------------------------------------- results
if spec is not None:
    try:
        spec.validate(columns)
    except ValueError as e:
        st.error(f"スペックが不正です: {e}")
        st.stop()

    sql, df = pipeline.execute(cfg, get_source(table), spec)
    st.session_state.update(spec=spec, sql=sql, df=df)

if "spec" in st.session_state:
    spec = st.session_state["spec"]
    sql = st.session_state["sql"]
    df = st.session_state["df"]

    left, right = st.columns([3, 2])
    with left:
        st.subheader("プレビュー")
        preview = build_preview(spec, df, theme)
        if isinstance(preview, tuple) and preview[0] == "kpi":
            st.markdown(f"#### {spec.title}")
            st.metric(label=f"{spec.measures[0].agg} {spec.measures[0].column}",
                      value=fmt_number(preview[1]))
        else:
            st.altair_chart(preview, use_container_width=True)
    with right:
        st.subheader("スペック")
        st.json({
            "chart_type": spec.chart_type,
            "dimensions": spec.dimensions,
            "measures": [f"{m.agg}({m.column})" for m in spec.measures],
            "filters": [f"{f.column} {f.op} {f.values}" for f in spec.filters],
        })

    with st.expander("生成されたSQL"):
        st.code(sql, language="sql")
    with st.expander(f"データ（{len(df)}行）"):
        st.dataframe(df, use_container_width=True)

    st.divider()
    try:
        twbx = pipeline.assemble(cfg, spec, df, theme_slug=slug(theme.name))
        st.success("`.twbx` を生成しました。Tableau Public Desktop で開いて公開してください。")
        st.download_button("⬇️ .twbx をダウンロード", data=Path(twbx).read_bytes(),
                           file_name=Path(twbx).name,
                           mime="application/octet-stream", type="primary")
    except FileNotFoundError as e:
        st.warning(f"テンプレートが未作成のため .twbx を生成できません。\n\n{e}\n\n"
                   "上のプレビューと同じ見た目になるよう、`templates/README.md` の手順で "
                   f"`{spec.chart_type}.twbx` を一度だけ Tableau Desktop で作成してください。")
