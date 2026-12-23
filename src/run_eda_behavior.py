from pathlib import Path
import time
import duckdb

DB_PATH = Path("data/fraud_dw.duckdb")
BEHAVIOR_SQL = Path("sql/04_behavior.sql")
DOCS_DIR = Path("docs")


def run_behavior_eda() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run src/build_schema.py first.")

    start_time = time.perf_counter()
    con = duckdb.connect(str(DB_PATH))

    raw_sql = BEHAVIOR_SQL.read_text(encoding="utf-8")
    queries = [q.strip() for q in raw_sql.split(";") if q.strip()]

    titles = [
        "1. FRAUD RATE BY HOUR OF DAY (0 - 23)",
        "2. FRAUD STABILITY ACROSS DAYS (DAY 1 - 31)",
        "3. ACCOUNT WIPEOUT / FULL DRAIN RATE (TRANSFER & CASH_OUT)",
        "4. MULE RELAY OVERLAP (TRANSFER RECEIVER -> CASH_OUT SENDER)",
    ]

    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    for idx, (title, query) in enumerate(zip(titles, queries), start=1):
        print(f"\n{'=' * 65}\n{title}\n{'=' * 65}")
        df = con.execute(query).df()
        print(df.to_string(index=False))
        df.to_csv(DOCS_DIR / f"eda_behavior_q{idx}.csv", index=False)

    elapsed = time.perf_counter() - start_time
    print(f"\nBehavioral EDA completed in {elapsed:.2f}s.")
    con.close()


if __name__ == "__main__":
    run_behavior_eda()
