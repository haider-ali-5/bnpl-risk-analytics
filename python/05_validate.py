"""Check the processed data and recompute the dashboard numbers outside Power BI.

Run after 03_cleaning.py / 04_risk_score.py:   python python/05_validate.py
- Part 1 checks the data (unique keys, links between tables, valid values). Exit code 1 if any check fails.
- Part 2 prints the numbers the dashboard should show with Year = All, so you can compare
  them with the cards on the Overview, Customers and Collections pages.
Only the Python standard library is used.
"""
import csv
import os
import sys
from datetime import date

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "processed")
DATE_TABLE = (date(2023, 7, 1), date(2025, 7, 31))  # CALENDAR() range of the 'Date' table


def load(name):
    with open(os.path.join(DATA, name + ".csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


cust, trx, pay, coll, risk = (load(n) for n in
                              ("customers", "transactions", "payments", "collections", "risk_scores"))
d = date.fromisoformat
failed = 0


def check(ok, text):
    global failed
    print(("  PASS  " if ok else "  FAIL  ") + text)
    failed += not ok


# ---------------------------------------------------------------- part 1: data checks
print("Data checks")
cust_ids = {r["customer_id"] for r in cust}
trx_ids = {r["transaction_id"] for r in trx}
check(len(cust_ids) == len(cust), f"customer_id is unique ({len(cust):,} customers)")
check(len(trx_ids) == len(trx), f"transaction_id is unique ({len(trx):,} transactions)")
check(len({r['payment_id'] for r in pay}) == len(pay), "payment_id is unique")
check(len({r['case_id'] for r in coll}) == len(coll), "case_id is unique")
check(all(r["customer_id"] in cust_ids for r in trx), "every transaction belongs to a known customer")
for name, rows in (("payment", pay), ("collection case", coll), ("risk score", risk)):
    check(all(r["transaction_id"] in trx_ids for r in rows), f"every {name} belongs to a known transaction")
check(len({r["transaction_id"] for r in pay}) == len(pay), "one payment per transaction")
check(all(float(r["amount"]) > 0 for r in trx), "transaction amounts are positive")
check(all(300 <= int(r["credit_score"]) <= 850 for r in cust), "credit scores are between 300 and 850")
check(all(0 <= float(r["risk_score"]) <= 1 for r in risk), "risk scores are between 0 and 1")
check(all(r["payment_status"] in ("On-Time", "Late", "Defaulted") for r in pay), "payment status is known")
check(all(float(r["days_late"]) <= 0 for r in pay if r["payment_status"] == "On-Time"),
      "on-time payments have days_late <= 0 (negative = paid early)")
check(all(float(r["days_late"]) > 0 for r in pay if r["payment_status"] == "Late"), "late payments have days_late > 0")
check(all(r["days_late"] == "" for r in pay if r["payment_status"] == "Defaulted"),
      "defaulted payments have no days_late (never paid)")
defaulted = {r["transaction_id"] for r in pay if r["payment_status"] == "Defaulted"}
check(all(r["transaction_id"] in defaulted for r in coll), "collection cases exist only for defaulted payments")
check(all(r["resolved"] in ("Y", "N") for r in coll), "resolved is Y or N")
outside = sum(not (DATE_TABLE[0] <= d(r["due_date"]) <= DATE_TABLE[1]) for r in pay)
check(outside == 0, f"every due date is inside the Date table ({outside} outside)")

# ---------------------------------------------------------------- part 2: dashboard numbers
amount = {r["transaction_id"]: float(r["amount"]) for r in trx}
due = {r["transaction_id"]: d(r["due_date"]) for r in pay}
status = {r["transaction_id"]: r["payment_status"] for r in pay}
high = {r["customer_id"] for r in cust if r["high_risk"] == "True"}
active_high = {r["customer_id"] for r in trx if r["customer_id"] in high and r["transaction_id"] in due}


def kpis(tids):
    tids = [t for t in tids if t in due]
    cases = [c for c in coll if c["transaction_id"] in set(tids)]
    dflt = [t for t in tids if status[t] == "Defaulted"]
    late = [float(p["days_late"]) for p in pay if p["transaction_id"] in set(tids) and p["payment_status"] == "Late"]
    return {
        "Total Transactions": len(tids),
        "Default Rate %": 100 * len(dflt) / len(tids),
        "Revenue at Risk": sum(amount[t] for t in dflt),
        "Collection Efficiency %": 100 * sum(c["resolved"] == "Y" for c in cases) / len(cases),
        "Total Cases": len(cases),
        "Unresolved Cases": sum(c["resolved"] == "N" for c in cases),
        "Avg Days Late": sum(late) / len(late),
    }


print("\nDashboard numbers (Year = All)")
k = kpis(list(due))
k["Total Transaction Value"] = sum(amount.values())
k["High Risk Customers"] = len(active_high)
for name, v in k.items():
    txt = f"{v:,.2f}" if isinstance(v, float) else f"{v:,}"
    print(f"  {name:<26}{txt:>16}")

# YoY as the cards show it: latest year vs the year before, same months only
years = sorted({v.year for v in due.values()})
cur_y = years[-1]
months = {v.month for v in due.values() if v.year == cur_y} & {v.month for v in due.values() if v.year == cur_y - 1}
cur = kpis([t for t, v in due.items() if v.year == cur_y and v.month in months])
prev = kpis([t for t, v in due.items() if v.year == cur_y - 1 and v.month in months])
print(f"\nYoY on the cards: months {min(months)}-{max(months)} of {cur_y} vs {cur_y - 1}")
for name in ("Total Transactions", "Default Rate %", "Revenue at Risk", "Collection Efficiency %",
             "Total Cases", "Unresolved Cases"):
    if name.endswith("%"):
        print(f"  {name:<26}{cur[name] - prev[name]:>+12.1f} pp")
    else:
        print(f"  {name:<26}{100 * (cur[name] - prev[name]) / prev[name]:>+12.1f} %")

print("\nAll checks passed." if not failed else f"\n{failed} check(s) FAILED.")
sys.exit(1 if failed else 0)
