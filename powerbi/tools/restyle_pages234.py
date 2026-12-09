"""Give pages 2-4 of the BNPL Risk Pulse report the page 1 look (colours, sidebar, header, cards) and
switch the report theme to the same palette. Keeps every visual's query, fields, filters and chart type
(legacy KPI 'card' becomes the new 'cardVisual' exactly as on page 1). Idempotent.

usage: python restyle_pages234.py <path to 'BNPL Risk Pulse.Report'> <path to powerbi/theme.json>
"""
import json, os, sys

REPORT, THEME_COPY = sys.argv[1], sys.argv[2]
PAGES = os.path.join(REPORT, "definition", "pages")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"

SIDEBAR, CONTROL, SIDE_TEXT, DIVIDER = "#0B3B3A", "#0F4F4C", "#CFE3DF", "#35625F"
SLICER_BORDER, PAGE_BG, CARD, CARD_BORDER = "#4E8580", "#EEF1EF", "#FFFFFF", "#DFE3E1"
TEXT, TEXT2, TEAL, AMBER, RED, ORANGE, ROWLINE = ("#17201E", "#59625F", "#0B6E69", "#F2A600", "#B3261E",
                                                  "#F47230", "#E6E9E8")
FONT, FONT_SEMI = "Segoe UI", "Segoe UI Semibold"
DEFAULT = {"id": "default"}


def pt(px):
    return round(px * 0.75, 2)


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


def num(v):
    return {"expr": {"Literal": {"Value": f"{v}D"}}}


def color(hex_):
    return {"solid": {"color": lit(hex_)}}


def obj(props, selector=None):
    o = {"properties": props}
    if selector is not None:
        o["selector"] = selector
    return [o]


def no_frame():
    return {"background": obj({"show": lit(False)}), "border": obj({"show": lit(False)}),
            "dropShadow": obj({"show": lit(False)}), "visualHeader": obj({"show": lit(False)}),
            "title": obj({"show": lit(False)})}


def container(title):
    return {
        "background": obj({"show": lit(True), "color": color(CARD), "transparency": num(0)}),
        "border": obj({"show": lit(True), "color": color(CARD_BORDER), "width": num(1), "radius": num(8)}),
        "dropShadow": obj({"show": lit(False)}),
        "title": obj({"show": lit(True), "text": lit(title), "alignment": lit("left"), "fontColor": color(TEXT),
                      "fontSize": num(pt(14)), "fontFamily": lit(FONT_SEMI), "bold": lit(False)}),
        "subTitle": obj({"show": lit(False)}),
    }


