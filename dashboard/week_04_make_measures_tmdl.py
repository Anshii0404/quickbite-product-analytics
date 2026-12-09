"""QuickBite: week 4 - turn docs/week_04_dax_measures.md into a TMDL script for Power BI's TMDL view.

Run from the project folder:  python dashboard/week_04_make_measures_tmdl.py
Writes dashboard/week_04_measures.tmdl. In Power BI: TMDL view -> paste the file -> Apply. The doc stays the single
source of the formulas; tests/test_week04_power_bi.py checks the file is up to date.
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "dashboard" / "week_04_measures.tmdl"
md = (ROOT / "docs" / "week_04_dax_measures.md").read_text(encoding="utf-8")


def fmt(text):
    m = re.search(r"Format: (whole number|decimal, (\d) places?|percentage, (\d) places?)", text)
    if not m:
        return None
    if m.group(1).startswith("whole"):
        return "#,0"
    if m.group(2):
        d = int(m.group(2))
        return "#,0" + ("." + "0" * d if d else "") if d < 4 else "0." + "0" * d
    d = int(m.group(3))
    return "0" + ("." + "0" * d if d else "") + "%"


measures = []  # (table, name, expression, format)
section_home = None
parts = re.split(r"```dax\n(.*?)```\n", md, flags=re.S)
for i in range(0, len(parts) - 1, 2):
    before, block, after = parts[i], parts[i + 1], parts[i + 2]
    for h in re.findall(r"^## .*\(home tables?: ([\w, ]+)\)", before, flags=re.M):
        section_home = h.split(",")[0].strip()
    note = after.split("```dax")[0]
    home = re.search(r"Home: (\w+)\.", note)
    table = home.group(1) if home else section_home
    f = fmt(note)
    lines = block.rstrip("\n").split("\n")
    if all(re.match(r"^[^ ].* = ", l) for l in lines) and len(lines) > 1:
        defs = [l.split(" = ", 1) for l in lines]
    else:
        name, first = block.split(" =", 1)
        defs = [[name.strip(), first.strip("\n").strip() if "\n" not in first.strip() else first.lstrip(" ").lstrip("\n")]]
    for name, expr in defs:
        measures.append((table, name.strip(), expr.rstrip(), f))

out = ["createOrReplace", ""]
for table in dict.fromkeys(m[0] for m in measures):
    out.append(f"\tref table {table}")
    out.append("")
    for t, name, expr, f in measures:
        if t != table:
            continue
        qname = name if re.fullmatch(r"\w+", name) else "'" + name.replace("'", "''") + "'"
        if "\n" in expr:
            out.append(f"\t\tmeasure {qname} =")
            for line in expr.split("\n"):
                out.append("\t\t\t\t" + line.replace("    ", "\t") if line.strip() else "")
        else:
            out.append(f"\t\tmeasure {qname} = {expr.strip()}")
        if f:
            out.append(f"\t\t\tformatString: {f}")
        out.append("")
text = "\n".join(out).rstrip() + "\n"
OUT.write_text(text, encoding="utf-8", newline="\n")
print(len(measures), "measures")
