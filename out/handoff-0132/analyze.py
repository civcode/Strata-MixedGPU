"""Run from the repository root with python3 out/handoff-0132/analyze.py."""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path('out/handoff-0132')
P = re.compile(r'conversation cache: parked (\d+) tokens')
R = re.compile(r'conversation cache: restored (\d+) tokens \((\w+)\).*?parked=(\d+)')
Q = re.compile(r'strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+)(?: of \d+)? read in (\d+) ms .*?, (\d+) generated in (\d+) ms')
E = re.compile(r'strata serve: non-finite logits \(#879\).*?position (\d+)')

def jsonlines(path):
    with path.open() as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

def analyze(path, run, build):
    lines = [''] + path.read_text(errors='replace').splitlines()
    count = sum('strata serve: non-finite logits (#879)' in l for l in lines)
    if not any(R.search(l) for l in lines):
        assert not count
        return []
    results = path.parents[2] / 'results' / path.parent.name
    owners = defaultdict(set)
    for pi in results.glob('pi-*.jsonl'):
        for record in jsonlines(pi):
            m = record.get('message', {})
            if record.get('type') == 'message_end' and m.get('role') == 'assistant':
                u = m['usage']; owners[(u['input'] + u['cacheRead'], u['output'])].add(pi.stem)
    times = defaultdict(dict)
    for x in jsonlines(results / 'phases.jsonl'):
        if x.get('prompt_tokens') and x.get('elapsed_s') is not None and x['state'] != 'idle':
            times[x['prompt_tokens']].setdefault(x['last_done'], x['t'] - x['elapsed_s'])
    probe = []
    prev = {}
    for x in jsonlines(results.parents[1] / ('probe-' + results.name + '.jsonl')):
        now = {pid:v['evicted_ms'] for pid,v in x.get('kfd', {}).items() if v['exe']=='strata'}
        for pid in now.keys() & prev.keys():
            probe.append((pt, x['t'], now[pid]-prev[pid]))
        pt, prev = x['t'], now
    qs = {i:tuple(map(int,m.groups())) for i,l in enumerate(lines) if (m:=Q.search(l))}
    def owner(q):
        n,_,_,_,g,_ = qs[q]; s = owners[n,g] or set.union(set(), *(v for (k,_),v in owners.items() if k==n))
        return next(iter(s)) if len(s)==1 else None
    def start(q):
        t = times[qs[q][0]]
        return next(iter(t.values())) if len(t)==1 else None
    rows=[]; parked=[]; prevq=None; end=0
    for i,l in enumerate(lines):
        if i in qs: prevq=i; continue
        if 'after non-finite logits (#879)' in l: parked.clear()
        if m:=P.search(l): parked.append((i,int(m[1]),owner(prevq)))
        if not (m:=R.search(l)): continue
        n,k,c=int(m[1]),m[2],int(m[3]); q=next(j for j in qs if j>i); who=owner(q)
        candidates=[p for p in parked if (k!='live' or p[1]==n) and (who is None or p[2] in (None,who))]
        if k=='checkpoint': candidates=[p for p in candidates if who and p[2]==who and p[1]>=n]
        # A restore consumes the parked image. Only accept one compatible source.
        pos=next(((j,int(e[1])) for j in range(i+1,q) if (e:=E.search(lines[j]))),None)
        row=dict(run=run,build=build,restore_line=i,kind=k,tokens=n,parked=c,pi=who,park_line=None,park_tokens=None,age_approx_s=None,between_requests=None,other_pi_count=None,other_parks=None,other_restores=None,read_tokens_each=None,max_request_pause_ms=None,max_probe_step_ms=None,matching_length_drop=None,evictions=None,partial_kv_logged='no',front_unpark_diagnostic='none logged',event_line=pos and pos[0],event_position=pos and pos[1],distance=pos and pos[1]-n)
        if len(candidates)==1:
            p=candidates[0]; parked.remove(p); a,pn,_=p
            between=[j for j in qs if a<j<i]; seg='\n'.join(lines[a+1:i]); ids={owner(j) for j in between}
            t0=start(between[0]) if between else None; t1=start(q)
            row.update(park_line=a,park_tokens=pn,age_approx_s=round(t1-t0,1) if t0 and t1 else None,between_requests=len(between),other_pi_count=len(ids-{who}) if None not in ids and who else None,other_parks=len(P.findall(seg)),other_restores=len(R.findall(seg)),read_tokens_each=';'.join(str(qs[j][2]) for j in between),max_request_pause_ms=max(map(int,re.findall(r'paused the GPU for (\d+) ms',seg)),default='not logged'),max_probe_step_ms=max((d for s,t,d in probe if t0 and t1 and t0<=s<t<=t1),default=None),matching_length_drop=any(int(v) in (pn,n) for v in re.findall(r'front Drop .*?tokens=(\d+)',seg)),evictions=max(map(int,re.findall(r'evictions=(\d+)',seg)),default=0))
        row['park_reused_kv_bytes'] = (int(re.search(r'reused_kv_bytes=(\d+)', lines[row['park_line']])[1])
                                       if row['park_line'] else None)
        assert not any('retained K/V reused' in l or 'unpark' in l.lower() for l in lines[end:q+1]); end=q
        rows.append(row)
    assert sum(r['event_line'] is not None for r in rows)==count
    return rows

