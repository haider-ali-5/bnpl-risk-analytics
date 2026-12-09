"""
Clean raw BNPL CSVs, derive engineered columns, and save processed output.

Input:  data/raw/*.csv
Output: data/processed/*.csv
"""
import os

import numpy as np
import pandas as pd

RAW_DIR = "data/raw"
PROCESSED_DIR = "data/processed"

AGE_BINS = [17, 25, 35, 45, 55, 65]
AGE_LABELS = ["18-25", "26-35", "36-45", "46-55", "56-65"]


def load_raw():
    customers = pd.read_csv(f"{RAW_DIR}/customers.csv", parse_dates=["registration_date"])
    transactions = pd.read_csv(f"{RAW_DIR}/transactions.csv", parse_dates=["order_date"])
    payments = pd.read_csv(f"{RAW_DIR}/payments.csv", parse_dates=["due_date", "paid_date"])
    collections = pd.read_csv(f"{RAW_DIR}/collections.csv", parse_dates=["resolution_date"])
    return customers, transactions, payments, collections


def clean_payments(payments):
    payments = payments.copy()

    # Recalculate days_late from due_date / paid_date (source of truth).
    payments["days_late"] = (payments["paid_date"] - payments["due_date"]).dt.days

    # Derive payment_status from days_late; NULL paid_date == Defaulted.
    def status(days_late):
        if pd.isna(days_late):
            return "Defaulted"
        if days_late <= 0:
            return "On-Time"
        if days_late <= 30:
            return "Late"
        return "Defaulted"

    payments["payment_status"] = payments["days_late"].apply(status)

    # NULLs in paid_date (Defaulted rows) -> no paid_date, days_late left NaN,
    # paid_amount defaults to 0 if missing.
    payments["paid_amount"] = payments["paid_amount"].fillna(0.0)

    return payments


def clean_customers(customers):
    customers = customers.copy()
    customers["age_group"] = pd.cut(
        customers["age"], bins=AGE_BINS, labels=AGE_LABELS
    )
    return customers


def flag_high_risk(customers, transactions, payments):
    defaulted_txn_ids = set(payments.loc[payments["payment_status"] == "Defaulted", "transaction_id"])
    defaulted_customers = set(
        transactions.loc[transactions["transaction_id"].isin(defaulted_txn_ids), "customer_id"]
    )
    customers = customers.copy()
    customers["high_risk"] = (
        (customers["credit_score"] < 500) & (customers["customer_id"].isin(defaulted_customers))
    )
    return customers


def main():
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    customers, transactions, payments, collections = load_raw()

    payments = clean_payments(payments)
    customers = clean_customers(customers)
    customers = flag_high_risk(customers, transactions, payments)

    customers.to_csv(f"{PROCESSED_DIR}/customers.csv", index=False)
    transactions.to_csv(f"{PROCESSED_DIR}/transactions.csv", index=False)
    payments.to_csv(f"{PROCESSED_DIR}/payments.csv", index=False)
    collections.to_csv(f"{PROCESSED_DIR}/collections.csv", index=False)

    print("Cleaned payment_status distribution:")
    print(payments["payment_status"].value_counts(normalize=True).round(3))
    print(f"\nHigh-risk customers flagged: {customers['high_risk'].sum()} / {len(customers)}")
    print(f"\nSaved cleaned CSVs to {PROCESSED_DIR}/")


if __name__ == "__main__":
    main()
