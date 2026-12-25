#!/usr/bin/env python3
"""CPU, RAM and GPU power while a benchmark runs (the Human User, 2026-12-19), four samples a second.

    system_probe.py sample --out SYSTEM.jsonl [--root PID] [--interval 0.25] [--pss-every 240]
    system_probe.py report RUN=SYSTEM.jsonl [RUN=SYSTEM.jsonl ...] [--idle IDLE.jsonl] [--markdown OUT.md]

`sample` writes one JSON line per sample, until SIGTERM or SIGINT; the first line holds what was found:
- cpu: utilisation of all cores together and per core, from /proc/stat (the share of the interval not idle or iowait);
- cpu_w: CPU package power from the RAPL energy counter (/sys/class/powercap/*/energy_uj named "package*"), when
  this user may read it (often root-only: then null, and the first line says so);
- mem: MemTotal, MemAvailable, Cached, Shmem and swap in use (MiB), from /proc/meminfo; used = total - available;
- procs: the processes under --root (default: the parent of this probe, i.e. bench_set.py), grouped by what they are
  (engine, front stage, vision, server, pi, build or other), RSS every sample (/proc/PID/statm), PSS every
  --pss-every samples (/proc/PID/smaps_rollup: shared memory such as the expert arena split between the processes
  that map it, so PSS sums to real RAM; reading it walks the whole address space, 0.3 s for the 4070 alone and 0.4 s for
  1+1, so once a minute; until 2026-12-25 it was once a second);
- gpu: per AMD card (vendor 0x1002 under /sys/class/drm/card*/device) power1_average (or power1_input) and power1_cap
  in W, utilisation (gpu_busy_percent), VRAM used, the edge, junction and memory temperatures and the graphics (sclk)
  and memory clocks and the fan (RPM, and its duty in % from pwm1) from the card's hwmon (by their labels); per NVIDIA card the same from one `nvidia-smi
  --query-gpu=... -lms 250` loop (fan.speed in %, core temperature in place of the junction, clocks.sm, power.limit and the reasons the
  clock is held down).  Busy while the clock drops and the junction nears its limit, or the power sits at its cap, is
  throttling.

- sound: the level of an SLM-441 USB sound level meter in dB, its weighting (A or C) and the time of the reading, from one
  `slm watch --json --wait` loop (https://github.com/civcode/slm-441), about once a second; null without the program, the
  meter or a current reading, and while the meter holds its maximum.  Nothing on the meter is changed.

The GPUs' firmware averages power over its own window (roughly a second), so samples close together can repeat a value;
energy is the sum of power x interval.

`report` gives per run: CPU average and peak, CPU package W where read, RAM used average and peak, swap peak, PSS per
process group (average and peak), and per GPU utilisation (average and peak), average and peak W, energy in kJ and peak VRAM. When the run's
phases.jsonl (phase_probe.py) is in the results folder next to it, also generated tokens and, with --idle, J/tok: the
cards in use and the CPU package, less the CPU's base draw, which the tokens do not cause (the Human User, 2026-12-25).
--idle is a `sample` of about a minute with no model loaded; a footnote gives the base draw it found.
"""
import argparse, json, math, os, shutil, signal, subprocess, sys, threading, time
from pathlib import Path

PROC = Path("/proc")
SYS = Path("/sys")


# ---------------------------------------------------------------- CPU and memory

def read_cpu(proc=PROC):
    """{'cpu': (busy, total), 'cpu0': ...} jiffies."""
    out = {}
    for line in (proc / "stat").read_text().splitlines():
        if not line.startswith("cpu"):
            break
        f = line.split()
        v = [int(x) for x in f[1:]]
        idle = v[3] + (v[4] if len(v) > 4 else 0)
        total = sum(v[:8])
        out[f[0]] = (total - idle, total)
    return out


def cpu_util(prev, cur):
    res = {}
    for k, (b, t) in cur.items():
        if k in prev:
            db, dt = b - prev[k][0], t - prev[k][1]
            res[k] = round(100.0 * db / dt, 1) if dt > 0 else None
    return res.get("cpu"), [res[k] for k in sorted((k for k in res if k != "cpu"), key=lambda x: int(x[3:]))]


