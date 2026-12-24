#!/usr/bin/env python3
"""Report 0182: remove the builds in the working directory that nothing uses any more (the Human User, 2026-12-24).

    0182-clean-builds.py list RUN_CONFIG [--root DIR]        what would go and what stays; deletes nothing; writes out/handoff-0182/plan.json
    0182-clean-builds.py delete RUN_CONFIG [--root DIR]      deletes what plan.json lists and what still qualifies

A build is a folder with a CMakeCache.txt, a top-level folder build*, or a folder engine* with an engine in it (setup's copy).
Kept: every folder that RUN_CONFIG or the configs of reports 0178 to 0181 name, the folders their programs load libraries from, and report 0176's clone.
Never deleted: a folder with files that git tracks, sources, run data (*.jsonl, summary.md) or a running program in it; links; anything
that is not a build.  Every deleted build's CMakeCache.txt and BUILD.json go to out/handoff-0182/caches/."""
import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument('mode', choices=('list', 'delete'))
ap.add_argument('config', type=Path)
ap.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
a = ap.parse_args()
R = a.root.resolve()
O = R / 'out/handoff-0182'
SKIP = {'.git', '.venv', '.venv-build', 'node_modules', 'third_party', '__pycache__', '.ccache'}
ENGINE = re.compile(r'^(strata|strata-vision.*|sd-cli)$')

def rel(p):
    return str(Path(p).relative_to(R))

def elf(p):
    try:
        with open(p, 'rb') as f:
            return f.read(4) == b'\x7fELF'
    except OSError:
        return False

def builds():
    """The topmost build folders; a source folder that was built in place is looked into, never a candidate."""
    out = []
    for d, dirs, files in os.walk(R):
        p = Path(d)
        dirs[:] = sorted(x for x in dirs if x not in SKIP and not (p / x).is_symlink())
        if p == R or 'CMakeLists.txt' in files or '.git' in files or (p / '.git').exists():
            continue
        if 'CMakeCache.txt' in files or (p.parent == R and p.name.startswith('build')) or \
                (p.name.startswith('engine') and any(ENGINE.match(f) and elf(p / f) for f in files)):
            out.append(p)
            dirs[:] = []
    return out

def paths_in(x):
    """Every absolute path below the root in a config, wherever it stands."""
    if isinstance(x, dict):
        return [p for v in x.values() for p in paths_in(v)]
    if isinstance(x, list):
        return [p for v in x for p in paths_in(v)]
    if not isinstance(x, str) or not x.startswith('/'):
        return []
    return [q for q in {Path(os.path.normpath(x)), Path(x).resolve()} if q != R and R in q.parents]

def kept():
    """{path below the root: why}"""
    keep = {R / 'out/handoff-0176/clone': 'engines of the current runs'}
    cfgs = [(a.config, "the Human User's config")]
    for n in ('0178', '0179', '0180', '0181'):
        cfgs += [(c, f'config of report {n}') for c in sorted((R / f'out/handoff-{n}/configs').glob('*.json'))]
    # the night's 4070-alone and whole-R9700 configs come from these; their engines are replaced, their picture readers are not
    cfgs += [(R / f'out/handoff-{x}.json', 'picture reader of a planned run') for x in ('0174/configs/b-late-nv', '0171/configs/r1')]
    for c, why in cfgs:
        if not c.is_file():
            continue
        x = json.loads(c.read_text())
        for p in paths_in(x.get('vision') if why.startswith('picture') else x):
            if p.exists():
                keep.setdefault(p, why)
    for p in list(keep):                                  # what the kept programs load
        if p.is_file() and elf(p):
            env = {**os.environ, 'LC_ALL': 'C'}
            for m in re.finditer(r'=> (/\S+)', subprocess.run(['ldd', str(p)], capture_output=True, text=True, env=env).stdout):
                q = Path(m[1]).resolve()
                if R in q.parents:
                    keep.setdefault(q, f'library of {rel(p)}')
    return keep

