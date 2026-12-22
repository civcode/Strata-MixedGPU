"""phase_probe.py (decode speed per phase from the server's telemetry) and bench_set.py --tool pi."""
import http.server, json, os, sys, tempfile, threading, unittest
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import phase_probe  # noqa: E402
import bench_set  # noqa: E402


def poll(t, phase, gen, el, state='generating'):
    return dict(t=t, state=state, phase=phase, generated=gen, elapsed_s=el)


class Segments(unittest.TestCase):
    def test_phases_and_boundaries(self):
        polls = [poll(0, None, None, 1, 'reading'),
                 poll(1, 'thinking', 10, 2), poll(2, 'thinking', 110, 3), poll(3, 'thinking', 210, 4),
                 poll(4, 'writing a tool call: write', 300, 5),       # crosses the change: left out
                 poll(5, 'writing a tool call: write', 480, 6), poll(6, 'writing a tool call: write', 660, 7),
                 poll(7, 'tool call complete', 670, 8),
                 poll(8, 'thinking', 5, 0.5)]                          # a new request
        segs = phase_probe.segments(polls)
        self.assertEqual(segs, [('thinking', 200, 2, 0.0), ('tool call', 360, 2, 0.0)])

    def test_report_runs_apart(self):
        a = [poll(i, 'thinking', 100 * i, i) for i in range(6)]
        b = [poll(i, 'thinking', 110 * i, i) for i in range(6)]
        text = phase_probe.report({'r1': (a, []), 'r2': (b, [])}, 2.0)
        self.assertIn('| tok/s while writing (as the telemetry script) | 100.0 | 110.0 |', text)
        self.assertIn('10.0%', text)


class Stalls(unittest.TestCase):
    def test_stall_and_new_request_by_id(self):
        polls = [poll(0, 'thinking', 0, 1), poll(1, 'thinking', 100, 2), poll(2, 'thinking', 100, 3),
                 poll(3, 'thinking', 200, 4)]
        for p in polls:
            p['last_done'] = 'a'
        polls.append(dict(poll(4, 'thinking', 300, 5), last_done='b'))   # another request finished: a boundary
        self.assertEqual(phase_probe.segments(polls), [('thinking', 200, 3, 1.0)])
        st = phase_probe.phase_stats(phase_probe.segments(polls), 1.0)['thinking']
        self.assertEqual((st['writing'], st['tok_s'], st['stalled']), (100.0, 66.7, 1.0))


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = {'live': {'state': 'generating', 'phase': 'thinking', 'generated': 5, 'elapsed_s': 1},
                'requests': [{'prompt_read': 1000, 'prompt_ms': 500, 'drafts_offered': 10, 'drafts_accepted': 7}]}
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


class Pi(unittest.TestCase):
    def test_agent_dir_port(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'src').mkdir()
            (d / 'src' / 'models.json').write_text('{"providers":{"strata":{"baseUrl":"http://127.0.0.1:8096/v1"}}}')
            (d / 'src' / 'sessions').mkdir()
            out = bench_set.pi_agent_dir(d / 'src', d / 'dst', 8099)
            self.assertIn('127.0.0.1:8099/v1', (out / 'models.json').read_text())
            self.assertFalse((out / 'sessions').exists())
            self.assertIn('8096', (d / 'src' / 'models.json').read_text())   # the user's own is unchanged

    def test_agent_copy_local_sources(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src = d / 'home' / '.pi' / 'agent'
            src.mkdir(parents=True)
            (src / 'models.json').write_text('{"baseUrl":"http://127.0.0.1:8096/v1"}')
            mine = {"packages": ["../../workspace/pkg-a", {"source": "../../workspace/pkg-b"}, "npm:pi-foo"],
                    "skills": ["./skills/x"], "theme": "dark"}
            (src / 'settings.json').write_text(json.dumps(mine))
            out = bench_set.pi_agent_dir(src, d / 'tmp' / 'pi-agent', 8099, full=True)
            got = json.loads((out / 'settings.json').read_text())
            self.assertEqual(got['packages'][0], str(d / 'home' / 'workspace' / 'pkg-a'))
            self.assertEqual(got['packages'][1]['source'], str(d / 'home' / 'workspace' / 'pkg-b'))
            self.assertEqual(got['packages'][2], 'npm:pi-foo')
            self.assertEqual(got['skills'], [str(out / 'skills' / 'x')])   # inside the agent folder: the copy's
            self.assertEqual(json.loads((src / 'settings.json').read_text()), mine)   # the user's own unchanged

    def test_pi_session_time_limit(self):
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{srv.server_address[1]}'
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'bin').mkdir()
            (d / 'bin' / 'pi').write_text('#!/bin/sh\necho "{\\"cwd\\": \\"$(pwd)\\", \\"dir\\": \\"$PI_CODING_AGENT_DIR\\"}"\n'
                                          'sleep 300\n')
            (d / 'bin' / 'pi').chmod(0o755)
            (d / 'agent').mkdir()
            (d / 'agent' / 'models.json').write_text('{"baseUrl":"http://localhost:1234/v1"}')
            (d / 'tpl' / 'docs').mkdir(parents=True)
            (d / 'tpl' / 'docs' / 'x.md').write_text('x')
            res = d / 'res'
            res.mkdir()
            old_served, old_path = bench_set.served, os.environ['PATH']
            bench_set.served = lambda name, cfg, res_, sdma, client, root=None: client(url, dict(os.environ))
            os.environ['PATH'] = f"{d / 'bin'}:{old_path}"
            try:
                rc = bench_set.pi_session('x', d / 'c.json', res, False, 'build it', d / 'tpl', d / 'agent', 0.05, [],
                                          work_base=d / 'base')
            finally:
                bench_set.served, os.environ['PATH'] = old_served, old_path
                srv.shutdown()
            self.assertEqual(rc, 0)
            run = json.loads((res / 'pi-run.json').read_text())
            self.assertTrue(run['time_limit_reached'])
            first = json.loads((res / 'pi.jsonl').read_text().splitlines()[0])
            # fixed paths outside the result folder while pi runs (its system prompt names them, report 0156) ...
            self.assertEqual(first['cwd'], str(d / 'base' / 'work'))
            self.assertEqual(first['dir'], str(d / 'base' / 'pi-agent'))
            # ... then the project moves into the result folder and the agent copy is deleted
            self.assertTrue((res / 'work' / 'docs' / 'x.md').exists())
            self.assertFalse((res / 'work').is_symlink())
            self.assertFalse((d / 'base' / 'work').exists())
            self.assertFalse((d / 'base' / 'pi-agent').exists())
            polls, hist = phase_probe.load(res / 'phases.jsonl')
            self.assertTrue(polls and hist)


    def test_pi_session_refuses_a_left_folder(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'agent').mkdir()
            (d / 'agent' / 'models.json').write_text('{"baseUrl":"http://localhost:1234/v1"}')
            (d / 'base' / 'pi-agent').mkdir(parents=True)   # left by an earlier run
            with self.assertRaises(SystemExit):
                bench_set.pi_session('x', d / 'c.json', d / 'res', False, 'go', None, d / 'agent', 0.01, [],
                                     work_base=d / 'base')
            self.assertTrue((d / 'base' / 'pi-agent').exists())   # not deleted: not this run's


