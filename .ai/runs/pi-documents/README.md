# Agent task "documents": not programming

A benchmark task for a coding agent that has to read and write prose instead of code (the Human User, 2026-12-25: tasks other than C++, among them "something that is not software programming directly").

- `prompt.md`: what the agent is asked to do.
- `project/`: its project folder, copied fresh for every run; `documents/` holds 18 files, about 31,000 words.
- `key.md`: the 72 contradictions and 14 traps for false alarms, to check the result. The agent never gets it: it is not in `project/`.
- `check_key.py`: checks that every quotation of the key is in the documents and that the sums are right. Run it after every change.

**Second version (2026-12-26).** The first one had 6,800 words, and the agent was done after ten minutes (report 0186); the Human User: "a toy dataset". He made a medium variant of 50,000 words with 32 more contradictions. 18 of these are in here, worked into the text. The rest of
that variant was filler: 90% of the added words stood in sentences that came three times or more, which a drafter guesses too easily. Instead the files now have what such files really contain: bills of quantities, a site diary, lists of rooms, doors and samples, contract clauses, emails and notes
of discussions. Figures measured with the first version cannot be compared with the second.

Everything is invented: the town, the people, the companies and the case. No real document was used. It needs no internet, so it can be repeated anywhere.
