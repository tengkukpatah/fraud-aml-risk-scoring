-- 1. Create normalized transactions fact table
CREATE OR REPLACE TABLE transactions AS
SELECT
    ROW_NUMBER() OVER (ORDER BY step) AS tx_id,
    step,
    TIMESTAMP '2026-01-01 00:00:00' + INTERVAL (step) HOUR AS tx_timestamp,
    type AS tx_type,
    amount,
    nameOrig AS name_orig,
    oldbalanceOrg AS old_balance_orig,
    newbalanceOrig AS new_balance_orig,
    nameDest AS name_dest,
    oldbalanceDest AS old_balance_dest,
    newbalanceDest AS new_balance_dest,
    isFraud AS is_fraud,
    isFlaggedFraud AS is_flagged_fraud
FROM raw_transactions;

-- 2. Create normalized accounts dimension table
CREATE OR REPLACE TABLE accounts AS
WITH all_activity AS (
    SELECT name_orig AS account_id, step FROM transactions
    UNION ALL
    SELECT name_dest AS account_id, step FROM transactions
)
SELECT
    account_id,
    CASE
        WHEN LEFT(account_id, 1) = 'C' THEN 'Customer'
        WHEN LEFT(account_id, 1) = 'M' THEN 'Merchant'
        ELSE 'Unknown'
    END AS account_type,
    MIN(step) AS first_seen_step,
    MAX(step) AS last_seen_step,
    COUNT(*) AS total_tx_events
FROM all_activity
GROUP BY account_id;