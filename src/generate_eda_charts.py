from pathlib import Path
import time
import duckdb
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import seaborn as sns

DB_PATH = Path("data/fraud_dw.duckdb")
IMG_DIR = Path("docs/images")

# Consistent color palette: Slate for Legitimate, Crimson for Fraud
COLOR_LEGIT = "#64748B"
COLOR_FRAUD = "#DC2626"
COLOR_ACCENT = "#1E293B"


def setup_style() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    plt.rcParams["axes.edgecolor"] = "#CBD5E1"
    plt.rcParams["axes.linewidth"] = 0.8


def plot_1_fraud_by_type(con: duckdb.DuckDBPyConnection) -> None:
    df = con.execute("""
        SELECT
            tx_type,
            COUNT(*) AS total_tx,
            SUM(is_fraud) AS fraud_tx,
            ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 3) AS fraud_rate_pct
        FROM transactions
        GROUP BY tx_type
        ORDER BY fraud_tx ASC, total_tx ASC;
    """).df()

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)

    # Panel A: Absolute fraud count
    bars1 = axes[0].barh(df["tx_type"], df["fraud_tx"], color=COLOR_FRAUD, height=0.55)
    axes[0].set_title("Total Fraudulent Transactions", fontsize=12, fontweight="bold", pad=10)
    axes[0].set_xlabel("Fraud Case Count")
    axes[0].xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    axes[0].set_xlim(0, df["fraud_tx"].max() * 1.18)
    for bar in bars1:
        w = bar.get_width()
        axes[0].text(w + 80, bar.get_y() + bar.get_height() / 2, f"{int(w):,}", va="center", fontsize=9.5)

    # Panel B: Fraud rate (%)
    bars2 = axes[1].barh(df["tx_type"], df["fraud_rate_pct"], color=COLOR_ACCENT, height=0.55)
    axes[1].set_title("Fraud Rate (% of Channel Volume)", fontsize=12, fontweight="bold", pad=10)
    axes[1].set_xlabel("Fraud Rate (%)")
    axes[1].set_xlim(0, df["fraud_rate_pct"].max() * 1.22)
    for bar in bars2:
        w = bar.get_width()
        axes[1].text(w + 0.015, bar.get_y() + bar.get_height() / 2, f"{w:.3f}%", va="center", fontsize=9.5)

    fig.suptitle(
        "100% of Fraud Occurs Exclusively in CASH_OUT and TRANSFER Channels",
        fontsize=14,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    plt.savefig(IMG_DIR / "01_fraud_by_tx_type.png", dpi=300, bbox_inches="tight")
    plt.close()


def plot_2_hourly_pattern(con: duckdb.DuckDBPyConnection) -> None:
    df = con.execute("""
        SELECT
            step % 24 AS hour_of_day,
            COUNT(*) AS total_tx,
            SUM(is_fraud) AS fraud_tx,
            ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct
        FROM transactions
        GROUP BY hour_of_day
        ORDER BY hour_of_day;
    """).df()

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.8), sharex=True)

    # Top Panel: Total Transaction Volume
    axes[0].bar(df["hour_of_day"], df["total_tx"], color=COLOR_LEGIT, alpha=0.85, width=0.72)
    axes[0].set_title("Legitimate Traffic Drops Overnight While Fraud Attacks Stay Constant", fontsize=13, fontweight="bold", pad=12)
    axes[0].set_ylabel("Total Transactions")
    axes[0].yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    axes[0].axvspan(2.5, 6.5, color="#FEE2E2", alpha=0.6, label="Off-Peak Window (3 AM – 6 AM)")
    axes[0].legend(loc="upper left", frameon=True)

    # Bottom Panel: Fraud Rate (%)
    axes[1].plot(df["hour_of_day"], df["fraud_rate_pct"], color=COLOR_FRAUD, marker="o", linewidth=2.4)
    axes[1].fill_between(df["hour_of_day"], df["fraud_rate_pct"], color=COLOR_FRAUD, alpha=0.12)
    axes[1].axvspan(2.5, 6.5, color="#FEE2E2", alpha=0.6)
    axes[1].set_ylabel("Fraud Rate (%)")
    axes[1].set_xlabel("Hour of Day (0 = Midnight, 12 = Noon)")
    axes[1].set_xticks(range(0, 24))
    axes[1].annotate(
        "Peak: 22.3% fraud rate at 5 AM",
        xy=(5, 22.30),
        xytext=(7.5, 19.5),
        arrowprops=dict(arrowstyle="->", color=COLOR_FRAUD, lw=1.5),
        fontsize=10,
        fontweight="bold",
        color=COLOR_FRAUD,
    )

    plt.tight_layout()
    plt.savefig(IMG_DIR / "02_hourly_fraud_pattern.png", dpi=300, bbox_inches="tight")
    plt.close()


