"""
Generate synthetic BNPL data (customers, transactions, payments, collections,
risk_scores placeholder) using Faker. Reproducible with seed=42.

Output: data/raw/*.csv
"""
import random
from datetime import date, timedelta

import numpy as np
import pandas as pd
from faker import Faker

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

N_CUSTOMERS = 5000
# Fixed anchor date keeps the dataset reproducible regardless of run date.
TODAY = date(2025, 6, 30)

GERMAN_CITIES = [
    "Berlin", "Munich", "Hamburg", "Cologne", "Frankfurt", "Stuttgart",
    "Dusseldorf", "Dortmund", "Essen", "Leipzig", "Bremen", "Dresden",
    "Hanover", "Nuremberg", "Duisburg",
]
PRODUCT_CATEGORIES = ["Electronics", "Fashion", "Home", "Travel", "Beauty"]
COLLECTION_AGENTS = [
    "Anna Weber", "Jonas Fischer", "Lea Schneider", "Paul Becker",
    "Mia Hoffmann", "Felix Wagner", "Laura Schulz", "Tim Meyer",
]

OUT_DIR = "data/raw"


def gen_customers():
    rows = []
    for cid in range(1, N_CUSTOMERS + 1):
        age = int(np.clip(np.random.normal(38, 12), 18, 65))
        credit_score = int(np.clip(np.random.normal(650, 100), 300, 850))
        days_back = random.randint(0, 3 * 365)
        registration_date = TODAY - timedelta(days=days_back)
        rows.append({
            "customer_id": cid,
            "age": age,
            "city": random.choice(GERMAN_CITIES),
            "credit_score": credit_score,
            "registration_date": registration_date,
        })
    return pd.DataFrame(rows)


def gen_transactions(customers):
    rows = []
    tid = 1
    for _, cust in customers.iterrows():
        reg_date = cust["registration_date"]
        n_orders = np.random.poisson(3) + 1
        n_orders = min(n_orders, 10)
        earliest = max(reg_date, TODAY - timedelta(days=2 * 365))
        span_days = max((TODAY - earliest).days, 1)
        for _ in range(n_orders):
            order_date = earliest + timedelta(days=random.randint(0, span_days))
            amount = round(np.random.uniform(50, 2000), 2)
            rows.append({
                "transaction_id": tid,
                "customer_id": cust["customer_id"],
                "order_date": order_date,
                "amount": amount,
                "product_category": random.choice(PRODUCT_CATEGORIES),
            })
            tid += 1
    return pd.DataFrame(rows)


def gen_payments(transactions):
    rows = []
    pid = 1
    # ~77% On-Time, ~15% Late, ~8% Defaulted
    statuses = np.random.choice(
        ["On-Time", "Late", "Defaulted"],
        size=len(transactions),
        p=[0.77, 0.15, 0.08],
    )
    for (_, txn), status in zip(transactions.iterrows(), statuses):
        due_date = txn["order_date"] + timedelta(days=30)
        is_partial = random.random() < 0.03  # ~3% partial payments

        if status == "On-Time":
            paid_date = due_date - timedelta(days=random.randint(0, 5))
            days_late = (paid_date - due_date).days
            paid_amount = round(txn["amount"] * random.uniform(0.4, 0.95), 2) if is_partial else txn["amount"]
        elif status == "Late":
            paid_date = due_date + timedelta(days=random.randint(1, 30))
            days_late = (paid_date - due_date).days
            paid_amount = round(txn["amount"] * random.uniform(0.4, 0.95), 2) if is_partial else txn["amount"]
        else:  # Defaulted
            paid_date = pd.NaT
            days_late = np.nan
            paid_amount = round(txn["amount"] * random.uniform(0.0, 0.3), 2) if is_partial else 0.0

        rows.append({
            "payment_id": pid,
            "transaction_id": txn["transaction_id"],
            "due_date": due_date,
            "paid_date": paid_date,
            "paid_amount": paid_amount,
            "payment_status": status,
            "days_late": days_late,
        })
        pid += 1
    return pd.DataFrame(rows)


def gen_collections(transactions, payments):
    defaulted = payments[payments["payment_status"] == "Defaulted"].merge(
        transactions[["transaction_id"]], on="transaction_id"
    )
    rows = []
    case_id = 1
    for _, row in defaulted.iterrows():
        resolved = np.random.choice(["Y", "N"], p=[0.55, 0.45])
        contact_attempts = random.randint(1, 10)
        resolution_date = pd.NaT
        if resolved == "Y":
            resolution_date = row["due_date"] + timedelta(days=random.randint(5, 90))
        rows.append({
            "case_id": case_id,
            "transaction_id": row["transaction_id"],
            "assigned_agent": random.choice(COLLECTION_AGENTS),
            "contact_attempts": contact_attempts,
            "resolved": resolved,
            "resolution_date": resolution_date,
        })
        case_id += 1
    return pd.DataFrame(rows)


def gen_risk_scores_placeholder(transactions):
    # Placeholder only -- real probabilities are produced by 04_risk_score.py
    df = transactions[["customer_id", "transaction_id"]].copy()
    df["risk_score"] = np.nan
    return df


def main():
    import os
    os.makedirs(OUT_DIR, exist_ok=True)

    customers = gen_customers()
    transactions = gen_transactions(customers)
    payments = gen_payments(transactions)
    collections = gen_collections(transactions, payments)
    risk_scores = gen_risk_scores_placeholder(transactions)

    customers.to_csv(f"{OUT_DIR}/customers.csv", index=False)
    transactions.to_csv(f"{OUT_DIR}/transactions.csv", index=False)
    payments.to_csv(f"{OUT_DIR}/payments.csv", index=False)
    collections.to_csv(f"{OUT_DIR}/collections.csv", index=False)
    risk_scores.to_csv(f"{OUT_DIR}/risk_scores.csv", index=False)

    print(f"customers:    {len(customers):>6} rows")
    print(f"transactions: {len(transactions):>6} rows")
    print(f"payments:     {len(payments):>6} rows")
    print(f"collections:  {len(collections):>6} rows")
    print(f"risk_scores:  {len(risk_scores):>6} rows (placeholder)")
    print("\nPayment status distribution:")
    print(payments["payment_status"].value_counts(normalize=True).round(3))


if __name__ == "__main__":
    main()
