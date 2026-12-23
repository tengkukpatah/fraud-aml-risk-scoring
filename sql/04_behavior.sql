-- Query 1: Hour-of-Day Pattern (When do criminals strike?)
SELECT
    step % 24 AS hour_of_day,
    COUNT(*) AS total_tx,
    SUM(is_fraud) AS fraud_tx,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_pct
FROM transactions
GROUP BY hour_of_day
ORDER BY hour_of_day;

-- Query 2: Day-by-Day Stability (Checking timeline for Week 2 train/test split)
SELECT
    CAST(CEIL(step / 24.0) AS INT) AS day_num,
    COUNT(*) AS total_tx,
    SUM(is_fraud) AS fraud_tx,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_pct
FROM transactions
GROUP BY day_num
ORDER BY day_num;

-- Query 3: Account Wipeout / Drain Signature (TRANSFER & CASH_OUT only)
SELECT
    is_fraud,
    COUNT(*) AS total_tx,
    COUNT(*) FILTER (WHERE old_balance_orig > 0 AND new_balance_orig = 0) AS full_drain_tx,
    ROUND(
        COUNT(*) FILTER (WHERE old_balance_orig > 0 AND new_balance_orig = 0) * 100.0 / COUNT(*),
        2
    ) AS full_drain_pct
FROM transactions
WHERE tx_type IN ('TRANSFER', 'CASH_OUT')
GROUP BY is_fraud
ORDER BY is_fraud;

-- Query 4: Mule Relay Check (Do accounts receiving a TRANSFER later do a CASH_OUT?)
WITH transfer_receivers AS (
    SELECT DISTINCT
        name_dest AS account_id,
        is_fraud
    FROM transactions
    WHERE tx_type = 'TRANSFER'
),
cashout_senders AS (
    SELECT DISTINCT
        name_orig AS account_id
    FROM transactions
    WHERE tx_type = 'CASH_OUT'
)
SELECT
    t.is_fraud AS transfer_is_fraud,
    COUNT(*) AS unique_transfer_receivers,
    COUNT(c.account_id) AS also_did_cashout,
    ROUND(COUNT(c.account_id) * 100.0 / COUNT(*), 2) AS relay_overlap_pct
FROM transfer_receivers t
LEFT JOIN cashout_senders c
    ON t.account_id = c.account_id
GROUP BY t.is_fraud
ORDER BY t.is_fraud;
