"""Redesign page 1 ("1. Executive Overview") of the BNPL Risk Pulse PBIR report.

Keeps every existing visual's query (data, fields, filters, chart type); rewrites only position and
formatting, and adds decoration visuals (header, sidebar texts, divider) plus 4 'change vs last year'
cards. Font sizes in the design brief are px; Power BI uses pt, so px * 0.75 is written.

usage: python redesign_page1.py <path to 'BNPL Risk Pulse.Report'>
"""
import copy, json, os, shutil, sys

REPORT = sys.argv[1]
PAGE = os.path.join(REPORT, "definition", "pages", "b9e91065-9e2d-474d-b6dc-595191beb3f5")
VIS = os.path.join(PAGE, "visuals")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"

SIDEBAR, CONTROL, SIDE_TEXT, DIVIDER = "#0B3B3A", "#0F4F4C", "#CFE3DF", "#35625F"
SLICER_BORDER, PAGE_BG, CARD, CARD_BORDER = "#4E8580", "#EEF1EF", "#FFFFFF", "#DFE3E1"
TEXT, TEXT2, TEAL, AMBER, RED, ROWLINE = "#17201E", "#59625F", "#0B6E69", "#F2A600", "#B3261E", "#E6E9E8"
FONT, FONT_SEMI = "Segoe UI", "Segoe UI Semibold"


def pt(px):
    return round(px * 0.75, 2)


# ---------- literal helpers ----------
def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def num(v):  # number-typed property (D suffix)
    return {"expr": {"Literal": {"Value": f"{v}D"}}}


def color(hex_):
    return {"solid": {"color": lit(hex_)}}


def measure_color(name):
    return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}},
                                                      "Property": name}}}}}


def obj(props, selector=None):
    o = {"properties": props}
    if selector is not None:
        o["selector"] = selector
    return [o]


DEFAULT = {"id": "default"}


