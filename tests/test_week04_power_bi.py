"""Week 4, session 2: the Power BI connection guide and DAX measures match the database.

- Every relationship in the guide joins columns that exist, and every value on the many side has a match in its
  dimension (a missing key silently drops rows from filtered visuals).
- Every table[column] the DAX file uses exists in the view it names.
- The guide's checks repeat the BRD's reference values exactly.
"""
import re

import pytest

from conftest import ROOT

GUIDE = ROOT / "docs" / "week_04_power_bi_guide.md"
DAX = ROOT / "docs" / "week_04_dax_measures.md"
BRD = ROOT / "docs" / "week_04_dashboard_brd.md"
RENAMED = {"Date": "dim_date", "City": "vw_dim_city", "Device": "vw_dim_device", "Business line": "vw_dim_business_line"}


def table_after(text, header):
    rows = []
    for line in text[text.index(header):].splitlines()[2:]:
        if not line.startswith("|"):
            break
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def relationships():
    return [(r[1], r[2], RENAMED.get(r[3], r[3]), r[4])
            for r in table_after(GUIDE.read_text(encoding="utf-8"), "| # | From (many) |")]


def test_guide_lists_25_relationships_over_13_tables():
    rels = relationships()
    assert len(rels) == 25
    loaded = {r[1] for r in table_after(GUIDE.read_text(encoding="utf-8"), "| # | Name | Role |")}
    assert len(loaded) == 13
    for many, _, one, _ in rels:
        assert many in loaded and one in loaded


def test_every_loaded_table_is_listed_by_the_power_bi_connector(psql):
    """The Navigator lists only tables and plain views; a materialized view would be missing (found 8 Dec)."""
    loaded = [r[1] for r in table_after(GUIDE.read_text(encoding="utf-8"), "| # | Name | Role |")]
    names = ", ".join(f"'{n}'" for n in loaded)
    kinds = dict(psql(f"SELECT relname, relkind FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                      f"WHERE n.nspname = 'public' AND relname IN ({names})"))
    assert set(kinds) == set(loaded), set(loaded) - set(kinds)
    assert all(k in ("r", "v") for k in kinds.values()), kinds


@pytest.mark.parametrize("rel", relationships(), ids=lambda r: f"{r[0]}.{r[1]}")
def test_relationship_keys_exist_and_match(psql, rel):
    many, many_col, one, one_col = rel
    (dupes,) = psql(f"SELECT COUNT(*) - COUNT(DISTINCT {one_col}) FROM {one}")[0]
    assert int(dupes) == 0, f"{one}.{one_col} must be unique (the one side)"
    orphans = psql(f"SELECT DISTINCT m.{many_col}::text FROM {many} m "
                   f"WHERE m.{many_col} IS NOT NULL AND NOT EXISTS "
                   f"(SELECT 1 FROM {one} o WHERE o.{one_col} = m.{many_col})")
    orphans = [o[0] for o in orphans]
    if many == "vw_user_churn" and one == "dim_date":
        orphans = [o for o in orphans if not o.startswith("2025-")]      # 2025 signups: documented in the guide
    assert orphans == [], f"{many}.{many_col} values missing from {one}: {orphans[:5]}"


def dax_column_refs():
    code = "\n".join(re.findall(r"```dax\n(.*?)```", DAX.read_text(encoding="utf-8"), flags=re.S))
    refs = set(re.findall(r"'?([A-Za-z_][A-Za-z_ ]*?)'?\[([a-z_0-9]+)\]", code))
    return sorted({(RENAMED.get(t.strip(), t.strip()), c) for t, c in refs})


def test_dax_file_has_the_brd_kpis():
    text = DAX.read_text(encoding="utf-8")
    for measure in ["GOV", "Delivered orders", "AOV", "Ordering users", "WOU (latest full week)", "Payment conversion",
                    "Cohort retention", "D7 retention", "D30 retention", "Churn rate", "Chance an order is the last",
                    "Orders per store per day", "Fill rate", "Contribution per order", "Primary lift (pts)",
                    "Decision by rule", "Recommendation"]:
        assert re.search(rf"^{re.escape(measure)} =", text, flags=re.M), measure


@pytest.mark.parametrize("ref", dax_column_refs(), ids=lambda r: f"{r[0]}[{r[1]}]")
def test_dax_columns_exist(psql, ref):
    table, column = ref
    found = psql(f"SELECT COUNT(*) FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid "
                 f"WHERE c.relname = '{table}' AND a.attname = '{column}' AND a.attnum > 0")
    assert int(found[0][0]) == 1, f"{table}[{column}] used in the DAX file does not exist"


def test_guide_checks_repeat_the_brd_reference_values():
    brd = {r[0]: r[3] for r in table_after(BRD.read_text(encoding="utf-8"), "| Check | AC | Measure |")}
    for check, measure, filt, expected in table_after(GUIDE.read_text(encoding="utf-8"), "| BRD check | Measure |"):
        want = brd[check].replace(",", "")
        got = expected.replace(",", "").rstrip("%")
        assert float(got) == pytest.approx(float(want)), f"check {check}: guide {expected}, BRD {brd[check]}"
