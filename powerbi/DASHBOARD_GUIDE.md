# Power BI Dashboard Build Guide — "BNPL Risk Pulse"

## Option A (fastest): open the generated `.pbip` project

`BNPL Risk Pulse.pbip` in this folder is a **Power BI Project** — the
semantic model (tables, relationships, all DAX measures) and the 5-page
report layout (4 pages + a Customer Detail drill-through), written as plain-text TMDL/JSON rather than a compiled
`.pbix`. Power BI Desktop compiles the real data model itself the moment it
opens the project, which is the only legitimate way to produce a working
model without Desktop's own binary engine.

**Verified working**: I opened this exact project in Power BI Desktop myself
(scripted UI automation, screenshots at each step), refreshed the data, and
confirmed every page renders with real numbers — not just that it opens.
Layout per page:

- **Page 1 — Executive Overview**: left column of Year/Quarter slicers, a
  row of 4 KPI cards, a row of 3 charts (monthly trend, payment-status
  donut, default rate by category), and a bottom row of 2 visuals
  (highest-risk customers table — sorted by risk score descending, default
  rate by city).
- **Page 2 — Customer Risk Profile**: Age Group/City slicers, 3 KPI cards,
  a scatter of avg credit score vs. avg risk score by city, and a default
  rate by age group chart.
- **Page 3 — Collections Performance**: an Agent slicer, KPI cards, a
  gauge, a resolved/unresolved-by-agent chart, and a case table.
- **Page 4 — Payment Behaviour**: a Category slicer, a full-width category ×
  quarter heatmap matrix (it needs the whole row — at half width the 2025
  quarters sat behind a scrollbar), then an on-time/late/default column
  chart and an avg-days-late trend side by side beneath it.