def measure_field(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def container(title=None, card=True):
    """visualContainerObjects: white rounded card with 1px border, optional left title."""
    c = {
        "background": obj({"show": lit(card), "color": color(CARD), "transparency": num(0)}),
        "border": obj({"show": lit(card), "color": color(CARD_BORDER), "width": num(1), "radius": num(8)}),
        "dropShadow": obj({"show": lit(False)}),
        "visualHeader": obj({"show": lit(False)}) if not card else None,
    }
    c = {k: v for k, v in c.items() if v is not None}
    if title is None:
        c["title"] = obj({"show": lit(False)})
    else:
        c["title"] = obj({"show": lit(True), "text": lit(title), "alignment": lit("left"),
                          "fontColor": color(TEXT), "fontSize": num(pt(14)), "fontFamily": lit(FONT_SEMI),
                          "bold": lit(False)})
        c["subTitle"] = obj({"show": lit(False)})
    return c


def load(name):
    with open(os.path.join(VIS, name, "visual.json"), encoding="utf-8") as f:
        return json.load(f)


def save(v):
    d = os.path.join(VIS, v["name"])
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "visual.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(v, f, indent=2, ensure_ascii=False)
        f.write("\n")


def place(v, x, y, w, h, z, tab):
    v["position"] = {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": tab}


def new_visual(name, vtype, x, y, w, h, z, tab):
    v = {"$schema": SCHEMA, "name": name, "position": {}, "visual": {"visualType": vtype}}
    place(v, x, y, w, h, z, tab)
    return v


def textbox(name, paragraphs, x, y, w, h, z, tab):
    v = new_visual(name, "textbox", x, y, w, h, z, tab)
    v["visual"]["objects"] = {"general": [{"properties": {"paragraphs": paragraphs}}]}
    v["visual"]["visualContainerObjects"] = {
        "background": obj({"show": lit(False)}), "border": obj({"show": lit(False)}),
        "dropShadow": obj({"show": lit(False)}), "visualHeader": obj({"show": lit(False)}),
        "title": obj({"show": lit(False)}),
        "padding": obj({"top": num(0), "bottom": num(0), "left": num(0), "right": num(0)}),
    }
    v["visual"]["drillFilterOtherVisuals"] = True
    return v


def para(text, px, colour, semibold=False):
    style = {"fontFamily": FONT_SEMI if semibold else FONT, "fontSize": f"{pt(px)}pt", "color": colour}
    return {"textRuns": [{"value": text, "textStyle": style}]}


def rect(name, x, y, w, h, fill, z, tab):
    v = new_visual(name, "shape", x, y, w, h, z, tab)
    v["visual"]["objects"] = {
        "shape": obj({"tileShape": lit("rectangle")}),
        "rotation": obj({"shapeAngle": lit(0)}),
        "fill": obj({"show": lit(True), "fillColor": color(fill), "transparency": num(0)}, DEFAULT),
        "outline": obj({"show": lit(False)}, DEFAULT),
    }
    v["visual"]["visualContainerObjects"] = {
        "background": obj({"show": lit(False)}), "border": obj({"show": lit(False)}),
        "dropShadow": obj({"show": lit(False)}), "visualHeader": obj({"show": lit(False)}),
        "title": obj({"show": lit(False)}),
    }
    v["visual"]["drillFilterOtherVisuals"] = True
    v["howCreated"] = "InsertVisualButton"
    return v


# ---------- page ----------
with open(os.path.join(PAGE, "page.json"), encoding="utf-8") as f:
    page = json.load(f)
page["objects"] = {
    "background": obj({"color": color(PAGE_BG), "transparency": num(0)}),
    "outspace": obj({"color": color(PAGE_BG), "transparency": num(0)}),
}
with open(os.path.join(PAGE, "page.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(page, f, indent=2, ensure_ascii=False)
    f.write("\n")

# ---------- sidebar ----------
side = load("2fc00c97d414edd8902a")
side = rect(side["name"], 0, 0, 176, 720, SIDEBAR, 0, 0)
save(side)

# the old bottom wordmark becomes the sidebar title at the top
save(textbox("129b8ae4e8353987e1a2", [para("BNPL Risk Pulse", 22, "#FFFFFF", True)],
             10, 14, 164, 40, 100, 1))
div = rect("p1sideDivider", 16, 54, 144, 12, DIVIDER, 101, 2)
div["visual"]["objects"]["shape"] = obj({"tileShape": lit("line")})
div["visual"]["objects"]["fill"] = obj({"show": lit(False)}, DEFAULT)
div["visual"]["objects"]["outline"] = obj({"show": lit(True), "lineColor": color(DIVIDER), "weight": num(1),
                                           "transparency": num(0)}, DEFAULT)
save(div)
save(textbox("p1sideFilters", [para("Filters", 13, "#FFFFFF", True)], 16, 70, 144, 22, 102, 3))


def style_slicer(vid, label, y, tab):
    v = load(vid)
    place(v, 16, y, 144, 56, 1000 + tab, tab)
    v["visual"]["objects"] = {
        "data": obj({"mode": lit("Dropdown")}),
        "header": obj({"show": lit(True), "text": lit(label), "fontColor": color(SIDE_TEXT),
                       "textSize": num(pt(12)), "fontFamily": lit(FONT), "bold": lit(False),
                       "outlineStyle": lit(0)}),
        "items": obj({"fontColor": color("#FFFFFF"), "background": color(CONTROL),
                      "textSize": num(pt(13)), "fontFamily": lit(FONT), "outlineStyle": lit(0)}),
        "dropdown": obj({"borderColor": color(SLICER_BORDER), "borderRadius": lit(4),
                         "accentBarShow": lit(False), "iconColor": color("#FFFFFF")}),
        "general": obj({"outlineColor": color(SLICER_BORDER), "outlineWeight": num(1)}),
    }
    v["visual"]["visualContainerObjects"] = {
        "background": obj({"show": lit(False)}), "border": obj({"show": lit(False)}),
        "dropShadow": obj({"show": lit(False)}), "title": obj({"show": lit(False)}),
        "padding": obj({"top": num(0), "bottom": num(0), "left": num(0), "right": num(0)}),
    }
    save(v)


style_slicer("8a745933-4aed-41e0-b878-b208b031ebc6", "Year", 108, 4)        # 108..164
style_slicer("44d00559-a29f-4bb4-ab04-471ec5ce3a95", "Quarter", 180, 5)     # 16px gap

# ---------- header ----------
save(textbox("p1header", [para("BNPL Risk Overview", 22, TEXT, True),
                          para("Defaults, late payments and collection", 13, TEXT2)],
             196, 12, 1064, 54, 200, 6))

# ---------- KPI cards ----------
KPIS = [  # existing card visual id, base measure, x
    ("7865c1b6-007a-4e9a-9455-54f591d644bf", "Total Transactions", 196),
    ("03c0325b-337e-4aba-9321-cc80630e561f", "Default Rate %", 465),
    ("5caf1c4f-7221-4d6a-840c-fb38d15f757f", "Revenue at Risk", 734),
    ("83b73842-249d-41bb-9212-2c5058fd51cd", "Collection Efficiency %", 1003),
]
KPI_Y, KPI_W, KPI_H, PAD = 73, 257, 91, 14


def card_common(v, show_shape):
    v["visual"]["visualContainerObjects"] = {
        "background": obj({"show": lit(False)}), "border": obj({"show": lit(False)}),
        "dropShadow": obj({"show": lit(False)}), "title": obj({"show": lit(False)}),
        "subTitle": obj({"show": lit(False)}), "visualHeader": obj({"show": lit(False)}),
        "padding": obj({"top": num(0), "bottom": num(0), "left": num(0), "right": num(0)}),
    }
    o = v["visual"]["objects"]
    o["layout"] = obj({"alignment": lit("left"), "maxTiles": lit(1), "backgroundShow": lit(False)}, DEFAULT)
    o["shapeCustomRectangle"] = obj({"tileShape": lit("rectangleRoundedByPixel"),
                                     "rectangleRoundedCurve": lit(8)}, DEFAULT)
    o["fillCustom"] = obj({"show": lit(show_shape), "fillColor": color(CARD), "transparency": num(0)}, DEFAULT)
    o["outline"] = obj({"show": lit(show_shape), "lineColor": color(CARD_BORDER), "weight": num(1),
                        "transparency": num(0)}, DEFAULT)
    o["shadowCustom"] = obj({"show": lit(False)}, DEFAULT)
    o["accentBar"] = obj({"show": lit(False)}, DEFAULT)


for i, (vid, base, x) in enumerate(KPIS):
    old = load(vid)
    qs = old["visual"]["query"]["queryState"]
    proj = (qs.get("Values") or qs["Data"])["projections"]  # 'Values' on the original card, 'Data' once redesigned
    v = new_visual(vid, "cardVisual", x, KPI_Y, KPI_W, KPI_H, 3000 + 10 * i, 10 + 2 * i)
    v["visual"]["query"] = {"queryState": {"Data": {"projections": proj}}}
    v["visual"]["objects"] = {
        "label": obj({"show": lit(True), "position": lit("aboveValue"), "fontSize": num(pt(12)),
                      "fontColor": color(TEXT2), "fontFamily": lit(FONT), "horizontalAlignment": lit("left"),
                      "matchValueAlignment": lit(False)}, DEFAULT),
        "value": obj({"fontSize": num(pt(25)), "fontColor": color(TEXT), "fontFamily": lit(FONT_SEMI),
                      "bold": lit(False), "horizontalAlignment": lit("left")}, DEFAULT),
        # leave the bottom 30px free for the change line
        "padding": obj({"paddingIndividual": lit(True), "topMargin": lit(10), "bottomMargin": lit(30),
                        "leftMargin": lit(PAD), "rightMargin": lit(PAD)}, DEFAULT),
        "spacing": obj({"verticalSpacing": lit(2)}, DEFAULT),
    }
    card_common(v, True)
    v["visual"]["drillFilterOtherVisuals"] = True
    save(v)

    # change line: a borderless card on top of the bottom of the KPI card
    c = new_visual(f"p1kpiChange{i + 1}", "cardVisual", x + 1, KPI_Y + KPI_H - 30, KPI_W - 2, 26,
                   3001 + 10 * i, 11 + 2 * i)
    label_measure = f"{base} YoY Label"
    c["visual"]["query"] = {"queryState": {"Data": {"projections": [{
        "field": measure_field(label_measure), "queryRef": f"_Measures.{label_measure}",
        "nativeQueryRef": label_measure}]}}}
    c["visual"]["objects"] = {
        "label": obj({"show": lit(False)}, DEFAULT),
        "value": obj({"fontSize": num(pt(12)), "fontColor": measure_color(f"{base} YoY Color"),
                      "fontFamily": lit(FONT), "bold": lit(False), "horizontalAlignment": lit("left"),
                      "showBlankAs": lit(" ")}, DEFAULT),
        "padding": obj({"paddingIndividual": lit(True), "topMargin": lit(0), "bottomMargin": lit(0),
                        "leftMargin": lit(PAD - 1), "rightMargin": lit(PAD)}, DEFAULT),
    }
    card_common(c, False)
    c["visual"]["drillFilterOtherVisuals"] = True
    save(c)

# ---------- charts ----------
CH_Y, CH_W, CH_H = 176, 346, 286


def axis_style():
    return {
        "categoryAxis": obj({"labelColor": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT),
                             "showAxisTitle": lit(False), "gridlineShow": lit(False)}),
        "valueAxis": obj({"labelColor": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT),
                          "showAxisTitle": lit(False), "gridlineColor": color("#E6E9E8"),
                          "gridlineStyle": lit("solid")}),
        "legend": obj({"show": lit(False)}),
    }


# line: Default Rate % by month
v = load("e863d29d-64ef-4d5d-b9b4-e3c16be5e798")
place(v, 196, CH_Y, CH_W, CH_H, 5000, 20)
o = axis_style()
o["categoryAxis"][0]["properties"].update({"preferredCategoryWidth": num(1), "maxMarginFactor": lit(30),
                                           "concatenateLabels": lit(False)})
o["dataPoint"] = obj({"fill": color(TEAL)}, {"metadata": "_Measures.Default Rate %"})
o["lineStyles"] = obj({"strokeWidth": num(2), "lineChartType": lit("linear"), "showMarker": lit(False)})
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container("Default rate by month")
save(v)

# donut: Total Payments by payment_status
v = load("ba3b4f77-a2ce-4e69-bad9-0b11b3a2d7cb")
place(v, 555, CH_Y, CH_W, CH_H, 5010, 21)


def status_point(status, hex_):
    return {"properties": {"fill": color(hex_)},
            "selector": {"data": [{"scopeId": {"Comparison": {
                "ComparisonKind": 0,
                "Left": {"Column": {"Expression": {"SourceRef": {"Entity": "Payments"}},
                                    "Property": "payment_status"}},
                "Right": {"Literal": {"Value": f"'{status}'"}}}}}]}}


v["visual"]["objects"] = {
    "dataPoint": [status_point("On-Time", TEAL), status_point("Late", AMBER), status_point("Defaulted", RED)],
    "labels": obj({"show": lit(True), "labelStyle": lit("Percent of total"), "position": lit("outside"),
                   "color": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT),
                   "percentageLabelPrecision": lit(1)}),
    "legend": obj({"show": lit(True), "position": lit("Bottom"), "labelColor": color(TEXT2),
                   "fontSize": num(pt(11)), "fontFamily": lit(FONT), "showTitle": lit(False)}),
    "slices": obj({"innerRadiusRatio": lit(65)}),
    "value": obj({"fontColor": color(TEXT), "fontFamily": lit(FONT_SEMI)}),
}
v["visual"]["visualContainerObjects"] = container("Payments by status")
save(v)


def highlight_fill(measure):
    return [{"properties": {"fill": measure_color(measure)},
             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]


def value_labels():
    return obj({"show": lit(True), "color": color(TEXT), "fontSize": num(pt(11)), "fontFamily": lit(FONT),
                "labelPosition": lit("OutsideEnd")})


# columns: Default Rate % by product_category
v = load("ab69a36b-544b-4493-99ae-6f9155375813")
place(v, 914, CH_Y, CH_W, CH_H, 5020, 22)
o = axis_style()
o["valueAxis"][0]["properties"]["gridlineShow"] = lit(False)
o["dataPoint"] = highlight_fill("Category Bar Color")
o["labels"] = value_labels()
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container("Default rate by product")
save(v)

# ---------- bottom row ----------
B_Y, B_W, B_H = 474, 526, 230

# table
v = load("0f204ae9-6960-416b-acb1-b2aa29c1f746")
place(v, 196, B_Y, B_W, B_H, 6000, 30)
names = {"Customers.customer_id": "Customer", "Customers.city": "City",
         "Customers.credit_score": "Credit score", "_Measures.Avg Risk Score": "Avg risk score"}
for p in v["visual"]["query"]["queryState"]["Values"]["projections"]:
    p["displayName"] = names[p["queryRef"]]
v["visual"]["objects"] = {
    "columnHeaders": obj({"fontColor": color(TEXT2), "fontFamily": lit(FONT_SEMI), "fontSize": num(pt(13)),
                          "bold": lit(False), "backColor": color(CARD), "outlineStyle": lit(2),
                          "outlineColor": color(ROWLINE), "autoSizeColumnWidth": lit(False),
                          "columnAdjustment": lit("growToFit")}),
    "values": obj({"fontColor": color(TEXT), "fontColorPrimary": color(TEXT), "fontColorSecondary": color(TEXT),
                   "backColor": color(CARD), "backColorPrimary": color(CARD), "backColorSecondary": color(CARD),
                   "fontFamily": lit(FONT), "fontSize": num(pt(13)), "outlineStyle": lit(0)}),
    # no total row: an average risk score over all customers means nothing in a top-customers list
    "total": obj({"totals": lit(False), "fontColor": color(TEXT), "fontFamily": lit(FONT_SEMI),
                  "fontSize": num(pt(13)), "backColor": color(CARD), "outlineStyle": lit(1),
                  "outlineColor": color(ROWLINE)}),
    "grid": obj({"gridHorizontal": lit(True), "gridHorizontalColor": color(ROWLINE),
                 "gridHorizontalWeight": num(1), "gridVertical": lit(False), "rowPadding": num(1),
                 "outlineColor": color(ROWLINE)}),
}
v["visual"]["objects"]["columnWidth"] = [{"properties": {"value": num(w)}, "selector": {"metadata": q}} for q, w in [("Customers.customer_id", 100.0), ("Customers.city", 140.0), ("Customers.credit_score", 110.0), ("_Measures.Avg Risk Score", 124.0)]]
cont = container("Highest-risk customers")
cont.pop("visualHeader", None)  # keep the header icons, incl. the filter button
v["visual"]["visualContainerObjects"] = cont
save(v)

# bars: Default Rate % by city, sorted high -> low
v = load("46eb54dc-8e93-4e46-bbd1-88a5c45eba35")
place(v, 734, B_Y, B_W, B_H, 6010, 31)
v["visual"]["query"]["sortDefinition"] = {
    "sort": [{"field": measure_field("Default Rate %"), "direction": "Descending"}],
    "isDefaultSort": True}
o = axis_style()
o["valueAxis"][0]["properties"]["gridlineShow"] = lit(False)
o["valueAxis"][0]["properties"]["show"] = lit(False)
o["dataPoint"] = highlight_fill("City Bar Color")
o["labels"] = value_labels()
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container("Default rate by city")
save(v)

print("page 1 written:", sorted(os.listdir(VIS)))
