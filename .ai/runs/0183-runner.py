#!/usr/bin/env python3
"""Report 0183: live pi sessions on 1+2 and corrected replays (--as-live) on the same config and engines (report 0180's 12-live).

    0183-runner.py live-1|live-2|live-3        10 minutes of pi with the benchmark prompt, recorded into out/handoff-0183/recordings/NAME/
    0183-runner.py early-a|early-b|early-c     the first slice of session-0156a, -b, -c
    0183-runner.py own-1|own-2|own-3           the whole recording of live-1, -2, -3"""
import json, os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
R = here.parents[2]
O = R / 'out/handoff-0183'
EARLY = {'a': ('session-20261222T121205Z.jsonl', 27), 'b': ('session-20261222T125524Z.jsonl', 54), 'c': ('session-20261222T132715Z.jsonl', 41)}

def main(name):
    kind, _, which = name.partition('-')
    if kind not in ('live', 'early', 'own') or which not in ('abc' if kind == 'early' else '123') or not which:
        raise SystemExit(__doc__)
    c = json.loads((R / 'out/handoff-0180/configs/12-live.json').read_text())
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and Path(c['exe']).is_file()
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    cfg = O / 'configs' / f'{name}.json'
    cfg.write_text(json.dumps(c, indent=2) + '\n')
    os.environ['HANDOFF'] = 'handoff-0183'
    if kind == 'live':
        rec = O / 'recordings' / name
        if list(rec.glob('session-*.jsonl')):
            raise SystemExit(f'{name} is recorded already')
        os.environ.update(CONFIG=str(cfg), PI_MINUTES='10', PI_RECORD=str(rec))
        live_hooks()
        sys.argv = [sys.argv[0], 'pi', name]
        runpy.run_path(str(here.with_name('0156-runner.py')), run_name='__main__')
        return
    if kind == 'early':
        f, n = EARLY[which]
        rec, limit = Path(os.environ.get('RECORDINGS', '~/workspace/strata-local-archive/recordings')).expanduser() / f, f' --limit {n}'
        if not rec.is_file():
            raise SystemExit(f'no recording {f}')
    else:
        (rec,), limit = (O / 'recordings' / f'live-{which}').glob('session-*.jsonl'), ''
    os.environ.update(RECORDING=str(rec), REPLAY_ARGS=f'--as-live{limit}')
    sys.argv = [sys.argv[0], 'replay', name]
    runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')

def live_hooks():
    """The phases of a live session measured as in a replay (phase_tps.py), and no sound level meter tools for the agent: the
    recordings of report 0156 did not have them."""
    sys.path.insert(0, str(R / 'mixed_split/tools'))
    import bench_set, phase_probe, phase_tps
    class Sampler(phase_probe.Sampler):
        def start(self):
            super().start()
            self.tps = phase_tps.start_collector(self.url + '/metrics', str(Path(self.out).with_name('phase_samples.jsonl')))
        def stop(self):
            self.tps[1].set()
            self.tps[0].join(timeout=10)
            return super().stop()
    phase_probe.Sampler = Sampler
    copy = bench_set.pi_agent_dir
    def agent_dir(*a, **k):
        dst = copy(*a, **k)
        f = dst / 'mcp.json'
        if f.is_file():
            m = json.loads(f.read_text(encoding='utf-8'))
            gone = [s for s, v in (m.get('mcpServers') or {}).items() if Path(str((v or {}).get('command', ''))).name == 'slm']
            for s in gone:
                del m['mcpServers'][s]
            if gone:
                if f.is_symlink():
                    f.unlink()
                f.write_text(json.dumps(m, indent=2) + '\n', encoding='utf-8')
                print(f'left out of the agent copy: {", ".join(gone)}')
        return dst
    bench_set.pi_agent_dir = agent_dir

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) == 2 else '')
