from pathlib import Path
import time
import duckdb

RAW_CSV = Path("data/paysim_raw.csv")
DB_PATH = Path("data/fraud_dw.duckdb")


def ingest_raw_data() -> None:
    if not RAW_CSV.exists():
        raise FileNotFoundError(
            f"Dataset not found at {RAW_CSV}. Place paysim_raw.csv inside data/ first."
        )

    start_time = time.perf_counter()
    con = duckdb.connect(str(DB_PATH))

    print("Ingesting paysim_raw.csv into DuckDB...")
    con.execute(f"""
        CREATE OR REPLACE TABLE raw_transactions AS
        SELECT * FROM read_csv_auto('{RAW_CSV.as_posix()}', header=True);
    """)

    row_count = con.execute("SELECT COUNT(*) FROM raw_transactions;").fetchone()[0]
    columns = con.execute("DESCRIBE raw_transactions;").fetchall()

    elapsed = time.perf_counter() - start_time
    print(f"Ingestion complete in {elapsed:.2f}s.")
    print(f"Total rows loaded: {row_count:,}")
    print("\nDetected Schema:")
    for col in columns:
        print(f"  - {col[0]}: {col[1]}")

    con.close()


if __name__ == "__main__":
    ingest_raw_data()