def read_mem(proc=PROC):
    m = {}
    for line in (proc / "meminfo").read_text().splitlines():
        k, _, v = line.partition(":")
        m[k] = int(v.split()[0]) // 1024 if v.split() else 0
    used = m.get("MemTotal", 0) - m.get("MemAvailable", 0)
    return {"total": m.get("MemTotal"), "available": m.get("MemAvailable"), "used": used, "cached": m.get("Cached"),
            "shmem": m.get("Shmem"), "swap_used": m.get("SwapTotal", 0) - m.get("SwapFree", 0)}


# ---------------------------------------------------------------- CPU package power (RAPL)

def rapl_files(sys_root=SYS):
    """Readable package energy counters: [(path, max_range_uj)]."""
    out, unreadable = [], []
    base = sys_root / "class" / "powercap"
    if not base.is_dir():
        return out, "no /sys/class/powercap"
    for d in sorted(base.iterdir()):
        try:
            name = (d / "name").read_text().strip()
        except OSError:
            continue
        if not name.startswith("package"):
            continue
        f = d / "energy_uj"
        try:
            int(f.read_text())
            rng = int((d / "max_energy_range_uj").read_text()) if (d / "max_energy_range_uj").exists() else 0
            out.append((f, rng))
        except (OSError, ValueError):
            unreadable.append(str(f))
    note = None if out else ("package energy counters not readable by this user (root only): "
                             + ", ".join(unreadable) if unreadable else "no RAPL package counter")
    return out, note


# ---------------------------------------------------------------- processes