class Page:
    def __init__(self, pid):
        self.dir = os.path.join(PAGES, pid)
        self.vis = os.path.join(self.dir, "visuals")

    def load(self, name):
        with open(os.path.join(self.vis, name, "visual.json"), encoding="utf-8") as f:
            return json.load(f)

    def save(self, v):
        d = os.path.join(self.vis, v["name"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "visual.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(v, f, indent=2, ensure_ascii=False)
            f.write("\n")

    def background(self):
        p = os.path.join(self.dir, "page.json")
        with open(p, encoding="utf-8") as f:
            page = json.load(f)
        page["objects"] = {"background": obj({"color": color(PAGE_BG), "transparency": num(0)}),
                           "outspace": obj({"color": color(PAGE_BG), "transparency": num(0)})}
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(page, f, indent=2, ensure_ascii=False)
            f.write("\n")


def place(v, x, y, w, h, z, tab):
    v["position"] = {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": tab}


def new_visual(name, vtype, x, y, w, h, z, tab):
    v = {"$schema": SCHEMA, "name": name, "position": {}, "visual": {"visualType": vtype}}
    place(v, x, y, w, h, z, tab)
    return v


def para(text, px, colour, semibold=False):
    return {"textRuns": [{"value": text, "textStyle": {"fontFamily": FONT_SEMI if semibold else FONT,
                                                       "fontSize": f"{pt(px)}pt", "color": colour}}]}


def textbox(name, paragraphs, x, y, w, h, z, tab):
    v = new_visual(name, "textbox", x, y, w, h, z, tab)
    v["visual"]["objects"] = {"general": [{"properties": {"paragraphs": paragraphs}}]}
    v["visual"]["visualContainerObjects"] = no_frame()
    v["visual"]["visualContainerObjects"]["padding"] = obj({"top": num(0), "bottom": num(0), "left": num(0),
                                                             "right": num(0)})
    v["visual"]["drillFilterOtherVisuals"] = True
    return v


def shape(name, x, y, w, h, z, tab, line=False):
    v = new_visual(name, "shape", x, y, w, h, z, tab)
    if line:
        v["visual"]["objects"] = {
            "shape": obj({"tileShape": lit("line")}), "rotation": obj({"shapeAngle": lit(0)}),
            "fill": obj({"show": lit(False)}, DEFAULT),
            "outline": obj({"show": lit(True), "lineColor": color(DIVIDER), "weight": num(1),
                            "transparency": num(0)}, DEFAULT)}
    else:
        v["visual"]["objects"] = {
            "shape": obj({"tileShape": lit("rectangle")}), "rotation": obj({"shapeAngle": lit(0)}),
            "fill": obj({"show": lit(True), "fillColor": color(SIDEBAR), "transparency": num(0)}, DEFAULT),
            "outline": obj({"show": lit(False)}, DEFAULT)}
    v["visual"]["visualContainerObjects"] = no_frame()
    v["visual"]["drillFilterOtherVisuals"] = True
    v["howCreated"] = "InsertVisualButton"
    return v


def sidebar(pg, n, shape_id, wordmark_id, slicers):
    """Page 1 sidebar: panel, title, divider, 'Filters', dropdown slicers (16px gaps)."""
    pg.save(shape(shape_id, 0, 0, 176, 720, 0, 0))
    pg.save(textbox(wordmark_id, [para("BNPL Risk Pulse", 22, "#FFFFFF", True)], 10, 14, 164, 40, 100, 1))
    pg.save(shape(f"p{n}sideDivider", 16, 54, 144, 12, 101, 2, line=True))
    pg.save(textbox(f"p{n}sideFilters", [para("Filters", 13, "#FFFFFF", True)], 16, 70, 144, 22, 102, 3))
    for i, (vid, label) in enumerate(slicers):
        v = pg.load(vid)
        place(v, 16, 108 + 72 * i, 144, 56, 1000 + i, 4 + i)
        v["visual"]["objects"] = {
            "data": obj({"mode": lit("Dropdown")}),
            "header": obj({"show": lit(True), "text": lit(label), "fontColor": color(SIDE_TEXT),
                           "textSize": num(pt(12)), "fontFamily": lit(FONT), "bold": lit(False),
                           "outlineStyle": lit(0)}),
            "items": obj({"fontColor": color("#FFFFFF"), "background": color(CONTROL), "textSize": num(pt(13)),
                          "fontFamily": lit(FONT), "outlineStyle": lit(0)}),
            "dropdown": obj({"borderColor": color(SLICER_BORDER), "borderRadius": lit(4),
                             "accentBarShow": lit(False), "iconColor": color("#FFFFFF")}),
            "general": obj({"outlineColor": color(SLICER_BORDER), "outlineWeight": num(1)}),
        }
        vco = no_frame()
        vco.pop("visualHeader")
        vco["padding"] = obj({"top": num(0), "bottom": num(0), "left": num(0), "right": num(0)})
        v["visual"]["visualContainerObjects"] = vco
        pg.save(v)


def header(pg, n, title, subtitle):
    pg.save(textbox(f"p{n}header", [para(title, 22, TEXT, True), para(subtitle, 13, TEXT2)],
                    196, 12, 1064, 54, 200, 6))


def kpi(pg, vid, x, w, i):
    """Legacy card -> cardVisual with page 1's left-aligned label/value style (no YoY line)."""
    old = pg.load(vid)
    qs = old["visual"]["query"]["queryState"]
    proj = (qs.get("Values") or qs["Data"])["projections"]
    v = new_visual(vid, "cardVisual", x, 73, w, 91, 3000 + 10 * i, 10 + i)
    v["visual"]["query"] = {"queryState": {"Data": {"projections": proj}}}
    v["visual"]["objects"] = {
        "label": obj({"show": lit(True), "position": lit("aboveValue"), "fontSize": num(pt(12)),
                      "fontColor": color(TEXT2), "fontFamily": lit(FONT), "horizontalAlignment": lit("left"),
                      "matchValueAlignment": lit(False)}, DEFAULT),
        "value": obj({"fontSize": num(pt(25)), "fontColor": color(TEXT), "fontFamily": lit(FONT_SEMI),
                      "bold": lit(False), "horizontalAlignment": lit("left"),
                      "labelDisplayUnits": num(1)}, DEFAULT),  # 1.495, not 1K
        "padding": obj({"paddingIndividual": lit(True), "topMargin": lit(10), "bottomMargin": lit(30),
                        "leftMargin": lit(14), "rightMargin": lit(14)}, DEFAULT),
        "spacing": obj({"verticalSpacing": lit(2)}, DEFAULT),
        "layout": obj({"alignment": lit("left"), "maxTiles": lit(1), "backgroundShow": lit(False)}, DEFAULT),
        "shapeCustomRectangle": obj({"tileShape": lit("rectangleRoundedByPixel"),
                                     "rectangleRoundedCurve": lit(8)}, DEFAULT),
        "fillCustom": obj({"show": lit(True), "fillColor": color(CARD), "transparency": num(0)}, DEFAULT),
        "outline": obj({"show": lit(True), "lineColor": color(CARD_BORDER), "weight": num(1),
                        "transparency": num(0)}, DEFAULT),
        "shadowCustom": obj({"show": lit(False)}, DEFAULT),
        "accentBar": obj({"show": lit(False)}, DEFAULT),
    }
    vco = no_frame()
    vco["subTitle"] = obj({"show": lit(False)})
    vco["padding"] = obj({"top": num(0), "bottom": num(0), "left": num(0), "right": num(0)})
    v["visual"]["visualContainerObjects"] = vco
    v["visual"]["drillFilterOtherVisuals"] = True
    pg.save(v)


def axes(legend=False, axis_titles=False, gridlines=True):
    return {
        "categoryAxis": obj({"labelColor": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT),
                             "showAxisTitle": lit(axis_titles), "titleColor": color(TEXT2),
                             "titleFontFamily": lit(FONT), "gridlineShow": lit(False)}),
        "valueAxis": obj({"labelColor": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT),
                          "showAxisTitle": lit(axis_titles), "titleColor": color(TEXT2),
                          "titleFontFamily": lit(FONT), "gridlineShow": lit(gridlines),
                          "gridlineColor": color(ROWLINE), "gridlineStyle": lit("solid")}),
        "legend": obj({"show": lit(legend), "position": lit("Top"), "labelColor": color(TEXT2),
                       "fontSize": num(pt(11)), "fontFamily": lit(FONT), "showTitle": lit(False)}),
    }


def value_labels():
    return obj({"show": lit(True), "color": color(TEXT), "fontSize": num(pt(11)), "fontFamily": lit(FONT),
                "labelPosition": lit("OutsideEnd")})


def category_point(entity, column, value, hex_):
    return {"properties": {"fill": color(hex_)},
            "selector": {"data": [{"scopeId": {"Comparison": {
                "ComparisonKind": 0,
                "Left": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
                "Right": {"Literal": {"Value": f"'{value}'"}}}}}]}}


def chart(pg, vid, x, y, w, h, z, tab, title, objects):
    v = pg.load(vid)
    place(v, x, y, w, h, z, tab)
    v["visual"]["objects"] = objects
    v["visual"]["visualContainerObjects"] = container(title)
    pg.save(v)
    return v


def table_objects(totals=None):
    o = {
        "columnHeaders": obj({"fontColor": color(TEXT2), "fontFamily": lit(FONT_SEMI), "fontSize": num(pt(13)),
                              "bold": lit(False), "backColor": color(CARD), "outlineStyle": lit(2),
                              "outlineColor": color(ROWLINE), "autoSizeColumnWidth": lit(False),
                              "columnAdjustment": lit("growToFit")}),
        "values": obj({"fontColor": color(TEXT), "fontColorPrimary": color(TEXT),
                       "fontColorSecondary": color(TEXT), "backColor": color(CARD),
                       "backColorPrimary": color(CARD), "backColorSecondary": color(CARD),
                       "fontFamily": lit(FONT), "fontSize": num(pt(13)), "outlineStyle": lit(0)}),
        "total": obj({"fontColor": color(TEXT), "fontFamily": lit(FONT_SEMI), "fontSize": num(pt(13)),
                      "backColor": color(CARD), "outlineStyle": lit(1), "outlineColor": color(ROWLINE)}),
        "grid": obj({"gridHorizontal": lit(True), "gridHorizontalColor": color(ROWLINE),
                     "gridHorizontalWeight": num(1), "gridVertical": lit(False), "rowPadding": num(4),
                     "outlineColor": color(ROWLINE)}),
    }
    return o


def rename(v, names):
    for role in v["visual"]["query"]["queryState"].values():
        for p in role["projections"]:
            if p["queryRef"] in names:
                p["displayName"] = names[p["queryRef"]]


# =============== page 2: Customer Risk Profile ===============
pg = Page("79999c02-854c-4301-8d7d-83594db1f46a")
pg.background()
sidebar(pg, 2, "0b1f0f53a776235dd1a4", "3277cb3ca1316e53df72",
        [("1468c727-40e4-4de6-a636-67170b20064a", "Age group"), ("faf0414c-e1d5-4529-ae30-3e3ca935811a", "City")])
header(pg, 2, "Customer Risk Profile", "Default risk by age group, city and credit score")
for i, (vid, x) in enumerate([("6f9a2966-f483-4bd9-92b7-e47208cdf392", 196),
                              ("e8790b3f-93dc-4239-9dd4-a380b97e1eb0", 555),
                              ("c99b0c4d-166c-426a-974a-8e28f42a9f04", 914)]):
    kpi(pg, vid, x, 346, i)
o = axes(axis_titles=True)
o["dataPoint"] = obj({"defaultColor": color(TEAL), "fill": color(TEAL)})
o["markers"] = obj({"transparency": num(15), "borderShow": lit(False)})
o["categoryLabels"] = obj({"show": lit(True), "color": color(TEXT2), "fontSize": num(pt(11)),
                           "fontFamily": lit(FONT)})
chart(pg, "81ab87d6-97e4-49eb-9ae6-0bcf86448121", 196, 176, 705, 528, 5000, 20,
      "Credit score vs risk score by city", o)
o = axes(gridlines=False)
o["dataPoint"] = obj({"fill": color(TEAL)})
o["labels"] = value_labels()
chart(pg, "472c9dbc-e96f-40da-979f-c7017763c532", 914, 176, 346, 528, 5010, 21, "Default rate by age group", o)

# =============== page 3: Collections Performance ===============
pg = Page("ced44fe9-ac06-4ab9-bf85-08725fa4491f")
pg.background()
sidebar(pg, 3, "3c086b472d1508a4c437", "47c174b6a815ced7420b",
        [("5f1c6591-682c-40c9-b4f6-567f90177b84", "Agent")])
header(pg, 3, "Collections Performance", "Case volume, resolution and agent workload")
for i, (vid, x) in enumerate([("e265bb55-c412-46a5-82d1-6edb015f7b88", 196),
                              ("90e7a529-fc48-42e7-9ff9-07d4eee1ac71", 555),
                              ("21e35602-ad3a-4e39-8b1f-fc3093157ca2", 914)]):
    kpi(pg, vid, x, 346, i)
RESOLVED = [category_point("Collections", "resolved", "Y", TEAL),
            category_point("Collections", "resolved", "N", AMBER)]
o = axes(legend=True, gridlines=False)
o["dataPoint"] = RESOLVED
chart(pg, "3c63254b-0075-4c90-a601-c46f67ca25c0", 196, 176, 346, 286, 5000, 20, "Cases by agent", o)
o = {"dataPoint": RESOLVED,
     "labels": obj({"show": lit(True), "labelStyle": lit("Percent of total"), "position": lit("outside"),
                    "color": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT),
                    "percentageLabelPrecision": lit(1)}),
     "legend": obj({"show": lit(True), "position": lit("Bottom"), "labelColor": color(TEXT2),
                    "fontSize": num(pt(11)), "fontFamily": lit(FONT), "showTitle": lit(True),
                    "titleText": lit("Resolved")}),
     "slices": obj({"innerRadiusRatio": lit(65)}),
     "value": obj({"fontColor": color(TEXT), "fontFamily": lit(FONT_SEMI), "labelDisplayUnits": num(1)})}
