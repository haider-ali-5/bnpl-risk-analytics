"""Report enhancements on top of redesign_page1.py + restyle_pages234.py (run those first; idempotent):
synced Year/Quarter slicers on every page, YoY lines on pages 2-3, Resolved/Unresolved labels, continuous
month axis, scatter average lines + highest-risk highlight, sidebar page navigation, Customer Detail
drill-through page.

usage: python enhance_report.py <path to 'BNPL Risk Pulse.Report'>
"""
import copy, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pbir_helpers as H
from pbir_helpers import (AMBER, CARD, CARD_BORDER, CONTROL, DEFAULT, FONT, FONT_SEMI, ORANGE, RED, SIDE_TEXT,
                          SLICER_BORDER, TEAL, TEXT, TEXT2, Page, axes, category_point, chart, color, container,
                          lit, new_visual, no_frame, num, obj, para, place, pt, shape, table_objects, textbox,
                          value_labels)

H.init(sys.argv[1])
P1, P2, P3, P4 = ("b9e91065-9e2d-474d-b6dc-595191beb3f5", "79999c02-854c-4301-8d7d-83594db1f46a",
                  "ced44fe9-ac06-4ab9-bf85-08725fa4491f", "4f1b9329-7f5c-4cb2-9249-e568365395fe")
PD = "c5d7a1e2b3f4a5b6c7d8"  # Customer Detail (drill-through)
NAV = [("Overview", P1), ("Customers", P2), ("Collections", P3), ("Payments", P4)]


def mfield(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def cfield(table, col):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}}


def mproj(name, display=None):
    p = {"field": mfield(name), "queryRef": f"_Measures.{name}", "nativeQueryRef": name}
    if display:
        p["displayName"] = display
    return p


def cproj(table, col, display=None):
    p = {"field": cfield(table, col), "queryRef": f"{table}.{col}", "nativeQueryRef": col}
    if display:
        p["displayName"] = display
    return p


def swap_column(v, old, new_table, new_col):
    """Replace a column projection (queryRef `old`) in every role, keeping its position."""
    for role in v["visual"]["query"]["queryState"].values():
        for i, p in enumerate(role["projections"]):
            if p["queryRef"] == old:
                role["projections"][i] = {**p, **cproj(new_table, new_col)}
                role["projections"][i].pop("displayName", None)


# ---------- 1. Year / Quarter slicers on every page, kept in sync ----------
pg1 = Page(P1)
YEAR_ID, QTR_ID = "8a745933-4aed-41e0-b878-b208b031ebc6", "44d00559-a29f-4bb4-ab04-471ec5ce3a95"
src = {}
for vid, grp in [(YEAR_ID, "Year"), (QTR_ID, "Quarter")]:
    v = pg1.load(vid)
    v["visual"]["syncGroup"] = {"groupName": grp, "fieldChanges": True, "filterChanges": True}
    pg1.save(v)
    src[grp] = v

PAGE_SLICERS = {2: (P2, ["1468c727-40e4-4de6-a636-67170b20064a", "faf0414c-e1d5-4529-ae30-3e3ca935811a"]),
                3: (P3, ["5f1c6591-682c-40c9-b4f6-567f90177b84"]),
                4: (P4, ["93ad285f-a7f8-4910-b830-6370bd47459c"])}
for n, (pid, own) in PAGE_SLICERS.items():
    pg = Page(pid)
    for i, grp in enumerate(["Year", "Quarter"]):
        v = copy.deepcopy(src[grp])
        v["name"] = f"p{n}{grp.lower()}Slicer"
        place(v, 16, 108 + 72 * i, 144, 56, 1000 + i, 4 + i)
        pg.save(v)
    for j, vid in enumerate(own):
        v = pg.load(vid)
        place(v, 16, 252 + 72 * j, 144, 56, 1002 + j, 6 + j)
        pg.save(v)


