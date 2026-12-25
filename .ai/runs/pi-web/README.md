# Agent task "web": a small web app

A benchmark task for a coding agent: a booking app for a tool library in HTML, CSS and JavaScript without libraries (the Human User, 2026-12-25: tasks other than C++).

- `prompt.md`: what the agent is asked to do. More than fits into 10 minutes on purpose: it is stopped in the middle.
- `project/`: its project folder, copied fresh for every run: items, members, bookings, waiting list and the booking rules.
- `make_data.py`: makes the data, always the same; `make_data.py --check` lists the bookings that break a rule.
- `key.md`: what is hidden in the data, to check the result. The agent never gets it, nor `make_data.py`.

Everything is invented. No internet is needed.
