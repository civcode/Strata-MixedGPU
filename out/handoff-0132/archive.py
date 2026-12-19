"""Snapshot verified text-log hits; then analyze the immutable named copies.
Run `python3 out/handoff-0132/archive.py collect` once after the filename scan.
No external paths in the published tables. Unknown fields stay empty.
"""
import csv
import gzip
import re
import shutil
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

OUT = Path('out/handoff-0132'); LOG = OUT/'logs'
START = re.compile(r'^\[strata\] (\d{4}-\d\d-\d\d [\d:]+) engine started: (\S+)')
P = re.compile(r'^strata serve: conversation cache: parked (\d+) tokens')
R = re.compile(r'^strata serve: conversation cache: restored (\d+) tokens \((live|checkpoint)\).*?parked=(\d+)')
E = re.compile(r'^strata (serve|batch): non-finite logits \(#879\) in (.*?) at position (\d+)')
Q = re.compile(r'^strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+)(?: of \d+)? read in (\d+) ms .*?, (\d+) generated in (\d+) ms')
DROP = re.compile(r'front Drop .*?tokens=(\d+) removed=1')
DATE = re.compile(r'^\[strata\] (20\d\d-\d\d-\d\d [\d:]+)')

def dump(path, rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def build(exe):
    # Distinguish tmp, workspace, handoff clones and numbered build directories.
    return exe.removeprefix(str(Path.home())+'/')

def collect():
    index=[]
    for p in sorted({Path(x).absolute() for x in (OUT/'hits.txt').read_text().splitlines()}):
        with (gzip.open if p.suffix=='.gz' else open)(p,'rb') as f:
            if b'\0' in f.read(2048): continue
            f.seek(0); lines=f.read().decode(errors='replace').splitlines()
        if not any(P.match(l) or R.match(l) or E.match(l) for l in lines): continue
        dates=[m[1] for l in lines if (m:=DATE.match(l))]; starts=[build(m[2]) for l in lines if (m:=START.match(l))]
        name='daily-maxperf.log' if p==Path('strata-iq3_xxs-mixed-maxperf.log').absolute() else f'log-{len(index)+1:03}.log'
        if p.suffix=='.gz': name+='.gz'
        dest=LOG/name
        if dest.exists(): raise ValueError(f'not replacing {dest}')
        shutil.copy2(p,dest)
        index.append(dict(source=name,original=str(p),first_logged=min(dates,default=''),last_logged=max(dates,default=''),mtime=datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec='seconds'),build=';'.join(dict.fromkeys(starts)) or 'not recorded'))
    dump(LOG/'index.csv',index)

def add_scoped():
    index=list(csv.DictReader((LOG/'index.csv').open()))
    assert not any(r['source'].startswith('scoped-') for r in index)
    for h in range(128,132):
        root=Path(f'out/handoff-{h:04}')
        for p in sorted([*root.glob('*/run-state/*/engine.log'),*root.glob('*/*/run-state/*/engine.log')]):
            name='scoped-'+str(h)+'-'+'-'.join(k for k in p.parent.relative_to(root).parts if k!='run-state')+'.log'
            dest=LOG/name; assert not dest.exists(); shutil.copy2(p,dest)
            lines=dest.read_text(errors='replace').splitlines(); dates=[m[1] for l in lines if (m:=DATE.match(l))]; starts=[build(m[2]) for l in lines if (m:=START.match(l))]
            index.append(dict(source=name,original=str(p.absolute()),first_logged=min(dates,default=''),last_logged=max(dates,default=''),mtime=datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec='seconds'),build=';'.join(dict.fromkeys(starts)) or 'see scoped census'))
    dump(LOG/'index.csv',index)

