"""system_probe.py against fake /proc and /sys trees and a fake nvidia-smi."""
import json, os, sys, tempfile, threading, time, unittest
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import system_probe as sp  # noqa: E402


def write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def fake_proc(root, busy):
    # two cores; `busy` jiffies on each
    write(root / 'stat', f'cpu  {2*busy} 0 0 {2000-2*busy} 0 0 0 0 0 0\ncpu0 {busy} 0 0 {1000-busy} 0 0 0 0 0 0\n'
                         f'cpu1 {busy} 0 0 {1000-busy} 0 0 0 0 0 0\nintr 1\n')
    write(root / 'meminfo', 'MemTotal: 61440000 kB\nMemAvailable: 20480000 kB\nCached: 1024000 kB\nShmem: 0 kB\n'
                            'SwapTotal: 16384000 kB\nSwapFree: 16384000 kB\n')
    procs = {100: (1, 'python3\0bench_set.py\0'), 200: (100, 'python3\0serve/server.py\0'),
             300: (200, '/x/engine/strata\0--pack\0p\0'), 301: (300, '/x/engine-front/strata\0--front-stage\0'),
             400: (100, 'node\0/usr/lib/pi/cli.js\0--mode\0json\0'), 500: (400, 'cc1plus\0x.cpp\0')}
    for pid, (ppid, cmd) in procs.items():
        write(root / str(pid) / 'stat', f'{pid} (x y) S {ppid} 0 0')
        (root / str(pid) / 'cmdline').write_bytes(cmd.encode())
        write(root / str(pid) / 'statm', f'1000 {pid * 256} 0 0 0 0 0')     # pages
        write(root / str(pid) / 'smaps_rollup', f'Rss: 1 kB\nPss: {pid * 1024} kB\n')


def fake_sys(root):
    dev = root / 'class' / 'drm' / 'card1' / 'device'
    write(dev / 'vendor', '0x1002\n')
    write(dev / 'gpu_busy_percent', '73\n')
    write(dev / 'mem_info_vram_used', str(8 * 1048576 * 1024) + '\n')
    write(dev / 'hwmon' / 'hwmon3' / 'power1_average', '215000000\n')
    write(dev / 'hwmon' / 'hwmon3' / 'temp1_input', '61000\n')
    write(dev / 'hwmon' / 'hwmon3' / 'temp1_label', 'edge\n')
    write(dev / 'hwmon' / 'hwmon3' / 'temp2_input', '84000\n')
    write(dev / 'hwmon' / 'hwmon3' / 'temp2_label', 'junction\n')
    write(dev / 'hwmon' / 'hwmon3' / 'temp3_input', '78000\n')
    write(dev / 'hwmon' / 'hwmon3' / 'temp3_label', 'mem\n')
    write(dev / 'hwmon' / 'hwmon3' / 'freq1_input', '2350000000\n')
    write(dev / 'hwmon' / 'hwmon3' / 'freq1_label', 'sclk\n')
    write(dev / 'hwmon' / 'hwmon3' / 'power1_cap', '300000000\n')
    write(dev / 'hwmon' / 'hwmon3' / 'fan1_input', '1850\n')
    write(dev / 'hwmon' / 'hwmon3' / 'pwm1', '153\n')
    write(root / 'class' / 'drm' / 'card1-DP-1' / 'status', 'x')
    write(root / 'class' / 'drm' / 'card0' / 'device' / 'vendor', '0x10de\n')
    pc = root / 'class' / 'powercap' / 'intel-rapl:0'
    write(pc / 'name', 'package-0\n')
    write(pc / 'energy_uj', '1000000\n')
    write(pc / 'max_energy_range_uj', '262143328850\n')


