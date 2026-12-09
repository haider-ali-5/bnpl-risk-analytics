-- BNPL Risk & Collection Analytics -- Documented KPI queries
-- Run against sql/bnpl.db (SQLite). Each query is documented with its
-- business purpose before the statement.

-- ============================================================
-- 1. Overall default rate (%)
-- Share of all payments that ended up Defaulted.
-- ============================================================
SELECT
    ROUND(100.0 * SUM(CASE WHEN payment_status = 'Defaulted' THEN 1 ELSE 0 END) / COUNT(*), 2) AS overall_default_rate_pct
FROM payments;

-- ============================================================
-- 2. Revenue at risk (EUR)
-- Sum of transaction amounts tied to Defaulted payments.
-- ============================================================
SELECT
    ROUND(SUM(t.amount), 2) AS revenue_at_risk_eur
FROM transactions t
JOIN payments p ON p.transaction_id = t.transaction_id
WHERE p.payment_status = 'Defaulted';

-- ============================================================
-- 3. Average days late (Late + Defaulted payments with a value)
-- Defaulted rows have NULL days_late (never paid) and are excluded
-- from the average by definition; only realised lateness counts.
-- ============================================================
SELECT
    ROUND(AVG(days_late), 2) AS avg_days_late
FROM payments
WHERE payment_status IN ('Late', 'Defaulted') AND days_late IS NOT NULL;

-- ============================================================
-- 4. Top 10 high-risk customers by average risk score
-- ============================================================
SELECT
    customer_id,
    city,
    credit_score,
    total_orders,
    total_spend,
    avg_risk_score
FROM vw_customer_risk_profile
WHERE avg_risk_score IS NOT NULL
ORDER BY avg_risk_score DESC
LIMIT 10;

-- ============================================================
-- 5. Month-over-month default rate change (percentage points)
-- ============================================================
SELECT
    month,
    default_rate_pct,
    ROUND(default_rate_pct - LAG(default_rate_pct) OVER (ORDER BY month), 2) AS mom_change_pp
FROM vw_monthly_default_rate
ORDER BY month;

-- ============================================================
-- 6. Collection efficiency per agent
-- ============================================================
SELECT
    agent,
    total_cases,
    resolved_cases,
    efficiency_pct,
    avg_contact_attempts
FROM vw_collection_performance
ORDER BY efficiency_pct DESC;