def children_map(proc=PROC):
    kids = {}
    for d in proc.iterdir():
        if not d.name.isdigit():
            continue
        try:
            stat = (d / "stat").read_text()
            ppid = int(stat[stat.rindex(")") + 2:].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        kids.setdefault(ppid, []).append(int(d.name))
    return kids


def descendants(root, proc=PROC):
    kids, out, todo = children_map(proc), [], [root]
    while todo:
        p = todo.pop()
        for c in kids.get(p, []):
            out.append(c)
            todo.append(c)
    return out


def classify(cmdline):
    c = " ".join(cmdline)
    exe = os.path.basename(cmdline[0]) if cmdline else ""
    if exe == "slm":
        return "probe"
    if "strata-vision" in c:
        return "vision"
    if "serve/server.py" in c or "serve\\server.py" in c:
        return "server"
    if exe == "strata" or c.endswith("/strata") or "/strata " in c:
        return "front" if "--front-stage" in c else "engine"
    if "pi" == exe or "/pi " in c or "pi-coding-agent" in c or ("node" in exe and "--mode" in c):
        return "pi"
    if exe in ("cc1plus", "cc1", "c++", "g++", "gcc", "clang", "clang++", "ld", "ld.lld", "cmake", "ninja", "make",
               "nvcc", "hipcc", "as", "collect2", "lto1"):
        return "build"
    if "probe" in c:
        return "probe"
    return "other"


def read_cmdline(pid, proc=PROC):
    try:
        return [x.decode("utf-8", "replace") for x in (proc / str(pid) / "cmdline").read_bytes().split(b"\0") if x]
    except OSError:
        return []


PAGE_KIB = os.sysconf("SC_PAGE_SIZE") // 1024 if hasattr(os, "sysconf") else 4


def read_rss_mib(pid, proc=PROC):
    try:
        return int((proc / str(pid) / "statm").read_text().split()[1]) * PAGE_KIB // 1024
    except (OSError, ValueError, IndexError):
        return None


def read_pss_mib(pid, proc=PROC):
    try:
        for line in (proc / str(pid) / "smaps_rollup").read_text().splitlines():
            if line.startswith("Pss:"):
                return int(line.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


# ---------------------------------------------------------------- GPUs

def read_text(path):
    try:
        return path.read_text().strip()
    except OSError:
        return None


def amd_cards(sys_root=SYS):
    """[(name, device dir, power file)] for every AMD card; power1_average, else power1_input."""
    out = []
    drm = sys_root / "class" / "drm"
    if not drm.is_dir():
        return out
    for d in sorted(drm.iterdir()):
        if not d.name.startswith("card") or "-" in d.name:
            continue
        dev = d / "device"
        try:
            if (dev / "vendor").read_text().strip() != "0x1002":
                continue
        except OSError:
            continue
        hw = sorted((dev / "hwmon").glob("hwmon*")) if (dev / "hwmon").is_dir() else []
        if any("vddnb" in (read_text(f) or "") for h in hw for f in h.glob("in*_label")):
            continue          # the processor's built-in graphics (an APU's northbridge rail), not a card
        power = None
        for h in hw:
            for f in ("power1_average", "power1_input"):
                if (h / f).exists():
                    power = h / f
                    break
            if power:
                break
        try:
            bus = os.path.basename(os.path.realpath(dev))
        except OSError:
            bus = ""
        out.append((f"amd:{d.name}:{bus}", dev, power))
    return out


def read_int(path, scale=1.0):
    try:
        return round(int(path.read_text().strip()) * scale, 1)
    except (OSError, ValueError, AttributeError):
        return None


def hwmon_labelled(dev, kind):
    """{label: path} of a card's hwmon `kind` inputs (temp, freq), e.g. {"edge": .../temp1_input, "junction": ...}."""
    out = {}
    for h in sorted((dev / "hwmon").glob("hwmon*")) if (dev / "hwmon").is_dir() else []:
        for f in sorted(h.glob(f"{kind}*_input")):
            lab = h / f.name.replace("_input", "_label")
            try:
                label = lab.read_text().strip().lower()
            except OSError:
                label = f.name.replace("_input", "")
            out.setdefault(label, f)
    return out


def read_amd(card):
    """Power (W), utilisation (%), VRAM (MiB), edge / junction / memory temperature (C), graphics and memory clock
    (MHz), power cap (W). Junction is the hottest spot on the die, the one the card throttles by."""
    name, dev, power = card
    temps, freqs = hwmon_labelled(dev, "temp"), hwmon_labelled(dev, "freq")
    cap = fan_rpm = fan_pct = None
    for h in sorted((dev / "hwmon").glob("hwmon*")) if (dev / "hwmon").is_dir() else []:
        cap = read_int(h / "power1_cap", 1e-6)
        fan_rpm = read_int(h / "fan1_input")
        pwm, pwm_max = read_int(h / "pwm1"), read_int(h / "pwm1_max") or 255
        fan_pct = round(100.0 * pwm / pwm_max, 1) if pwm is not None else None
        if cap is not None or fan_rpm is not None:
            break
    return {"name": name, "w": read_int(power, 1e-6) if power else None, "w_cap": cap,
            "busy": read_int(dev / "gpu_busy_percent"), "vram_mib": read_int(dev / "mem_info_vram_used", 1 / 1048576),
            "temp": read_int(temps.get("edge") or temps.get("temp1"), 0.001),
            "junction": read_int(temps.get("junction") or temps.get("temp2"), 0.001),
            "mem_temp": read_int(temps.get("mem") or temps.get("temp3"), 0.001),
            "sclk_mhz": read_int(freqs.get("sclk") or freqs.get("freq1"), 1e-6),
            "mclk_mhz": read_int(freqs.get("mclk") or freqs.get("freq2"), 1e-6),
            "fan_rpm": fan_rpm, "fan_pct": fan_pct}


class Nvidia(threading.Thread):
    """One `nvidia-smi ... -lms` loop; `latest` holds each card's newest line.  The NVIDIA equivalents of the AMD
    readings: temperature.gpu (the core temperature; consumer cards report no hotspot through nvidia-smi, so it stands
    in for the junction), clocks.sm (the graphics clock) and clocks.max.sm, clocks.mem, power.limit, and
    clocks_event_reasons.active (why the clock is held down: a bit mask, 0 = not held down; older drivers name it
    clocks_throttle_reasons.active).  A driver that refuses a field gets the next, shorter query."""
    BASE = "index,pci.bus_id,power.draw,utilization.gpu,memory.used,temperature.gpu,fan.speed"
    QUERIES = (BASE + ",clocks.sm,clocks.max.sm,clocks.mem,power.limit,clocks_event_reasons.active",
               BASE + ",clocks.sm,clocks.max.sm,clocks.mem,power.limit,clocks_throttle_reasons.active",
               BASE + ",clocks.sm,clocks.max.sm,clocks.mem,power.limit",
               BASE)
    KEYS = ("w", "busy", "vram_mib", "temp", "fan_pct", "sclk_mhz", "sclk_max_mhz", "mclk_mhz", "w_cap", "reasons")

    def __init__(self, interval_ms=250, cmd=None):
        super().__init__(daemon=True)
        self.latest, self.proc, self.query = {}, None, None
        self.interval_ms, self.fixed_cmd = interval_ms, cmd

    def _cmd(self, q):
        return self.fixed_cmd or ["nvidia-smi", f"--query-gpu={q}", "--format=csv,noheader,nounits",
                                  f"-lms={self.interval_ms}"]

    def run(self):
        for q in (self.QUERIES if self.fixed_cmd is None else (self.QUERIES[0],)):
            try:
                self.proc = subprocess.Popen(self._cmd(q), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                             text=True)
            except OSError:
                return
            got = False
            for line in self.proc.stdout:
                f = [x.strip() for x in line.split(",")]
                if len(f) < 6 or not f[0].isdigit():
                    continue
                got = True
                self.query = q
                rec = {"name": f"nvidia:{f[0]}:{f[1]}"}
                for k, v in zip(self.KEYS, f[2:]):
                    if k == "reasons":
                        try:
                            rec[k] = int(v, 16)
                        except ValueError:
                            rec[k] = None
                        continue
                    try:
                        rec[k] = float(v)
                    except ValueError:
                        rec[k] = None
                self.latest[f[0]] = rec
            if got or self.proc.poll() is None:
                return
            self.proc.wait()

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()


# ---------------------------------------------------------------- sound level meter

def slm_command():
    """`slm` from the PATH or cargo's folder (a detached run often has no ~/.cargo/bin in its PATH); None without it."""
    exe = shutil.which("slm") or shutil.which("slm", path=str(Path.home() / ".cargo" / "bin"))
    return [exe, "watch", "--json", "--wait"] if exe else None


class Sound(threading.Thread):
    """The newest reading of the sound level meter.  `slm` asks its service when that runs (`slm serve`), else the meter itself."""
    STALE_S = 3.0                                        # a meter that is gone gives no line: a gap, never an old value

    def __init__(self, cmd=None):
        super().__init__(daemon=True)
        self.cmd = cmd if cmd is not None else slm_command()
        self.proc, self._latest, self._halted = None, None, False

    def run(self):
        if not self.cmd:
            return
        try:
            self.proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except OSError:
            return
        if self._halted:
            self.proc.terminate()
        for line in self.proc.stdout:
            try:
                r = json.loads(line)
                self._latest = (time.monotonic(), None if r.get("max_hold") else
                                {"db": float(r["level_db"]), "weighting": r.get("weighting"), "at": r.get("time")})
            except (ValueError, KeyError, TypeError, AttributeError):
                continue

    def latest(self):
        seen = self._latest
        return seen[1] if seen and time.monotonic() - seen[0] <= self.STALE_S else None

    def stop(self):
        self._halted = True
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()


def sound_stats(rows):
    """Average (energy, Leq: a plain mean of decibels is too low), median, the level exceeded 90% of the time (L90: the steady
    noise without voices and doors) and the loudest reading; every reading once.  No average over dB(A) and dB(C)."""
    seen = {(x.get("at"), x["db"]): x for x in (r.get("sound") for r in rows) if x}
    db = sorted(x["db"] for x in seen.values())
    if not db:
        return None
    kinds = sorted({str(x.get("weighting")) for x in seen.values()})
    if len(kinds) > 1:
        return {"readings": len(db), "weighting": "mixed: " + ", ".join(kinds)}
    return {"readings": len(db), "weighting": kinds[0],
            "leq": round(10 * math.log10(sum(10 ** (x / 10) for x in db) / len(db)), 1),
            "median": round((db[(len(db) - 1) // 2] + db[len(db) // 2]) / 2, 1),
            "l90": db[int(0.1 * (len(db) - 1))], "peak": db[-1]}


# ---------------------------------------------------------------- sampler

class Sampler:
    def __init__(self, out, root, interval=0.25, pss_every=240, proc=PROC, sys_root=SYS, nvidia_cmd=None, sound_cmd=None):
        self.out, self.root, self.interval, self.pss_every = out, root, interval, max(1, pss_every)
        self.proc, self.sys = proc, sys_root
        self.halt = threading.Event()
        self.nv = Nvidia(int(interval * 1000), nvidia_cmd)
        self.sound = Sound(sound_cmd)

    def run(self):
        cards = amd_cards(self.sys)
        rapl, rapl_note = rapl_files(self.sys)
        self.nv.start()
        self.sound.start()
        prev_cpu, prev_e, n = read_cpu(self.proc), None, 0
        names = {}
        with open(self.out, "a", encoding="utf-8") as f:
            time.sleep(min(2.0, self.interval * 4))     # nvidia-smi's first line (and its query fallback)
            f.write(json.dumps({"start": time.time(), "interval_s": self.interval, "pss_every": self.pss_every,
                                "nvidia_query": self.nv.query, "sound_cmd": bool(self.sound.cmd),
                                "root": self.root, "amd": [c[0] for c in cards],
                                "amd_power_file": [str(c[2]) if c[2] else None for c in cards],
                                "rapl": [str(p) for p, _ in rapl], "rapl_note": rapl_note}) + "\n")
            prev_t = time.time()
            while not self.halt.wait(max(0.0, self.interval - (time.time() - prev_t))):
                t = time.time()
                dt, prev_t = t - prev_t, t
                cur_cpu = read_cpu(self.proc)
                total, cores = cpu_util(prev_cpu, cur_cpu)
                prev_cpu = cur_cpu
                cpu_w = None
                if rapl:
                    e = []
                    for p, rng in rapl:
                        try:
                            e.append((int(p.read_text()), rng))
                        except (OSError, ValueError):
                            e.append((None, rng))
                    if prev_e is not None and all(x[0] is not None for x in e + prev_e) and dt > 0:
                        cpu_w = 0.0
                        for (v, rng), (pv, _) in zip(e, prev_e):
                            d = v - pv if v >= pv else v + rng - pv
                            cpu_w += d / 1e6 / dt
                        cpu_w = round(cpu_w, 1)
                    prev_e = e
                procs = {}
                pss_now = n % self.pss_every == 0
                for pid in descendants(self.root, self.proc):
                    if pid == os.getpid():
                        continue
                    if pid not in names:
                        names[pid] = classify(read_cmdline(pid, self.proc))
                    g = procs.setdefault(names[pid], {"n": 0, "rss": 0, "pss": 0 if pss_now else None})
                    g["n"] += 1
                    g["rss"] += read_rss_mib(pid, self.proc) or 0
                    if pss_now:
                        g["pss"] += read_pss_mib(pid, self.proc) or 0
                gpus = [read_amd(c) for c in cards] + [dict(v) for _, v in sorted(self.nv.latest.items())]
                f.write(json.dumps({"t": round(t, 3), "dt": round(dt, 3), "cpu": total, "cores": cores,
                                    "cpu_w": cpu_w, "mem": read_mem(self.proc), "procs": procs, "gpu": gpus,
                                    "sound": self.sound.latest()}) + "\n")
                f.flush()
                n += 1
        self.nv.stop()
        self.sound.stop()


# ---------------------------------------------------------------- report

def load(path):
    head, rows = None, []
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        x = json.loads(line)
        if "start" in x:
            head = x
        else:
            rows.append(x)
    return head, rows


def tokens_of(system_path):
    """Generated tokens of the run from phases.jsonl's request history, if it is in the run's results folder."""
    p = Path(system_path)
    name = p.stem[len("system-"):] if p.stem.startswith("system-") else None
    for cand in ([p.parent / "results" / name / "phases.jsonl"] if name else []) + [p.parent / "phases.jsonl"]:
        if cand.exists():
            hist = None
            for line in open(cand, encoding="utf-8"):
                if '"history"' in line:
                    hist = json.loads(line).get("history")
            if isinstance(hist, list):
                # the server's request history: engine_generated (what the GPUs produced, also for a disconnected
                # request), else output_tokens; generated / completion_tokens in older formats
                return sum((r.get("engine_generated") or r.get("output_tokens") or r.get("generated")
                            or r.get("completion_tokens") or 0) for r in hist)
    return None


def avg(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 1) if xs else None


def peak(xs):
    xs = [x for x in xs if x is not None]
    return round(max(xs), 1) if xs else None


def idle_cpu_w(path):
    """The CPU package's base draw: the average W of an idle minute (no model loaded)."""
    r = [(x["cpu_w"], x.get("dt") or 0) for x in load(path)[1] if x.get("cpu_w") is not None]
    t = sum(dt for _, dt in r)
    return round(sum(w * dt for w, dt in r) / t, 1) if t else None


IN_USE_MIB = 2048                                        # a card with an engine on it; a desktop alone takes less


def test_of(path):
    """What of a run is the test, for J/tok: {t0, t1, skip: [(from, to)], share, tokens}; None for a run that is neither a replay nor a live session.
    A replay: from its first timed request to the end of the last, without the untimed requests of --as-live; the tokens it wrote.
    A live session: from the first to the last moment in which the server worked on a request; the tokens of its request history."""
    p = Path(path)
    res = p.parent / "results" / p.stem[len("system-"):] if p.stem.startswith("system-") else p.parent
    rep = res / "replay"
    if (rep / "summary.json").is_file():
        run = json.loads((rep / "summary.json").read_text())
        rows = [json.loads(x) for x in open(rep / "requests.jsonl", encoding="utf-8") if x.strip()]
        tokens = sum(r.get("predicted_n") or r.get("completion_tokens") or 0 for r in rows)
        if rows and all(r.get("t_start") for r in rows):
            return {"t0": rows[0]["t_start"], "t1": rows[-1]["t_end"], "skip": [r["t_untimed"] for r in rows if r.get("t_untimed")], "share": 1.0, "tokens": tokens}
        # replays up to report 0183 did not note the times: the untimed requests are taken out by their share of the time
        t1, wall, untimed = (rep / "summary.json").stat().st_mtime, run.get("wall_s") or 0, run.get("untimed_s") or 0
        return {"t0": t1 - wall - untimed, "t1": t1, "skip": [], "share": wall / (wall + untimed), "tokens": tokens} if wall else None
    if (res / "phases.jsonl").is_file():
        t = [x["t"] for x in map(json.loads, open(res / "phases.jsonl", encoding="utf-8")) if x.get("state") in ("reading", "generating")]
        return {"t0": t[0], "t1": t[-1], "skip": [], "share": 1.0, "tokens": tokens_of(path)} if t else None
    return None


def energy(rows, test, base_w):
    """J/tok (.ai/PROJECT.md): every sample's W of the cards in use and of the CPU package times its seconds, added up over the test, less the CPU's
    base draw over the same time, divided by the tokens written.  None without a CPU reading, a base draw, or tokens."""
    if not test or not test["tokens"] or base_w is None:
        return None
    sel = [r for r in rows if test["t0"] <= r["t"] <= test["t1"] and r.get("cpu_w") is not None and not any(a <= r["t"] <= b for a, b in test["skip"])]
    vram = {}
    for r in sel:
        for g in r["gpu"]:
            vram[g["name"]] = max(vram.get(g["name"], 0), g.get("vram_mib") or 0)
    s = test["share"] / 1000
    e = {"cards_kj": sum((g.get("w") or 0) * r["dt"] for r in sel for g in r["gpu"] if vram[g["name"]] >= IN_USE_MIB) * s,
         "cpu_kj": sum(r["cpu_w"] * r["dt"] for r in sel) * s, "seconds": sum(r["dt"] for r in sel) * test["share"], "tokens": test["tokens"]}
    e["base_kj"] = base_w * e["seconds"] / 1000
    if not sel or e["cpu_kj"] < e["base_kj"]:            # a base above the run's own draw is a wrong base
        return None
    e["j_per_token"] = (e["cards_kj"] + e["cpu_kj"] - e["base_kj"]) * 1000 / e["tokens"]
    return e


def jtok_note(base_w):
    return (f"\\* The CPU's base draw of {base_w:g} W (measured idle, no model loaded) is subtracted, because the tokens do not cause it. "
            "Cards not in use are not counted.")


def summarize(path, base_w=None):
    head, rows = load(path)
    s = {"samples": len(rows), "seconds": round(sum(r.get("dt") or 0 for r in rows), 1),
         "cpu_avg": avg(r.get("cpu") for r in rows), "cpu_peak": peak(r.get("cpu") for r in rows),
         "cpu_w_avg": avg(r.get("cpu_w") for r in rows),
         "cpu_kj": round(sum((r.get("cpu_w") or 0) * (r.get("dt") or 0) for r in rows) / 1000, 2)
         if any(r.get("cpu_w") is not None for r in rows) else None,
         "ram_used_avg": avg(r["mem"]["used"] for r in rows), "ram_used_peak": peak(r["mem"]["used"] for r in rows),
         "swap_peak": peak(r["mem"]["swap_used"] for r in rows), "rapl_note": (head or {}).get("rapl_note")}
    s["sound"] = sound_stats(rows)
    groups = sorted({g for r in rows for g in r.get("procs", {})})
    s["procs"] = {g: {"pss_avg": avg(r["procs"].get(g, {}).get("pss") for r in rows if g in r.get("procs", {})),
                      "pss_peak": peak(r["procs"].get(g, {}).get("pss") for r in rows if g in r.get("procs", {})),
                      "rss_peak": peak(r["procs"].get(g, {}).get("rss") for r in rows if g in r.get("procs", {}))}
                  for g in groups}
    names = sorted({g["name"] for r in rows for g in r.get("gpu", [])})
    s["gpus"] = {}
    for nme in names:
        ws = [(next((g.get("w") for g in r["gpu"] if g["name"] == nme), None), r.get("dt") or 0) for r in rows]
        s["gpus"][nme] = {"w_avg": avg(w for w, _ in ws), "w_peak": peak(w for w, _ in ws),
                          "kj": round(sum((w or 0) * dt for w, dt in ws) / 1000, 2),
                          "busy_avg": avg(next((g.get("busy") for g in r["gpu"] if g["name"] == nme), None)
                                          for r in rows),
                          "busy_peak": peak(next((g.get("busy") for g in r["gpu"] if g["name"] == nme), None)
                                            for r in rows),
                          "vram_peak": peak(next((g.get("vram_mib") for g in r["gpu"] if g["name"] == nme), None)
                                            for r in rows)}
        recs = [next((g for g in r["gpu"] if g["name"] == nme), {}) for r in rows]
        busy = [g for g in recs if (g.get("busy") or 0) >= 50]
        s["gpus"][nme].update({
            "junction_avg": avg(g.get("junction") for g in recs), "junction_peak": peak(g.get("junction") for g in recs),
            "temp_avg": avg(g.get("temp") for g in recs), "temp_peak": peak(g.get("temp") for g in recs),
            "mem_temp_peak": peak(g.get("mem_temp") for g in recs),
            "sclk_busy_avg": avg(g.get("sclk_mhz") for g in busy),
            "sclk_busy_min": round(min(x for x in (g.get("sclk_mhz") for g in busy) if x is not None), 1)
            if any(g.get("sclk_mhz") is not None for g in busy) else None,
            "w_cap": peak(g.get("w_cap") for g in recs),
            "fan_pct_avg": avg(g.get("fan_pct") for g in recs), "fan_pct_peak": peak(g.get("fan_pct") for g in recs),
            "fan_rpm_avg": avg(g.get("fan_rpm") for g in recs), "fan_rpm_peak": peak(g.get("fan_rpm") for g in recs),
            "held_pct": round(100.0 * sum(1 for g in recs if g.get("reasons")) / len(recs), 1)
            if recs and any("reasons" in g for g in recs) else None})
    gpu_kj = round(sum(v["kj"] for v in s["gpus"].values()), 2)
    s["gpu_kj"] = gpu_kj
    tok = tokens_of(path)
    s["tokens"] = tok
    s["energy"] = energy(rows, test_of(path), base_w)
    return s


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in rows]
    return "\n".join(out)


def report(runs, idle=None):
    base_w = idle_cpu_w(idle) if idle else None
    sums = {n: summarize(p, base_w) for n, p in runs.items()}
    names = list(sums)
    rows = [[label] + [sums[n].get(k) for n in names] for k, label in (
        ("seconds", "seconds sampled"), ("cpu_avg", "CPU % average"), ("cpu_peak", "CPU % peak"),
        ("cpu_w_avg", "CPU package W average"), ("ram_used_avg", "RAM used MiB average"),
        ("ram_used_peak", "RAM used MiB peak"), ("swap_peak", "swap used MiB peak"), ("gpu_kj", "GPU energy kJ (all)"),
        ("tokens", "generated tokens"))]
    if base_w is not None:
        for k, label, form in (("seconds", "the test, s", "{:.0f}"), ("cards_kj", "cards in use, kJ", "{:.1f}"), ("cpu_kj", "CPU package, kJ", "{:.1f}"),
                               ("base_kj", "less the CPU's base draw, kJ", "{:.1f}"), ("tokens", "tokens written in the test", "{}"),
                               ("j_per_token", "**J/tok**\\*", "{:.2f}")):
            rows.append([label] + [form.format(sums[n]["energy"][k]) if sums[n]["energy"] else None for n in names])
    if any(sums[n]["sound"] for n in names):
        rows += [[label] + [(sums[n]["sound"] or {}).get(k) for n in names] for k, label in (
            ("leq", "sound level dB average (Leq)"), ("median", "sound level dB median"),
            ("l90", "sound level dB exceeded 90% of the time (L90)"), ("peak", "sound level dB loudest"),
            ("weighting", "sound level weighting"), ("readings", "sound level readings"))]
    parts = ["### system\n\n" + table(["", *names], rows) + (f"\n\n{jtok_note(base_w)}" if base_w is not None else "")]
    gpus = sorted({g for n in names for g in sums[n]["gpus"]})
    rows = []
    for g in gpus:
        for k, label in (("busy_avg", "utilisation % average"), ("busy_peak", "utilisation % peak"),
                         ("w_avg", "W average"), ("w_peak", "W peak"), ("w_cap", "power cap W"), ("kj", "kJ"),
                         ("junction_avg", "junction C average"), ("junction_peak", "junction C peak"),
                         ("temp_avg", "edge / core C average"), ("temp_peak", "edge / core C peak"),
                         ("mem_temp_peak", "memory C peak"), ("sclk_busy_avg", "clock MHz average while busy"),
                         ("sclk_busy_min", "clock MHz lowest while busy"),
                         ("held_pct", "% of samples clock held down (NVIDIA reasons)"),
                         ("fan_pct_avg", "fan % average"), ("fan_pct_peak", "fan % peak"),
                         ("fan_rpm_avg", "fan RPM average"), ("fan_rpm_peak", "fan RPM peak"),
                         ("vram_peak", "VRAM MiB peak")):
            rows.append([f"{g} {label}"] + [sums[n]["gpus"].get(g, {}).get(k) for n in names])
    parts.append("### GPUs\n\n" + table(["", *names], rows))
    groups = sorted({g for n in names for g in sums[n]["procs"]})
    rows = []
    for g in groups:
        for k, label in (("pss_avg", "PSS MiB average"), ("pss_peak", "PSS MiB peak"), ("rss_peak", "RSS MiB peak")):
            rows.append([f"{g} {label}"] + [sums[n]["procs"].get(g, {}).get(k) for n in names])
    parts.append("### processes\n\n" + table(["", *names], rows))
    notes = {sums[n]["rapl_note"] for n in names if sums[n]["rapl_note"]}
    if notes:
        parts.append("CPU package power: " + "; ".join(sorted(notes)))
    return "\n\n".join(parts) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--out", required=True)
    s.add_argument("--root", type=int, default=os.getppid())
    s.add_argument("--interval", type=float, default=0.25)
    s.add_argument("--pss-every", type=int, default=240)
    r = sub.add_parser("report")
    r.add_argument("runs", nargs="+", metavar="NAME=SYSTEM.jsonl")
    r.add_argument("--idle", help="a sample of an idle minute (no model loaded): its CPU package W is the base draw J/tok leaves out")
    r.add_argument("--markdown")
    a = ap.parse_args()
    if a.cmd == "sample":
        smp = Sampler(a.out, a.root, a.interval, a.pss_every)
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, lambda *_: smp.halt.set())
        smp.run()
        return 0
    runs = {}
    for spec in a.runs:
        name, path = spec.split("=", 1) if "=" in spec else (Path(spec).stem, spec)
        runs[name] = path
    text = report(runs, a.idle)
    if a.markdown:
        Path(a.markdown).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