rows=[]; scoped_counts=[]
for h in range(128,132):
    root=Path(f'out/handoff-{h:04}')
    for path in sorted([*root.glob('*/run-state/*/engine.log'),*root.glob('*/*/run-state/*/engine.log')]):
        run=str(path.parent.relative_to(root)).replace('run-state/',''); build='0127' if h<130 else ('0131-new' if run.startswith('runs/new-') else '0130-old')
        group=analyze(path,f'{h:04}/{run}',build); rows.extend(group)
        kinds=Counter(r['kind'] for r in group); events=sum(bool(r['event_line']) for r in group)
        scoped_counts.append(dict(source_log='scoped-'+str(h)+'-'+run.replace('/','-')+'.log',start_line=1,period='2026-12',build=build,live=kinds['live'],checkpoint=kinds['checkpoint'],events=events))
        print(h,run,build,dict(kinds),events)
for r in rows:
    ident, *parts=r['run'].split('/')
    r['source_log']='scoped-'+str(int(ident))+'-'+'-'.join(parts)+'.log'; r['start_period']='2026-12'
    if r['event_line']:
        lines=(OUT/'logs'/r['source_log']).read_text().splitlines(); q=Q.search(lines[r['event_line']]); r['prompt_end_minus_position']=int(q[1])-r['event_position']; r['window']='a prompt window'
from archive import analyze as external_rows
rows.extend(external_rows())
for r in rows:
    r['build_cohort']=('November' if r['start_period']=='2026-11' or '/build-0093-hip/' in r['build'] else 'December')
with (OUT/'restores.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=dict.fromkeys(k for r in rows for k in r)); w.writeheader(); w.writerows(rows)
    with (OUT/'events.csv').open('w',newline='') as ef:
        ew=csv.DictWriter(ef,fieldnames=w.fieldnames,lineterminator='\n'); ew.writeheader(); ew.writerows(r for r in rows if r.get('event_line'))
with (OUT/'run-census.csv').open('w',newline='') as f, (OUT/'external-runs.csv').open() as ext:
    w=csv.DictWriter(f,fieldnames=['source_log','start_line','period','build_cohort','build','live','checkpoint','events'],extrasaction='ignore',lineterminator='\n'); w.writeheader()
    for r in [*scoped_counts,*csv.DictReader(ext)]:
        r['build_cohort']=('November' if r['period']=='2026-11' or '/build-0093-hip/' in r['build'] else 'December' if r['period']=='2026-12' else 'unknown')
        w.writerow(r)