class Units(unittest.TestCase):
    def test_cpu_util(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            fake_proc(d, 100)
            a = sp.read_cpu(d)
            fake_proc(d, 600)                              # +500 busy of +1000 per core... totals stay 1000/2000
            write(d / 'stat', 'cpu  1200 0 0 1800 0 0 0 0\ncpu0 600 0 0 900 0 0 0 0\ncpu1 600 0 0 900 0 0 0 0\n')
            total, cores = sp.cpu_util(a, sp.read_cpu(d))
            self.assertEqual(total, 100.0 * 1000 / 1000)
            self.assertEqual(len(cores), 2)

    def test_classify(self):
        self.assertEqual(sp.classify(['/x/engine-front/strata', '--front-stage']), 'front')
        self.assertEqual(sp.classify(['/x/engine/strata', '--pack']), 'engine')
        self.assertEqual(sp.classify(['/x/bin/strata-vision-hip']), 'vision')
        self.assertEqual(sp.classify(['python3', '/r/serve/server.py']), 'server')
        self.assertEqual(sp.classify(['node', '/usr/lib/pi/cli.js', '--mode', 'json']), 'pi')
        self.assertEqual(sp.classify(['cc1plus', 'x.cpp']), 'build')
        self.assertEqual(sp.classify(['/h/.cargo/bin/slm', 'watch', '--json']), 'probe')


class JoulesPerToken(unittest.TestCase):
    """100 s: a 4070 at 150 W, an R9700 not in use at 13 W, the CPU at 100 W, 15 W of it base draw."""

    def rows(self, n=100, w=150.0):
        return [{'t': 1000.0 + i, 'dt': 1.0, 'cpu_w': 100.0, 'gpu': [{'name': 'nv', 'w': w, 'vram_mib': 15000}, {'name': 'amd', 'w': 13.0, 'vram_mib': 60}]} for i in range(n)]

    def test_total_energy_less_the_base_over_the_tokens(self):
        t = dict(t0=1000, t1=1099, skip=[], share=1.0, tokens=5000)
        e = sp.energy(self.rows(), t, 15.0)
        self.assertEqual((e['cards_kj'], e['cpu_kj'], e['base_kj'], e['seconds']), (15.0, 10.0, 1.5, 100.0))
        self.assertEqual(round(e['j_per_token'], 2), 4.7)
        self.assertIsNone(sp.energy(self.rows(), t, None))
        self.assertIsNone(sp.energy(self.rows(), t, 110.0))                             # more than the run drew itself

    def replay(self, d, rows, **run):
        write(d / 'results/r/replay/requests.jsonl', ''.join(json.dumps(x) + '\n' for x in rows))
        write(d / 'results/r/replay/summary.json', json.dumps(run))
        return d / 'system-r.jsonl'

    def test_a_replays_untimed_requests_are_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.replay(Path(d), [dict(t_start=1010, t_end=1029, t_untimed=[1000, 1009], predicted_n=1000),
                                      dict(t_start=1040, t_end=1059, t_untimed=[1030, 1039], predicted_n=1500)], wall_s=40, untimed_s=18)
            e = sp.energy(self.rows(), sp.test_of(p), 15.0)
            self.assertEqual((e['seconds'], e['tokens']), (40.0, 2500))
            self.assertEqual(round(e['j_per_token'], 2), 3.76)                          # 235 W, 40 s

    def test_an_older_replay_takes_them_out_by_their_share(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.replay(Path(d), [dict(predicted_n=2500)], wall_s=40, untimed_s=10)
            os.utime(Path(d) / 'results/r/replay/summary.json', (1059, 1059))
            t = sp.test_of(p)
            self.assertEqual((t['t0'], t['t1'], t['share']), (1009, 1059, 0.8))
            self.assertEqual(round(sp.energy(self.rows(), t, 15.0)['seconds'], 1), 40.8)

    def test_a_live_session_is_the_time_the_server_worked(self):
        with tempfile.TemporaryDirectory() as d:
            polls = [(1005, 'idle'), (1010, 'reading'), (1020, 'generating'), (1030, 'idle'), (1040, 'generating'), (1050, 'idle')]
            write(Path(d) / 'results/r/phases.jsonl', ''.join(json.dumps({'t': t, 'state': s}) + '\n' for t, s in polls)
                  + json.dumps({'history': [{'engine_generated': 900}, {'engine_generated': 100}]}))
            t = sp.test_of(Path(d) / 'system-r.jsonl')
            self.assertEqual((t['t0'], t['t1'], t['tokens']), (1010, 1040, 1000))        # the pause in between is part of it


class SoundLevel(unittest.TestCase):
    def row(self, at, db, w='A'):
        return {'sound': {'at': at, 'db': db, 'weighting': w}}

    def test_average_is_over_energy_and_counts_a_reading_once(self):
        rows = [self.row('1', 40.0)] * 4 + [self.row('2', 50.0), {'sound': None}, {}]      # sampled four times, read once
        s = sp.sound_stats(rows)
        self.assertEqual((s['readings'], s['leq'], s['median'], s['l90'], s['peak']), (2, 47.4, 45.0, 40.0, 50.0))
        self.assertIsNone(sp.sound_stats([{'sound': None}, {}]))

    def test_weightings_are_not_averaged(self):
        s = sp.sound_stats([self.row('1', 40.0), self.row('2', 50.0, 'C')])
        self.assertEqual(s['weighting'], 'mixed: A, C')
        self.assertNotIn('leq', s)

    def test_no_old_value_no_held_maximum_no_program(self):
        s = sp.Sound([])
        s.start()
        s.join(5)
        self.assertIsNone(s.latest())                                                    # no program: nothing, and no error
        s._latest = (time.monotonic(), {'db': 40.0})
        self.assertIsNotNone(s.latest())
        s._latest = (time.monotonic() - 10, {'db': 40.0})
        self.assertIsNone(s.latest())
        s = sp.Sound(['echo', '{"time":"t","level_db":60.0,"weighting":"A","max_hold":true}'])
        s.start()
        s.join(5)
        self.assertIsNone(s.latest())


class Sampling(unittest.TestCase):
    def test_igpu_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for card, labels in (("card1", ["vddgfx"]), ("card4", ["vddgfx", "vddnb"])):
                dev = root / 'class' / 'drm' / card / 'device'
                write(dev / 'vendor', '0x1002\n')
                for i, lab in enumerate(labels):
                    write(dev / 'hwmon' / 'hwmon1' / f'in{i}_label', lab + '\n')
                write(dev / 'hwmon' / 'hwmon1' / 'power1_average', '1000000\n')
            self.assertEqual([c[0].split(':')[1] for c in sp.amd_cards(root)], ['card1'])

    def test_sample_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            proc, sysr = d / 'proc', d / 'sys'
            fake_proc(proc, 100)
            fake_sys(sysr)
            nv = d / 'nvidia-smi'
            write(nv, '#!/bin/sh\nwhile true; do echo "0, 00000000:01:00.0, 180.5, 90, 15000, 55, 47, 2610, 3105, 10501, 285.0, 0x0000000000000004"; sleep 0.05; done\n')
            nv.chmod(0o755)
            slm = d / 'slm'
            write(slm, '#!/bin/sh\necho "not json"\ni=0; while true; do i=$((i+1)); echo "{\\"time\\":\\"t$i\\",\\"level_db\\":41.5,\\"weighting\\":\\"A\\",\\"max_hold\\":false}"; sleep 0.05; done\n')
            slm.chmod(0o755)
            out = d / 'system-r1.jsonl'
            smp = sp.Sampler(str(out), 100, interval=0.05, pss_every=2, proc=proc, sys_root=sysr, nvidia_cmd=[str(nv)], sound_cmd=[str(slm)])
            th = threading.Thread(target=smp.run)
            th.start()
            for e in range(2000000, 12000000, 1000000):
                time.sleep(0.08)
                write(sysr / 'class' / 'powercap' / 'intel-rapl:0' / 'energy_uj', f'{e}\n')
            smp.halt.set()
            th.join(10)
            head, rows = sp.load(out)
            self.assertEqual(head['amd'][0].split(':')[1], 'card1')
            self.assertEqual(len(head['amd']), 1)                      # the NVIDIA card0 and the connector are not AMD
            last = rows[-1]
            amd = [g for g in last['gpu'] if g['name'].startswith('amd')][0]
            self.assertEqual((amd['w'], amd['busy'], amd['temp']), (215.0, 73, 61.0))
            self.assertEqual((amd['junction'], amd['mem_temp'], amd['sclk_mhz'], amd['w_cap']), (84.0, 78.0, 2350.0, 300.0))
            nvr = [g for g in last['gpu'] if g['name'].startswith('nvidia')][0]
            self.assertEqual((nvr['sclk_mhz'], nvr['sclk_max_mhz'], nvr['w_cap'], nvr['reasons']), (2610.0, 3105.0, 285.0, 4))
            self.assertEqual((amd['fan_rpm'], amd['fan_pct'], nvr['fan_pct']), (1850, 60.0, 47.0))
            self.assertTrue(any(g['name'].startswith('nvidia:0') and g['w'] == 180.5 for g in last['gpu']))
            self.assertEqual(set(last['procs']), {'server', 'engine', 'front', 'pi', 'build'})
            self.assertTrue(any(r['procs']['engine']['pss'] == 300 for r in rows))   # 300*1024 kB
            self.assertTrue(any(r['procs']['engine']['pss'] is None for r in rows))  # not every sample
            self.assertEqual((last['sound']['db'], last['sound']['weighting']), (41.5, 'A'))
            self.assertIsNotNone(smp.sound.proc.poll())                              # the meter is free again
            self.assertEqual(last['mem']['used'], 40000)
            self.assertTrue(any(r['cpu_w'] for r in rows))
            # a run's phases next to it give joules per token
            write(d / 'results' / 'r1' / 'phases.jsonl', json.dumps({'history': [{'engine_generated': 520, 'output_tokens': 518}, {'output_tokens': 480}]}))
            idle = d / 'idle.jsonl'
            write(idle, json.dumps({'start': 0}) + '\n' + ''.join(json.dumps({'t': i, 'dt': 1, 'cpu_w': w}) + '\n' for i, w in enumerate((1.0, 2.0, 3.0))))
            self.assertNotIn('J/tok', sp.report({'r1': str(out)}))                    # no idle minute, no figure
            with open(d / 'results' / 'r1' / 'phases.jsonl') as f:
                hist = f.read()
            write(d / 'results' / 'r1' / 'phases.jsonl', ''.join(json.dumps({'t': r['t'], 'state': 'generating'}) + '\n' for r in rows) + hist)
            text = sp.report({'r1': str(out)}, str(idle))
            self.assertIn('base draw of 2 W', text)
            self.assertIn('generated tokens | 1000', text)
            self.assertRegex(text, r'J/tok\*\*\\\* \| \d+\.\d\d \|')                       # two decimals
            self.assertIn('amd:card1', text)
            self.assertIn('utilisation % peak | 73', text)
            self.assertIn('junction C peak | 84', text)
            self.assertIn('clock MHz lowest while busy | 2350', text)
            self.assertIn('held down (NVIDIA reasons) | 100.0', text)
            self.assertIn('fan RPM peak | 1850', text)
            self.assertIn('sound level dB average (Leq) | 41.5', text)

    def test_a_failed_reading_of_the_energy_counter_does_not_stop_the_sampler(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            fake_proc(d / 'proc', 100)
            fake_sys(d / 'sys')
            f = d / 'sys/class/powercap/intel-rapl:0/energy_uj'
            smp = sp.Sampler(str(d / 'o.jsonl'), 100, interval=0.05, proc=d / 'proc', sys_root=d / 'sys', nvidia_cmd=['true'], sound_cmd=['true'])
            th = threading.Thread(target=smp.run)
            th.start()
            time.sleep(0.4)
            write(f, '')                                                            # read as nothing for a moment
            time.sleep(0.2)
            write(f, '9000000\n')
            time.sleep(0.3)
            alive = th.is_alive()
            smp.halt.set()
            th.join(10)
            self.assertTrue(alive)
            w = [r['cpu_w'] for r in sp.load(d / 'o.jsonl')[1]]
            self.assertIn(None, w[1:-1])
            self.assertIsNotNone(w[-1])

    def test_rapl_unreadable(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pc = d / 'class' / 'powercap' / 'intel-rapl:0'
            write(pc / 'name', 'package-0\n')
            (pc / 'energy_uj').mkdir(parents=True)                      # reading it fails like a root-only file
            files, note = sp.rapl_files(d)
            self.assertEqual(files, [])
            self.assertIn('not readable', note)


if __name__ == '__main__':
    unittest.main()
