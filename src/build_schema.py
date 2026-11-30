from pathlib import Path
import time
import duckdb

DB_PATH = Path("data/fraud_dw.duckdb")
SCHEMA_SQL = Path("sql/01_schema.sql")


def build_warehouse_schema() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run src/ingest.py first.")

    start_time = time.perf_counter()
    con = duckdb.connect(str(DB_PATH))

    sql_script = SCHEMA_SQL.read_text(encoding="utf-8")
    print("Executing sql/01_schema.sql...")
    con.execute(sql_script)

    tx_count = con.execute("SELECT COUNT(*) FROM transactions;").fetchone()[0]
    acct_breakdown = con.execute("""
        SELECT account_type, COUNT(*) AS acct_count
        FROM accounts
        GROUP BY account_type
        ORDER BY acct_count DESC;
    """).fetchall()

    elapsed = time.perf_counter() - start_time
    print(f"Schema built in {elapsed:.2f}s.")
    print(f"transactions rows: {tx_count:,}")
    print("accounts breakdown:")
    for acct_type, count in acct_breakdown:
        print(f"  - {acct_type}: {count:,}")

    con.close()


if __name__ == "__main__":
    build_warehouse_schema()