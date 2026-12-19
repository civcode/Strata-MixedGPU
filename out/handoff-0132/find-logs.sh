#!/usr/bin/env bash
# Run from the repository root. Read only regular files; do not follow links or enter mounts.
set -eu
out=out/handoff-0132
find "$HOME" -xdev \( -type d \( -name .git -o -name node_modules -o -name __pycache__ -o -name site-packages \
  -o -name .claude -o -name .cline -o -name .copilot -o -name .codex -o -path "$HOME/.pi/agent/sessions" \
  -o -path "$HOME/models" -o -path "$HOME/workspace/Strata-data" -o -path "$PWD/out/handoff-0128" \
  -o -path "$PWD/out/handoff-0129" -o -path "$PWD/out/handoff-0130" -o -path "$PWD/out/handoff-0131" \
  -o -path "$PWD/$out" \) -prune \) -o -type f \( -iname '*.txt' -o -iname '*.log' -o -iname '*.log.*' \
  -o -iname '*.gz' -o -regex '.*\.[0-9]+' -o -iname '*.old' -o -iname '*.out' -o ! -name '*.*' \) -print0 > "$out/candidates.z"
# rg returns 1 for a batch with no matches. Inspect stderr for any unreadable logs.
xargs -0 -a "$out/candidates.z" -n1000 -P4 sh -c 'rg --no-config -z -l "conversation cache: (parked|restored)|non-finite logits \\(#879\\)" -- "$@"; [ $? -le 1 ]' _ > "$out/hits.txt" 2> "$out/search-errors.txt"
