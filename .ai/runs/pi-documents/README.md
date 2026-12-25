# Agent task "documents": not programming

A benchmark task for a coding agent that has to read and write prose instead of code (the Human User, 2026-12-25: tasks other than C++, among them "something that is not software programming directly").

- `prompt.md`: what the agent is asked to do.
- `project/`: its project folder, copied fresh for every run; `documents/` holds 18 documents, about 6,800 words.
- `key.md`: the contradictions that were put into the documents, to check the result. The agent never gets it: it is not in `project/`.

Everything is invented: the town, the people, the companies and the case. No real document was used. It needs no internet, so it can be repeated anywhere.
