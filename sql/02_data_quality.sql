WITH total_stats AS (
    SELECT COUNT(*) AS total_rows FROM transactions
),
dq_checks AS (
    -- 1. Completeness: Critical columns must not be NULL
    SELECT
        'DQ-01: Completeness (Null Check)' AS rule_name,
        'Critical fields (tx_type, amount, name_orig, name_dest, is_fraud) are non-null' AS rule_description,
        COUNT(*) FILTER (
            WHERE tx_type IS NULL
               OR amount IS NULL
               OR name_orig IS NULL
               OR name_dest IS NULL
               OR is_fraud IS NULL
        ) AS failed_rows
    FROM transactions

    UNION ALL

    -- 2. Uniqueness: Surrogate tx_id must be unique
    SELECT
        'DQ-02: Uniqueness (Primary Key)' AS rule_name,
        'No duplicate tx_id values exist in transactions' AS rule_description,
        COUNT(*) - COUNT(DISTINCT tx_id) AS failed_rows
    FROM transactions

    UNION ALL

    -- 3. Validity: Zero or negative transaction amounts
    SELECT
        'DQ-03: Validity (Non-Positive Amount)' AS rule_name,
        'Transaction amount must be strictly greater than 0' AS rule_description,
        COUNT(*) FILTER (WHERE amount <= 0) AS failed_rows
    FROM transactions

    UNION ALL

    -- 4. Validity: Negative account balances
    SELECT
        'DQ-04: Validity (Negative Balances)' AS rule_name,
        'Originator and destination balances must be >= 0' AS rule_description,
        COUNT(*) FILTER (
            WHERE old_balance_orig < 0
               OR new_balance_orig < 0
               OR old_balance_dest < 0
               OR new_balance_dest < 0
        ) AS failed_rows
    FROM transactions

    UNION ALL

    -- 5. Accounting Integrity: Originator balance reconciliation
    SELECT
        'DQ-05: Originator Balance Conservation' AS rule_name,
        'ROUND(old_balance_orig - amount, 2) = ROUND(new_balance_orig, 2)' AS rule_description,
        COUNT(*) FILTER (
            WHERE ROUND(old_balance_orig - amount, 2) != ROUND(new_balance_orig, 2)
        ) AS failed_rows
    FROM transactions

    UNION ALL

    -- 6. Accounting Integrity: Destination balance reconciliation (Customer accounts only)
    SELECT
        'DQ-06: Destination Balance Conservation (Customer)' AS rule_name,
        'ROUND(old_balance_dest + amount, 2) = ROUND(new_balance_dest, 2) for C-accounts' AS rule_description,
        COUNT(*) FILTER (
            WHERE LEFT(name_dest, 1) = 'C'
              AND ROUND(old_balance_dest + amount, 2) != ROUND(new_balance_dest, 2)
        ) AS failed_rows
    FROM transactions
)
SELECT
    d.rule_name,
    t.total_rows,
    d.failed_rows,
    ROUND(d.failed_rows * 100.0 / t.total_rows, 4) AS fail_pct,
    CASE
        WHEN d.failed_rows = 0 THEN 'PASS'
        ELSE 'FLAGGED (INVESTIGATE)'
    END AS status
FROM dq_checks d
CROSS JOIN total_stats t;
