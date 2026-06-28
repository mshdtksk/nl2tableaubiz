# Templates — the one part you build by hand (once)

Generating `.twb` XML from scratch is brittle and version-specific. Instead,
build each chart **once in Tableau Desktop** against a dummy extract, save it as
a packaged workbook (`.twbx`), and the pipeline swaps data + captions into it.

You need three files in this folder:

```
templates/bar.twbx
templates/line.twbx
templates/kpi.twbx
```

## Fast path: generate scaffolds, then validate

```bash
python tools/make_templates.py              # default theme
python tools/make_templates.py --all-themes # also <chart>_<theme>.twbx
```

This emits `_seed/seed.csv` (+ `seed.hyper` if pantab is installed), best-effort
`<chart>.twbx` scaffolds, and raw `_scaffold/*.twb` for inspection. The scaffolds
are **not guaranteed to open** (hand-authored .twb is version-sensitive):

1. Open each `<chart>.twbx` in Tableau Desktop. If it opens → beautify using the
   palette below, then **re-save** (Tableau rewrites clean, valid XML).
2. If it refuses to open → connect to `_seed/seed.csv`, make it an **Extract**
   named `Extract`, and build the sheet by hand. This is the reliable fallback.

Theme-specific templates are named `<chart>_<themeslug>.twbx` (e.g.
`bar_ocean.twbx`); `assemble()` picks them by the theme selected in the app and
falls back to the plain `<chart>.twbx`.

## The placeholder contract (important)

The pipeline renames query columns to fixed placeholder names before building
the extract (`extract.py`). Your template must be built against an extract whose
table and columns use exactly these names:

| Item              | Name                                  |
|-------------------|---------------------------------------|
| Extract table     | `Extract`                             |
| Dimensions        | `DIM1`, `DIM2`, …                     |
| Measures          | `MEAS1`, `MEAS2`, …                   |

So a `bar` template puts `DIM1` on Rows and `SUM(MEAS1)` on Columns. The runtime
extract will carry real data under those same column names — no field rebinding
needed.

## Text tokens

In the worksheet/dashboard **title**, type these literal tokens. `workbook.py`
substitutes them per request:

- `{{TITLE}}` — dashboard title
- `{{DIM1_CAPTION}}`, `{{MEAS1_CAPTION}}`, … — optional axis/label captions

## Build steps (per chart)

1. Make a tiny CSV with columns `DIM1, MEAS1` (and `DIM2`/`MEAS2` if the chart
   needs them). Add a date-like `DIM1` for `line`.
2. In Tableau Desktop: connect to the CSV → **Extract** (not Live) → name the
   extract table `Extract`.
3. Build the viz using `DIM*` / `MEAS*` fields. Put `{{TITLE}}` in the title.
4. **File → Export Packaged Workbook** → save as `bar.twbx` here.
5. Repeat for `line` and `kpi`.

## Why pre-aggregated data is fine

`sql_gen.py` already GROUPs BY in Snowflake, so the extract has one row per
group. The template's `SUM(MEAS1)` then just sums a single value per mark —
identical to the intended aggregate. Keep template aggregations as `SUM`.

## Make it "beautiful" — match the app themes

So the downloaded `.twbx` looks like the in-app preview, style each template
with one of the palettes from `nl2tableau/theme.py`. Recommended defaults
(theme **Clean Light**):

| Element            | Value                                   |
|--------------------|-----------------------------------------|
| Primary mark color | `#4C78A8`                               |
| Categorical colors | `#4C78A8 #F58518 #54A24B #E45756 …`     |
| Gridlines          | `#ECECEC` (light), drop axis ticks      |
| Text               | `#2B2B2B`, font Inter / Segoe UI        |
| Background         | `#FFFFFF`, generous padding             |

Clean-dashboard conventions worth baking into each template:

- One strong left-aligned title (`{{TITLE}}`); hide the chrome you don't need.
- Remove redundant gridlines and borders; keep plenty of whitespace.
- Sort bars by value (descending); format numbers with thin separators.
- Pick ONE accent color; use grey for everything secondary.

Build one template per theme if you want a theme switcher that also changes the
`.twbx` (e.g. `bar.twbx`, `bar_ocean.twbx`) and extend `assemble()` to pick by
theme — currently it selects by chart type only.
