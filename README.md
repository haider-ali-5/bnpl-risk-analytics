# BNPL Risk & Collection Analytics Dashboard

## Problem Statement

Buy Now Pay Later (BNPL) companies like Klarna and Riverty let customers buy
goods on credit and repay in instalments. The core business risk is
**default** — customers failing to repay. This project simulates the full
analytics pipeline a BI/Data Analyst would own at a company like this: from
raw data generation to an executive Power BI dashboard tracking default
rates, collection efficiency, and customer risk profiles.

## Tech Stack

| Tool | Purpose |
|------|---------|
| Python (Pandas, NumPy, Faker, scikit-learn, Matplotlib, Seaborn) | Data generation, EDA, cleaning, logistic-regression risk scoring |
| SQL (SQLite) | Data warehouse schema, analytical views, KPI queries |
| Power BI Desktop | Interactive dashboard ("BNPL Risk Pulse"): 4 pages + a drill-through page |
| Git + GitHub | Version control, portfolio presentation |

## Project Structure

```
bnpl-analytics/
├── data/
│   ├── raw/            # Synthetic CSVs from Faker (seed=42)
│   └── processed/      # Cleaned tables + exported SQL views for Power BI
├── python/
│   ├── 01_data_gen.py      # Synthetic data generation
│   ├── 02_eda.ipynb        # Exploratory analysis + charts
│   ├── 03_cleaning.py      # Cleaning + feature engineering
│   ├── 04_risk_score.py    # Logistic Regression risk model
│   └── 05_validate.py      # Data checks + the numbers the dashboard should show
├── sql/
│   ├── schema.sql       # Table definitions (PK/FK)
│   ├── load_data.py     # Loads processed CSVs into SQLite + exports views
│   ├── views.sql         # 4 analytical views for Power BI
│   └── queries.sql       # 6 documented KPI queries
├── powerbi/
│   ├── dashboard.pbix                 # Compiled Power BI report
│   ├── BNPL Risk Pulse.pbip           # Power BI Project (open this in Desktop)
│   ├── BNPL Risk Pulse.Report/        # Report layout (5 pages, PBIR JSON)
│   ├── BNPL Risk Pulse.SemanticModel/ # Data model in TMDL (tables, relationships, measures)
│   ├── theme.json            # "BNPL Risk Pulse" custom Power BI theme
│   ├── dax_measures.dax      # All DAX measures (fallback reference)
│   ├── tools/                # Python scripts that generated the report/model changes
│   └── DASHBOARD_GUIDE.md    # How to open the .pbip + manual build guide
├── screenshots/
│   ├── eda/             # EDA charts (PNG)
│   └── dashboard/       # One screenshot per dashboard page
├── requirements.txt
└── README.md
```

## How to Run

```bash
pip install -r requirements.txt

python python/01_data_gen.py          # generate 5 raw CSVs (seed=42, 5000 customers)
jupyter nbconvert --to notebook --execute --inplace python/02_eda.ipynb
python python/03_cleaning.py          # clean + feature-engineer -> data/processed/
python python/04_risk_score.py        # train risk model, score every transaction

python sql/load_data.py               # build sql/bnpl.db, create views, export CSVs for Power BI
python python/05_validate.py          # 19 data checks + expected dashboard numbers (exit 1 on failure)

# Power BI: open powerbi/dashboard.pbix directly, or File > Open >
# "powerbi/BNPL Risk Pulse.pbip" in Power BI Desktop and click Refresh.
```