# ---------- 2/3. KPI changes: page 2 third card -> Default Rate %; YoY lines on pages 2-3 ----------
def change_card(pg, name, base, x, w, i):
    c = new_visual(name, "cardVisual", x + 1, 134, w - 2, 26, 3001 + 10 * i, 11 + 2 * i)
    c["visual"]["query"] = {"queryState": {"Data": {"projections": [mproj(f"{base} YoY Label")]}}}
    c["visual"]["objects"] = {
        "label": obj({"show": lit(False)}, DEFAULT),
        "value": obj({"fontSize": num(pt(12)), "fontColor": {"solid": {"color": {"expr": mfield(f"{base} YoY Color")}}},
                      "fontFamily": lit(FONT), "bold": lit(False), "horizontalAlignment": lit("left"),
                      "showBlankAs": lit(" ")}, DEFAULT),
        "padding": obj({"paddingIndividual": lit(True), "topMargin": lit(0), "bottomMargin": lit(0),
                        "leftMargin": lit(13), "rightMargin": lit(14)}, DEFAULT),
        "layout": obj({"alignment": lit("left"), "maxTiles": lit(1), "backgroundShow": lit(False)}, DEFAULT),
        "fillCustom": obj({"show": lit(False)}, DEFAULT), "outline": obj({"show": lit(False)}, DEFAULT),
        "shadowCustom": obj({"show": lit(False)}, DEFAULT), "accentBar": obj({"show": lit(False)}, DEFAULT),
    }
    vco = no_frame()
    vco["padding"] = obj({"top": num(0), "bottom": num(0), "left": num(0), "right": num(0)})
    c["visual"]["visualContainerObjects"] = vco
    c["visual"]["drillFilterOtherVisuals"] = True
    pg.save(c)


pg2, pg3 = Page(P2), Page(P3)
v = pg2.load("c99b0c4d-166c-426a-974a-8e28f42a9f04")
v["visual"]["query"]["queryState"]["Data"]["projections"] = [mproj("Default Rate %")]
pg2.save(v)
for i, (base, x) in enumerate([("Avg Risk Score", 555), ("Default Rate %", 914)]):
    change_card(pg2, f"p2kpiChange{i + 1}", base, x, 346, i + 1)
for i, (base, x) in enumerate([("Total Cases", 196), ("Unresolved Cases", 555), ("Avg Contact Attempts", 914)]):
    change_card(pg3, f"p3kpiChange{i + 1}", base, x, 346, i)

# ---------- 4. Resolved / Unresolved instead of Y / N ----------
STATUS = [category_point("Collections", "Resolution", "Resolved", TEAL),
          category_point("Collections", "Resolution", "Unresolved", AMBER)]
v = pg3.load("3c63254b-0075-4c90-a601-c46f67ca25c0")
swap_column(v, "Collections.resolved", "Collections", "Resolution")
v["visual"]["objects"]["dataPoint"] = STATUS
pg3.save(v)
v = pg3.load("e4d0cf66-2c54-473d-aa22-fd5b6c7a39c6")
swap_column(v, "Collections.resolved", "Collections", "Resolution")
v["visual"]["objects"]["dataPoint"] = STATUS
v["visual"]["objects"]["legend"][0]["properties"]["showTitle"] = lit(False)
pg3.save(v)
v = pg3.load("0eff11d6-6149-4464-9d60-7a11b6935664")
swap_column(v, "Collections.resolved", "Collections", "Resolution")
for p in v["visual"]["query"]["queryState"]["Values"]["projections"]:
    if p["queryRef"] == "Collections.Resolution":
        p["displayName"] = "Status"
for cw in v["visual"]["objects"].get("columnWidth", []):
    if cw["selector"]["metadata"] == "Collections.resolved":
        cw["selector"]["metadata"] = "Collections.Resolution"
pg3.save(v)

# ---------- 5. page 1 line: continuous month axis, all months without a scrollbar ----------
v = pg1.load("e863d29d-64ef-4d5d-b9b4-e3c16be5e798")
swap_column(v, "Date.YearMonth", "Date", "MonthStart")
v["visual"]["query"].pop("sortDefinition", None)
ca = v["visual"]["objects"]["categoryAxis"][0]["properties"]
for k in ("preferredCategoryWidth", "maxMarginFactor", "concatenateLabels"):
    ca.pop(k, None)
ca["axisType"] = lit("Scalar")
pg1.save(v)

# page 1 table: tell people about the drill-through
v = pg1.load("0f204ae9-6960-416b-acb1-b2aa29c1f746")
v["visual"]["visualContainerObjects"]["subTitle"] = obj({
    "show": lit(True), "text": lit("Right-click a customer > Drill through > Customer Detail"),
    "fontColor": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT)})
pg1.save(v)

