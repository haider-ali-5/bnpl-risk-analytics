"""Model additions for the report enhancements (idempotent). Existing measures are not touched.

usage: python add_model_v2.py <path to 'BNPL Risk Pulse.SemanticModel/definition/tables'>
"""
import os, sys, uuid

TABLES = sys.argv[1]
FOLDER = "displayFolder: Report enhancements"
TEAL, RED, GREY, ORANGE = "#0B6E69", "#B3261E", "#59625F", "#F47230"


def read(name):
    p = os.path.join(TABLES, name + ".tmdl")
    text = open(p, "rb").read().decode("utf-8")
    return p, text, ("\r\n" if "\r\n" in text else "\n")


def write(p, text):
    open(p, "wb").write(text.encode("utf-8"))


def insert_before(text, anchor, block):
    assert text.count(anchor) == 1, f"anchor {anchor!r} not found exactly once"
    return text.replace(anchor, block + anchor)


# ---------- calculated columns ----------
p, text, nl = read("Collections")
if "column Resolution" not in text:
    block = nl.join(["\tcolumn Resolution = IF ( Collections[resolved] = \"Y\", \"Resolved\", \"Unresolved\" )",
                     f"\t\tlineageTag: {uuid.uuid4()}", "\t\tsummarizeBy: none", "", ""])
    write(p, insert_before(text, "\tpartition Collections", block))
    print("added Collections[Resolution]")

p, text, nl = read("Date")
if "column MonthStart" not in text:
    block = nl.join(["\tcolumn MonthStart = DATE ( YEAR ( 'Date'[Date] ), MONTH ( 'Date'[Date] ), 1 )",
                     "\t\tformatString: mmm yyyy", f"\t\tlineageTag: {uuid.uuid4()}", "\t\tsummarizeBy: none",
                     "", ""])
    write(p, insert_before(text, "\tcolumn Date\r\n" if nl == "\r\n" else "\tcolumn Date\n", block))
    print("added Date[MonthStart]")

# ---------- measures ----------
p, text, nl = read("_Measures")
if FOLDER in text:
    sys.exit("measures already present")

MONTHS = """VAR _yr = SELECTEDVALUE ( 'Date'[Year] )
VAR _curMonths =
    DISTINCT ( SELECTCOLUMNS ( Payments, "m", MONTH ( Payments[due_date] ) ) )
VAR _prevMonths =
    CALCULATETABLE (
        DISTINCT ( SELECTCOLUMNS ( Payments, "m", MONTH ( Payments[due_date] ) ) ),
        REMOVEFILTERS ( 'Date' ),
        'Date'[Year] = _yr - 1
    )
VAR _months = INTERSECT ( _curMonths, _prevMonths )"""


def change(base):
    return f"""{MONTHS}
VAR _cur =
    CALCULATE (
        [{base}],
        KEEPFILTERS ( FILTER ( ALL ( 'Date'[Date] ), MONTH ( 'Date'[Date] ) IN _months ) )
    )
VAR _prev =
    CALCULATE (
        [{base}],
        REMOVEFILTERS ( 'Date' ),
        'Date'[Year] = _yr - 1,
        FILTER ( ALL ( 'Date'[Date] ), MONTH ( 'Date'[Date] ) IN _months )
    )
RETURN
    IF ( NOT ISBLANK ( _yr ) && NOT ISEMPTY ( _months ) && NOT ISBLANK ( _prev ), DIVIDE ( _cur - _prev, _prev ) )"""


def label(chg):
    return f"""VAR _d = [{chg}]
RETURN
    IF (
        NOT ISBLANK ( _d ),
        IF ( _d > 0, UNICHAR ( 9650 ), IF ( _d < 0, UNICHAR ( 9660 ), UNICHAR ( 9644 ) ) )
            & " " & FORMAT ( ABS ( _d ), "0.0%" ) & " vs last year"
    )"""


def color(chg):  # every KPI here is "lower is better"
    return f"""VAR _d = [{chg}]
RETURN
    SWITCH ( TRUE (), ISBLANK ( _d ), BLANK (), _d = 0, "{GREY}", _d < 0, "{TEAL}", "{RED}" )"""


measures = []
for base in ["Avg Risk Score", "Total Cases", "Unresolved Cases", "Avg Contact Attempts"]:
    chg = f"{base} YoY Change"
    measures += [(chg, change(base), "0.0%"), (f"{base} YoY Label", label(chg), None),
                 (f"{base} YoY Color", color(chg), None)]
measures += [
    ("Scatter Point Color", f"""VAR _max = MAXX ( ALLSELECTED ( Customers[city] ), [Avg Risk Score] )
RETURN
    IF ( NOT ISBLANK ( [Avg Risk Score] ), IF ( [Avg Risk Score] = _max, "{ORANGE}", "{TEAL}" ) )""", None),
    ("Avg Credit Score (all cities)", "CALCULATE ( [Avg Credit Score], ALLSELECTED ( Customers[city] ) )", "0"),
    ("Avg Risk Score (all cities)", "CALCULATE ( [Avg Risk Score], ALLSELECTED ( Customers[city] ) )", "0.0000"),
    ("Customer Label", """IF (
    HASONEVALUE ( Customers[customer_id] ),
    "Customer " & SELECTEDVALUE ( Customers[customer_id] ) & "  ·  " & SELECTEDVALUE ( Customers[city] )
        & "  ·  age " & SELECTEDVALUE ( Customers[age] ) & " (" & SELECTEDVALUE ( Customers[age_group] ) & ")"
        & IF ( SELECTEDVALUE ( Customers[high_risk] ) = TRUE (), "  ·  high risk", "" ),
    "Right-click a customer and choose Drill through > Customer Detail"
)""", None),
]


def tmdl(name, expr, fmt):
    lines = [f"\tmeasure '{name}' ="] + ["\t\t\t" + l for l in expr.split("\n")]
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines += [f"\t\t{FOLDER}", f"\t\tlineageTag: {uuid.uuid4()}"]
    return nl.join(lines) + nl + nl


write(p, insert_before(text, "\tcolumn Column1", "".join(tmdl(*m) for m in measures)))
print(f"added {len(measures)} measures")