def plot_3_amount_distribution(con: duckdb.DuckDBPyConnection) -> None:
    df = con.execute("""
        SELECT
            tx_type,
            CASE WHEN is_fraud = 1 THEN 'Fraud' ELSE 'Legitimate' END AS class_label,
            LOG10(amount + 1) AS log_amount
        FROM transactions
        WHERE tx_type IN ('TRANSFER', 'CASH_OUT');
    """).df()

    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    sns.boxplot(
        data=df,
        x="tx_type",
        y="log_amount",
        hue="class_label",
        palette={"Legitimate": COLOR_LEGIT, "Fraud": COLOR_FRAUD},
        width=0.5,
        fliersize=1.5,
        ax=ax,
    )

    ax.set_title(
        "Transaction Size Alone Cannot Separate Fraud on TRANSFER Channels",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("High-Risk Channel")
    ax.set_ylabel("Transaction Amount (Log10 Scale)")
    ax.set_yticks([2, 3, 4, 5, 6, 7])
    ax.set_yticklabels(["$100", "$1K", "$10K", "$100K", "$1M", "$10M"])
    ax.legend(title="Transaction Class", frameon=True)

    plt.tight_layout()
    plt.savefig(IMG_DIR / "03_amount_distribution_log.png", dpi=300, bbox_inches="tight")
    plt.close()


def plot_4_behavioral_signatures(con: duckdb.DuckDBPyConnection) -> None:
    df = con.execute("""
        SELECT
            CASE WHEN is_fraud = 1 THEN 'Fraud' ELSE 'Legitimate' END AS class_label,
            ROUND(
                COUNT(*) FILTER (WHERE old_balance_orig > 0 AND new_balance_orig = 0) * 100.0 / COUNT(*),
                2
            ) AS full_drain_pct,
            ROUND(
                COUNT(*) FILTER (WHERE ROUND(old_balance_orig - amount, 2) != ROUND(new_balance_orig, 2)) * 100.0 / COUNT(*),
                2
            ) AS orig_math_mismatch_pct
        FROM transactions
        WHERE tx_type IN ('TRANSFER', 'CASH_OUT')
        GROUP BY is_fraud
        ORDER BY is_fraud;
    """).df()

    metrics = ["Full Account Drain\n(Ending Balance = $0)", "Originator Balance\nMath Mismatch (DQ-05)"]
    legit_vals = [df.loc[0, "full_drain_pct"], df.loc[0, "orig_math_mismatch_pct"]]
    fraud_vals = [df.loc[1, "full_drain_pct"], df.loc[1, "orig_math_mismatch_pct"]]

    x = np.arange(len(metrics))
    width = 0.34

    fig, ax = plt.subplots(figsize=(9, 5))
    rects1 = ax.bar(x - width / 2, legit_vals, width, label="Legitimate", color=COLOR_LEGIT)
    rects2 = ax.bar(x + width / 2, fraud_vals, width, label="Fraud", color=COLOR_FRAUD)

    ax.set_title(
        "Behavioral Signatures: 97.6% of Fraud Completely Drains the Sender's Account",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    ax.set_ylabel("Percentage of Transactions (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=10.5)
    ax.set_ylim(0, 112)
    ax.legend(frameon=True)

    for rect in rects1:
        h = rect.get_height()
        ax.text(rect.get_x() + rect.get_width() / 2, h + 1.8, f"{h:.1f}%", ha="center", fontsize=10, fontweight="bold", color=COLOR_LEGIT)
    for rect in rects2:
        h = rect.get_height()
        ax.text(rect.get_x() + rect.get_width() / 2, h + 1.8, f"{h:.1f}%", ha="center", fontsize=10, fontweight="bold", color=COLOR_FRAUD)

    plt.tight_layout()
    plt.savefig(IMG_DIR / "04_behavioral_signatures.png", dpi=300, bbox_inches="tight")
    plt.close()


def generate_all_charts() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run src/build_schema.py first.")

    start_time = time.perf_counter()
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    setup_style()

    con = duckdb.connect(str(DB_PATH))
    print("Generating Chart 1: Fraud by Transaction Type...")
    plot_1_fraud_by_type(con)

    print("Generating Chart 2: Hourly Traffic vs. Fraud Rate...")
    plot_2_hourly_pattern(con)

    print("Generating Chart 3: Log-Scale Amount Distribution...")
    plot_3_amount_distribution(con)

    print("Generating Chart 4: Account Drain & Balance Mismatch Signatures...")
    plot_4_behavioral_signatures(con)

    con.close()
    elapsed = time.perf_counter() - start_time
    print(f"\nAll 4 charts saved to {IMG_DIR}/ in {elapsed:.2f}s.")


if __name__ == "__main__":
    generate_all_charts()
