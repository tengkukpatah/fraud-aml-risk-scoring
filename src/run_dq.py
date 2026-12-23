from pathlib import Path
import time
import duckdb

DB_PATH = Path("data/fraud_dw.duckdb")
DQ_SQL = Path("sql/02_data_quality.sql")
OUT_CSV = Path("docs/dq_audit_summary.csv")


def run_data_quality_audit() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run src/build_schema.py first.")

    start_time = time.perf_counter()
    con = duckdb.connect(str(DB_PATH))

    sql_script = DQ_SQL.read_text(encoding="utf-8")
    print("Running automated data quality audit (sql/02_data_quality.sql)...\n")
    df_results = con.execute(sql_script).df()

    # Save audit summary for Week 1 documentation
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df_results.to_csv(OUT_CSV, index=False)

    elapsed = time.perf_counter() - start_time
    print(df_results.to_string(index=False))
    print(f"\nAudit completed in {elapsed:.2f}s. Saved summary to {OUT_CSV}.")

    con.close()


if __name__ == "__main__":
    run_data_quality_audit()
