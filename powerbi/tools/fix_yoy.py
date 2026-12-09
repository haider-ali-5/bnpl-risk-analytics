"""Rewrite every '<KPI> YoY Change/Label/Color' measure so the comparison always shows (idempotent).

- No single year selected (Year = All): compare the latest year in the selection with the year before.
- One year selected: compare that year with the year before.
- Only months present in both years are compared (e.g. Jan-Jul 2025 vs Jan-Jul 2024).
- The label names what it compares ("Jan-Jul 2025 vs 2024", or "2024 vs 2023" for a full year).
- Without data for the year before (2023), the label says so in grey instead of being empty.

usage: python fix_yoy.py <path to _Measures.tmdl>
"""
import re, sys

PATH = sys.argv[1]
TEAL, RED, GREY = "#0B6E69", "#B3261E", "#59625F"
KPIS = {  # base measure: (percentage-point change?, lower is better?)
    "Total Transactions": (False, False),
    "Default Rate %": (True, True),
    "Revenue at Risk": (False, True),
    "Collection Efficiency %": (True, False),
    "Avg Risk Score": (False, True),
    "Total Cases": (False, True),
    "Unresolved Cases": (False, True),
    "Avg Contact Attempts": (False, True),
}

MONTHS = """VAR _yr = YEAR ( MAX ( Payments[due_date] ) )
VAR _curMonths =
    CALCULATETABLE (
        DISTINCT ( SELECTCOLUMNS ( Payments, "m", MONTH ( Payments[due_date] ) ) ),
        KEEPFILTERS ( 'Date'[Year] = _yr )
    )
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
        KEEPFILTERS ( 'Date'[Year] = _yr ),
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


def label(base, pp):
    # German number format (decimal comma) so the labels match the cards: 182,8% like 7,57%
    fmt = ('FORMAT ( ABS ( _d ), "0.0", "de-DE" ) & " pp"' if pp
           else 'FORMAT ( ABS ( _d ), "0.0%", "de-DE" )')
    return f"""{MONTHS}
VAR _d = [{base} YoY Change]
VAR _first = MINX ( _months, [m] )
VAR _last = MAXX ( _months, [m] )
VAR _period =
    IF (
        COUNTROWS ( _months ) = 12,
        "",
        FORMAT ( DATE ( 2000, _first, 1 ), "mmm" )
            & IF ( _last <> _first, "-" & FORMAT ( DATE ( 2000, _last, 1 ), "mmm" ) ) & " "
    ) & FORMAT ( _yr, "0" ) & " vs " & FORMAT ( _yr - 1, "0" )
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( _yr ), BLANK (),
        ISBLANK ( _d ), "No " & FORMAT ( _yr - 1, "0" ) & " data to compare",
        IF ( _d > 0, UNICHAR ( 9650 ), IF ( _d < 0, UNICHAR ( 9660 ), UNICHAR ( 9644 ) ) )
            & " " & {fmt} & "  " & _period
    )"""


def color(base, lower):
    good = "_d < 0" if lower else "_d > 0"
    return f"""VAR _d = [{base} YoY Change]
RETURN
    SWITCH ( TRUE (), ISBLANK ( _d ), "{GREY}", _d = 0, "{GREY}", {good}, "{TEAL}", "{RED}" )"""


raw = open(PATH, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in raw else "\n"
lines = raw.split(nl)
out, i, done = [], 0, []
header = re.compile(r"^\tmeasure '(.+) YoY (Change|Label|Color)' =\s*$")
while i < len(lines):
    m = header.match(lines[i])
    if m and m.group(1) in KPIS:
        base, kind = m.group(1), m.group(2)
        pp, lower = KPIS[base]
        expr = {"Change": change(base, pp), "Label": label(base, pp), "Color": color(base, lower)}[kind]
        out.append(lines[i])
        out += ["\t\t\t" + l for l in expr.split("\n")]
        i += 1
        while i < len(lines) and lines[i].startswith("\t\t\t"):  # skip the old expression
            i += 1
        done.append(f"{base} YoY {kind}")
        continue
    out.append(lines[i])
    i += 1
assert len(done) == 3 * len(KPIS), f"expected {3 * len(KPIS)} measures, rewrote {len(done)}"
open(PATH, "wb").write(nl.join(out).encode("utf-8"))
print(f"rewrote {len(done)} measures")