All five CSV queries read from one Power BI parameter, **DataFolder**. If
the project lives somewhere other than `D:\BNPL_analytics\BNPL_analytics`,
open Transform data > Edit parameters, set DataFolder to your
`data\processed\` folder (keep the trailing `\`), then click Refresh.

## Dashboard

![Dashboard tour](screenshots/dashboard/dashboard_tour.gif)

The dashboard ships in two forms:

- `powerbi/dashboard.pbix`: the compiled Power BI file, ready to open.
- `powerbi/BNPL Risk Pulse.pbip`: the same report as a **Power BI Project**
  (data model in TMDL, report pages in PBIR JSON), so every table,
  relationship, DAX measure and visual is diffable in Git.

Both use the custom `theme.json` (teal palette, dark-teal sidebar) and the
`Payments[due_date] → Date[DateKey]` relationship that drives the monthly
trend and the category × quarter heatmap. Build notes and the bugs fixed
along the way are in `powerbi/DASHBOARD_GUIDE.md`.

### How it works

- **One look on every page:** a dark-teal sidebar, a page header and white
  rounded cards.
  - One status-colour system: On-Time = teal, Late = amber, Defaulted = red.
  - Orange marks the highest bar.
  - The heatmap uses a light-to-teal ramp.
- **Filters that follow you:** the Year and Quarter dropdowns are synced
  across all pages. Pick 2025 on any page and every page shows 2025.
- **Year-over-year on the KPI cards:** the KPI cards on pages 1–3 always
  show a change line, for example "▲ 182,8% Jan-Jul 2025 vs 2024".
  The labels use the German number format (decimal comma), like the cards.
  - With Year = All, it compares the latest year with the year before.
  - With one year picked, it compares that year with the year before.
  - Only months that both years have are compared.
  - Teal means better, red means worse.
  - For 2023, which has no prior year, the card says "No 2022 data to
    compare".
- **Sidebar navigation:** page buttons in the sidebar (Ctrl+click in Power BI
  Desktop, plain click once published).
- **Customer drill-through:** right-click a customer in the highest-risk
  table, then choose Drill through > Customer Detail. The page shows that
  customer's credit and risk score, payments and transactions.

**Page 1 — Executive Overview:**
- KPI cards: Total Transactions, Default Rate %, Revenue at Risk and
  Collection Efficiency %.
- Monthly default-rate trend, covering all months without a scrollbar.
- Payment-status donut.
- Default rate by product and by city.
- Highest-risk customers table.

![Executive Overview](screenshots/dashboard/page1_executive_overview.png)

**Page 2 — Customer Risk Profile:**
- KPI cards: High Risk Customers, Avg Risk Score and Default Rate %.
  High Risk Customers counts flagged customers with payments due in the
  selected period (79 in total, 59 in 2024).
- Credit score vs. risk score by city, with dashed average lines. The city
  with the highest risk is shown in orange.
- Default rate by age group.

![Customer Risk Profile](screenshots/dashboard/page2_customer_risk_profile.png)

**Page 3 — Collections Performance:**
- KPI cards: Total Cases, Unresolved Cases and Avg Contact Attempts.
- Resolved vs. unresolved cases by agent.
- Collection efficiency gauge against an 80% target.
- Largest unresolved cases.

![Collections Performance](screenshots/dashboard/page3_collections_performance.png)

**Page 4 — Payment Behaviour:**
- Product-category × quarter default-rate heatmap.
- On-Time / Late / Defaulted column chart.
- Average days late by quarter.

![Payment Behaviour](screenshots/dashboard/page4_payment_behaviour.png)

**Customer Detail (drill-through):**
- One customer's credit score, risk score, transactions and default rate.
- Their payments by status and amount by product.
- Every transaction with its due date and status.

![Customer Detail](screenshots/dashboard/page5_customer_detail.png)

## Key Insights (from the generated dataset)

- The **26-35 age group has the highest default rate (8.18%)**, only
  modestly above the 56-65 group (7.06%) — age is a weak default signal in
  this dataset (≈1pp spread).
- Default rate is **fairly flat across credit-score bands (6.9%–8.1%)** in
  this synthetic dataset, since payment outcomes were generated
  independently of credit score with fixed noise ratios. In a real BNPL
  portfolio, credit score would typically carry a much stronger signal —
  worth calling out as a modelling caveat when discussing this project.
- **Fashion carries the highest revenue at risk (~€334K)** and the highest
  category default rate (8.06%), narrowly ahead of Beauty and Travel.
- **Nuremberg has the highest city default rate (9.32%)**; Berlin the
  lowest (6.06%) — a ~3.3pp spread across the 15 cities.
- **Collection efficiency ranges 49%–59% across the 8 agents**, all below
  the 80% target used on the Page 3 gauge — average 5.4 contact attempts
  per resolved case.
- **79 customers** are flagged `high_risk` (credit score < 500 **and** at
  least one Defaulted payment).

## Business Impact & Recommendations

The question the dashboard answers: **how much money is at risk, where does
it come from, and how much of it does collections bring back?**

| Finding | Number |
|---|---|
| Transaction value | €20.4M across 19,754 transactions |
| Revenue at risk (defaulted) | **€1.55M (7.6%)** |
| Late but paid | €3.16M |
| Collection cases / resolved | 1,495 / 821 (**54.9%**, target 80%) |
| Unresolved | 674 cases worth €718K |

1. **Collections, not customer quality, is the bottleneck.** From Jan–Jul
   2024 to Jan–Jul 2025, volume grew 183% while the default rate rose only
   0.3 pp. Over the same months unresolved cases grew 233% and collection
   efficiency fell 5.3 pp.
2. **More calls do not help.** Cases with 1–3 contact attempts were resolved
   57% of the time, and cases with 7 or more only 54%. Change the approach
   (offer payment plans, choose a different channel or timing) rather than
   add attempts.
3. **Agent spread.** Resolution rates run from 49.4% to 59.0%. Share what the
   best agents do.

Estimated recovery potential (simple estimates: each extra resolved case
assumes the average unresolved amount, €1,065):

| Action | Potential |
|---|---|
| Lift collection efficiency from 55% to the 80% target | **≈ €400K** (375 more cases) |
| Bring every agent up to the best agent's rate | ≈ €65K |
| Bring Nuremberg's default rate to the average | ≈ €26K |
| Bring Fashion's default rate to the average | ≈ €20K |

The biggest lever is collections (≈ €400K). Restricting cities or product
categories is worth about a tenth of that.

## Limitations

- **Synthetic data.** All figures are *potential*, not money actually
  saved or recovered.
- **Risk-score leakage.** The model uses `days_late`, which exists only for
  paid instalments, so it separates defaults almost perfectly. Do not read
  it as real predictive performance.
- **Circular high-risk flag.** `high_risk` requires at least one default,
  so "high-risk customers default more" is true by definition.
- **Credit score barely matters.** Payment outcomes were generated
  independently of credit score: 740+ defaults 8.2%, <580 7.1%.
- **Partial history.** Data starts July 2023, so 2023 has no prior year to
  compare. The YoY cards compare only months that both years have.
- **Descriptive only.** There is no forecast or out-of-time model
  validation.
- **Model design choice.** `Payments → Transactions` filters in both
  directions so that the date slicers reach transactions, customers and
  collections. This is fine at this size but should be revisited for a
  larger model.

## Data Notes

- Payment status distribution (by design, `python/01_data_gen.py`):
  ~77% On-Time, ~15% Late, ~8% Defaulted, with ~3% partial payments.
- `days_late` is recomputed in `03_cleaning.py` from `due_date`/`paid_date`
  as the source of truth; Defaulted rows have a `NULL` `paid_date` and
  therefore a `NULL` `days_late`.
- The risk model (`04_risk_score.py`) uses `days_late` as a feature; since
  Defaulted rows only exist because `paid_date` is null, lateness and
  default status are closely linked by construction — this is a known
  synthetic-data leakage effect, not a claim about real-world model
  performance.