chart(pg, "e4d0cf66-2c54-473d-aa22-fd5b6c7a39c6", 555, 176, 346, 286, 5010, 21, "Resolved vs unresolved", o)
gauge = pg.load("3ebe1cd4-0d08-49af-8b25-484dbdb897c1")
o = {"axis": gauge["visual"]["objects"]["axis"],  # keep min 0 / max 100 / target 80
     "dataPoint": obj({"fill": color(TEAL), "target": color(ORANGE)}),
     "labels": obj({"color": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT)}),
     "calloutValue": obj({"color": color(TEXT), "fontFamily": lit(FONT_SEMI)}),
     "target": obj({"color": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT)})}
chart(pg, "3ebe1cd4-0d08-49af-8b25-484dbdb897c1", 914, 176, 346, 286, 5020, 22, "Collection efficiency", o)
v = chart(pg, "0eff11d6-6149-4464-9d60-7a11b6935664", 196, 474, 1064, 230, 6000, 30,
          "Largest unresolved cases", table_objects())
rename(v, {"Transactions.transaction_id": "Transaction", "Transactions.amount": "Amount",
           "Collections.assigned_agent": "Agent", "Collections.contact_attempts": "Contact attempts",
           "Collections.resolved": "Resolved"})
v["visual"]["objects"]["columnWidth"] = [
    {"properties": {"value": num(w)}, "selector": {"metadata": q}}
    for q, w in [("Transactions.transaction_id", 170.0), ("Transactions.amount", 200.0),
                 ("Collections.assigned_agent", 260.0), ("Collections.contact_attempts", 200.0),
                 ("Collections.resolved", 180.0)]]
