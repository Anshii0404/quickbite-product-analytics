# QuickBite project rules

SQL + Power BI portfolio project (simulated Indian food delivery + quick commerce app), built over 6 weeks for
product-company Business Analyst / Product Analyst interviews. Plan and specs live in two Claude Docs:
project document https://claude.ai/artifact/R1RXW8NDnyaXyhMLhuqcpQ and implementation plan
https://claude.ai/artifact/Vfx6NXnVXnTDYW12xurLc4. Keep both in step when paths, numbers or steps change.

## Rule 1: nothing reaches `main` untested

Every change follows these steps, in order. Never commit directly on `main`.

1. **Branch:** `git switch -c week-NN/<short-topic>` (or `chore/<topic>` for project plumbing).
2. **Review:** read every changed file; check paths, numbering, comments and that SQL runs from the project folder.
3. **Tests:** add or update tests in `tests/test_weekNN_*.py` for what changed (new SQL files get a test that
   runs them; new solutions get a test that checks their results against expected values).
4. **Run all tests:** `python -m pytest` (the database tests read the password from `pgpass.conf`, see below). Every test must pass and
   none may be skipped for a reason other than a deliberately missing optional input. Report the output.
5. **Only if everything passes:** merge into `main` with `git merge --no-ff`, push `main`, delete the branch.
   If anything fails, fix it on the branch and repeat steps 2-4. Never push a red build.

## Rule 2: week-numbered files

Work is filed by week so the user always knows what to open:

```
sql/week_01/01_schema.sql, 02_load.sql, 03_validation.sql
sql/week_02/01_cleaning.sql, 02_level1_questions.sql, 03_level2_questions.sql
sql/week_02/solutions/...        (reference answers, kept apart so the user tries first)
tests/test_week02_*.py
```

- Folders are `week_NN` (two digits); files inside start with a two-digit step number in the order they are used.
- Every SQL file starts with a header comment: `-- QuickBite: week N, file NN - <purpose>` and how to run it.
- Docs for a week go in `docs/` with the same prefix, e.g. `docs/week_02_data_dictionary.md`.

## Rule 3: the user's own work

The user is learning SQL. Questions files contain the questions and empty space for answers; reference solutions
live in `solutions/` and are not shown unless asked. "Save my work" means: review, test, merge, push (Rule 1).

## Rule 4: update both documents when a week is completed

As soon as a week's work is merged to `main`, update both Claude Docs (links at the top) in the same session,
without waiting to be asked:

1. **Implementation plan:** tick every finished task (only what is verifiably done), add a "Status: done on
   <date>" line under the week's heading with the key results (numbers, tests passing), mark anything skipped or
   on hold and why, and correct paths, numbers or steps that changed.
2. **Project document:** update the folder layout, checklists and any section the week's results change.
3. Tell the user what was updated and list anything still open from that week or earlier weeks.

Decided on 7 Dec 2026: the SQL question levels (Levels 1-3 and 5) and the write-your-own-schema practice
(`sql/week_01/04_my_schema.sql`) are on hold until the project is built; question drafts are on the local branch
`parked/week-02-sql-questions`. Focus on building the project.

## Environment notes

- Windows 11, PowerShell 5.1. Refresh PATH in a new shell:
  `$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')`
- PostgreSQL 16 service on localhost:5432, database `quickbite`, user `postgres`. The password is saved by the
  user in `%APPDATA%\postgresql\pgpass.conf` (outside the repository); psql and the tests read it automatically.
  Never ask for it in chat or write it into a file in this repository. If it is missing, ask the user to run a
  script that prompts for it with hidden input and writes that file.
- Smart App Control is ON and blocks pandas 3.x: keep `pandas==2.2.3` (see requirements.txt). Never suggest
  turning Smart App Control off.
- `data/*.csv` is git-ignored; rebuild with `python data_generation/generate_data.py` (~30 s, seed fixed).
