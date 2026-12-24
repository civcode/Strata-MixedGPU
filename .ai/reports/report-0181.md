# Report 0181

**Status: Completed.** One run, 4 of 10 minutes (60 s idle, 2.6 minutes with 1+2), after-run check normal. `HSA_ENABLE_SDMA=0` in the GPU run. No build, no change to the engine or the server.

## Does it work? Yes

The meter's level arrives in every sample of the benchmark data, beside fan, power and temperature.

| | Idle | 1+2, with loading |
|---|---:|---:|
| Seconds sampled | 58.8 | 156.4 |
| **Readings** | **59** | **157** |
| Longest gap between two readings, s | 1.0 | 1.0 |
| Samples without a level | 0 of 235 | 0 of 625 |
| Oldest reading in a sample, s | 1.1 | 1.6 |
| Weighting | A throughout | A throughout |

- **The level follows the fans, not the power.** From 60 s on, once the start-up peak had died away, its correlation with the fastest fan is 0.92, with the power of the three cards 0.15 to 0.27.
- **Under steady load 1+2 is about 5 dB above the idle room:** 38.4 against a median of 33.4 dB(A). Later, with the fans slower, it was 35.1, less than 2 dB above it.
- **The loudest moment is not the work but the long warm-up prompt:** 51.2 dB(A), when the 4070's fan ran at 90 to 100% for 8 seconds.

## The levels

dB(A), response "slow".

| | Idle | Idle without 4 s of another sound | 1+2, whole run | 1+2, after the warm-up | Steady part, 60 to 90 s |
|---|---:|---:|---:|---:|---:|
| **Average (Leq)** | 35.6 | 34.3 | 39.5 | **37.0** | **38.4** |
| **Median** | 33.4 | 33.4 | 35.9 | 36.3 | 38.4 |
| **L90** | 32.5 | 32.5 | 33.6 | 34.3 | 38.1 |
| **Loudest** | 46.1 | 41.9 | 51.2 | 41.0 | 39.6 |

- **The idle minute had a sound of its own,** 42 to 46 dB for about 3 s, while no fan changed: something in the room. It lifts the idle average, not the median and the L90.
- **"Idle"** includes the PC itself: both R9700 fans at 25%, the 4070's off.
- **"After the warm-up"** contains the timed requests, the untimed ones of `--as-live` and the pauses.

### By 30 seconds

Per card: fan % / W, averages.

| | From, s | Readings | Average | L90 | Loudest | R9700 `03:00.0` | R9700 `07:00.0` | 4070 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Idle | 0 | 31 | 33.9 | 32.5 | 38.4 | 25 / 11 | 25 / 13 | 0 / 11 |
| | 30 | 29 | 36.8 | 32.5 | 46.1 | 25 / 11 | 25 / 13 | 0 / 11 |
| 1+2: loading, warm-up from 16 s | 0 | 31 | 38.5 | 32.7 | 50.1 | 26 / 123 | 26 / 115 | 24 / 118 |
| end of the warm-up, first request | 30 | 31 | 44.3 | 36.3 | 51.2 | 35 / 186 | 39 / 188 | 60 / 176 |
| requests | 60 | 31 | 38.4 | 38.1 | 39.6 | 42 / 159 | 45 / 146 | 41 / 148 |
| | 90 | 31 | 36.6 | 35.1 | 40.9 | 38 / 119 | 38 / 107 | 34 / 116 |
| | 120 | 31 | 35.0 | 34.2 | 37.6 | 33 / 115 | 34 / 99 | 30 / 112 |
| | 150 | 7 | 34.5 | 34.1 | 35.3 | 32 / 98 | 34 / 82 | 30 / 108 |

- **Power without fans is not heard:** at 24 to 26 s both R9700s drew 220 to 300 W with their fans still at 27 to 28%, and
  the level was still 34 to 35 dB, although the 4070's fan was already at 51 to 57%. It rose to 47 to 51 dB when that fan reached 90 to 100%.
- **The fans lag behind the load** by 10 to 40 s, and the sound with them. A short test says little about the noise of a long run.

## For the next runs

1. **State the level of the timed part, not of the whole run.** The 8 seconds of the warm-up lift the whole run's average by 2.5 dB. The probe's report covers the whole run.
2. **Compare setups by median and L90** beside the average: a voice or a door changes the average at once.
3. **What this test does not say:** how 1+2 compares with other setups, and how loud long runs get (the 25 requests took 2 minutes). The levels also hold only for where the meter stands now; if it moves, they cannot be compared.
   Its range is set to 30 to 130 dB, so the idle room is close to the lowest value it shows.

## The service

- **Started** with `slm serve --weighting A --response slow` (`slm` 0.1.0, already installed) as the transient user service `slm-serve`. **It is still running** and gave 32.9 dB(A) after the test.
- **Web page:** `http://127.0.0.1:5000/`, on the test machine only.
- **Stop it:** `systemctl --user stop slm-serve`. It does not come back after a restart of the machine.
- **Nothing was needed from the Human User:** the udev rule was there and no `sudo` was used.

## The run

- **25 of 25 requests** without an error, 24 with their answer cached first; decode 151 tok/s.
- **After-run check: normal.** No non-finite logits, stalls or kernel errors. Eight driver pauses, 2.2 s in all.
- **CPU tests:** 158 of 158.

## Files

`out/handoff-0181/`: `sound.md`, `system-idle.jsonl`, `replay-12-sound/`, `sound-run.log`, `slm-serve.log`.
