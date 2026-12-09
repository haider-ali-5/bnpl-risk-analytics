"""Shared PBIR helpers (from restyle_pages234). Give pages 2-4 of the BNPL Risk Pulse report the page 1 look (colours, sidebar, header, cards) and
switch the report theme to the same palette. Keeps every visual's query, fields, filters and chart type
(legacy KPI 'card' becomes the new 'cardVisual' exactly as on page 1). Idempotent.

usage: python restyle_pages234.py <path to 'BNPL Risk Pulse.Report'> <path to powerbi/theme.json>
"""
import json, os, sys

REPORT = PAGES = None  # set by init()


def init(report):
    global REPORT, PAGES
    REPORT = report
    PAGES = os.path.join(report, "definition", "pages")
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