def analyze():
    index=list(csv.DictReader((LOG/'index.csv').open())); seen={}; rows=[]; census=[]; aliases=[]
    # Prefer the longest complete log rather than a copied prefix/tail.
    for rec in sorted(index,key=lambda v:-(LOG/v['source']).stat().st_size):
        name=rec['source']; path=LOG/name
        if name.startswith('scoped-'): continue
        with (gzip.open if name.endswith('.gz') else open)(path,'rt',errors='replace') as f: lines=['']+f.read().splitlines()
        starts=[i for i,l in enumerate(lines) if START.match(l)]; boundaries=sorted(set([1,*starts,len(lines)])); local={}
        for a,b in zip(boundaries,boundaries[1:]):
            m=START.match(lines[a]); date=m[1] if m else ''; period=date[:7] or 'undated'; exe=build(m[2]) if m else 'unknown'; run=f'{name}:{a}'; group=[]
            c=Counter(); parks=[]; last_r=None; last_any=None; last_q=0; last_evict=None; complete=bool(m); drop_idx=defaultdict(list); park_idx=defaultdict(list)
            if not any(P.match(l) or R.match(l) or E.match(l) for l in lines[a:b]): continue
            for i in range(a,b):
                if d:=DROP.search(lines[i]): drop_idx[int(d[1])].append(i)
                if p:=P.match(lines[i]): park_idx[int(p[1])].append(i)
            for i in range(a,b):
                l=lines[i]
                if 'after non-finite logits (#879)' in l: parks=[]; complete=True; last_r=None
                if d:=DROP.search(l):
                    matches=[p for p in parks if p[1]==int(d[1])]
                    if len(matches)==1: parks.remove(matches[0])
                if p:=P.match(l):
                    ev=re.search(r'evictions=(\d+)',l); ev=int(ev[1]) if ev else None
                    parks.append((i,int(p[1]),ev)); last_evict=ev; c['parks']+=1
                if Q.match(l) or re.match(r'^strata serve: prompt \d+ tokens',l): last_q=i; last_r=None
                r=R.match(l); e=E.match(l)
                if not (e or r): continue
                # Same text alone is insufficient (workload replays fail at the same position).
                # Match both neighbors, including measured engine timings. Never fold repetitions within one source.
                sig=tuple(lines[max(a,i-1):min(b,i+2)]); dup=seen.get(sig); local[sig]=(name,i)
                if dup: aliases.append(dict(source=name,line=i,canonical=dup[0],canonical_line=dup[1]))
                if r:
                    n,k,occ=int(r[1]),r[2],int(r[3]); c['raw_'+k]+=1
                    row=dict(run=run,source_log=name,build=exe,start_period=period,restore_line=i,kind=k,tokens=n,parked=occ,partial_kv_logged='no',front_unpark_diagnostic='none logged'); group.append(row); last_r=last_any=row
                    if not dup: c[k]+=1; rows.append(row)
                    candidates=[]
                    for p in parks:
                        j,pn,ev=p
                        if j>last_q or (pn!=n if k=='live' else pn<n): continue
                        # A later Drop of this length before another park of the same length rules it out if unique.
                        ds=drop_idx[pn]; ps=park_idx[pn]; di=bisect_left(ds,i); pj=bisect_left(ps,i)
                        if di<len(ds) and (pj==len(ps) or ds[di]<ps[pj]) and sum(z[1]==pn for z in parks)==1: continue
                        candidates.append(p)
                    if complete and len(candidates)==1:
                        p=candidates[0]; parks.remove(p); j,pn,ev=p; seg=lines[j+1:i]; qs=[q for s in seg if (q:=Q.match(s))];
                        row.update(park_line=j,park_tokens=pn,other_pi_count=1 if len(qs)==1 else None,between_requests=len(qs),other_parks=sum(bool(P.match(s)) for s in seg),other_restores=sum(bool(R.match(s)) for s in seg),read_tokens_each=';'.join(q[3] for q in qs),max_request_pause_ms=max((int(v[1]) for s in seg if (v:=re.search(r'paused the GPU for (\d+) ms',s))),default='not logged'),matching_length_drop=any(int(v[1]) in (pn,n) for s in seg if (v:=DROP.search(s))),evictions=last_evict-ev if ev is not None and last_evict is not None else None,engine_work_s=round(sum(int(q[4])+int(q[6]) for q in qs)/1000,3)); kv=re.search(r'reused_kv_bytes=(\d+)',lines[j]); row['park_reused_kv_bytes']=kv and kv[1]
                    # No identity on an ambiguous checkpoint. Keep the candidate superset, not a guessed association.
                    continue
                c['raw_events']+=1
                if dup: continue
                c['events']+=1
                if last_r is not None and e[1]=='serve' and not last_r.get('event_line'): row=last_r
                else:
                    row=dict(run=run,source_log=name,build=exe,start_period=period,kind='no same-request restore'); rows.append(row)
                qnext=next((m for s in lines[i+1:min(b,i+8)] if (m:=Q.match(s))),None)
                row['prompt_end_minus_position']=int(qnext[1])-int(e[3]) if qnext and e[2]=='a prompt window' else None
                row.update(event_line=i,event_position=int(e[3]),window=e[2],distance=int(e[3])-row['tokens'] if row.get('tokens') else None,prior_restore_line=last_any and last_any['restore_line'],prior_restore_tokens=last_any and last_any['tokens'],prior_restore_kind=last_any and last_any['kind'])
            # Include only explicit retained-K/V and front diagnostic lines, in the restoring request.
            for row in group:
                i=row['restore_line']; j=i-1
                while j>=a and not (Q.match(lines[j]) or R.match(lines[j])): j-=1
                k2=i+1
                while k2<b and not (Q.match(lines[k2]) or R.match(lines[k2])): k2+=1
                span=lines[j+1:k2]; row['partial_kv_logged']='yes' if any('retained K/V reused' in s for s in span) else 'no'; row['front_unpark_diagnostic']=';'.join(s for s in span if re.search(r'front.*(?:unpark|missing part)|ERR restoring parked',s,re.I)) or 'none logged'
            census.append(dict(source_log=name,start_line=a,start=date,period=period,build=exe,**{k:c[k] for k in ('parks','raw_live','raw_checkpoint','raw_events','live','checkpoint','events')}))
        seen.update(local)
    dump(OUT/'external-runs.csv',census); dump(OUT/'duplicate-lines.csv',aliases)
    return rows

if __name__=='__main__':
    if sys.argv[1:] == ['collect']: collect()
    elif sys.argv[1:] == ['add-scoped']: add_scoped()
    else: raise SystemExit('use collect, add-scoped or run analyze.py')
