#!/usr/bin/env python3
"""Compares the answers of `quiet` and `fast` (handoff m0041), read-only and without a card. The histories in wrong.json hold the earlier
questions and answers of their conversation; the prompts of both runs are the same until an answer differs.

    compare.py            all codes in the output are made up"""
import json
import os
import re
from pathlib import Path

O = Path(os.environ.get("OUT_DIR") or Path(__file__).resolve().parents[3] / "out" / "handoff-m0041")
RUNS = ("quiet", "fast")
NUM = re.compile(r"(?<!\d)\d{5,}(?!\d)")
turns = {r: {(x["agent"], x["n"]): x for x in map(json.loads, (O / r / "turns.jsonl").read_text().splitlines())} for r in RUNS}


def history(run: str) -> dict:
    """(agent, question) -> (place in the conversation, answer, the codes wanted)"""
    out = {}
    for w in sorted(json.loads((O / run / "wrong.json").read_text()), key=lambda w: w["row"]["n"]):
        codes, m = {}, [*w["messages"], {"role": "assistant", "content": w["answer"]}]
        for i in range(0, len(m) - 1, 2):
            q, a = m[i]["content"], m[i + 1]["content"]
            new = {int(x): int(y) for x, y in re.findall(r"Entry (\d+): .*? code (\d+)\.", q)}
            codes.update(new)
            e = re.search(r"code of entry (\d+) first", q)
            if e:
                out.setdefault((w["row"]["agent"], q), (i // 2, a, [codes.get(int(e[1])), *list(new.values())[-3:]]))
    return out


def form(a: str, want: list) -> str:
    n = [int(x) for x in NUM.findall(a)]
    t = n[1:4]
    return ("first right, " if n[:1] == want[:1] else "first wrong, ") + (
        "last three right" if t == want[1:] else "last three backwards" if t == want[:0:-1] else "last three in another order" if sorted(t) == sorted(want[1:])
        else f"{len(set(t) & set(want[1:]))} of the last three" if len(t) == 3 else f"{len(t)} codes after the first")


h = {r: history(r) for r in RUNS}
for r in RUNS:
    count = {}
    for _, a, want in h[r].values():
        count[form(a, want)] = count.get(form(a, want), 0) + 1
    print(f"{r}: {len(h[r])} answers known: " + "; ".join(f"{v} {k}" for k, v in sorted(count.items(), key=lambda x: -x[1])))
both = [k for k in h["quiet"] if k in h["fast"]]
differ = [k for k in both if h["quiet"][k][1] != h["fast"][k][1]]
print(f"the same question in both: {len(both)}; the answer differs in {len(differ)}")
for agent in ("north", "south"):
    for k in [k for k in differ if k[0] == agent][:3]:
        print(f"- {agent}, place {h['quiet'][k][0]}: wanted {h['quiet'][k][2]}")
        for r in RUNS:
            print(f"    {r:5} {h[r][k][1].split()} ({form(h[r][k][1], h[r][k][2])})")
common = sorted(set(turns["quiet"]) & set(turns["fast"]))
for what in ("prompt", "cached", "right", "last_three"):
    d = [k for k in common if turns["quiet"][k].get(what) != turns["fast"][k].get(what) and turns["quiet"][k]["kind"] in ("on", "back")]
    print(f"{what}: differs in {len(d)} checked turns" + (f", the first: " + ", ".join(f"{a} {n} ({turns['quiet'][a, n].get(what)} / {turns['fast'][a, n].get(what)})" for a, n in sorted(d, key=lambda k: k[1])[:6]) if d else ""))
