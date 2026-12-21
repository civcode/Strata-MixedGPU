#!/usr/bin/env python3
"""Run one 0153 token probe (copy of 0149-tokens-runner.py; every probe replays 0145 serial-trace inputs, copied to out/handoff-0153/serial-trace/replay.json) in a transient user service (SendSIGKILL=no).

Pass RUN_DIR CONFIG; start only after the previous run's after-run check is normal.
"""
import json
import os
import runpy
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path


if sys.argv[1:2] == ['--server']:
    # The vanilla server's last-resort kill paths must not force-kill an engine.
    subprocess.Popen.kill = subprocess.Popen.terminate
    sys.argv = sys.argv[2:]
    sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent.parent))
    server = runpy.run_path(sys.argv[0])
    token_path = os.environ.get('STRATA_0153_TOKENS')
    if token_path:
        eng = server['StrataEngine']
        generate = eng.generate
        top_logprobs = server['top_logprobs']

        class RecordedLP(server['LPLines']):
            def __init__(self, owner):
                super().__init__(owner)
                self.raw = []

            def append(self, item):
                self.raw.append(item)
                super().append(item)

        def record(self, ids, max_new, sampling, *args, **kwargs):
            stream = generate(self, ids, max_new, sampling, *args, **kwargs)
            if top_logprobs(sampling or {}) is None:
                yield from stream
                return
            tokens = []
            try:
                for token in stream:
                    if token is not None:
                        tokens.append(token)
                    yield token
            finally:
                with open(token_path, 'a', encoding='utf-8') as f:
                    print(json.dumps({'prompt': list(ids), 'tokens': tokens, 'lp': self.lp_lines.raw}), file=f)

        generate.__globals__['LPLines'] = RecordedLP
        eng.generate = record
    sys.exit(server['main']())

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set
import phase_tps

out, config = (Path(arg).resolve() for arg in sys.argv[1:])
name = config.stem
out.mkdir(parents=True, exist_ok=True)


def guard():
    since = None
    while True:
        time.sleep(1)
        try:
            full = next(s for s in Path('/proc/pressure/memory').read_text().splitlines() if s.startswith('full '))
            value = float(next(x.split('=')[1] for x in full.split() if x.startswith('avg10=')))
        except (OSError, StopIteration, ValueError):
            since = None
            continue
        now = time.monotonic()
        if value < 40:
            since = None
        elif since is None:
            since = now
        elif now - since >= 10:
            (out / 'pressure-stop.txt').write_text(f'PSI full avg10 {value:.2f}%; sent SIGINT\n')
            os.kill(os.getpid(), signal.SIGINT)
            return


original_ready = bench_set.ready


def ready(*args, **kwargs):
    try:
        return original_ready(*args, **kwargs)
    except KeyboardInterrupt:
        raise bench_set.Interrupted('interrupted during startup') from None


bench_set.ready = ready
# Use the same server as bench_set.served, with cooperative shutdown even on error paths.
original_popen = subprocess.Popen


def popen(args, *p, **kw):
    if list(args[1:2]) == [str(root / 'serve/server.py')]:
        args = [args[0], str(Path(__file__).resolve()), '--server', *args[1:]]
        if probes:
            kw['env']['STRATA_0153_TOKENS'] = str(out / 'tokens.jsonl')
    return original_popen(args, *p, **kw)


def replay_tokens(url, key):
    """Use quick-suite prompts, replaying the serial conversation inputs verbatim on the pipeline."""
    import urllib.request

    sys.path.insert(0, str(root / 'tools'))
    suite = runpy.run_path(str(root / 'tools/strata_bench.py'))['Suite']
    scope = suite.run_chat.__globals__
    reference = out.parent / 'serial-trace' / 'replay.json'
    expected = None if name == 'serial-trace' else iter(json.loads(reference.read_text()))
    saved = []
    real_chat = scope['chat']
    urlopen = urllib.request.urlopen

    def with_logprobs(req, *args, **kwargs):
        if isinstance(req, urllib.request.Request) and req.data and req.full_url.endswith('/v1/chat/completions'):
            body = json.loads(req.data)
            body.update(logprobs=True, top_logprobs=5)
            req = urllib.request.Request(req.full_url, data=json.dumps(body).encode(), headers=dict(req.header_items()))
        return urlopen(req, *args, **kwargs)

    def chat(base, key, messages, max_tokens, think, tools=None):
        current = {'messages': messages, 'max_tokens': max_tokens, 'tools': tools}
        if expected is not None:
            current = next(expected)
        else:
            saved.append(json.loads(json.dumps(current)))  # the suite extends the same message list each turn
        result = real_chat(base, key, current['messages'], current['max_tokens'], True, tools=current['tools'])
        if result['err'] or not result['pieces']:
            raise RuntimeError(f'token replay failed: {result["err"]}')
        return result

    scope['chat'] = chat
    urllib.request.urlopen = with_logprobs
    try:
        s = suite(url, key, 262144, 1, True)
        s.nonce = '0144-greedy'   # as 0145's probes (the inputs come from replay.json)
        s.run_chat()
        if len(s.agent_session(0)) != scope['AGENT_TURNS'] + 1:
            raise RuntimeError('incomplete agent token replay')
    finally:
        urllib.request.urlopen = urlopen
    if expected is None:
        reference.write_text(json.dumps(saved) + '\n')


probe_only = os.environ.get('PROBE_ONLY') == '1'
probes = name.endswith('-trace') and not name.startswith('smoke')


def quick(name, cfg, args, res, sdma_on, checkout):
    def client(url, env):
        cmd = [bench_set.python(), str(root / 'tools/strata_bench.py'), '--url', url,
               '--config', str(cfg), *args, '--out', str(res)]
        rc = 0 if probe_only else bench_set.wait(subprocess.Popen(cmd, cwd=root, env=env))
        if not rc and probes:
            collector = stop = None
            if name.endswith('-util-trace'):
                collector, stop, _ = phase_tps.start_collector(url + '/metrics', str(out / 'phase_samples.jsonl'), 0.1)
            try:
                replay_tokens(url, json.loads(cfg.read_text()).get('api_key') or '')
            except KeyboardInterrupt:
                raise bench_set.Interrupted('interrupted during token replay') from None
            except Exception as exc:
                print(f'token replay failed: {exc}', file=sys.stderr)
                return 2
            finally:
                if collector is not None:
                    stop.set()
                    collector.join()
        return rc

    return bench_set.served(name, cfg, res, sdma_on, client, checkout)


subprocess.Popen = popen
bench_set.quick_served = quick
threading.Thread(target=guard, daemon=True).start()
sys.argv = ['bench_set.py', '--out', str(out), '--serve-from-checkout', '--tool', 'quick',
            '--no-thp', name, '--sysprobe', '--bench=--runs 1 --long --think', f'{name}={root}:{config}']
rc = bench_set.main()
if rc:
    sys.exit(rc)
summary = (out / 'summary.md').read_text()
sys.exit(0 if f'| {name} | 0 |' in summary else 2)
