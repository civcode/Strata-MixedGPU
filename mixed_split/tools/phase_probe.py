#!/usr/bin/env python3
"""Decode speed per phase of a real agent session, from the Strata server's own telemetry.

    phase_probe.py sample --url http://127.0.0.1:8099 --out PHASES.jsonl [--interval 0.5]
    phase_probe.py report RUN=PHASES.jsonl [RUN=PHASES.jsonl ...] [--markdown OUT.md] [--html OUT.html] [--min-s 2]

`sample` polls GET /metrics: its "live" block says what the server is doing right now (reading, or generating in a
phase: "thinking", "answering", "writing a tool call: NAME") and how many tokens the running request has generated.
One JSON line per poll; at the end (SIGTERM or SIGINT) one line with the server's request history
(/metrics?requests=all: prompt tokens, prompt and decode times, drafts offered and accepted).

`report` cuts each request into phase segments (consecutive polls of one request in one phase), charges the tokens
generated between two polls to the phase when both polls show the same phase (an interval that crosses a phase change
is left out), and gives per run and phase: tok/s while writing (intervals with new tokens, as the Human User's
telemetry script counts), tok/s including stalls and the stalled seconds, and the median and spread of the segments'
own tok/s. Segments shorter than --min-s seconds are left out of the spread (too few polls). Phases:
thinking, tool call (the arguments of any tool call, i.e. the code a write or edit carries), answer.

Reading: per request the new tokens read (not reused from the cache) over the engine's own prompt time, by size of the
read (<1K ... 128K+): requests, median, range; `--html` draws it as bar charts.

The rates are those the server's Monitor shows, sampled; the request history gives the reading side (prompt tok/s from
the engine's own prompt time). For the question of report 0121's follow-up: how close are three runs of the same
session, phase by phase (the Human User, 2026-12-18).
"""
import argparse, json, signal, statistics, sys, threading, time, urllib.request


def get(url, timeout=10):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def phase_name(p):
    if not p:
        return None
    if p == "thinking":
        return "thinking"
    if p == "answering":
        return "answer"
    if p.startswith("writing a tool call"):
        return "tool call"
    return None                                        # "tool call complete" and anything else: not a writing phase


class Sampler(threading.Thread):
    """Polls /metrics into OUT until stop(); then writes the request history."""

    def __init__(self, url, out, interval=0.25):
        super().__init__(daemon=True)
        self.url, self.out, self.interval = url.rstrip("/"), out, interval
        self.halt = threading.Event()

    def run(self):
        with open(self.out, "a", encoding="utf-8") as f:
            while not self.halt.is_set():
                t = time.time()
                try:
                    m = get(self.url + "/metrics")
                    live, reqs = m.get("live") or {}, m.get("requests") or []
                    f.write(json.dumps({"t": round(t, 3), "state": live.get("state"), "phase": live.get("phase"),
                                        "generated": live.get("generated"), "elapsed_s": live.get("elapsed_s"),
                                        "prompt_tokens": live.get("prompt_tokens"),
                                        "last_done": reqs[0].get("id") if reqs else None}) + "\n")
                    f.flush()
                except Exception as e:                  # noqa: BLE001 - a missed poll, not a reason to stop
                    f.write(json.dumps({"t": round(t, 3), "error": str(e)[:200]}) + "\n")
                self.halt.wait(max(0.0, self.interval - (time.time() - t)))
            try:
                hist = get(self.url + "/metrics?requests=all", 30).get("requests") or []
            except Exception as e:                      # noqa: BLE001
                hist = {"error": str(e)[:200]}
            f.write(json.dumps({"history": hist}) + "\n")

    def stop(self):
        self.halt.set()
        self.join(60)


def load(path):
    polls, hist = [], []
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        x = json.loads(line)
        if "history" in x:
            hist = x["history"] if isinstance(x["history"], list) else []
        elif "error" not in x:
            polls.append(x)
    return polls, hist