Six real bugs were found and fixed by actually opening it (see "Known
issues already fixed" below) — this has been through multiple real load
cycles, not just a syntax check.

**Sidebar panel and logo**: the sidebar and logo were first added in the
Desktop UI. An early attempt to hand-write `rectangle`/`textbox` JSON in the
old `report.json` format broke the canvas with "Unable to fetch documents
from ReportViewDocumentProvider". In the PBIR format, `shape` and `textbox`
visuals written as JSON load fine. The redesign below writes them that way.

**Page 1 redesign (9 Dec 2026)**: page 1 was restyled by editing the PBIR
files: 1280×720 page with an `#EEF1EF` background, a `#0B3B3A` sidebar with
Year/Quarter dropdown slicers, white cards (1px `#DFE3E1` border, 8px
radius), teal charts with the highest product/city bar in orange
(`#F47230`), and Segoe UI throughout. All data, fields, filters and chart
types stay the same. There are two exceptions:
- The four KPI tiles use the new **Card** visual (`cardVisual`), because the
  legacy card cannot left-align its text.
- A separate borderless card sits on each KPI tile and shows the YoY line.

**Pages 2–4 got the same look.** Each page now has:
- The same sidebar: title, divider, "Filters" and dropdown slicers.
- A page header.
- White card visuals with 14px titles, and left-aligned KPI cards.
- The same colours: teal bars and lines, and status colours that match
  page 1.

The page 4 heatmap now uses a light-to-teal ramp, which comes from the theme's
`minimum`/`maximum` colours. The report theme (`theme.json` and its
registered copy in `StaticResources`) now uses the same palette, so new
visuals start out on-brand. Data, fields, filters and chart types are
unchanged, except that the legacy KPI cards are now `cardVisual`, as on
page 1.

Font sizes in the brief were given in px; the JSON stores pt (px × 0.75).

New measures, all in the `_Measures` display folder "Page 1 redesign":
- `<KPI> YoY Change`, `YoY Label` and `YoY Color` for each of the four KPIs.
  The YoY line appears only when one Year is selected and the prior year has
  data. It compares the same months in both years only. The two % KPIs show
  the change in percentage points, and for Default Rate % and Revenue at Risk
  lower is better.
- `Category Bar Color` and `City Bar Color`, which colour the highest bar.

**Relationship change**: `Payments[transaction_id] → Transactions[transaction_id]`
now filters in both directions, so the Year/Quarter slicers also filter the
Transactions-based KPIs (Revenue at Risk, Total Transactions). Before this
change those KPIs ignored the slicers.

When all 25 months are shown, the monthly line chart scrolls, because Power BI
enforces a minimum category width. With one year selected it fits without
scrolling.

**Report enhancements (9 Dec 2026)**:
- **Synced filters**: every page has the Year and Quarter dropdowns in
  the sync groups `Year`/`Quarter` (`visual.syncGroup` in the slicer
  JSON), so a choice on one page applies to all pages. The page-specific
  slicers (age group, city, agent, category) sit below them.
- **YoY lines on pages 2–3**: new `… YoY Change/Label/Color` measures for
  Avg Risk Score, Total Cases, Unresolved Cases and Avg Contact Attempts.
  They use the same "same months only" logic as page 1, and lower is better
  for all four. High Risk Customers has no YoY line. It follows the Year
  and Quarter slicers, but the flag itself does not change over time.
- **YoY always visible**: `tools/fix_yoy.py` rewrites all 24 `… YoY`
  measures. The comparison year is `YEAR(MAX(Payments[due_date]))`, the
  latest year in the current selection. With Year = All, the cards
  therefore show the latest year against the one before instead of staying
  empty. The label names the period ("Jan-Jul 2025 vs 2024"). With no
  prior-year data it shows "No 2022 data to compare" in grey.
- **Page 2 KPI**: the third card shows Default Rate % instead of Avg
  Contact Attempts, which is a collections metric and is still on page 3.
- **Resolved / Unresolved**: a calculated column `Collections[Resolution]`
  replaces the raw Y/N in the page 3 chart, donut and table. The table's
  "unresolved only" filter still uses `Collections[resolved]`.
- **Monthly trend**: a calculated column `Date[MonthStart]` with a
  continuous axis shows all months without a scrollbar.
- **Scatter**:
  - Dashed reference lines at the average credit score and average risk
    score, from the measures `… (all cities)`.
  - The city with the highest risk is coloured orange by
    `Scatter Point Color`.
- **Sidebar navigation**: `actionButton` visuals of type PageNavigation. The
  current page is highlighted. Note for hand-written button JSON: `show`
  goes in an entry without a selector, and colours go in per-state entries
  (`{"id":"default"}`, `{"id":"hover"}`). Otherwise the button renders with
  no text.
- **Customer Detail drill-through page** (hidden in view mode,
  `pageBinding` type Drillthrough on `Customers[customer_id]`):
  - Customer label: the `Customer Label` measure.
  - Four KPI cards.
  - Payments by status and amount by product.
  - A transactions and payments table.
  - A Back button.
- **Dates**: `order_date`, `due_date` and `paid_date` use the short
  `dd mmm yyyy` format.

**Clean-up fixes** (`tools/fix_model.py`, plus small edits to `fix_yoy.py`
and `redesign_page1.py`):
- **DataFolder parameter** replaces the five hardcoded CSV paths.
- **Number format**: the YoY labels call `FORMAT(…, "0.0%", "de-DE")`.
  - Desktop formats the cards with the Windows region of this machine
    (English (Germany), decimal comma), but DAX `FORMAT` uses the model
    culture, en-US.
  - The labels therefore printed "182.8%" next to "7,57%". They now print
    "182,8%".
  - `USERCULTURE()` was tried first, but in Desktop it returns en-US.
- **High Risk Customers** = `DISTINCTCOUNT(Transactions[customer_id])` with
  `high_risk = TRUE`.
  - It now follows the Year and Quarter slicers: 79 in total, 59 in 2024.
  - Before, the Customers table was never filtered by date, so the card
    always showed 79.
- **Date table**: marked as a date table (`dataCategory: Time`, with
  `'Date'[Date]` as `isKey`).
- **Measure table**: `_Measures[Column1]` is hidden.
- **Page 1 table**:
  - The total row is removed. It showed the average risk score of all
    customers (0,0870), which means nothing in a top-customers list.
  - Row padding is reduced from 4 to 1, so 6 customers fit instead of 3.
- **Number checks**: `python/05_validate.py` runs 19 data checks and prints
  the numbers the cards should show. All of them match the dashboard.

All files were checked by opening them in Power BI Desktop. The scripts
that generated them are in `powerbi/tools/`. Each one is idempotent and is
run with Desktop closed:
- **Model**: `add_measures.py`, `add_model_v2.py`, `fix_yoy.py` and
  `fix_model.py`.
  - `add_model_v2.py` takes the `…SemanticModel/definition/tables` folder.
  - `add_measures.py` and `fix_yoy.py` take the `_Measures.tmdl` file
    itself.
  - `fix_model.py` takes the `…SemanticModel/definition` folder. An
    optional second argument sets the data folder.
- **Report**: run `redesign_page1.py`, then `restyle_pages234.py` (which
  also takes the path to `theme.json`), then `enhance_report.py`. Pass each
  one the `.Report` folder.

**Report format**: saving in Desktop upgraded the report from legacy
`report.json` to **PBIR** (`BNPL Risk Pulse.Report/definition/pages/...`,
one JSON file per page and visual). A copy of the compiled report is in
`dashboard.pbix`.

**To open it:**
1. Launch Power BI Desktop.
2. **File → Open → Browse**, navigate here, and select `BNPL Risk Pulse.pbip`
   (there's no file association for `.pbip` by default, so double-clicking
   it in Explorer may just open a blank Desktop window — use File → Open
   from inside Desktop instead).
3. Desktop builds the model from the TMDL files but doesn't auto-import
   data. **Click "Refresh now"** in the yellow/blue banner (or Home tab →
   Refresh) to import the 5 CSVs from `data/processed/` — every page needs
   this once after opening. All 5 queries read `DataFolder & "<file>.csv"`.
   `DataFolder` is a text parameter (`definition/expressions.tmdl`) that
   defaults to `D:\BNPL_analytics\BNPL_analytics\data\processed\`. If you
   move the project, open Home → Transform data → Edit parameters, change
   it, keep the trailing `\`, and refresh.
4. **File → Save As → Power BI file (.pbix)** to get `dashboard.pbix`.

### Known issues already fixed (don't reintroduce these)

- The `SemanticModel` folder needs a `definition.pbism` manifest file
  (parallel to the Report's `definition.pbir`) — Desktop refuses to open
  the project without it.
- TMDL calculated columns take their DAX expression inline in the column
  header (`column Year = YEAR('Date'[Date])`), **not** a separate
  `expression:` property — the latter throws "Property 'expression' is
  unknown."
- **`Measures` is a reserved table name** — Power BI Desktop rejects it with
  "Unsupported Table name 'Measures' has been found in data model schema."
  The measures table here is named `_Measures` instead.
- A `Payments[due_date] → Date[Date]` relationship made Desktop report
  "invalid column ID" on load (`Date[Date]` is the base column of a
  calculated table). The relationship now targets the calculated column
  `Date[DateKey]` (`= 'Date'[Date]`) instead, which loads cleanly: verified
  on 9 Dec 2026 that the Page 1 monthly trend and the Page 4 heatmap vary by
  month and quarter. Without this relationship they show the same total in
  every time bucket.
- The Page 2 scatter chart (credit score vs. risk score) errored with
  "Remove Values to display x- and y-axis pairs" — a plain column (X) can't
  be plotted against a measure (Y) without an explicit aggregation. Fixed
  by adding an `Avg Credit Score` measure and plotting both axes as
  measures, grouped by city.
- The Page 4 funnel visual (`visualType: "funnel"`) rendered completely
  blank with no error — the title showed but no bars, even with the exact
  field bindings that worked fine on an identical donut chart elsewhere. I
  couldn't identify the correct data-role name blind, so it's now a
  clustered column chart instead (same On-Time/Late/Defaulted breakdown,
  different shape). If you want the funnel look back, delete that visual
  and add a Funnel from the Insert pane by hand, then drag `payment_status`
  to Category and `Total Payments` to Values.
- Power BI Desktop auto-creates hidden `LocalDateTable_*`/`DateTableTemplate_*`
  tables and relationships the first time you interact with a date column
  (its "Auto Date/Time" feature). Deleting those tables is not enough — they
  come straight back — so the feature itself is now **disabled** in
  `model.tmdl` via `annotation __PBI_TimeIntelligenceEnabled = 0`, which is
  the file-level equivalent of unticking **File → Options → Current File →
  Data Load → Auto Date/Time**. The template table and its `ref table` line
  were removed with it. Verified against the live model: 7 tables, no hidden
  date tables. Don't set that annotation back to 1 unless you want the
  clutter back.
- The Page 3 table's `resolved = "N"` filter didn't apply when the `filters`
  JSON was nested inside the visual's `config` string — Power BI silently
  ignored it (no error, just showed all rows). Fixed by placing `filters` as
  a sibling key of `config` on the outer `visualContainer` object, matching
  the pattern used for page-level filters.
- **A Top-N filter is deliberately not used on the Page 3 table.** The
  relationship runs `Collections[transaction_id] → Transactions[transaction_id]`
  with Transactions on the one-side, so filters flow Transactions → Collections
  and **not** back. A `Top 10 by amount` filter on `Transactions[transaction_id]`
  therefore ranks all 20k transactions globally, ignoring `resolved = "N"`
  entirely — and since none of the ten largest transactions happen to have an
  unresolved collection case, intersecting the two left the table completely
  empty. The table is sorted by `amount` descending instead, which puts the
  highest-value unresolved cases on top and always renders. If you genuinely
  need a hard ten-row cap, add a measure like
  `CALCULATE(SUM(Transactions[amount]), Collections[resolved]="N")` and rank
  by that rather than by the raw column.
- **Two report.json shapes were captured from Power BI rather than guessed**
  — the matrix colour scale and the table sort. Both were first applied by
  hand in Power BI Desktop, then the file was saved (choosing **"Don't
  upgrade"** at the PBIR prompt, which keeps the legacy `report.json` this
  generator writes) and the resulting JSON read back and copied verbatim.
  This matters because the colour-scale object is not guessable: `Input` is a
  `SelectRef`/`ExpressionName` naming the projection's queryRef rather than a
  `Measure`/`SourceRef` expression, its gradient colours are bare `Literal`s
  with no `expr` wrapper, and the selector needs a `dataViewWildcard` entry
  alongside `metadata`. Two earlier hand-written guesses at that shape each
  made the whole matrix vanish from the page with no error at all. **If you
  ever need another format property that isn't in here, use the same
  approach** — set it in the UI, save, diff report.json — rather than
  guessing at the schema.

### If something else doesn't load right

- **A single visual shows an error or blank ("Couldn't load the data")** —
  the rest of the report is unaffected. Click the visual, re-drag the
  correct fields from the Fields pane (they're listed per visual in the
  page sections below) — takes seconds.
- **The gauge (Page 3) axis is set** — Min 0, Max 100, Target 80, captured
  the same way as the heatmap color scale (set by hand in the Format pane,
  saved, then the resulting `axis` object in report.json copied verbatim).
  It also moved out of the 100px-tall KPI row into the 250px chart row next
  to it — a gauge's axis labels and callout value need more vertical room
  than a KPI card, and were overlapping unreadably in the original slot.
- **The heatmap (Page 4) colour scale is applied** — the matrix cells are
  shaded light→dark by default rate. See the note below on how the exact
  JSON for it was obtained.
- **The whole project fails to open** — tell me the exact error text and
  which file/line it references; I'll fix that specific TMDL or JSON file
  directly.
- **Measures are missing** — every measure is also in `dax_measures.dax` as
  a fallback you can paste in manually.

The custom theme is already applied (stored as a registered resource under
`BNPL Risk Pulse.Report/StaticResources/RegisteredResources/`). If you edit
`theme.json`, re-apply it with **Design → Import theme** → `theme.json`.

## Option B: build it from scratch in Desktop

If the generated project doesn't open cleanly and you'd rather not debug
individual files, everything below rebuilds the same dashboard by hand in
well under an hour.

## 1. Connect and shape data

1. Open Power BI Desktop → **Get Data → ODBC** (SQLite ODBC driver) pointed at
   `sql/bnpl.db`, **or** simpler: **Get Data → Text/CSV** and import every file
   in `data/processed/` (the 5 base tables + the 4 `vw_*.csv` view exports —
   `sql/load_data.py` regenerates these each run).
2. In Power Query, set correct types: dates as Date, `amount`/`paid_amount` as
   Decimal, `risk_score`/`*_pct` as Decimal, `*_id` columns as Whole Number.
3. Create relationships (Model view): `customer_id` and `transaction_id` as the
   join keys, matching the FKs in `sql/schema.sql` (1-to-many, single direction).
4. **Home → New Table**: `Date = CALENDAR(DATE(2023,7,1), DATE(2025,7,31))`,
   then add Year/Quarter/Month columns. Mark it as a Date table
   (Table tools → Mark as Date Table) — required for the MoM measure.
5. Import the theme: **View → Themes → Browse for themes…** → `theme.json`.
6. Paste every measure from `dax_measures.dax` into a dedicated `Measures`
   table (Home → Enter Data → create an empty table first).

## 2. Design language

| Element | Choice |
|---|---|
| Brand colour | Teal `#0B6E69`. Sidebar `#0B3B3A`, page `#EEF1EF`, highlight (highest bar) `#F47230` |
| Status colours | On-Time `#0B6E69`, Late `#F2A600`, Defaulted `#B3261E`. These are the same on every page (page 1 donut, page 4 status columns). Collections use resolved = teal and unresolved = amber |
| Card style | White surface, 8px corner radius, 1px `#DFE3E1` border, no shadow |
| Type | Segoe UI (Power BI default) — bold callouts, regular labels |
| Grid | 4-column KPI row on page 1/3; single accent colour for magnitude-only bars; status colours reserved for outcome fields |

## 3. Page 1 — Executive Overview

- **4 KPI cards** (top row): Total Transactions, Default Rate %, Revenue at
  Risk, Collection Efficiency %. Use the *Card* visual; format callout at 28pt
  bold, category label 11pt uppercase muted.
- **Line chart**: X = `vw_monthly_default_rate[month]`, Y =
  `vw_monthly_default_rate[default_rate_pct]`. Single 2px line, brand blue,
  markers only on the last point + on hover.
- **Donut chart**: Legend/category = `payments[payment_status]`, values =
  count of `payment_id`. Apply status colours via a colour-by-field rule
  (On-Time→good, Late→warning, Defaulted→critical) so the same mapping is
  reused on page 4's funnel.
- **Slicers**: `Date[Year]` and `Date[Quarter]`, styled as a horizontal
  tile/pill slicer, placed above the KPI row.

## 4. Page 2 — Customer Risk Profile

- **Scatter plot**: X = `customers[credit_score]`, Y = `risk_scores[risk_score]`,
  Legend = `payments[payment_status]` (same 3 status colours as page 1 — this
  repetition is what makes the "risk pulse" language legible across pages).
  Marker size constant, ~8px.
- **Bar chart**: Default Rate by Age Group — X = `customers[age_group]`, Y =
  a measure `DIVIDE(COUNTROWS(FILTER(payments,...)), COUNTROWS(payments))`
  or the pre-aggregated `age_default` field if you materialise it; single
  brand-blue bars, highlight the tallest bar with a direct data label.
- **Bar/Map**: Default Rate by City — horizontal bar chart (or Filled/Shape
  map with `city` bound to the Location field) sorted descending.
- **Slicers**: Age Group, City, Credit Score (field parameter or a numeric
  range slicer 300–850).

## 5. Page 3 — Collections Performance

- **Stacked bar**: Resolved vs Unresolved cases by agent —
  X = `collections[assigned_agent]`, Y = count of `case_id`, Legend =
  `collections[resolved]` mapped to good/critical status colours.
- **KPI card**: `[Avg Contact Attempts]` measure.
- **Table**: unresolved high-value cases — columns `transaction_id`,
  `amount` (from `transactions`), `assigned_agent`, `contact_attempts`;
  pre-filtered to `resolved = "N"` and sorted by `amount` descending, both
  baked into the generated report. See the note above on why this is a sort
  rather than a Top N filter.
- **Gauge**: `[Collection Efficiency %]` measure, min 0 / max 100, target
  line at 80 (Format → Target). Colour the value arc `warning` when below
  target, `good` when at/above — matches the mockup's amber arc at 54.9%.

## 6. Page 4 — Payment Behaviour Deep Dive

- **Matrix (heatmap)**: Rows = `transactions[product_category]`, Columns =
  `Date[Quarter]` (or Month if you want finer granularity), Values =
  `[Default Rate %]`. Apply conditional-formatting background colour, single
  hue (brand blue), light→dark by value — this is a *sequential* encoding,
  never a diverging one, since there's no meaningful "zero" midpoint here.
- **Waterfall / stacked funnel**: On-Time → Late → Default counts from
  `vw_payment_behaviour` (sum `on_time_count`, `late_count`,
  `default_count`). Funnel visual works directly; if using Waterfall, feed
  it three category/value pairs. Colour each stage with its status colour
  (good/warning/critical) — same 3 colours as the page 1 donut and page 2
  scatter.
- **Line chart**: `[Avg Days Late]` measure by month/quarter, single line in
  the secondary categorical colour (orange) to visually separate it from the
  brand-blue trend line on page 1.

## 7. What makes this "unique" rather than a stock template

1. **One status-colour system, reused everywhere** `payment_status` appears
   (donut → scatter → stacked bar → funnel) instead of each visual getting
   its own default palette — a viewer learns the colour code once.
2. **A single sequential ramp for magnitude** (the category × quarter
   heatmap) instead of a rainbow gradient, so "darker = worse" reads
   instantly without a legend.
3. **KPI cards carry inline context**, not bare numbers — e.g. "7.6% of
   total transaction value" under Revenue at Risk, MoM delta arrows on
   Default Rate — so page 1 answers "so what?" without a second click.
4. **The gauge target line and its colour state** (amber below 80%, green at
   or above) turn a single visual into a pass/fail signal instead of a
   decorative dial.

## 8. Export checklist before pushing to GitHub

- [x] Page-by-page screenshots in `screenshots/dashboard/`, linked from the
  README.
- [x] `File → Save As` → `powerbi/dashboard.pbix`.
- [ ] If the `.pbix` embeds the SQLite ODBC connection, note the DSN
  requirement in the README so reviewers can reconnect it locally — or keep
  it on the CSV import path (no ODBC driver needed) for portability.
