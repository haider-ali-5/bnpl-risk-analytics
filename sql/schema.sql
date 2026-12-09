-- BNPL Risk & Collection Analytics -- SQLite schema
-- Run via sql/load_data.py, which executes this file before inserting data.

DROP TABLE IF EXISTS risk_scores;
DROP TABLE IF EXISTS collections;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id         INTEGER PRIMARY KEY,
    age                  INTEGER NOT NULL,
    city                 TEXT NOT NULL,
    credit_score         INTEGER NOT NULL,
    registration_date    DATE NOT NULL,
    age_group            TEXT,
    high_risk            INTEGER  -- 0/1
);

CREATE TABLE transactions (
    transaction_id       INTEGER PRIMARY KEY,
    customer_id          INTEGER NOT NULL,
    order_date           DATE NOT NULL,
    amount               DECIMAL(10, 2) NOT NULL,
    product_category     TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
);

CREATE TABLE payments (
    payment_id           INTEGER PRIMARY KEY,
    transaction_id        INTEGER NOT NULL,
    due_date              DATE NOT NULL,
    paid_date             DATE,
    paid_amount           DECIMAL(10, 2),
    payment_status        TEXT NOT NULL CHECK (payment_status IN ('On-Time', 'Late', 'Defaulted')),
    days_late             INTEGER,
    FOREIGN KEY (transaction_id) REFERENCES transactions (transaction_id)
);

CREATE TABLE collections (
    case_id               INTEGER PRIMARY KEY,
    transaction_id        INTEGER NOT NULL,
    assigned_agent         TEXT NOT NULL,
    contact_attempts       INTEGER NOT NULL,
    resolved               TEXT NOT NULL CHECK (resolved IN ('Y', 'N')),
    resolution_date        DATE,
    FOREIGN KEY (transaction_id) REFERENCES transactions (transaction_id)
);

CREATE TABLE risk_scores (
    customer_id           INTEGER NOT NULL,
    transaction_id         INTEGER NOT NULL,
    risk_score              REAL NOT NULL CHECK (risk_score BETWEEN 0.0 AND 1.0),
    PRIMARY KEY (transaction_id),
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    FOREIGN KEY (transaction_id) REFERENCES transactions (transaction_id)
);

CREATE INDEX idx_transactions_customer ON transactions (customer_id);
CREATE INDEX idx_payments_transaction ON payments (transaction_id);
CREATE INDEX idx_collections_transaction ON collections (transaction_id);
CREATE INDEX idx_risk_scores_customer ON risk_scores (customer_id);
