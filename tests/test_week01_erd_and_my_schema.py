"""Week 1 leftovers: the ER diagram matches the schema, and the my-schema worksheet and its comparison work.

The ER diagram checks need no database. The worksheet checks run inside BEGIN ... ROLLBACK,
so your own practice schema is never changed by the tests.
"""
import re

import pytest

from conftest import ROOT, SQL, schema_columns

DOCS = ROOT / "docs"
WORKSHEET = SQL / "week_01" / "04_my_schema.sql"


def foreign_keys():
    """[(table, column, referenced table)] from the load script, the single source of the 15 keys."""
    text = (SQL / "week_01" / "02_load.sql").read_text(encoding="utf-8")
    return re.findall(r"^ALTER TABLE (\w+)\s+ADD FOREIGN KEY \((\w+)\)\s+REFERENCES (\w+);", text, flags=re.M)


def test_fifteen_foreign_keys():
    assert len(foreign_keys()) == 15


def test_mermaid_diagram_has_every_table_column_and_link():
    text = (DOCS / "week_01_er_diagram.md").read_text(encoding="utf-8")
    mer = re.search(r"```mermaid\n(.*?)```", text, flags=re.S).group(1)
    for table, cols in schema_columns().items():
        block = re.search(rf"^\s+{table.upper()} \{{\n(.*?)^\s+\}}", mer, flags=re.S | re.M)
        assert block, f"{table} missing from the diagram"
        drawn = re.findall(r"^\s+\w+ (\w+)", block.group(1), flags=re.M)
        assert drawn == cols, f"{table}: diagram columns differ from the schema"
    links = set(re.findall(r"^\s+(\w+) \S+--\S+ (\w+) :", mer, flags=re.M))
    assert links == {(ref.upper(), table.upper()) for table, _, ref in foreign_keys()}
    assert "DIM_DATE ||..o{ ORDERS" in mer


def test_dbml_has_every_table_column_and_ref():
    text = (DOCS / "week_01_er_diagram.dbml").read_text(encoding="utf-8")
    for table, cols in schema_columns().items():
        block = re.search(rf"^Table {table} \{{\n(.*?)^\}}", text, flags=re.S | re.M)
        assert block, f"{table} missing from the DBML"
        assert re.findall(r"^  (\w+) ", block.group(1), flags=re.M) == cols
    refs = set(re.findall(r"^Ref: (\w+)\.(\w+) > (\w+)\.", text, flags=re.M))
    assert refs == set(foreign_keys())


def test_design_choices_section():
    text = (DOCS / "week_01_er_diagram.md").read_text(encoding="utf-8")
    section = text.split("## Design choices", 1)[1].split("\n## ", 1)[0]
    assert len(re.findall(r"^\d+\. \*\*", section, flags=re.M)) == 10


def test_step_by_step_viewer_has_ten_steps():
    text = (DOCS / "week_01_er_diagram_steps.html").read_text(encoding="utf-8")
    assert text.count('"title":') == 10


def test_worksheet_header():
    text = WORKSHEET.read_text(encoding="utf-8")
    assert text.startswith("-- =====")
    assert "-- QuickBite: week 1, file 04 - " in text.splitlines()[1]
    assert "-f sql/week_01/04_my_schema.sql" in text
    assert "SET search_path TO practice;" in text, "your tables must stay out of the real (public) schema"


def comparison_query():
    text = WORKSHEET.read_text(encoding="utf-8")
    return text[text.index("SET search_path TO public;"):]


def test_your_worksheet_runs(psql):
    """Your 04_my_schema.sql runs without errors (rolled back afterwards)."""
    psql(script="SET client_min_messages = warning;\nBEGIN;\n"
                f"\\i '{WORKSHEET.as_posix()}'\nROLLBACK;\n")


def test_comparison_finds_no_differences_for_the_reference(psql):
    fks = "\n".join(f"ALTER TABLE {t} ADD FOREIGN KEY ({c}) REFERENCES {r};" for t, c, r in foreign_keys())
    rows = psql(script="SET client_min_messages = warning;\nBEGIN;\n"
                       "DROP SCHEMA IF EXISTS practice CASCADE; CREATE SCHEMA practice; SET search_path TO practice;\n"
                       f"\\i '{(SQL / 'week_01' / '01_schema.sql').as_posix()}'\n{fks}\n"
                       f"{comparison_query()}\nROLLBACK;\n")
    assert rows == [], f"reference schema should match itself exactly, got {rows[:5]}"


def test_comparison_lists_everything_for_an_empty_schema(psql):
    rows = psql(script="SET client_min_messages = warning;\nBEGIN;\n"
                       "DROP SCHEMA IF EXISTS practice CASCADE; CREATE SCHEMA practice;\n"
                       f"{comparison_query()}\nROLLBACK;\n")
    missing = [r for r in rows if r[2] == "missing in yours"]
    assert len(missing) == sum(len(c) for c in schema_columns().values()) == 83
    assert any("FOREIGN KEY" in r[2] for r in rows)
