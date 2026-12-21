#!/usr/bin/env python3
"""With the mixed split off, the engine sources must be vanilla's, line for line.

Resolves every `#if defined(STRATA_MIXED_SPLIT)` block as false in each file this branch changes outside `mixed_split/`
and compares the result with the same file at the vanilla reference (default: the commit 'Carried divergence: HIP pinned snapshot readback ...', vanilla
0.2.15 plus the one carried divergence of .ai/HARDENING.md, with this branch's upstream backports applied on top: every
later commit made with `git cherry-pick -x`, whose message says "cherry picked from commit"; pass c775728 for plain
vanilla 0.2.15, with nothing applied).  Only the
form `#if defined(STRATA_MIXED_SPLIT)` with an optional `#else` is handled; anything else is refused.  Needs no GPU
and no build.

  python3 mixed_split/tools/check_off_is_vanilla.py [REF]
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MACRO = 'STRATA_MIXED_SPLIT'


def resolve_off(macro, path):
    """FILE as it reads with `#if defined(MACRO)` false (lines kept, in order)."""
    ours = re.compile(r'^\s*#\s*if\s+defined\(\s*' + re.escape(macro) + r'\s*\)\s*(//.*)?$')
    any_if = re.compile(r'^\s*#\s*if(n?def)?\b')
    els = re.compile(r'^\s*#\s*else\b')
    elif_ = re.compile(r'^\s*#\s*elif\b')
    endif = re.compile(r'^\s*#\s*endif\b')
    stack = []  # entries: 'ours-if' (dropping), 'ours-else' (keeping), 'other'
    out = []
    nums = []
    for n, line in enumerate(open(path), 1):
        if macro in line and line.lstrip().startswith('#') and not ours.match(line) and not endif.match(line) \
                and not els.match(line) and 'define' not in line.split(macro)[0][-8:]:
            raise SystemExit(f'{path}:{n}: unhandled form: {line.strip()}')
        dropping = any(s == 'ours-if' for s in stack)
        if ours.match(line):
            stack.append('ours-if')
            continue
        if any_if.match(line):
            stack.append('other')
            if not dropping:
                (out.append(line), nums.append(n))
            continue
        if elif_.match(line):
            if stack and stack[-1].startswith('ours'):
                raise SystemExit(f'{path}:{n}: #elif in a {macro} block')
            if not dropping:
                (out.append(line), nums.append(n))
            continue
        if els.match(line):
            if stack and stack[-1] == 'ours-if':
                stack[-1] = 'ours-else'
                continue
            if not dropping:
                (out.append(line), nums.append(n))
            continue
        if endif.match(line):
            top = stack.pop()
            if top == 'other' and not dropping:
                (out.append(line), nums.append(n))
            continue
        if not dropping:
            (out.append(line), nums.append(n))
    if stack:
        raise SystemExit(f'{path}: unbalanced conditionals')
    return ''.join(out)


CARRIED = '^Carried divergence: HIP pinned snapshot readback'


def default_ref():
    """Vanilla 0.2.15 plus the carried patch: the commit with that subject (found in any full clone, no tag needed)."""
    out = subprocess.run(['git', '-C', str(REPO), 'log', '-1', '--format=%H', '--grep', CARRIED, 'HEAD'],
                         text=True, capture_output=True).stdout.strip()
    if not out:
        raise SystemExit('the carried-patch commit is not in this history (a shallow clone?): '
                         'pass a reference, for example c775728 for plain vanilla 0.2.15')
    return out


def backports(ref):
    """This branch's upstream backports since REF, oldest first (.ai/DIVERGENCE.md: cherry-picked with -x)."""
    out = subprocess.run(['git', '-C', str(REPO), 'log', '--reverse', '--format=%H', '--grep',
                          'cherry picked from commit', f'{ref}..HEAD'], text=True, capture_output=True, check=True)
    # only picks that change an engine source (src/, include/: what is compared); a pick between this fork's own
    # branches of repository files (AGENTS.md removed, 26862cfa6) is no backport and may not apply to vanilla
    return [h for h in out.stdout.split()
            if subprocess.run(['git', '-C', str(REPO), 'show', '--name-only', '--format=', h, '--', 'src', 'include'],
                              text=True, capture_output=True, check=True).stdout.strip()]


def reference_tree(ref, picks):
    """A temporary worktree at REF with PICKS applied (no commit is made), or None if there are none."""
    if not picks:
        return None
    tmp = Path(tempfile.mkdtemp(prefix='vanilla-ref-'))
    tree = tmp / 'tree'
    subprocess.run(['git', '-C', str(REPO), 'worktree', 'add', '--detach', '--quiet', str(tree), ref], check=True)
    for h in picks:
        r = subprocess.run(['git', '-C', str(tree), 'cherry-pick', '--no-commit', h], text=True, capture_output=True)
        if r.returncode != 0:
            drop_tree(tree)
            raise SystemExit(f'the backport {h[:9]} does not apply to the reference {ref[:9]}: {r.stderr.strip()}')
    return tree


def drop_tree(tree):
    if tree is not None:
        subprocess.run(['git', '-C', str(REPO), 'worktree', 'remove', '--force', str(tree)], capture_output=True)
        shutil.rmtree(tree.parent, ignore_errors=True)


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else default_ref()
    picks = backports(ref) if len(sys.argv) == 1 else []
    tree = reference_tree(ref, picks)
    try:
        return compare(ref, tree, picks)
    finally:
        drop_tree(tree)


def compare(ref, tree, picks):
    if picks:
        print(f'reference: {ref[:9]} with {len(picks)} backport(s): ' + ', '.join(h[:9] for h in picks))
    names = subprocess.run(['git', '-C', str(REPO), 'diff', '--name-only', ref, '--', 'src', 'include'],
                           text=True, capture_output=True, check=True).stdout.split()
    bad = 0
    for name in names:
        path = REPO / name
        if not path.is_file():
            print(f'removed from vanilla: {name}')
            bad += 1
            continue
        if tree is not None:
            f = tree / name
            vanilla = subprocess.CompletedProcess([], 0 if f.is_file() else 1, f.read_text() if f.is_file() else '', '')
        else:
            vanilla = subprocess.run(['git', '-C', str(REPO), 'show', f'{ref}:{name}'], text=True, capture_output=True)
        if vanilla.returncode != 0:
            print(f'not in vanilla (a new file outside mixed_split/): {name}')
            bad += 1
            continue
        same = resolve_off(MACRO, path) == vanilla.stdout
        print(f'{"same" if same else "DIFFERS"}: {name}')
        bad += not same
    print(f'{len(names) - bad} of {len(names)} changed files are vanilla with {MACRO} off')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
