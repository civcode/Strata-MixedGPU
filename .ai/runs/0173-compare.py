#!/usr/bin/env python3
"""Report 0173: compare the checksums of STRATA_MIXED_ROWS_CHECK between runs that read the same lists.

    0173-compare.py NAME=ENGINE_LOG[,FRONT_LOG] ...       (the first run is the one the others are compared with)

A chunk is known by its position, length and tokens; a checkpoint part by its length and tokens.  Chunks under 1,024 tokens are shown apart: they
follow a written answer, whose windows need not be cut the same way in two runs.  Exit 0: nothing differs; 1: a chunk of 1,024 tokens or more or
a part differs, or rows changed while they were read; 2: nothing to compare."""
import re, sys
ROW = re.compile(r'mixed split: rows (\d+) \+(\d+) tokens=(\w+) rows=(\w+) buf=(\d) read-ahead=(\d) next=(\d)')
PART = re.compile(r'mixed split: part (saved|restored) (\d+) tokens=(\w+) gdn=(\w+) ple=(\w+) tails=(\w+) dead=(\w+) block_pos=(\w+)')
FIELDS = ('gdn', 'ple', 'tails', 'dead', 'block_pos')

def read(spec):
    name, _, files = spec.partition('=')
    t = '\n'.join(open(f, errors='replace').read() for f in files.split(','))
    rows, parts, ahead = {}, {}, 0
    for p, n, tok, h, _, was, _ in ROW.findall(t):
        rows.setdefault((int(p), int(n), tok), set()).add(h)
        ahead += was == '1'
    for what, n, tok, *h in PART.findall(t):
        parts.setdefault((int(n), tok), []).append((what, tuple(h)))
    return name, rows, parts, ahead, re.findall(r'ROWS CHANGED.*', t)

def main():
    runs = [read(x) for x in sys.argv[1:]]
    bad = seen = 0
    for name, rows, parts, ahead, changed in runs:
        own = [k for k, v in rows.items() if len(v) > 1]
        odd = [k for k, v in parts.items() if len({h for _, h in v}) > 1]
        print(f'{name}: {len(rows)} chunks ({ahead} read ahead), {len(parts)} parts; rows changed while read: {len(changed)}; '
              f'the same chunk twice with other bits: {len(own)}; a part restored or saved again with other bits: {len(odd)}')
        for x in changed + [f'  chunk {k[0]} +{k[1]}' for k in own] + [f'  part {k[0]}' for k in odd]:
            print('   ', x)
        bad += len(changed) + sum(k[1] >= 1024 for k in own) + len(odd)
    n0, r0, p0, *_ = runs[0]
    for name, rows, parts, *_ in runs[1:]:
        both = sorted(set(rows) & set(r0))
        big, small = [k for k in both if k[1] >= 1024], [k for k in both if k[1] < 1024]
        dr, ds = [k for k in big if rows[k] != r0[k]], [k for k in small if rows[k] != r0[k]]
        pb = sorted(set(parts) & set(p0))
        dp = [(k[0], [f for i, f in enumerate(FIELDS) if parts[k][0][1][i] != p0[k][0][1][i]]) for k in pb if parts[k][0][1] != p0[k][0][1]]
        seen += len(big)
        bad += len(dr) + len(dp)
        print(f'{name} against {n0}: chunks {len(big) - len(dr)} of {len(big)} equal, parts {len(pb) - len(dp)} of {len(pb)} equal, short chunks {len(small) - len(ds)} of {len(small)} equal')
        for k in dr[:5]:
            print(f'    FIRST DIFFERENT CHUNKS: {k[0]} +{k[1]}')
        for x in dp:
            print(f'    DIFFERENT PART: {x[0]} tokens, {", ".join(x[1])}')
    return 1 if bad else 0 if seen else 2

if __name__ == '__main__':
    sys.exit(main())