def not_found(keep):
    """{(program, library it does not find)}; ROCm's may be missing here and come from the config's lib_dirs, so only new ones count"""
    return {(rel(p), l.split()[0]) for p in keep if p.is_file() and elf(p)
            for l in subprocess.run(['ldd', str(p)], capture_output=True, text=True, env={**os.environ, 'LC_ALL': 'C'}).stdout.splitlines() if 'not found' in l}

def running():
    out = set()
    for d in Path('/proc').iterdir():
        if d.name.isdigit():
            try:
                out.add(Path(os.readlink(d / 'exe')))
            except OSError:
                pass
    return out

def refuse(b, run):
    if any(b in p.parents for p in run):
        return 'a program in it is running'
    if subprocess.run(['git', '-C', str(b), 'ls-files', '--error-unmatch', '.'], capture_output=True).returncode == 0:
        return 'files tracked by git'
    for d, dirs, files in os.walk(b):
        if (Path(d) / '.git').exists():
            continue                                      # sources that cmake fetched
        for f in files:
            if f.endswith('.jsonl') or f == 'summary.md':
                return f'run data: {rel(Path(d) / f)}'
    return None

def size(p):
    n = 0
    for d, _, files in os.walk(p):
        for f in files:
            try:
                n += os.lstat(os.path.join(d, f)).st_blocks * 512
            except OSError:
                pass
    return n

if not a.config.is_file():
    raise SystemExit('RUN_CONFIG is missing')
if not [p for p in paths_in(json.loads(a.config.read_text()).get('exe')) if p.is_file()]:
    raise SystemExit("the config's engine is not below the root or does not exist: wrong config or root, nothing done")
keep, run = kept(), running()
go, stay = [], []
for b in builds():
    why = next((w for p, w in keep.items() if p == b or b in p.parents or p in b.parents), None) or refuse(b, run)
    (stay if why else go).append((b, size(b), why))
gb = lambda n: f'{n / 1e9:.1f} GB'
O.mkdir(parents=True, exist_ok=True)
plan = O / 'plan.json'
if a.mode == 'list':
    plan.write_text(json.dumps([rel(b) for b, _, _ in go], indent=1) + '\n')
    print(f'STAY ({gb(sum(n for _, n, _ in stay))})')
    for b, n, why in sorted(stay): print(f'  {gb(n):>9}  {rel(b)}   ({why})')
    print(f'\nGO ({len(go)} folders, {gb(sum(n for _, n, _ in go))})')
    for b, n, _ in sorted(go, key=lambda x: -x[1]): print(f'  {gb(n):>9}  {rel(b)}')
    names = [(b, str(b) + '/') for b, _, _ in go]
    print('\nRun files in the working directory that name a folder on the GO list (they would no longer start):')
    for f in sorted(x for x in R.iterdir() if x.is_file() and x.suffix in ('.json', '.sh') and x.stat().st_size < 1e6):
        t = f.read_text(errors='replace')
        hit = [rel(b) for b, s in names if s in t]
        if hit: print(f'  {f.name}: {", ".join(hit)}')
    raise SystemExit(0)
if not plan.is_file():
    raise SystemExit('no plan.json: run `list` first')
existed = {p for p in keep if p.exists()}
planned, gone, freed, before = set(json.loads(plan.read_text())), [], 0, not_found(keep)
for b, n, _ in go:
    if rel(b) not in planned:
        print(f'not on the list, left: {rel(b)}')
        continue
    dst = O / 'caches' / rel(b).replace('/', '__')
    for f in ('CMakeCache.txt', 'BUILD.json'):
        if (b / f).is_file():
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copy2(b / f, dst / f)
    shutil.rmtree(b)
    gone.append(rel(b)); freed += n
    print(f'deleted {rel(b)}')
for x in sorted(planned - set(gone)): print(f'on the list, not deleted: {x}')
missing = [rel(p) for p in keep if not p.exists() and p in existed] + [f'{l} of {p}' for p, l in sorted(not_found(keep) - before)]
print(f'\n{len(gone)} folders deleted, {gb(freed)} freed. ' + ('MISSING NOW: ' + ', '.join(missing) if missing else 'Everything kept is still there and finds its libraries.'))
sys.exit(1 if missing else 0)
