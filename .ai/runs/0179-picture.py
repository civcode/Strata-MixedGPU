#!/usr/bin/env python3
"""Report 0179: does the picture reader start with the first picture, read it right, and stop when idle?
Draws its own pictures (a coloured square on white); greedy, thinking off.

    0179-picture.py --url URL --out DIR       (writes DIR/picture.json; exit 1 if a step is not as expected)"""
import argparse, base64, json, struct, sys, time, urllib.request, zlib
from pathlib import Path
COLOURS = {'red': (220, 20, 20), 'green': (20, 160, 40), 'blue': (20, 60, 220)}

def png(rgb, w=640, h=480):
    line = lambda y: b'\0' + b''.join(bytes(rgb if 220 <= x < 420 and 140 <= y < 340 else (255, 255, 255)) for x in range(w))
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(map(line, range(h))))) + chunk(b'IEND', b'')

def readers():
    """the picture reader processes: (pid, resident MiB)"""
    out = []
    for p in Path('/proc').glob('[0-9]*'):
        try:
            exe = (p / 'cmdline').read_bytes().split(b'\0')[0].rsplit(b'/', 1)[-1]
            if exe.startswith(b'strata-vision'):
                out.append((int(p.name), next((int(l.split()[1]) // 1024 for l in (p / 'status').read_text().splitlines() if l.startswith('VmRSS')), 0)))
        except OSError:
            pass
    return out

def available():
    return next(int(l.split()[1]) // 1024 for l in open('/proc/meminfo') if l.startswith('MemAvailable'))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', required=True); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--idle', type=float, default=150)
    a = ap.parse_args()
    rows, bad = [], []
    def note(step, ok, **kw):
        rows.append(dict(step=step, ok=ok, readers=readers(), mem_available_mib=available(), **kw))
        print(f'{step}: {"ok" if ok else "NOT AS EXPECTED"} {kw} readers {rows[-1]["readers"]}, MemAvailable {rows[-1]["mem_available_mib"]} MiB', flush=True)
        if not ok:
            bad.append(step)
    def ask(content):
        body = {'model': 'strata', 'messages': [{'role': 'user', 'content': content}], 'temperature': 0, 'max_tokens': 30, 'chat_template_kwargs': {'enable_thinking': False}}
        rq = urllib.request.Request(a.url + '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
        t = time.time()
        with urllib.request.urlopen(rq, timeout=300) as r:
            text = json.loads(r.read())['choices'][0]['message'].get('content') or ''
        return text.strip(), round(time.time() - t, 2)
    def picture(step, colour):
        url = 'data:image/png;base64,' + base64.b64encode(png(COLOURS[colour])).decode()
        text, s = ask([{'type': 'text', 'text': 'Which colour is the square in this picture? One word.'}, {'type': 'image_url', 'image_url': {'url': url}}])
        note(step, colour in text.lower() and bool(readers()), seconds=s, answer=text)
    note('before', not readers())
    text, s = ask('Say hello.')
    note('text only', bool(text) and not readers(), seconds=s)
    picture('first picture (starts the reader)', 'red')
    picture('second picture', 'green')
    time.sleep(a.idle)
    note(f'after {a.idle:g} s without a picture', not readers())
    picture('a picture after the stop', 'blue')
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'picture.json').write_text(json.dumps(rows, indent=1) + '\n')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
