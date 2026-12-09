"""
Create the SQLite warehouse and load the processed CSVs into it.

Input:  data/processed/*.csv, sql/schema.sql, sql/views.sql
Output: sql/bnpl.db
"""
import sqlite3

import pandas as pd

DB_PATH = "sql/bnpl.db"
PROCESSED_DIR = "data/processed"


def run_sql_file(conn, path):
    with open(path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())


def load_table(conn, csv_path, table_name):
    df = pd.read_csv(csv_path)
    if "high_risk" in df.columns:
        df["high_risk"] = df["high_risk"].astype(bool).astype(int)
    df.to_sql(table_name, conn, if_exists="append", index=False)
    print(f"  loaded {len(df):>6} rows -> {table_name}")


def main():
    conn = sqlite3.connect(DB_PATH)
    try:
        print("Creating schema...")
        run_sql_file(conn, "sql/schema.sql")

        print("Loading tables...")
        load_table(conn, f"{PROCESSED_DIR}/customers.csv", "customers")
        load_table(conn, f"{PROCESSED_DIR}/transactions.csv", "transactions")
        load_table(conn, f"{PROCESSED_DIR}/payments.csv", "payments")
        load_table(conn, f"{PROCESSED_DIR}/collections.csv", "collections")
        load_table(conn, f"{PROCESSED_DIR}/risk_scores.csv", "risk_scores")

        print("Creating views...")
        run_sql_file(conn, "sql/views.sql")
        conn.commit()

        print("Exporting views to CSV for Power BI import...")
        for view in [
            "vw_monthly_default_rate",
            "vw_customer_risk_profile",
            "vw_collection_performance",
            "vw_payment_behaviour",
        ]:
            df = pd.read_sql(f"SELECT * FROM {view}", conn)
            df.to_csv(f"{PROCESSED_DIR}/{view}.csv", index=False)
            print(f"  exported {len(df):>6} rows -> {PROCESSED_DIR}/{view}.csv")

        print(f"\nDatabase ready at {DB_PATH}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
