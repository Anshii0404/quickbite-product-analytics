# QuickBite Product Analytics

End-to-end product analytics project for a simulated Indian food-delivery and quick-commerce app:
PostgreSQL data model, 46 SQL problems, and a 5-page Power BI dashboard.

> Status: in progress (week 1 of 6). The data is simulated (a 10% user sample for 2026) and
> calibrated to public industry benchmarks. Patterns are planted on purpose so the analysis has
> real findings to uncover, including one hypothesis that should be rejected.

## Run it

Requirements: Python 3.12, PostgreSQL 16 (with `psql` on PATH), and a database named `quickbite`.

```powershell
# 1. Python packages
python -m pip install -r requirements.txt

# 2. Generate the 12 CSV files into data/ (about 30 seconds, ~490 MB)
python data_generation/generate_data.py

# optional: confirm the planted patterns with pandas
python data_generation/check_patterns.py

# 3. Create tables and load (run from this folder; about 2-4 minutes)
psql -U postgres -h localhost -d quickbite -f sql/week_01/01_schema.sql
psql -U postgres -h localhost -d quickbite -f sql/week_01/02_load.sql

# 4. Week 1 exit check
psql -U postgres -h localhost -d quickbite -f sql/week_01/03_validation.sql

# 5. Automated tests (database tests need $env:PGPASSWORD set)
python -m pytest
```

## How work is organised

- **By week:** every week has its own folder, `sql/week_01/`, `sql/week_02/`, and so on. Files inside are
  numbered in the order you use them (`01_...`, `02_...`). Reference solutions sit in a `solutions/` subfolder.
- **Tested before `main`:** each change is made on a branch, reviewed, covered by tests in `tests/`, and merged
  into `main` only when every test passes. See `CLAUDE.md` for the full workflow.

## The data

| Table | Rows | One row per |
| --- | --- | --- |
| `users` | 50,000 | user (40% signed up in 2025) |
| `events` | ~5.1M | app event |
| `orders` | ~595,000 | order (food or quick commerce) |
| `order_items` | ~1.74M | item in an order |
| `restaurants` | 3,000 | restaurant |
| `dark_stores` | 8 | quick-commerce dark store |
| `skus` | 500 | grocery product |
| `inventory_snapshots` | ~1.11M | store x SKU x day |
| `delivery_partners` | ~1,500 | delivery partner |
| `experiments` | ~11,300 | user in the one-tap checkout test |
| `subscriptions` | ~28,000 | membership period |
| `dim_date` | 365 | calendar day of 2026 |

All patterns are controlled from `data_generation/config.yaml`; the fixed seed makes every run identical.

## Folder structure

| Folder | Contents |
| --- | --- |
| `data_generation/` | Generator, config and a pandas pattern check |
| `data/` | Generated CSV files (not committed; rebuilt by the script) |
| `sql/week_NN/` | That week's SQL files, numbered in order of use |
| `tests/` | Automated tests, one file group per week (`test_weekNN_*.py`) |
| `docs/` | Data dictionary, ER diagram, dashboard BRD, findings log |
| `dashboard/` | Power BI report and screenshots |
| `notebooks/` | pandas versions of key analyses |
| `insights/` | Findings memo |

## Note for Windows with Smart App Control

pandas is pinned to 2.2.3 because Smart App Control blocked the compiled files of pandas 3.x
("An Application Control policy has blocked this file"). Leave Smart App Control on and use the pinned version.