if __name__ == '__main__':
    unittest.main()


class Reading(unittest.TestCase):
    def test_bins_and_html(self):
        hist = [{'prompt_read': 500, 'prompt_ms': 1000}, {'prompt_read': 20000, 'prompt_ms': 5000},
                {'prompt_read': 30000, 'prompt_ms': 6000}, {'prompt_read': 200000, 'prompt_ms': 50000}]
        b = phase_probe.reading_bins(hist)
        self.assertEqual(b[0][:3], ['<1K', 1, 500.0])
        self.assertEqual(b[3][:3], ['16-64K', 2, 4500.0])
        self.assertEqual(b[5][:3], ['128K+', 1, 4000.0])

    def test_live_reads(self):
        def rd(t, pos, el, mean=None, done='a'):
            return dict(t=t, state='reading', prompt_read=pos, prompt_total=50000, elapsed_s=el, prefill_mean=mean,
                        last_done=done)
        polls = [rd(0, 8000, 0.1), rd(1, 8000, 1.1), rd(2, 24384, 2.1, 4000.0), rd(3, 40768, 3.1, 4100.0),
                 dict(t=4, state='generating', phase='thinking', generated=1, elapsed_s=4.1, last_done='a'),
                 rd(5, 0, 0.2, done='b')]
        self.assertEqual(phase_probe.live_reads(polls)[0], (50000, 32768, 3, 4100.0))
        b = phase_probe.live_bins(polls)
        self.assertEqual(b[3], ['16-64K', 1, 10922.7, 4100.0])


class ManyPi(unittest.TestCase):
    def test_three_agents_each_in_its_own_folder(self):
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{srv.server_address[1]}'
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'bin').mkdir()
            # agent 2 ends on its own after 1 s with exit 3; the others run until stopped
            (d / 'bin' / 'pi').write_text('#!/bin/sh\necho "{\\"cwd\\": \\"$(pwd)\\"}"\n'
                                          'case "$(pwd)" in *work-2) sleep 1; exit 3;; esac\nsleep 300\n')
            (d / 'bin' / 'pi').chmod(0o755)
            (d / 'agent').mkdir()
            (d / 'agent' / 'models.json').write_text('{"baseUrl":"http://localhost:1234/v1"}')
            res = d / 'res'
            res.mkdir()
            old_served, old_path = bench_set.served, os.environ['PATH']
            bench_set.served = lambda name, cfg, res_, sdma, client, root=None: client(url, dict(os.environ))
            os.environ['PATH'] = f"{d / 'bin'}:{old_path}"
            try:
                rc = bench_set.pi_session('x', d / 'c.json', res, False, 'go', None, d / 'agent', 0.06, [], count=3,
                                          work_base=d / 'base')
            finally:
                bench_set.served, os.environ['PATH'] = old_served, old_path
                srv.shutdown()
            self.assertEqual(rc, 3)
            run = json.loads((res / 'pi-run.json').read_text())
            self.assertEqual([a['agent'] for a in run['agents']], ['1', '2', '3'])
            self.assertIsNotNone(run['agents'][1]['ended_on_its_own_min'])
            self.assertIsNone(run['agents'][0]['ended_on_its_own_min'])
            for i in (1, 2, 3):
                first = json.loads((res / f'pi-{i}.jsonl').read_text().splitlines()[0])
                self.assertEqual(first['cwd'], str(d / 'base' / f'work-{i}'))
                self.assertTrue((res / f'work-{i}').is_dir() and not (res / f'work-{i}').is_symlink())
