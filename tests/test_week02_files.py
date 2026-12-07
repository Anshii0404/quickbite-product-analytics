"""Week 2: the cleaning worksheet, its reference solution and the data dictionary are complete and well formed.

No database needed.
"""
import re

import pytest

from conftest import ROOT, SQL, schema_columns

WEEK = SQL / "week_02"
WORKSHEETS = ["01_cleaning.sql"]
SOLUTIONS = ["01_cleaning_solution.sql"]
DICTIONARY = ROOT / "docs" / "week_02_data_dictionary.md"


def all_week02_sql():
    return sorted(WEEK.rglob("*.sql"))


def test_expected_files_exist():
    for name in WORKSHEETS:
        assert (WEEK / name).is_file(), name
    for name in SOLUTIONS:
        assert (WEEK / "solutions" / name).is_file(), name
    assert DICTIONARY.is_file()


@pytest.mark.parametrize("path", all_week02_sql(), ids=lambda p: p.name)
def test_sql_header_and_encoding(path):
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "byte-order mark at the start breaks psql"
    text = raw.decode("utf-8")
    step = path.name[:2]
    first_lines = "\n".join(text.splitlines()[:3])
    assert re.search(rf"^-- QuickBite: week 2, file {step} - ", first_lines, flags=re.M), first_lines
    assert f"-f {path.relative_to(ROOT).as_posix()}" in text, "header must say how to run the file"


def test_data_dictionary_lists_every_column():
    text = DICTIONARY.read_text(encoding="utf-8")
    rows = set(re.findall(r"^\|\s*(\w+)\s*\|\s*(\w+)\s*\|", text, flags=re.M))
    for table, cols in schema_columns().items():
        for col in cols:
            assert (table, col) in rows, f"{table}.{col} missing from the data dictionary"
    for table, col in [("orders_clean", "is_late"), ("dq_log", "issue")]:
        assert (table, col) in rows, f"{table}.{col} missing from the data dictionary"


def dictionary_rows():
    """{(table, column): [type, meaning, example, allowed values]} from the dictionary's tables."""
    rows = {}
    for line in DICTIONARY.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[0] not in ("Table", "---"):
            rows[(cells[0], cells[1])] = cells[2:]
    return rows


def test_data_dictionary_rows_are_filled_in():
    empty = [f"{t}.{c}" for (t, c), cells in dictionary_rows().items() if not all(cells)]
    assert empty == [], f"rows with an empty cell: {empty}"
