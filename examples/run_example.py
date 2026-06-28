"""End-to-end smoke run.

    python examples/run_example.py "Top 10 products by revenue last quarter" ORDERS

Prerequisites (in YOUR environment):
  - pip install -r requirements.txt
  - cp config.example.yaml config.yaml  (and fill it in)
  - templates/bar.twbx, line.twbx, kpi.twbx built once in Tableau Desktop
    (see templates/README.md)
"""
import sys

from nl2tableau.pipeline import run


def main() -> None:
    question = sys.argv[1] if len(sys.argv) > 1 else "Top 10 categories by total sales"
    table = sys.argv[2] if len(sys.argv) > 2 else "SALES"

    result = run(question, table, config_path="config.yaml")

    print(f"Chart type : {result.spec.chart_type}")
    print(f"Title      : {result.spec.title}")
    print(f"SQL        : {result.sql}")
    print(f"Rows       : {result.rows}")
    print(f"Workbook   : {result.twbx_path}")
    print("\nNext: open the .twbx in Tableau Public Desktop -> Server -> "
          "Tableau Public -> Save to Tableau Public As...")


if __name__ == "__main__":
    main()
