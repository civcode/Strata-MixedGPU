"""agent_table.py's session time for the same work, and bench_set's --bench value (report 0121)."""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import agent_table  # noqa: E402
import bench_set  # noqa: E402


def run(d, name, rows):
    p = os.path.join(d, name)
    os.makedirs(p)
    with open(os.path.join(p, 'requests.jsonl'), 'w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    return agent_table.load(p)


def row(sha, ttft, gen, rate):
    return dict(sha256=sha, ttft_s=ttft, completion_tokens=gen, decode_tok_s=rate,
                wall_s=ttft + (gen - 1) / rate, prompt_tokens=1000, cached_tokens=0, kind='tool', cycle=0, n=1)


class Normalized(unittest.TestCase):
    def test_same_work_removes_length_difference(self):
        with tempfile.TemporaryDirectory() as d:
            # equal speed, but b generates twice as much: measured time differs, time for the same work does not
            a = run(d, 'a', [row('x', 1.0, 101, 100.0), row('y', 1.0, 51, 100.0)])
            b = run(d, 'b', [row('x', 1.0, 201, 100.0), row('y', 1.0, 101, 100.0)])
            text = agent_table.normalized([a, b])
            same = [l for l in text.splitlines() if l.startswith('| time for the same work')][0]
            cells = [c.strip() for c in same.strip('|').split('|')]
            self.assertEqual(cells[1], cells[2])
            self.assertIn('+0.0%', text)

    def test_faster_decode_shows_positive(self):
        with tempfile.TemporaryDirectory() as d:
            a = run(d, 'a', [row('x', 1.0, 101, 100.0)])
            b = run(d, 'b', [row('x', 1.0, 101, 200.0)])
            self.assertIn('+33.3%', agent_table.normalized([a, b]))

    def test_different_sequences_refused(self):
        with tempfile.TemporaryDirectory() as d:
            a = run(d, 'a', [row('x', 1.0, 10, 100.0)])
            b = run(d, 'b', [row('z', 1.0, 10, 100.0)])
            self.assertIn('not computed', agent_table.normalized([a, b]))


class BenchValue(unittest.TestCase):
    def test_dash_value_joined(self):
        self.assertEqual(bench_set.join_value_options(['--tool', 'session', '--bench', '--scaled', 'a=b:c']),
                         ['--tool', 'session', '--bench=--scaled', 'a=b:c'])

    def test_equals_form_kept(self):
        self.assertEqual(bench_set.join_value_options(['--bench=--max-requests 40']), ['--bench=--max-requests 40'])


if __name__ == '__main__':
    unittest.main()


class FrontEnv(unittest.TestCase):
    def test_wrapper_sets_env_and_execs(self):
        import subprocess
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            real = d / 'front'
            real.write_text('#!/bin/sh\necho "$STRATA_ARENA_PIN_GIB $*"\n')
            real.chmod(0o755)
            args = ['--front-arg', '--front-exe', '--front-exe', 'front', '--x', '1']
            out = bench_set.front_env_wrapper(args, {'STRATA_ARENA_PIN_GIB': '1'}, d, d)
            self.assertEqual(out[:3], ['--front-arg', '--front-exe', '--front-exe'])   # a front-arg pair is kept
            self.assertTrue(out[3].endswith('front-exe.sh'))
            r = subprocess.run([out[3], 'a', 'b c'], capture_output=True, text=True)
            self.assertEqual(r.stdout.strip(), '1 a b c')
