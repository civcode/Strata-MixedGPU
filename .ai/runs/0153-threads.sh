#!/bin/sh
# Report 0153: per-thread CPU of a running mixed start (pidstat -t -u -w, 1 s), and each thread's name and CPU list.
#   0153-threads.sh OUT_DIR   (waits for both engines and the server, samples until the host engine exits)
O=$1
H=; F=
while [ -z "$H" ] || [ -z "$F" ]; do
  sleep 0.5
  H=$(pgrep -f '^[^ ]*handoff-0152/hip/strata --serve' | head -1); F=$(pgrep -f '^[^ ]*handoff-0152/cuda/strata' | head -1)
done
until grep -q 'CUDA1: [0-9]* MiB of VRAM free with everything loaded' "$O"/run-state/*/engine.log 2>/dev/null; do sleep 0.5; done
sleep 1
P="$H,$F"
for x in $(pgrep -f 'serve/server.py|strata-vision|0153-tokens-runner'); do P="$P,$x"; done
echo "host $H front $F all $P" > "$O/threads-pids.txt"
for p in $(echo $P | tr , ' '); do
  for t in /proc/$p/task/*; do
    echo "$p $(basename $t) $(cat $t/comm) $(grep Cpus_allowed_list $t/status | cut -f2)"
  done
done > "$O/threads-list.txt"
pidstat -h -t -u -w -p "$P" 1 > "$O/pidstat.txt" 2>&1 &
S=$!
while kill -0 "$H" 2>/dev/null; do sleep 1; done
kill -INT $S