v["visual"]["visualContainerObjects"].pop("visualHeader", None)  # keep header icons incl. filter button
pg.save(v)

# =============== page 4: Payment Behaviour ===============
pg = Page("4f1b9329-7f5c-4cb2-9249-e568365395fe")
pg.background()
sidebar(pg, 4, "6dc2552a74b1fc085f67", "c6cb31c386af5cd47e06",
        [("93ad285f-a7f8-4910-b830-6370bd47459c", "Category")])
header(pg, 4, "Payment Behaviour", "Payment status, lateness and default by category")
mx = pg.load("ab383a43-6878-45f0-a851-44b1f92b7b3c")
o = table_objects()
o["rowHeaders"] = obj({"fontColor": color(TEXT), "fontFamily": lit(FONT), "fontSize": num(pt(13)),
                       "backColor": color(CARD), "outlineStyle": lit(0)})
o["values"][0]["properties"].pop("backColor")
o["values"] += mx["visual"]["objects"]["values"]  # keep the heatmap conditional formatting
v = chart(pg, "ab383a43-6878-45f0-a851-44b1f92b7b3c", 196, 73, 1064, 280, 5000, 20,
          "Default rate by category and quarter", o)
rename(v, {"Transactions.product_category": "Category", "Date.QuarterLabel": "Quarter"})
pg.save(v)
o = axes(gridlines=False)
o["dataPoint"] = [category_point("Payments", "payment_status", "On-Time", TEAL),
                  category_point("Payments", "payment_status", "Late", AMBER),
                  category_point("Payments", "payment_status", "Defaulted", RED)]
