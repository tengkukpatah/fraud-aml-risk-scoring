-- Query 1: Overall Fraud Rate (How rare is a needle in this haystack?)
SELECT
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS total_fraud_cases,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS total_fraud_loss
FROM transactions;

-- Query 2: Fraud by Transaction Type (Which channels do criminals use?)
SELECT
    tx_type,
    COUNT(*) AS total_tx,
    SUM(is_fraud) AS fraud_tx,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 4) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_loss_amount
FROM transactions
GROUP BY tx_type
ORDER BY fraud_tx DESC, total_tx DESC;

-- Query 3: Old Rule-Based Alarm vs. Actual Fraud (Confusion Matrix)
SELECT
    is_fraud AS actual_fraud,
    is_flagged_fraud AS legacy_rule_flagged,
    COUNT(*) AS tx_count
FROM transactions
GROUP BY is_fraud, is_flagged_fraud
ORDER BY actual_fraud DESC, legacy_rule_flagged DESC;

-- Query 4: Amount Comparison on Risky Channels + Zero-Amount Check
SELECT
    tx_type,
    is_fraud,
    COUNT(*) AS tx_count,
    COUNT(*) FILTER (WHERE amount = 0) AS zero_amount_count,
    ROUND(MEDIAN(amount), 2) AS median_amount,
    ROUND(QUANTILE_CONT(amount, 0.90), 2) AS p90_amount,
    ROUND(QUANTILE_CONT(amount, 0.99), 2) AS p99_amount
FROM transactions
WHERE tx_type IN ('TRANSFER', 'CASH_OUT')
GROUP BY tx_type, is_fraud
ORDER BY tx_type, is_fraud;