# ---------- 6. scatter: average lines + highest-risk city in orange ----------
v = pg2.load("81ab87d6-97e4-49eb-9ae6-0bcf86448121")
o = v["visual"]["objects"]
o["dataPoint"] = [{"properties": {"defaultColor": color(TEAL)}},
                  {"properties": {"fill": {"solid": {"color": {"expr": mfield("Scatter Point Color")}}}},
                   "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]


def ref_line(measure, label):
    return [{"properties": {"show": lit(True), "displayName": lit(label), "value": {"expr": mfield(measure)},
                            "lineColor": color(TEXT2), "style": lit("dashed"), "width": num(1),
                            "transparency": num(30), "position": lit("back"), "dataLabelShow": lit(True),
                            "dataLabelText": lit("Name"), "dataLabelColor": color(TEXT2)},
             "selector": {"id": "1"}}]


o["xAxisReferenceLine"] = ref_line("Avg Credit Score (all cities)", "Avg credit score")
o["y1AxisReferenceLine"] = ref_line("Avg Risk Score (all cities)", "Avg risk score")
v["visual"]["visualContainerObjects"]["subTitle"] = obj({
    "show": lit(True), "text": lit("Orange = highest average risk score; dashed lines = averages"),
    "fontColor": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT)})
pg2.save(v)


# ---------- 7. sidebar page navigation ----------
def nav_button(name, text, y, z, tab, active=False, target=None, back=False):
    v = new_visual(name, "actionButton", 16, y, 144, 32, z, tab)
    # buttons: "show" sits in a selector-less entry; colours etc. per state ($id default / hover)
    bg = CONTROL if active else "#0B3B3A"
    link = {"show": lit(True), "type": lit("Back")} if back else \
        {"show": lit(True), "type": lit("PageNavigation"), "navigationSection": lit(target)}
    text_props = {"text": lit(text), "fontColor": color("#FFFFFF" if active else SIDE_TEXT),
                  "fontSize": num(pt(13)), "fontFamily": lit(FONT_SEMI if active else FONT),
                  "horizontalAlignment": lit("left"), "verticalAlignment": lit("middle"),
                  "leftMargin": lit(10), "topMargin": lit(0), "bottomMargin": lit(0)}
    hover_text = dict(text_props, fontColor=color("#FFFFFF"))
    v["visual"]["objects"] = {
        "icon": [{"properties": {"show": lit(False)}}],
        "text": [{"properties": {"show": lit(True)}},
                 {"properties": text_props, "selector": {"id": "default"}},
                 {"properties": hover_text, "selector": {"id": "hover"}}],
        "fill": [{"properties": {"show": lit(True)}},
                 {"properties": {"fillColor": color(bg), "transparency": num(0)}, "selector": {"id": "default"}},
                 {"properties": {"fillColor": color(CONTROL), "transparency": num(0)}, "selector": {"id": "hover"}}],
        "outline": [{"properties": {"show": lit(active)}},
                    {"properties": {"lineColor": color(SLICER_BORDER), "weight": num(1), "transparency": num(0)},
                     "selector": {"id": "default"}}],
        "shape": [{"properties": {"tileShape": lit("rectangleRoundedByPixel"), "rectangleRoundedCurve": lit(4)}}],
        "visualLink": obj(link),
    }
    v["visual"]["visualContainerObjects"] = no_frame()
    v["visual"]["drillFilterOtherVisuals"] = True
    v["howCreated"] = "InsertVisualButton"
    return v


def nav(pg, n, current):
    pg.save(shape(f"p{n}navDivider", 16, 424, 144, 12, 1100, 40, line=True))
    pg.save(textbox(f"p{n}navLabel", [para("Pages", 13, "#FFFFFF", True)], 16, 440, 144, 22, 1101, 41))
    for i, (label, target) in enumerate(NAV):
        pg.save(nav_button(f"p{n}nav{i + 1}", label, 470 + 40 * i, 1102 + i, 42 + i, target == current, target))


for n, pid in [(1, P1), (2, P2), (3, P3), (4, P4)]:
    nav(Page(pid), n, pid)

# ---------- 8. Customer Detail drill-through page ----------
pages_dir = os.path.join(H.PAGES)
pd_dir = os.path.join(pages_dir, PD)
if os.path.isdir(pd_dir):
    shutil.rmtree(pd_dir)  # rebuilt from scratch every run
os.makedirs(os.path.join(pd_dir, "visuals"))
with open(os.path.join(pages_dir, P2, "page.json"), encoding="utf-8") as f:
    page_schema = json.load(f)["$schema"]
CUST = cfield("Customers", "customer_id")
page = {
    "$schema": page_schema, "name": PD, "displayName": "Customer Detail", "displayOption": "FitToPage",
    "height": 720, "width": 1280,
    "objects": {"background": obj({"color": color("#EEF1EF"), "transparency": num(0)}),
                "outspace": obj({"color": color("#EEF1EF"), "transparency": num(0)})},
    "filterConfig": {"filters": [{"name": "d7e1c0a9b8f6e5d4c3b2", "field": CUST, "type": "Categorical",
                                  "howCreated": "Drillthrough"}]},
    "pageBinding": {"name": "a1b2c3d4e5f60718293a", "type": "Drillthrough", "referenceScope": "Default",
                    "parameters": [{"name": "b2c3d4e5f60718293a4b", "boundFilter": "d7e1c0a9b8f6e5d4c3b2",
                                    "fieldExpr": CUST}]},
    "type": "Drillthrough",
    "visibility": "HiddenInViewMode",
}
with open(os.path.join(pd_dir, "page.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(page, f, indent=2, ensure_ascii=False)
    f.write("\n")
pages_json = os.path.join(pages_dir, "pages.json")
with open(pages_json, encoding="utf-8") as f:
    pj = json.load(f)
if PD not in pj["pageOrder"]:
    pj["pageOrder"].append(PD)
pj["activePageName"] = P1
with open(pages_json, "w", encoding="utf-8", newline="\n") as f:
    json.dump(pj, f, indent=2, ensure_ascii=False)
    f.write("\n")

pd = Page(PD)
pd.save(shape("pdSidebar", 0, 0, 176, 720, 0, 0))
pd.save(textbox("pdTitle", [para("BNPL Risk Pulse", 22, "#FFFFFF", True)], 10, 14, 164, 40, 100, 1))
pd.save(shape("pdDivider", 16, 54, 144, 12, 101, 2, line=True))
pd.save(nav_button("pdBack", "←  Back", 70, 102, 3, back=True))
nav(pd, "d", None)
pd.save(textbox("pdHeader", [para("Customer Detail", 22, TEXT, True)], 196, 12, 1064, 32, 200, 6))
lab = new_visual("pdLabel", "cardVisual", 196, 42, 1064, 26, 201, 7)
lab["visual"]["query"] = {"queryState": {"Data": {"projections": [mproj("Customer Label")]}}}
lab["visual"]["objects"] = {
    "label": obj({"show": lit(False)}, DEFAULT),
    "value": obj({"fontSize": num(pt(13)), "fontColor": color(TEXT2), "fontFamily": lit(FONT), "bold": lit(False),
                  "horizontalAlignment": lit("left")}, DEFAULT),
    "padding": obj({"paddingIndividual": lit(True), "topMargin": lit(0), "bottomMargin": lit(0),
                    "leftMargin": lit(0), "rightMargin": lit(0)}, DEFAULT),
    "layout": obj({"alignment": lit("left"), "maxTiles": lit(1), "backgroundShow": lit(False)}, DEFAULT),
    "fillCustom": obj({"show": lit(False)}, DEFAULT), "outline": obj({"show": lit(False)}, DEFAULT),
    "shadowCustom": obj({"show": lit(False)}, DEFAULT), "accentBar": obj({"show": lit(False)}, DEFAULT),
}
vco = no_frame()
vco["background"] = obj({"show": lit(True), "color": color("#EEF1EF"), "transparency": num(0)})
vco["padding"] = obj({"top": num(0), "bottom": num(0), "left": num(0), "right": num(0)})
lab["visual"]["visualContainerObjects"] = vco
lab["visual"]["objects"]["fillCustom"] = obj({"show": lit(True), "fillColor": color("#EEF1EF"),
                                             "transparency": num(0)}, DEFAULT)
pd.save(lab)


def new_kpi(name, measure, display, x, i):
    v = new_visual(name, "cardVisual", x, 73, 257, 91, 3000 + 10 * i, 10 + i)
    v["visual"]["query"] = {"queryState": {"Data": {"projections": [mproj(measure, display)]}}}
    v["visual"]["objects"] = {
        "label": obj({"show": lit(True), "position": lit("aboveValue"), "fontSize": num(pt(12)),
                      "fontColor": color(TEXT2), "fontFamily": lit(FONT), "horizontalAlignment": lit("left"),
                      "matchValueAlignment": lit(False)}, DEFAULT),
        "value": obj({"fontSize": num(pt(25)), "fontColor": color(TEXT), "fontFamily": lit(FONT_SEMI),
                      "bold": lit(False), "horizontalAlignment": lit("left"), "labelDisplayUnits": num(1)}, DEFAULT),
        "padding": obj({"paddingIndividual": lit(True), "topMargin": lit(10), "bottomMargin": lit(20),
                        "leftMargin": lit(14), "rightMargin": lit(14)}, DEFAULT),
        "spacing": obj({"verticalSpacing": lit(2)}, DEFAULT),
        "layout": obj({"alignment": lit("left"), "maxTiles": lit(1), "backgroundShow": lit(False)}, DEFAULT),
        "shapeCustomRectangle": obj({"tileShape": lit("rectangleRoundedByPixel"),
                                     "rectangleRoundedCurve": lit(8)}, DEFAULT),
        "fillCustom": obj({"show": lit(True), "fillColor": color(CARD), "transparency": num(0)}, DEFAULT),
        "outline": obj({"show": lit(True), "lineColor": color(CARD_BORDER), "weight": num(1),
                        "transparency": num(0)}, DEFAULT),
        "shadowCustom": obj({"show": lit(False)}, DEFAULT), "accentBar": obj({"show": lit(False)}, DEFAULT),
    }
    vco = no_frame()
    vco["subTitle"] = obj({"show": lit(False)})
    vco["padding"] = obj({"top": num(0), "bottom": num(0), "left": num(0), "right": num(0)})
    v["visual"]["visualContainerObjects"] = vco
    v["visual"]["drillFilterOtherVisuals"] = True
    pd.save(v)


for i, (m, d, x) in enumerate([("Avg Credit Score", "Credit score", 196), ("Avg Risk Score", "Avg risk score", 465),
                               ("Total Transactions", "Transactions", 734), ("Default Rate %", "Default rate", 1003)]):
    new_kpi(f"pdKpi{i + 1}", m, d, x, i)


def new_chart(name, vtype, query, x, y, w, h, z, tab, title, objects, sort=None):
    v = new_visual(name, vtype, x, y, w, h, z, tab)
    v["visual"]["query"] = {"queryState": query}
    if sort:
        v["visual"]["query"]["sortDefinition"] = sort
    v["visual"]["objects"] = objects
    v["visual"]["visualContainerObjects"] = container(title)
    v["visual"]["drillFilterOtherVisuals"] = True
    pd.save(v)
    return v


new_chart("pdDonut", "donutChart",
          {"Category": {"projections": [cproj("Payments", "payment_status")]},
           "Y": {"projections": [mproj("Total Payments")]}},
          196, 176, 346, 286, 5000, 20, "Payments by status",
          {"dataPoint": [category_point("Payments", "payment_status", "On-Time", TEAL),
                         category_point("Payments", "payment_status", "Late", AMBER),
                         category_point("Payments", "payment_status", "Defaulted", RED)],
           "labels": obj({"show": lit(True), "labelStyle": lit("Data value, percent of total"),
                          "position": lit("outside"), "color": color(TEXT2), "fontSize": num(pt(11)),
                          "fontFamily": lit(FONT), "percentageLabelPrecision": lit(0)}),
           "legend": obj({"show": lit(True), "position": lit("Bottom"), "labelColor": color(TEXT2),
                          "fontSize": num(pt(11)), "fontFamily": lit(FONT), "showTitle": lit(False)}),
           "slices": obj({"innerRadiusRatio": lit(65)}),
           "value": obj({"fontColor": color(TEXT), "fontFamily": lit(FONT_SEMI), "labelDisplayUnits": num(1)})})
o = axes(gridlines=False)
o["valueAxis"][0]["properties"]["show"] = lit(False)
o["dataPoint"] = obj({"fill": color(TEAL)})
o["labels"] = value_labels()
new_chart("pdCategory", "clusteredBarChart",
          {"Category": {"projections": [cproj("Transactions", "product_category", "Category")]},
           "Y": {"projections": [mproj("Total Transaction Value", "Amount")]}},
          196, 474, 346, 230, 5010, 21, "Amount by product", o,
          sort={"sort": [{"field": mfield("Total Transaction Value"), "direction": "Descending"}],
                "isDefaultSort": True})
o = table_objects()
o["columnWidth"] = [{"properties": {"value": num(w)}, "selector": {"metadata": q}}
                    for q, w in [("Transactions.transaction_id", 95.0), ("Transactions.order_date", 100.0),
                                 ("Transactions.product_category", 95.0), ("Transactions.amount", 90.0),
                                 ("Payments.due_date", 100.0), ("Payments.payment_status", 90.0),
                                 ("Payments.days_late", 75.0)]]
t = new_chart("pdTable", "tableEx",
              {"Values": {"projections": [cproj("Transactions", "transaction_id", "Transaction"),
                                          cproj("Transactions", "order_date", "Order date"),
                                          cproj("Transactions", "product_category", "Product"),
                                          cproj("Transactions", "amount", "Amount"),
                                          cproj("Payments", "due_date", "Due date"),
                                          cproj("Payments", "payment_status", "Status"),
                                          cproj("Payments", "days_late", "Days late")]}},
              555, 176, 705, 528, 5020, 22, "Transactions and payments", o,
              sort={"sort": [{"field": cfield("Payments", "due_date"), "direction": "Descending"}]})

print("enhancements written; pages:", pj["pageOrder"])