def segments(polls):
    """[(phase, tokens, seconds, stalled seconds)] for every phase segment. Two polls belong to one request when both
    are generating, neither elapsed_s nor generated fell, and the newest finished request is the same (the Human
    User's telemetry script, 2026-12-18). Stalled seconds: intervals in the phase with no new token (a GPU pause
    shows up here); the rate "while writing" leaves them out, as that script does."""
    out, cur = [], None                                # cur: [phase, tokens, seconds, stalled]
    prev = None
    for p in polls:
        ph = phase_name(p.get("phase")) if p.get("state") == "generating" else None
        if prev is not None:
            same_req = (p.get("state") == "generating" and prev.get("state") == "generating"
                        and (p.get("elapsed_s") or 0) >= (prev.get("elapsed_s") or 0)
                        and (p.get("generated") or 0) >= (prev.get("generated") or 0)
                        and p.get("last_done") == prev.get("last_done"))
            pph = phase_name(prev.get("phase")) if prev.get("state") == "generating" else None
            if same_req and ph is not None and ph == pph:
                dt = p["t"] - prev["t"]
                dn = (p.get("generated") or 0) - (prev.get("generated") or 0)
                if cur is None or cur[0] != ph:
                    if cur is not None:
                        out.append(tuple(cur))
                    cur = [ph, 0, 0.0, 0.0]
                cur[1] += dn
                cur[2] += dt
                if dn == 0:
                    cur[3] += dt
            elif cur is not None:
                out.append(tuple(cur))
                cur = None
        prev = p
    if cur is not None:
        out.append(tuple(cur))
    return out


def phase_stats(segs, min_s):
    by = {}
    for ph, n, sec, stall in segs:
        by.setdefault(ph, []).append((n, sec, stall))
    res = {}
    for ph, xs in by.items():
        tok, sec, stall = sum(x[0] for x in xs), sum(x[1] for x in xs), sum(x[2] for x in xs)
        rates = sorted(n / (s - st) for n, s, st in xs if s - st >= min_s and n > 0)
        q = statistics.quantiles(rates, n=4) if len(rates) >= 4 else None
        res[ph] = dict(segments=len(xs), tokens=tok, seconds=round(sec, 1), stalled=round(stall, 1),
                       writing=round(tok / (sec - stall), 1) if sec - stall > 0 else None,
                       tok_s=round(tok / sec, 1) if sec else None,
                       counted=len(rates), median=round(statistics.median(rates), 1) if rates else None,
                       p25=round(q[0], 1) if q else None, p75=round(q[2], 1) if q else None,
                       cv=round(statistics.pstdev(rates) / statistics.mean(rates), 3) if len(rates) >= 2 else None)
    return res


def reading_stats(hist):
    rates = [r["prompt_read"] / (r["prompt_ms"] / 1000) for r in hist
             if r.get("prompt_read") and r.get("prompt_ms") and r["prompt_read"] >= 512]
    off = sum(r.get("drafts_offered") or 0 for r in hist)
    acc = sum(r.get("drafts_accepted") or 0 for r in hist)
    return dict(requests=len(hist), prompt_tok_s=round(statistics.median(rates), 1) if rates else None,
                read_requests=len(rates),
                largest_prompt=max((r.get("prompt_total") or r.get("prompt_tokens") or 0 for r in hist), default=0),
                draft_accept=round(acc / off, 3) if off else None)


READ_BINS = ((0, 1024, "<1K"), (1024, 4096, "1-4K"), (4096, 16384, "4-16K"), (16384, 65536, "16-64K"),
             (65536, 131072, "64-128K"), (131072, 1 << 40, "128K+"))


def reading_rows(hist):
    """(new tokens read, whole prompt, prompt tok/s) per request, from the engine's own prompt time."""
    return [(r["prompt_read"], r.get("prompt_total") or r.get("prompt_tokens") or 0,
             r["prompt_read"] / (r["prompt_ms"] / 1000))
            for r in hist if r.get("prompt_read") and r.get("prompt_ms")]


def reading_bins(hist):
    """Per bin of new tokens read: [label, requests, median tok/s, lowest, highest]."""
    rows = reading_rows(hist)
    out = []
    for lo, hi, label in READ_BINS:
        rates = sorted(x[2] for x in rows if lo <= x[0] < hi)
        out.append([label, len(rates), round(statistics.median(rates), 1) if rates else None,
                    round(rates[0], 1) if rates else None, round(rates[-1], 1) if rates else None])
    return out


HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Prompt reading speed</title>
<style>
:root{--surface:#ffffff;--ink:#191919;--ink2:#666666;--grid:#e6e6e6;--s1:#257de0;--s2:#f47230;--s3:#00b894}
@media (prefers-color-scheme:dark){:root{--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#383838;
--s1:#338ced;--s2:#e76624;--s3:#00a888}}
body{background:var(--surface);color:var(--ink);font:14px/1.4 system-ui,sans-serif;margin:24px;max-width:960px}
h1{font-size:18px;margin:0 0 4px}h2{font-size:15px;margin:28px 0 4px}p{color:var(--ink2);margin:0 0 8px}
.legend{display:flex;gap:16px;margin:8px 0;color:var(--ink2)}.legend i{display:inline-block;width:10px;height:10px;
border-radius:2px;margin-right:6px;vertical-align:-1px}
svg text{fill:var(--ink2);font-size:12px}.tip{position:fixed;pointer-events:none;background:var(--surface);
color:var(--ink);border:1px solid var(--grid);border-radius:6px;padding:6px 8px;font-size:12px;display:none;
box-shadow:0 2px 8px rgba(0,0,0,.15)}
table{border-collapse:collapse;margin-top:8px;font-size:13px}td,th{padding:3px 10px;text-align:right;
border-bottom:1px solid var(--grid)}th:first-child,td:first-child{text-align:left}
</style></head><body>
<h1>Prompt reading speed by size of the read</h1>
<p>Each request's new tokens read (the part of the prompt not reused from the cache) and the engine's own prompt time.
Bars: median prompt tok/s per size; hover for the number of requests and the range.</p>
<div class="legend" id="legend"></div>
<svg id="speed" width="960" height="320"></svg>
<h2>Requests per size of the read</h2>
<svg id="count" width="960" height="220"></svg>
<h2>Table</h2><div id="table"></div>
<div class="tip" id="tip"></div>
<script>
const DATA = __DATA__;
const COLORS = ['var(--s1)','var(--s2)','var(--s3)'];
const NS = 'http://www.w3.org/2000/svg', tip = document.getElementById('tip');
function el(t, a, p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);p.appendChild(e);return e;}
function nice(v){const e=Math.pow(10,Math.floor(Math.log10(v||1)));for(const m of [1,2,2.5,5,10])if(m*e>=v)return m*e;}
function chart(id, key, fmt){
  const svg=document.getElementById(id), W=+svg.getAttribute('width'), H=+svg.getAttribute('height');
  const L=56,R=8,T=8,B=28, bins=DATA.bins, runs=DATA.runs;
  let max=0; runs.forEach(r=>r.bins.forEach(b=>{if(b[key]!=null)max=Math.max(max,b[key]);}));
  max=nice(max*1.05)||1;
  const y=v=>T+(H-T-B)*(1-v/max), gw=(W-L-R)/bins.length, bw=Math.min(28,(gw-12)/runs.length-2);
  for(let i=0;i<=4;i++){const v=max*i/4;el('line',{x1:L,x2:W-R,y1:y(v),y2:y(v),stroke:'var(--grid)'},svg);
    el('text',{x:L-6,y:y(v)+4,'text-anchor':'end'},svg).textContent=fmt(v);}
  bins.forEach((label,i)=>{
    const x0=L+i*gw+(gw-runs.length*(bw+2))/2;
    el('text',{x:L+i*gw+gw/2,y:H-8,'text-anchor':'middle'},svg).textContent=label;
    runs.forEach((r,j)=>{const b=r.bins[i], v=b[key]; if(v==null||v===0)return;
      const x=x0+j*(bw+2), h=y(0)-y(v), rr=Math.min(4,h/2,bw/2);
      const d=`M${x},${y(0)}V${y(v)+rr}Q${x},${y(v)} ${x+rr},${y(v)}H${x+bw-rr}Q${x+bw},${y(v)} ${x+bw},${y(v)+rr}V${y(0)}Z`;
      el('path',{d,fill:COLORS[j]},svg);
      const hit=el('rect',{x:x-1,y:T,width:bw+2,height:H-T-B,fill:'transparent'},svg);
      hit.addEventListener('mousemove',ev=>{tip.style.display='block';tip.style.left=(ev.clientX+12)+'px';
        tip.style.top=(ev.clientY+12)+'px';tip.innerHTML=`<b>${r.name}</b>, ${label} new tokens<br>`+
        `${b.n} requests<br>median ${b.median??'-'} tok/s<br>range ${b.lo??'-'} - ${b.hi??'-'} tok/s`;});
      hit.addEventListener('mouseleave',()=>tip.style.display='none');});});
}
document.getElementById('legend').innerHTML=DATA.runs.map((r,j)=>`<span><i style="background:${COLORS[j]}"></i>${r.name}</span>`).join('');
chart('speed','median',v=>Math.round(v).toLocaleString());
chart('count','n',v=>Math.round(v));
let t='<table><tr><th>new tokens</th>'+DATA.runs.map(r=>`<th>${r.name} n</th><th>median tok/s</th><th>range</th>`).join('')+'</tr>';
DATA.bins.forEach((l,i)=>{t+=`<tr><td>${l}</td>`+DATA.runs.map(r=>{const b=r.bins[i];
  return `<td>${b.n}</td><td>${b.median??''}</td><td>${b.lo!=null?b.lo+' - '+b.hi:''}</td>`;}).join('')+'</tr>';});
document.getElementById('table').innerHTML=t+'</table>';
</script></body></html>
"""


def reading_html(runs_hist):
    """A page with the median prompt tok/s per size of the read (grouped bars, one colour per run, at most three)
    and the number of requests per size, with hover details and a table."""
    data = {"bins": [b[2] for b in READ_BINS],
            "runs": [{"name": name, "bins": [dict(n=b[1], median=b[2], lo=b[3], hi=b[4]) for b in reading_bins(h)]}
                     for name, h in list(runs_hist.items())[:3]]}
    return HTML.replace("__DATA__", json.dumps(data))


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in rows]
    return "\n".join(out)


def report(runs, min_s):
    """runs: {name: (polls, history)}."""
    stats = {name: (phase_stats(segments(polls), min_s), reading_stats(hist)) for name, (polls, hist) in runs.items()}
    names = list(stats)
    parts = []
    for ph in ("thinking", "tool call", "answer"):
        rows = []
        for k, label in (("writing", "tok/s while writing (as the telemetry script)"),
                         ("tok_s", "tok/s including stalls"), ("stalled", "stalled seconds (no new token)"),
                         ("median", "segment median tok/s"),
                         ("p25", "segment 25th percentile"), ("p75", "segment 75th percentile"),
                         ("cv", "segment spread (std / mean)"), ("segments", "segments"),
                         ("counted", f"segments of at least {min_s} s"), ("tokens", "tokens"), ("seconds", "seconds")):
            rows.append([label] + [(stats[n][0].get(ph) or {}).get(k) for n in names])
        vals = [(stats[n][0].get(ph) or {}).get("writing") for n in names]
        vals = [v for v in vals if v]
        if len(vals) >= 2:
            rows.append(["runs apart (max / min - 1)"] + [f"{100 * (max(vals) / min(vals) - 1):.1f}%"]
                        + [None] * (len(names) - 1))
        parts.append(f"### {ph}\n\n" + table(["", *names], rows))
    rows = [[label] + [stats[n][1].get(k) for n in names] for k, label in
            (("requests", "requests"), ("read_requests", "requests reading at least 512 new tokens"),
             ("prompt_tok_s", "median prompt tok/s"), ("largest_prompt", "largest prompt (tokens)"),
             ("draft_accept", "drafts accepted / offered"))]
    parts.append("### reading and drafts\n\n" + table(["", *names], rows))
    rows = []
    bins = {n: reading_bins(runs[n][1]) for n in names}
    for i, (_, _, label) in enumerate(READ_BINS):
        rows.append([label] + [v for n in names for v in (bins[n][i][1], bins[n][i][2],
                                                         f"{bins[n][i][3]} - {bins[n][i][4]}" if bins[n][i][1] else None)])
    parts.append("### prompt tok/s by new tokens read (engine's prompt time)\n\n"
                 + table(["new tokens", *[f"{n} {c}" for n in names for c in ("n", "median tok/s", "range")]], rows))
    return "\n\n".join(parts) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--url", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--interval", type=float, default=0.25)
    r = sub.add_parser("report")
    r.add_argument("runs", nargs="+", metavar="NAME=PHASES.jsonl")
    r.add_argument("--markdown")
    r.add_argument("--min-s", type=float, default=2.0)
    r.add_argument("--html", help="a page with prompt tok/s by size of the read as bar charts (at most three runs)")
    a = ap.parse_args()
    if a.cmd == "sample":
        smp = Sampler(a.url, a.out, a.interval)
        done = threading.Event()
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, lambda *_: done.set())
        smp.start()
        done.wait()
        smp.stop()
        return 0
    runs = {}
    for spec in a.runs:
        name, path = spec.split("=", 1) if "=" in spec else (spec, spec)
        runs[name] = load(path)
    text = report(runs, a.min_s)
    if a.markdown:
        open(a.markdown, "w", encoding="utf-8").write(text)
    if a.html:
        open(a.html, "w", encoding="utf-8").write(reading_html({n: h for n, (_, h) in runs.items()}))
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
