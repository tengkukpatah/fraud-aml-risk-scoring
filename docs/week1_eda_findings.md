# Week 1 Findings: Data Warehouse Architecture, Quality Audit & Exploratory Analysis

## 1. Warehouse Architecture Summary
To mirror an enterprise banking environment rather than querying flat CSV files, all **6,362,620** PaySim transaction logs were ingested into a local columnar **DuckDB** warehouse (`data/fraud_dw.duckdb`) and normalized into a star-schema layout (`sql/01_schema.sql`):

* **`transactions` (Fact Table — 6,362,620 rows):** Stores individual payment events enriched with a unique surrogate primary key (`tx_id`) and standardized `TIMESTAMP` values (`tx_timestamp`) converted from raw hourly steps (`step`).
* **`accounts` (Dimension Table — 9,073,900 rows):** Extracts unique sender and receiver entities segmented into **6,923,499 Customer (`C`)** accounts and **2,150,401 Merchant (`M`)** accounts, tracking `first_seen_step`, `last_seen_step`, and `total_tx_events`.

---

## 2. Automated Data Quality & Integrity Audit (`sql/02_data_quality.sql`)
Before conducting exploratory analysis, six automated SQL assertions were executed across all 6.36M transactions:

| Rule ID | Integrity Check | Failed Rows | Fail % | Status & Engineering Decision |
| :--- | :--- | ---: | ---: | :--- |
| **DQ-01** | Completeness (No `NULL`s in critical fields) | 0 | 0.0000% | **PASS** — No imputation required. |
| **DQ-02** | Uniqueness (`tx_id` primary key) | 0 | 0.0000% | **PASS** — Zero duplicate event keys. |
| **DQ-03** | Validity (`amount > 0`) | 16 | 0.0003% | **FLAGGED** — All 16 rows are fraudulent `$0.00` `CASH_OUT` probes on empty accounts; retained. |
| **DQ-04** | Validity (Non-negative balances) | 0 | 0.0000% | **PASS** — Zero corrupted negative ledger values. |
| **DQ-05** | Originator Balance Conservation (`old - amount = new`) | 5,125,552 | 80.5573% | **FLAGGED** — Driven by `CASH_IN` inflows and zero-balance legitimate logs; retained as predictive signal. |
| **DQ-06** | Destination Balance Conservation (Customer accounts) | 2,213,429 | 34.7880% | **FLAGGED** — Captures mule-account balance suppression; retained as predictive signal. |

**Key Governance Takeaway:** Rather than dropping rows failing ledger conservation checks (`DQ-05` and `DQ-06`), 100% of rows were preserved because balance calculation discrepancies strongly differentiate fraudulent ledger behavior from normal traffic.

---

## 3. Exploratory Data Analysis & Visual Findings

### 3.1 Channel Concentration & Legacy Rule Failure
* **Extreme Class Imbalance:** Only **8,213** out of **6,362,620** transactions (**0.1291%**) are fraudulent—making raw accuracy a misleading metric and requiring Precision-Recall AUC and cost-based thresholding in Week 3.
* **Channel Isolation:** **100% of fraud** occurs exclusively in **`CASH_OUT`** (4,116 cases; `0.184%` rate) and **`TRANSFER`** (4,097 cases; `0.769%` rate). `PAYMENT`, `CASH_IN`, and `DEBIT` have **0%** fraud.
* **Legacy Rule Failure:** The existing rule flag (`is_flagged_fraud`) caught only **16** of 8,213 fraudulent cases (**99.8% false-negative rate**).

![Fraud by Transaction Type](images/01_fraud_by_tx_type.png)

### 3.2 Overnight Attack Window (3:00 AM – 6:00 AM)
* Fraud volume remains steady 24 hours a day (~300–375 attacks/hour), whereas legitimate customer traffic drops sharply overnight.
* Consequently, the fraud rate surges from **~0.06% during daytime hours** to a peak of **22.30% at 5:00 AM** (`366` frauds out of `1,641` total transactions).

![Hourly Fraud Pattern](images/02_hourly_fraud_pattern.png)

### 3.3 Why Transaction Amount Alone Fails
* On `TRANSFER` transactions, legitimate transfers have a slightly higher median amount (**$486,522**) than fraudulent transfers (**$445,706**).
* Static dollar-value thresholds cannot separate normal commercial transfers from account takeovers without behavioral context.

![Transaction Amount Distribution](images/03_amount_distribution_log.png)

### 3.4 Account Wipeout & Ledger Conservation Signatures
* **Full Account Drain:** **97.55%** (`8,012 / 8,213`) of fraudulent `TRANSFER` and `CASH_OUT` transactions completely empty the originator's balance down to `$0.00`, compared to **42.72%** for legitimate transactions.
* **Ledger Math Divergence:** Among `TRANSFER` and `CASH_OUT` events, **99.4%** of fraudulent transactions deduct the exact transfer amount from the sender's starting balance (`0.6%` mismatch), whereas **90.8%** of legitimate transactions initiate from zero-balance logs (`90.8%` mismatch).

![Behavioral Signatures](images/04_behavioral_signatures.png)

### 3.5 Timeline Guardrails & Invalidated Hypotheses
* **Day 31 Simulation Artifact:** Daily stability checks revealed that **Day 31** contains only **272 transactions—100% of which are fraud** (`272 / 272`)—because normal background traffic stops at the end of Day 30. Day 31 must be excluded from test-set evaluation to prevent artificially inflated metrics.
* **Mule Account ID Overlap (Invalidated):** Testing whether `TRANSFER` destination IDs directly reappear as `CASH_OUT` originator IDs showed only **0.07% overlap** (`3 / 4,097`), confirming that the simulator assigns distinct synthetic IDs across transfer and cash-out legs.

---

## 4. Week 2 Feature Engineering Hypotheses & Modeling Plan
Based on Week 1 findings, downstream modeling will filter to high-risk channels (`TRANSFER` and `CASH_OUT`), exclude the Day 31 simulation tail, enforce a strict chronological train/validation/test split, and engineer four core feature groups:

1. **Account Depletion Features:** `drain_ratio = amount / (old_balance_orig + 1)` and binary `is_full_drain` (`new_balance_orig == 0 AND old_balance_orig > 0`) to capture the `97.55%` account wipeout signature.
2. **Ledger Reconciliation Features:** `orig_balance_diff = old_balance_orig - amount - new_balance_orig` and `dest_balance_diff = old_balance_dest + amount - new_balance_dest` to capture ledger math anomalies.
3. **Behavioral Velocity Features (SQL Window Functions):** Rolling `1h` and `24h` transaction counts and amount-to-rolling-average ratios per account to detect rapid automated bursts.
4. **Cyclical Temporal Features:** Hour-of-day (`step % 24`) and off-peak night flags (`hour BETWEEN 2 AND 6`) to capture overnight risk concentration.