o["labels"] = value_labels()
chart(pg, "07dff0af-25de-4605-ab8b-6779e6121c79", 196, 365, 526, 339, 5010, 21, "Payments by status", o)
o = axes()
o["dataPoint"] = obj({"fill": color(TEAL)}, {"metadata": "_Measures.Avg Days Late"})
o["lineStyles"] = obj({"strokeWidth": num(2), "lineChartType": lit("linear"), "showMarker": lit(True)})
o["labels"] = obj({"show": lit(True), "color": color(TEXT2), "fontSize": num(pt(11)), "fontFamily": lit(FONT)})
chart(pg, "d5ebdcd6-51b1-4492-a817-94ac94bc0704", 734, 365, 526, 339, 5020, 22, "Avg days late by quarter", o)


# page 1 donut: centre total in the text colour instead of the old theme blue
pg = Page("b9e91065-9e2d-474d-b6dc-595191beb3f5")
v = pg.load("ba3b4f77-a2ce-4e69-bad9-0b11b3a2d7cb")
v["visual"]["objects"]["value"] = obj({"fontColor": color(TEXT), "fontFamily": lit(FONT_SEMI)})
pg.save(v)


# =============== theme: same palette everywhere ===============
def update_theme(path):
    with open(path, encoding="utf-8-sig") as f:
        t = json.load(f)
    t["dataColors"] = [TEAL, ORANGE, AMBER, RED, "#59625F", "#5E9F9A", "#0B3B3A", "#A9CFCB", "#8C6D1F",
                       "#7A8580", "#F7B48F", "#3F7F7A"]
    t.update({"good": TEAL, "neutral": AMBER, "bad": RED, "maximum": "#5E9F9A", "center": "#A9CFCB",
              "minimum": "#F3F7F6", "null": "#EEF1EF", "background": CARD, "foreground": TEXT,
              "tableAccent": TEAL})
    vs = t.setdefault("visualStyles", {})
    star = vs.setdefault("*", {}).setdefault("*", {})
    star["outspacePane"] = [{"backgroundColor": {"solid": {"color": PAGE_BG}}}]
    star["border"] = [{"show": True, "color": {"solid": {"color": CARD_BORDER}}, "radius": 8}]
    star["dropShadow"] = [{"show": False}]
    vs["page"] = {"*": {"background": [{"color": {"solid": {"color": PAGE_BG}}, "transparency": 0}],
                        "outspace": [{"color": {"solid": {"color": PAGE_BG}}, "transparency": 0}]}}
    vs["shape"] = {"*": {"fill": [{"fillColor": {"solid": {"color": SIDEBAR}}}], "border": [{"show": False}]}}
    vs["textbox"] = {"*": {"border": [{"show": False}], "background": [{"show": False}]}}
    vs["slicer"]["*"]["header"] = [{"fontColor": {"solid": {"color": SIDE_TEXT}}, "bold": False}]
    vs["slicer"]["*"]["border"] = [{"show": False}]
    vs["card"] = {"*": {"labels": [{"color": {"solid": {"color": TEXT}}, "fontSize": 19}],
                        "categoryLabels": [{"color": {"solid": {"color": TEXT2}}, "fontSize": 9}]}}
    t["textClasses"] = {"title": {"fontSize": 10.5, "fontFace": FONT_SEMI, "color": TEXT},
                        "label": {"fontSize": 9, "fontFace": FONT, "color": TEXT2},
                        "callout": {"fontSize": 19, "fontFace": FONT_SEMI, "color": TEXT}}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(t, f, indent=2, ensure_ascii=False)
        f.write("\n")


update_theme(os.path.join(REPORT, "StaticResources", "RegisteredResources", "BNPL_Risk_Pulse49843860994921263.json"))
update_theme(THEME_COPY)
print("pages 2-4 and theme written")
