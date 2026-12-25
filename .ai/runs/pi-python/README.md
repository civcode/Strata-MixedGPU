# Agent task "python": a command line program

A benchmark task for a coding agent: evaluate one week of measurements with errors in them (the Human User, 2026-12-25: tasks other than C++).

- `prompt.md`: what the agent is asked to do. More than fits into 10 minutes on purpose: it is stopped in the middle.
- `project/`: its project folder, copied fresh for every run: nine CSV files and the evaluation rules.
- `make_data.py`: makes the CSV files, always the same.
- `reference.py`, `key.md`: the right figures and the errors that were put in, to check the result. The agent never gets them.

Everything is invented. No internet and no packages beyond Python are needed.
