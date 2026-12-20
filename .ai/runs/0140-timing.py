#!/usr/bin/env python3
"""Summarize fixed quick-suite request lines and host-clock pipeline trace intervals."""
import re
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'out/handoff-0140'
num = r'([0-9]+(?:\.[0-9]+)?)'
dec = re.compile(r'strata decode timing: (\d+) windows, avg T ' + num + r', ' + num + r' tokens/window, ' + num + r' ms/window = (.*)')
serial = re.compile(r'adapt wait ' + num + r' \+ verify ' + num + r'.*?\+ commit/emit ' + num + r' \+ draft ' + num + r' \+ adapt join ' + num + r' \+ other ' + num)
pipe = re.compile(r'strata pipeline: (\d+) windows in .*?: (\d+) speculative, (\d+) on the path, (\d+) rolled back, (\d+) below the gate')
mixed = re.compile(r'per window since the last report: (\d+) windows; link run ' + num + r' ms, link commit ' + num + r' ms \((\d+)\), first local stage.s wait for the front stage.s ready word ' + num + r' ms \((\d+)\); (.*)')
stages = re.compile(r'stage (\d+) GPU ' + num + r' ms \((\d+)\)')
front = re.compile(r'front stage timing .*per window since the last request(?: \(at the link.s end\))?: (\d+) windows; GPU ' + num + r' ms \((\d+)\)')
pl_front = re.compile(r'front stage timing .*pipelined windows since the last request: (\d+); GPU ' + num + r' ms for the (\d+) kept, ' + num + r' ms for the (\d+) a wrong guess undid')
pl_wait = re.compile(r'pipelined windows since the last report: first local stage.s wait for the front stage.s ready word ' + num + r' ms per window \((\d+)\)')
pl_run = re.compile(r'PlRun (\d+) x ' + num + r' ms')

def weighted(pairs):
    n = sum(c for c, v in pairs)
    return (round(sum(c*v for c,v in pairs)/n, 3), n) if n else (None, 0)

def trace_blocks(path):
    blocks=[]
    for line in path.read_text().splitlines():
        if line.startswith('# request'):
            blocks.append([])
        elif line.strip():
            t, event, seq, x, y = line.split()
            blocks[-1].append((float(t),event,int(seq),int(x),int(y)))
    return blocks

def trace_stats(events):
    """L0/F0 = entire host stage 0 (including remote front); L1/F1 = host stage 1.
    Count the host-clock intersection for each completed speculative stage-0 interval.
    These timestamps are scheduling/observation times, not GPU-event overlap.
    """
    stage0={}; stage1={}; specs=[]; lasts=[]; wrong=undo=0
    for t,e,seq,x,y in events:
        if e=='L0' and y>=10: stage0[seq]=t
        elif e=='F0' and y==1 and seq in stage0: specs.append((stage0.pop(seq),t))
        elif e=='L1': stage1[seq]=t
        elif e=='F1' and seq in stage1: lasts.append((stage1.pop(seq),t))
        elif e=='V' and y==-1: wrong+=1
        elif e=='U': undo+=1
    overlaps=[sum(max(0,min(b,d)-max(a,c)) for c,d in lasts) for a,b in specs]
    return len(specs), sum(overlaps), sum(v>0 for v in overlaps), wrong, undo, len(lasts), sum(b-a for a,b in lasts)

for name in ['ser-m2','pl-m2','ser-w4-m2','pl-w4-m2']:
    records=[]; pending=None
    for line in (root/'quick'/name/'run-state'/name/'engine.log').read_text().splitlines():
        p=pipe.search(line)
        if p: pending=tuple(map(int,p.groups()))
        d=dec.search(line)
        if d:
            n,t,tok,total,rest=d.groups(); r={'n':int(n),'tok':float(tok),'total':float(total),'pipe':pending}; pending=None
            s=serial.search(rest)
            if s:
                wait,verify,commit,draft,join,other=map(float,s.groups()); r.update(verify=verify,commit=commit,draft=draft,rest=wait+join+other)
            records.append(r)
        if not records: continue
        m=mixed.search(line)
        if m:
            n,link,lc,lcn,wait,wn,tail=m.groups(); records[-1]['mixed']=(int(n),float(link),float(wait),int(wn),[(int(i),float(v),int(c)) for i,v,c in stages.findall(tail)])
        f=front.search(line)
        if f: records[-1]['front']=(int(f.group(3)),float(f.group(2)))
        pf=pl_front.search(line)
        if pf:
            _,keep,kn,drop,dn=pf.groups(); records[-1]['plfront']=(int(kn),float(keep),int(dn),float(drop))
        pw=pl_wait.search(line)
        if pw: records[-1]['plwait']=(int(pw.group(2)),float(pw.group(1)))
        pr=pl_run.search(line)
        if pr: records[-1]['plrun']=(int(pr.group(1)),float(pr.group(2)))
    assert len(records)==16,(name,len(records))
    if name.startswith('pl'):
        blocks=iter(trace_blocks(root/'traces'/f'{name}.trace'))
        for r in records:
            if r['pipe']: r['trace']=trace_stats(next(blocks))
        assert next(blocks,None) is None
    for part,sub in [('chat',records[4:7]),('agent',records[9:15])]:
        n=sum(r['n'] for r in sub)
        avg=lambda k:weighted([(r['n'],r[k]) for r in sub if k in r])[0]
        print(name,part,'decode',n,'tok/w',avg('tok'),'total',avg('total'),'verify',avg('verify'),'draft',avg('draft'),'commit',avg('commit'),'rest',avg('rest'))
        if name.startswith('ser'):
            samples=[r['mixed'] for r in sub if 'mixed' in r]
            print(' split front',weighted([r['front'] for r in sub if 'front' in r]),'link',weighted([(x[0],x[1]) for x in samples]),
                  'ready',weighted([(x[3],x[2]) for x in samples]),'HIP',weighted([(c,v) for x in samples for i,v,c in x[4] if i==0]))
        else:
            assert all(r['pipe'] for r in sub), (name,part,'serial fallback')
            f=[r['plfront'] for r in sub if 'plfront' in r]
            totals=[sum(r['pipe'][i] for r in sub) for i in range(5)]
            tr=[r['trace'] for r in sub]; tc=sum(x[0] for x in tr); overlap=sum(x[1] for x in tr)
            print(' pipeline windows/spec/on/undo/gated',totals,'front',weighted([(kn,v) for kn,v,dn,w in f]+[(dn,w) for kn,v,dn,w in f]),
                  'ready',weighted([r['plwait'] for r in sub if 'plwait' in r]),'PlRun',weighted([r['plrun'] for r in sub if 'plrun' in r]),
                  'trace complete spec',tc,'overlap avg',round(overlap/tc,3) if tc else None,'nonzero',sum(x[2] for x in tr),
                  'trace wrong/undo',sum(x[3] for x in tr),sum(x[4] for x in tr),
                  'stage1 host duration', weighted([(x[5], x[6]/x[5]) for x in tr if x[5]]))
