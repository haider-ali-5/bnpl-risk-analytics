"""Model hygiene fixes (idempotent).

1. DataFolder parameter: every CSV query reads DataFolder & "<file>.csv" instead of a hardcoded
   D:\\... path. On another computer change it once: Transform data > Edit parameters > DataFolder.
2. High Risk Customers now follows the Year/Quarter slicers (counts high-risk customers that have
   transactions in the selected period). Before, it always showed the all-time number.
3. 'Date' is marked as the date table ('Date'[Date] is the key).
4. The helper column _Measures[Column1] is hidden.

usage: python fix_model.py "<path to ...SemanticModel/definition>" "<data folder, ending with \\>"
"""
import os, re, sys, uuid

DEF = sys.argv[1]
FOLDER = sys.argv[2] if len(sys.argv) > 2 else r"D:\BNPL_analytics\BNPL_analytics\data\processed" + "\\"
TABLES = os.path.join(DEF, "tables")


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)


def nl(s):
    return "\r\n" if "\r\n" in s else "\n"


# 1. DataFolder parameter ---------------------------------------------------------------
expr_path = os.path.join(DEF, "expressions.tmdl")
if not os.path.exists(expr_path):
    tag = str(uuid.uuid4())
    write(expr_path, "\r\n".join([
        f'expression DataFolder = "{FOLDER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        f"\tlineageTag: {tag}",
        "",
        "\tannotation PBI_NavigationStepName = Navigation",
        "",
        "\tannotation PBI_ResultType = Text",
        "",
    ]))
    print("created expressions.tmdl (DataFolder)")

for name in ("Customers", "Transactions", "Payments", "Collections", "RiskScores"):
    p = os.path.join(TABLES, name + ".tmdl")
    s = read(p)
    s2 = re.sub(r'File\.Contents\("[^"]*\\([A-Za-z_]+\.csv)"\)', r'File.Contents(DataFolder & "\1")', s)
    if s2 != s:
        write(p, s2)
        print(f"{name}: CSV path -> DataFolder")

model = os.path.join(DEF, "model.tmdl")
s = read(model)
s2 = s.replace('annotation PBI_QueryOrder = ["Customers"', 'annotation PBI_QueryOrder = ["DataFolder","Customers"')
if s2 != s:
    write(model, s2)
    print("model.tmdl: query order")

# 2. High Risk Customers follows the date slicers ------------------------------------------
p = os.path.join(TABLES, "_Measures.tmdl")
s = read(p)
old = "measure 'High Risk Customers' = CALCULATE(DISTINCTCOUNT(Customers[customer_id]), Customers[high_risk] = TRUE)"
new = "measure 'High Risk Customers' = CALCULATE(DISTINCTCOUNT(Transactions[customer_id]), Customers[high_risk] = TRUE)"
if old in s:
    s = s.replace(old, new)
    print("High Risk Customers: follows Year/Quarter")

# 4. hide Column1
n = nl(s)
if "\tcolumn Column1" + n + "\t\tisHidden" not in s:
    s = s.replace("\tcolumn Column1" + n, "\tcolumn Column1" + n + "\t\tisHidden" + n, 1)
    print("_Measures[Column1]: hidden")
write(p, s)

# 3. mark the date table --------------------------------------------------------------
p = os.path.join(TABLES, "Date.tmdl")
s = read(p)
n = nl(s)
if "dataCategory: Time" not in s:
    s = s.replace("table Date" + n, "table Date" + n + "\tdataCategory: Time" + n, 1)
    s = s.replace("\tcolumn Date" + n, "\tcolumn Date" + n + "\t\tdataType: dateTime" + n + "\t\tisKey" + n
                  + "\t\tformatString: dd mmm yyyy" + n, 1)
    write(p, s)
    print("Date: marked as date table")
