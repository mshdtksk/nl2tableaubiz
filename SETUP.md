# 利用手順（セットアップ & 使い方）

nl2tableau の導入から、ダッシュボード生成・公開までの手順をまとめます。
（概要・設計は `README.md`、テンプレ作成の詳細は `templates/README.md` を参照）

---

## 1. 動作要件

| 項目 | 要件 |
|---|---|
| Python | 3.10〜3.12 推奨 |
| OS | Windows / macOS / Linux（アプリ実行はどれでも可） |
| Tableau Public Desktop | **公開に必須**（無料。最後の「Save to Tableau Public」に使用） |
| Tableau Public アカウント | 公開先。無料登録 |
| Snowflake | 本番データを使う場合のみ（**読み取り専用ロール**推奨） |
| LLM APIキー | 自然言語モードを使う場合のみ（Anthropic など） |

> アプリの **デモモード＋手動ビルダー**は、Snowflake も LLM キーも無しで動きます。

---

## 2. 必要パッケージ一覧

| パッケージ | 用途 | 必須となる場面 |
|---|---|---|
| `pandas` | データ処理（全工程） | 常時 |
| `pyyaml` | `config.yaml` の読込 | 本番設定を使うとき |
| `streamlit` | 画面（UI） | アプリ起動時 |
| `altair` | テーマ付きプレビュー描画 | アプリ起動時 |
| `duckdb` | デモCSVに対して生成SQLを実行 | デモモード |
| `pantab` | DataFrame → `.hyper` 抽出（`.twbx` 生成の要） | `.twbx` を作るとき |
| `snowflake-connector-python[pandas]` | 本番データ取得 | Snowflake接続時 |
| `anthropic`（または `openai`） | 自然言語 → 仕様への変換 | 自然言語モード |

### モード別の最小セット

| やりたいこと | 入れるもの |
|---|---|
| デモで触る（プレビューまで） | `pandas streamlit altair duckdb` |
| デモで `.twbx` まで作る | 上記 ＋ `pantab` |
| 自然言語で指示する | 上記 ＋ `anthropic`（＋`pyyaml`） |
| 本番（Snowflake）で使う | `pandas streamlit altair pantab pyyaml snowflake-connector-python[pandas]`（＋NL使うなら `anthropic`） |

> 迷ったら全部入り：`pip install -r requirements.txt`

---

## 3. インストール

```bash
# 1) 仮想環境（推奨）
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2) パッケージ
pip install -r requirements.txt
```

---

## 4. 設定

### A) デモモード（設定不要）
`config.yaml` が無ければ**自動でデモモード**（同梱 `data/sample_sales.csv` を DuckDB で参照）。
そのまま手順6へ。

### B) 本番モード（Snowflake / 自然言語）
```bash
cp config.example.yaml config.yaml
```
`config.yaml` を編集します（`config.yaml` は `.gitignore` 済み）。

```yaml
source: "snowflake"          # デモに戻すなら "demo"

snowflake:
  account: "xxxxx.ap-northeast-1.aws"
  user: "ANALYTICS_RO"
  password: "${SNOWFLAKE_PASSWORD}"   # ${ } は環境変数を展開
  role: "ANALYTICS_READONLY"          # 読み取り専用ロール
  warehouse: "ANALYTICS_WH"
  database: "ANALYTICS"
  schema: "PUBLIC"

llm:
  provider: "anthropic"
  model: "claude-opus-4-8"
  api_key: "${ANTHROPIC_API_KEY}"
```

環境変数（例）:
```bash
export SNOWFLAKE_PASSWORD="********"
export ANTHROPIC_API_KEY="sk-ant-********"
```

---

## 5. テンプレートの準備（`.twbx` を作るなら必須・初回のみ）

きれいな `.twbx` の見た目は「一度作るテンプレ」が決めます。

```bash
python tools/make_templates.py            # 既定テーマ
python tools/make_templates.py --all-themes  # テーマ別も生成
```

生成物（`templates/` 配下）:
- `_seed/seed.csv`（＋ `pantab` があれば `seed.hyper`）… Tableau で接続する種データ
- `bar.twbx` / `line.twbx` / `kpi.twbx` … **雛形（ベストエフォート）**
- `_scaffold/*.twb` … 生成XML（確認用）

**続けて Tableau Desktop で検証**：
1. 各 `*.twbx` を開く → 開けたらパレットで整えて**再保存**（Tableauが正規XMLに直す）
2. 開けない場合 → `_seed/seed.csv` に接続し、**Extract** 化（表名 `Extract`）して
   `DIM1`/`MEAS1` で作図、タイトルに `{{TITLE}}` を入れて `.twbx` 保存

> プレビューまでで良いなら、この章はスキップ可（`.twbx` 生成時のみテンプレを要求）。

---

## 6. 起動と利用（Streamlit）

```bash
streamlit run app.py
```

1. サイドバーで**テーブル名**と**配色テーマ**を選ぶ
2. 入力方法を選ぶ
   - **自然言語**（要LLMキー）：例「地域ごとの売上を棒グラフで。EMEAとAPACだけ」
   - **手動ビルダー**（オフライン可）：チャート種別・ディメンジョン・メジャー・集計・フィルタを選択
3. 「ダッシュボードを生成」→ **プレビュー / スペック / SQL / データ**を確認
4. **「.twbx をダウンロード」**（テンプレが必要。未作成ならプレビューまで）

### CLI（任意）
```bash
python examples/run_example.py "売上トップ10カテゴリ" SALES   # → dist/<title>.twbx
```

---

## 7. Tableau Public へ公開（手動）

1. ダウンロードした `.twbx` を **Tableau Public Desktop** で開く
2. メニュー **Server → Tableau Public → Save to Tableau Public As…**
3. アカウントでサインイン → 公開 → 公開URLが発行される

> ⚠️ Public に上げたものは**誰でも閲覧・DL可能**です。機微データは載せないでください。

---

## 8. トラブルシュート

| 症状 | 対処 |
|---|---|
| `ModuleNotFoundError: pantab` | `.twbx` 生成に必要。`pip install pantab`（プレビューだけなら不要） |
| `ModuleNotFoundError: duckdb` | デモモードに必要。`pip install duckdb` |
| 自然言語モードが押せない | LLMキー未設定。`config.yaml` の `llm.api_key` か環境変数を設定（手動ビルダーは不要） |
| `No template found for 'bar' …` | 手順5でテンプレ生成＆Tableau検証 |
| 雛形 `.twbx` が Tableau で開かない | 手順5の「2」へ（`_seed/seed.csv` から手作り）。手書きXMLは版依存のため |
| `Refusing to run non-SELECT statement.` | 生成SQLがSELECT以外。スペックを見直す（安全装置なので想定通り） |
| 列が見つからない（VizSpec エラー） | テーブル名・列名を確認。NLが実在しない列を指したときに弾く設計 |

---

## 9. 既知の制約（再掲）

- **公開は手動**：Tableau Public に publish API は無い（REST publish は Server/Cloud 専用）。
- **スナップショット運用**：Public はライブ接続不可。データは `.hyper` に焼き込み、更新は再実行＋再公開。
- **データは全世界に公開**：機微データ厳禁。
- **行数・容量上限**：Public のワークブック上限に注意（`guardrails.max_rows` で抑制）。
- **対応チャート**：`bar` / `line` / `kpi`（テンプレ追加で拡張可）。
