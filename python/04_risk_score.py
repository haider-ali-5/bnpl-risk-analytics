"""
Train a logistic regression default-risk model and score every transaction.

Features: credit_score, age, amount, days_late
Target:   is_default (1 if payment_status == "Defaulted")

Input:  data/processed/{customers,transactions,payments}.csv
Output: data/processed/risk_scores.csv (customer_id, transaction_id, risk_score)
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

PROCESSED_DIR = "data/processed"


def load_data():
    customers = pd.read_csv(f"{PROCESSED_DIR}/customers.csv")
    transactions = pd.read_csv(f"{PROCESSED_DIR}/transactions.csv")
    payments = pd.read_csv(f"{PROCESSED_DIR}/payments.csv")
    return customers, transactions, payments


def build_feature_frame(customers, transactions, payments):
    df = transactions.merge(payments, on="transaction_id", how="left")
    df = df.merge(customers[["customer_id", "age", "credit_score"]], on="customer_id", how="left")
    df["is_default"] = (df["payment_status"] == "Defaulted").astype(int)
    # Defaulted rows have no days_late (NULL paid_date) -> impute with the
    # observed max lateness so the model sees "worse than any resolved late payment".
    max_late = df.loc[df["days_late"].notna(), "days_late"].max()
    df["days_late_filled"] = df["days_late"].fillna(max_late + 1)
    return df


def main():
    customers, transactions, payments = load_data()
    df = build_feature_frame(customers, transactions, payments)

    feature_cols = ["credit_score", "age", "amount", "days_late_filled"]
    X = df[feature_cols]
    y = df["is_default"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    model = LogisticRegression(random_state=42, class_weight="balanced")
    model.fit(X_train_scaled, y_train)

    y_pred = model.predict(X_test_scaled)
    y_proba_test = model.predict_proba(X_test_scaled)[:, 1]

    print("Classification report (test set):")
    print(classification_report(y_test, y_pred, target_names=["Not Default", "Default"]))
    print(f"ROC AUC: {roc_auc_score(y_test, y_proba_test):.4f}")

    # Score every transaction and persist.
    X_all_scaled = scaler.transform(X[feature_cols])
    df["risk_score"] = model.predict_proba(X_all_scaled)[:, 1].round(4)

    risk_scores = df[["customer_id", "transaction_id", "risk_score"]]
    risk_scores.to_csv(f"{PROCESSED_DIR}/risk_scores.csv", index=False)
    print(f"\nSaved {len(risk_scores)} risk scores to {PROCESSED_DIR}/risk_scores.csv")


if __name__ == "__main__":
    main()
