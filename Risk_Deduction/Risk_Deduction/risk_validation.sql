
-- ============================================================
-- BANKING TRANSACTION INTELLIGENCE
-- MEMBER 4: SUSPICIOUS ACTIVITY DETECTION
-- SQL VALIDATION SCRIPT
-- Database: Banking_Transaction_System
-- MySQL 8.0+
-- ============================================================

USE Banking_Transaction_System;

-- ------------------------------------------------------------
-- R01: HIGH VALUE TRANSACTION
-- Flag transactions above Rs. 50,000
-- ------------------------------------------------------------

SELECT
    'R01' AS rule_id,
    transaction_id,
    account_id,
    transaction_amount,
    'High value transaction' AS reason
FROM Transactions
WHERE transaction_amount > 50000;


-- ------------------------------------------------------------
-- R02: RAPID TRANSACTIONS
-- Flag a transaction occurring within 10 minutes
-- of the previous transaction for the same account.
-- ------------------------------------------------------------

WITH ordered_transactions AS (
    SELECT
        transaction_id,
        account_id,
        transaction_date,
        transaction_time,
        transaction_amount,
        LAG(
            TIMESTAMP(transaction_date, transaction_time)
        ) OVER (
            PARTITION BY account_id
            ORDER BY transaction_date, transaction_time, transaction_id
        ) AS previous_time
    FROM Transactions
),
rapid_transactions AS (
    SELECT *
    FROM ordered_transactions
    WHERE previous_time IS NOT NULL
      AND TIMESTAMPDIFF(
            MINUTE,
            previous_time,
            TIMESTAMP(transaction_date, transaction_time)
          ) BETWEEN 0 AND 9
)
SELECT
    'R02' AS rule_id,
    transaction_id,
    account_id,
    transaction_amount,
    'Transaction occurred within 10 minutes of previous account transaction' AS reason
FROM rapid_transactions;


-- ------------------------------------------------------------
-- R03: EXCESSIVE DAILY TRANSACTIONS
-- Flag transactions for an account with more than
-- 10 transactions on the same day.
-- ------------------------------------------------------------

WITH daily_counts AS (
    SELECT
        account_id,
        transaction_date,
        COUNT(*) AS daily_transaction_count
    FROM Transactions
    GROUP BY account_id, transaction_date
)
SELECT
    'R03' AS rule_id,
    t.transaction_id,
    t.account_id,
    t.transaction_amount,
    d.daily_transaction_count,
    'Account exceeded 10 transactions in one day' AS reason
FROM Transactions t
JOIN daily_counts d
    ON t.account_id = d.account_id
   AND t.transaction_date = d.transaction_date
WHERE d.daily_transaction_count > 10;


-- ------------------------------------------------------------
-- R04: DISTANT LOCATION TRANSACTIONS
-- NOT EVALUATED:
-- The current database has no latitude/longitude table.
-- Text locations alone cannot reliably calculate distance.
-- ------------------------------------------------------------

SELECT
    'R04' AS rule_id,
    'NOT EVALUATED' AS validation_status,
    'Latitude and longitude coordinates are required to calculate distance.' AS reason;


-- ------------------------------------------------------------
-- R05: THREE FAILED TRANSACTIONS FOLLOWED BY SUCCESS
-- Flag a successful transaction when the three immediately
-- preceding transactions for the same account failed,
-- and the first failed transaction was within 30 minutes.
-- ------------------------------------------------------------

WITH transaction_sequence AS (
    SELECT
        transaction_id,
        account_id,
        transaction_date,
        transaction_time,
        transaction_status,

        LAG(LOWER(TRIM(transaction_status)), 1)
            OVER (
                PARTITION BY account_id
                ORDER BY transaction_date, transaction_time, transaction_id
            ) AS status_1,

        LAG(LOWER(TRIM(transaction_status)), 2)
            OVER (
                PARTITION BY account_id
                ORDER BY transaction_date, transaction_time, transaction_id
            ) AS status_2,

        LAG(LOWER(TRIM(transaction_status)), 3)
            OVER (
                PARTITION BY account_id
                ORDER BY transaction_date, transaction_time, transaction_id
            ) AS status_3,

        LAG(
            TIMESTAMP(transaction_date, transaction_time), 3
        ) OVER (
            PARTITION BY account_id
            ORDER BY transaction_date, transaction_time, transaction_id
        ) AS first_failed_time

    FROM Transactions
)
SELECT
    'R05' AS rule_id,
    transaction_id,
    account_id,
    'Three failed transactions followed by success' AS reason
FROM transaction_sequence
WHERE LOWER(TRIM(transaction_status)) IN ('success', 'successful')
  AND status_1 = 'failed'
  AND status_2 = 'failed'
  AND status_3 = 'failed'
  AND TIMESTAMPDIFF(
        MINUTE,
        first_failed_time,
        TIMESTAMP(transaction_date, transaction_time)
      ) BETWEEN 0 AND 30;


-- ------------------------------------------------------------
-- R06: INACTIVE OR BLOCKED ACCOUNT
-- Flag transactions made using inactive or blocked accounts.
-- ------------------------------------------------------------

SELECT
    'R06' AS rule_id,
    t.transaction_id,
    t.account_id,
    a.account_status,
    'Transaction made using inactive or blocked account' AS reason
FROM Transactions t
JOIN Accounts a
    ON t.account_id = a.account_id
WHERE LOWER(TRIM(a.account_status)) IN ('inactive', 'blocked');


-- ------------------------------------------------------------
-- R07: UNUSUAL DEBIT TRANSACTION
-- Flag a successful debit greater than 3 times the average
-- of at least 5 previous successful debit transactions
-- for the same account.
-- ------------------------------------------------------------

SELECT
    'R07' AS rule_id,
    current_tx.transaction_id,
    current_tx.account_id,
    current_tx.transaction_amount,
    history.previous_average,
    'Successful debit exceeds three times its historical average' AS reason
FROM Transactions current_tx
JOIN (
    SELECT
        current_tx.transaction_id,
        current_tx.account_id,
        AVG(previous_tx.transaction_amount) AS previous_average,
        COUNT(*) AS previous_count
    FROM Transactions current_tx
    JOIN Transactions previous_tx
        ON previous_tx.account_id = current_tx.account_id
       AND TIMESTAMP(
            previous_tx.transaction_date,
            previous_tx.transaction_time
           ) < TIMESTAMP(
            current_tx.transaction_date,
            current_tx.transaction_time
           )
    WHERE LOWER(TRIM(previous_tx.transaction_type)) = 'debit'
      AND LOWER(TRIM(previous_tx.transaction_status))
          IN ('success', 'successful')
      AND LOWER(TRIM(current_tx.transaction_type)) = 'debit'
      AND LOWER(TRIM(current_tx.transaction_status))
          IN ('success', 'successful')
    GROUP BY
        current_tx.transaction_id,
        current_tx.account_id
    HAVING COUNT(*) >= 5
) history
    ON current_tx.transaction_id = history.transaction_id
WHERE current_tx.transaction_amount > 3 * history.previous_average;


-- ------------------------------------------------------------
-- ACCOUNT STATUS SUMMARY
-- ------------------------------------------------------------

SELECT
    account_status,
    COUNT(*) AS total_accounts
FROM Accounts
GROUP BY account_status;


-- ------------------------------------------------------------
-- TRANSACTION SUMMARY
-- ------------------------------------------------------------

SELECT
    transaction_status,
    COUNT(*) AS total_transactions
FROM Transactions
GROUP BY transaction_status;


-- ------------------------------------------------------------
-- END OF SQL VALIDATION SCRIPT
-- ------------------------------------------------------------
