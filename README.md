# nl2tableau — 自然言語 → きれいな Tableau ダッシュボード（.twbx）

自然言語の質問を、Snowflake のデータを焼き込んだ Tableau の `.twbx` に変換する
**Python アプリ（UI は Streamlit）**です。**[1]→[5] までを自動化**し、最後の
Tableau Public への公開だけは手動（Tableau Public Desktop の「Save to Tableau
Public」）に委ねます。

入力は2通り: **自然言語**（要LLMキー）／**手動ビルダー**（デモはオフラインで完結）。
どちらも同じ `VizSpec` を作り、SQL → データ → **配色テーマ付きプレビュー** →
`.twbx` ダウンロード、という流れです。

```
自然言語
 ├▶[1] intent    NL + 実スキーマ        → VizSpec        (LLM・構造化／唯一の非決定論)
 ├▶[2] sql_gen   VizSpec + スキーマ      → SQL            (決定論・SELECTのみ・行数上限)
 ├▶[2] snowflake SQL                     → DataFrame      (読み取り専用ロール)
 ├▶[3] extract   DataFrame               → data.hyper     (pantab)
 ├▶[4] workbook  テンプレ.twb + spec      → 穴埋め済み.twb
 └▶[5] packager  穴埋め.twb + data.hyper  → dashboard.twbx
        ↓（手動）
      Tableau Public Desktop で公開
```

## 設計上の要点

- **危ない部分を最小化**: LLM が触るのは [1] の「NL→VizSpec」だけ。SQL もチャートも
  構造化スペックからの決定論生成なので、監査・テストが容易。
- **列ハルシネーション対策**: `INFORMATION_SCHEMA` から実列を取り、スペックを
  必ず再検証（`VizSpec.validate`）。
- **.twb をゼロ生成しない**: Tableau Desktop で一度作ったテンプレ `.twbx` を再利用し、
  抽出の列名をプレースホルダ（`DIM1`/`MEAS1`…）に合わせることで、フィールド再束縛なしに
  データだけ差し替える（`templates/README.md` 参照）。
- **読み取り専用**: Snowflake は read-only ロール前提、SELECT 以外は実行拒否、全クエリに
  `LIMIT` を注入。

> 📘 導入から公開までの詳しい手順とパッケージ早見表は **[SETUP.md](SETUP.md)** にまとめています。

## セットアップ（あなたの環境で）

```bash
pip install -r requirements.txt
# 本番接続する場合のみ:
cp config.example.yaml config.yaml      # 値を埋める（source / Snowflake / LLM）

# テンプレ雛形を自動生成（配色入り）→ Tableau Desktop で開いて検証・整形
python tools/make_templates.py           # --all-themes でテーマ別も生成
#   詳細・検証手順: templates/README.md
```

> 雛形 `.twbx` は**ベストエフォート**です（手書き `.twb` はバージョン依存）。Tableau で
> 開ければ整えて再保存、開けなければ生成された `templates/_seed/seed.csv` から一度だけ
> 手で作ってください（プレースホルダ列 `DIM1/MEAS1` ＋ タイトルに `{{TITLE}}`）。

## アプリの起動（Streamlit）

```bash
streamlit run app.py
```

- `config.yaml` が**無ければ自動でデモモード**（同梱の `data/sample_sales.csv` を
  DuckDB で参照）。LLMキー無しでも**手動ビルダー**で最後まで動きます。
- 配色テーマを選ぶと、その場のプレビューに反映されます。**同じ配色で `.twbx` を
  きれいにするには**、`templates/README.md` のパレットでテンプレを作ってください。
- `templates/*.twbx` 未作成でもプレビューまでは動作し、`.twbx` 生成時のみテンプレを要求。

## CLI（任意）

```bash
python examples/run_example.py "売上トップ10カテゴリ" SALES   # → dist/<title>.twbx
```

生成された `.twbx` を Tableau Public Desktop で開き、
**Server → Tableau Public → Save to Tableau Public As…** で公開してください。

## ⚠️ 既知の制約（必読）

1. **公開は手動**: Tableau Public には公式の publish API が無い（REST publish は
   Server/Cloud 専用）。完全自動化するにはデスクトップ UI 自動操作が必要で、壊れやすい
   ため本PoCでは対象外。
2. **スナップショット運用**: Public は SQL ライブ接続を公開できないため、データは抽出
   （`.hyper`）に焼き込む。「更新」＝パイプライン再実行＋再公開。
3. **データは全世界に公開される**: Snowflake のデータを Public に上げる＝誰でも閲覧・
   ダウンロード可能。機微データは絶対に載せないこと。
4. **行数・容量上限**: Tableau Public にはワークブックあたりの行数/容量の上限がある
   （要確認）。`guardrails.max_rows` で抑制しているが、可視化用に十分集約すること。
5. **チャート種別**: 現状 `bar` / `line` / `kpi`。テンプレ `.twbx` を足せば拡張可能。

## このリポジトリで実行検証は未実施

Snowflake / Tableau への接続も依存ライブラリの導入もできない環境で生成したため、
コードは**あなたの環境での実行が前提**です。最初の通し実行時は、まずテンプレ `.twbx`
の作成（`templates/README.md`）と `config.yaml` の設定から始めてください。

## ディレクトリ

```
app.py                        # Streamlit UI（NL／手動・プレビュー・DLボタン）
nl2tableau/
  __init__.py  schema.py      # VizSpec などのデータ構造
  llm.py       intent.py      # [1] NL → VizSpec
  sql_gen.py   snowflake_client.py  # [2] SQL生成・実行
  datasource.py               # [2] Snowflake／CSV(DuckDB) 共通インターフェース
  extract.py                  # [3] .hyper 生成（列名プレースホルダ化）
  workbook.py  packager.py    # [4][5] テンプレ穴埋め・.twbx 梱包
  theme.py     preview.py     # 配色テーマ＋Altairプレビュー
  pipeline.py                 # 全体オーケストレーション（ステージ分解）
templates/   README.md        # テンプレ作成レシピ＋トークン規約＋配色仕様
examples/    run_example.py
data/        sample_sales.csv # デモ用データ（72行）
```
