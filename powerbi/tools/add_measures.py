"""Append the Page 1 redesign helper measures to _Measures.tmdl (idempotent)."""
import sys, uuid

path = sys.argv[1]
raw = open(path, "rb").read()
text = raw.decode("utf-8")
nl = "\r\n" if "\r\n" in text else "\n"
MARK = "displayFolder: Page 1 redesign"
if MARK in text:
    sys.exit("measures already present - nothing to do")

TEAL, RED, GREY = "#0B6E69", "#B3261E", "#59625F"

# Months that have payments in the current selection AND in the same months of the year before.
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


def change(base, pp):
    diff = "_cur - _prev" if pp else "DIVIDE ( _cur - _prev, _prev )"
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
    IF ( NOT ISBLANK ( _yr ) && NOT ISEMPTY ( _months ) && NOT ISBLANK ( _prev ), {diff} )"""


def label(chg, pp):
    fmt = 'FORMAT ( ABS ( _d ), "0.0" ) & " pp"' if pp else 'FORMAT ( ABS ( _d ), "0.0%" )'
    return f"""VAR _d = [{chg}]
RETURN
    IF (
        NOT ISBLANK ( _d ),
        IF ( _d > 0, UNICHAR ( 9650 ), IF ( _d < 0, UNICHAR ( 9660 ), UNICHAR ( 9644 ) ) )
            & " " & {fmt} & " vs last year"
    )"""


def color(chg, lower_is_better):
    good = "_d < 0" if lower_is_better else "_d > 0"
    return f"""VAR _d = [{chg}]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( _d ), BLANK (),
        _d = 0, "{GREY}",
        {good}, "{TEAL}",
        "{RED}"
    )"""


def highest(col):
    return f"""VAR _max = MAXX ( ALLSELECTED ( {col} ), [Default Rate %] )
RETURN
    IF ( NOT ISBLANK ( [Default Rate %] ), IF ( [Default Rate %] = _max, "#F47230", "{TEAL}" ) )"""


kpis = [  # base measure, percentage-point change?, lower is better?
    ("Total Transactions", False, False),
    ("Default Rate %", True, True),
    ("Revenue at Risk", False, True),
    ("Collection Efficiency %", True, False),
]
measures = []
for base, pp, lower in kpis:
    chg = f"{base} YoY Change"
    measures.append((chg, change(base, pp), '0.0" pp"' if pp else "0.0%"))
    measures.append((f"{base} YoY Label", label(chg, pp), None))
    measures.append((f"{base} YoY Color", color(chg, lower), None))
measures.append(("Category Bar Color", highest("Transactions[product_category]"), None))
measures.append(("City Bar Color", highest("Customers[city]"), None))


def tmdl(name, expr, fmt):
    lines = [f"\tmeasure '{name}' ="]
    lines += ["\t\t\t" + l for l in expr.split("\n")]
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines.append(f"\t\t{MARK}")
    lines.append(f"\t\tlineageTag: {uuid.uuid4()}")
    return nl.join(lines) + nl + nl


block = "".join(tmdl(*m) for m in measures)
anchor = "\tcolumn Column1"
assert text.count(anchor) == 1, "anchor not found exactly once"
text = text.replace(anchor, block + anchor)
open(path, "wb").write(text.encode("utf-8"))
print(f"added {len(measures)} measures, newline={'CRLF' if nl == chr(13)+chr(10) else 'LF'}")
