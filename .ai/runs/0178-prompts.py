#!/usr/bin/env python3
"""Report 0178: prompt time by prompt length, driver pauses and the decode windows of the four replays, beside report 0177.   0178-prompts.py"""
import re,statistics as S
R=[(n,f'out/handoff-0178/replay-{n}/run-state/{n}/engine.log') for n in '32p s32 16a 16p'.split()]+[('o32b','out/handoff-0177/replay-32b/run-state/32b/engine.log'),('o16a','out/handoff-0177/replay-16a/run-state/16a/engine.log'),('o32h','out/handoff-0177/replay-32h/run-state/32h/engine.log')]
D={}
for n,p in R:
    r=[];pa=[0]
    for l in open(p,errors='replace'):
        m=re.search(r'prompt (\d+) tokens = (\d+) reused \+ (\d+) read in (\d+) ms',l)
        if m: r.append((int(m[3]),int(m[4])))
        if x:=re.search(r'paused the GPU for (\d+) ms',l): pa.append(int(x[1]))
    D[n]=r[1:]; print(n,len(r)-1,'tokens',sum(x[0] for x in r[1:]),'ms',sum(x[1] for x in r[1:]),'warm tok/s',round(r[0][0]/r[0][1]*1000),'pauses',len(pa)-1,sum(pa),max(pa))
for lo,hi in ((0,300),(300,800),(800,2000),(2000,10**7)):
    print(f'{lo}-{hi}',{n:(len(v),S.median(x[0] for x in v),S.median(x[1] for x in v)) for n in D if (v:=[x for x in D[n] if lo<=x[0]<hi])})
def timing(log):
    k,W,s=0,0,{}
    for l in log:
        if re.search(r'strata serve: prompt \d+ tokens = ',l): k+=1
        elif k and (m:=re.search(r'decode timing: (\d+) windows, avg T ([\d.]+), ([\d.]+) tokens/window, ([\d.]+) ms/window = (.*?); per layer-window: CPU experts ([\d.]+) \(([\d.]+) entries\), VRAM hits ([\d.]+), PCIe ([\d.]+)',l)):
            c=int(m[1]);W+=c
            for x,v in zip(('T','tok','ms','cpu_ms','entries','hits','pcie'),(m[2],m[3],m[4],m[6],m[7],m[8],m[9])): s[x]=s.get(x,0)+c*float(v)
    return W,{x:round(v/W,3) for x,v in s.items()} if W else {}
for n,p in R: print(n,timing(open(p,errors='replace')))
