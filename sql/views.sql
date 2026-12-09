-- BNPL Risk & Collection Analytics -- Analytical views for Power BI
-- Executed by sql/load_data.py after tables are loaded.

DROP VIEW IF EXISTS vw_monthly_default_rate;
DROP VIEW IF EXISTS vw_customer_risk_profile;
DROP VIEW IF EXISTS vw_collection_performance;
DROP VIEW IF EXISTS vw_payment_behaviour;

-- Monthly default rate trend (based on payment due_date)
CREATE VIEW vw_monthly_default_rate AS
SELECT
    strftime('%Y-%m', due_date)                                   AS month,
    COUNT(*)                                                      AS total_payments,
    SUM(CASE WHEN payment_status = 'Defaulted' THEN 1 ELSE 0 END) AS defaults,
    ROUND(
        100.0 * SUM(CASE WHEN payment_status = 'Defaulted' THEN 1 ELSE 0 END) / COUNT(*),
        2
    )                                                              AS default_rate_pct
FROM payments
GROUP BY month
ORDER BY month;

-- Per-customer risk profile
CREATE VIEW vw_customer_risk_profile AS
SELECT
    c.customer_id,
    c.age,
    c.city,
    c.credit_score,
    COUNT(DISTINCT t.transaction_id)                                AS total_orders,
    ROUND(SUM(t.amount), 2)                                         AS total_spend,
    ROUND(AVG(r.risk_score), 4)                                     AS avg_risk_score,
    SUM(CASE WHEN p.payment_status = 'Defaulted' THEN 1 ELSE 0 END) AS defaults
FROM customers c
LEFT JOIN transactions t ON t.customer_id = c.customer_id
LEFT JOIN payments p ON p.transaction_id = t.transaction_id
LEFT JOIN risk_scores r ON r.transaction_id = t.transaction_id
GROUP BY c.customer_id, c.age, c.city, c.credit_score;

-- Collection agent performance
CREATE VIEW vw_collection_performance AS
SELECT
    assigned_agent                                              AS agent,
    COUNT(*)                                                    AS total_cases,
    SUM(CASE WHEN resolved = 'Y' THEN 1 ELSE 0 END)             AS resolved_cases,
    ROUND(100.0 * SUM(CASE WHEN resolved = 'Y' THEN 1 ELSE 0 END) / COUNT(*), 2) AS efficiency_pct,
    ROUND(AVG(contact_attempts), 2)                             AS avg_contact_attempts
FROM collections
GROUP BY assigned_agent;

-- Payment behaviour by product category x month
CREATE VIEW vw_payment_behaviour AS
SELECT
    t.product_category,
    strftime('%Y-%m', t.order_date)                                  AS month,
    SUM(CASE WHEN p.payment_status = 'On-Time' THEN 1 ELSE 0 END)    AS on_time_count,
    SUM(CASE WHEN p.payment_status = 'Late' THEN 1 ELSE 0 END)       AS late_count,
    SUM(CASE WHEN p.payment_status = 'Defaulted' THEN 1 ELSE 0 END)  AS default_count
FROM transactions t
JOIN payments p ON p.transaction_id = t.transaction_id
GROUP BY t.product_category, month
ORDER BY month, t.product_category;
