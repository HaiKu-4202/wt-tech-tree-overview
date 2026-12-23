# -*- coding: utf-8 -*-
# Mirror all tech-tree vehicle thumbnails locally so the tree loads instantly (no per-image network latency).
import json, os, time, http.client, threading
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'tt')
os.makedirs(OUT, exist_ok=True)
HOST = 'wtvehiclesapi.duckdns.org'
PREFIX = '/assets/techtrees/'

d = json.load(open(os.path.join(ROOT, 'data', 'merged.json'), encoding='utf-8'))
ids = set()
for n, nd in d['nations'].items():
    for b, bd in nd['branches'].items():
        for v in bd['vehicles']:
            ids.add(v['id'].lower())
ids = sorted(ids)
print('unique ids:', len(ids), flush=True)

local = threading.local()
def conn():
    c = getattr(local, 'c', None)
    if c is None:
        c = http.client.HTTPSConnection(HOST, timeout=25)
        local.c = c
    return c

def drop():
    try: local.c.close()
    except Exception: pass
    local.c = None

def fetch(i):
    dst = os.path.join(OUT, i + '.png')
    if os.path.exists(dst) and os.path.getsize(dst) > 100:
        return (i, 'cached')
    for attempt in range(10):
        try:
            c = conn()
            c.request('GET', PREFIX + i + '.png', headers={'User-Agent': 'Mozilla/5.0', 'Connection': 'keep-alive'})
            r = c.getresponse()
            data = r.read()
            if r.status == 200:
                if data[:8] == b'\x89PNG\r\n\x1a\n' and len(data) > 100:
                    open(dst, 'wb').write(data)
                    return (i, 'ok')
                return (i, 'bad')
            if r.status == 404:
                return (i, '404')
            time.sleep(1.2 + attempt * 0.4)        # 429 / 5xx -> back off
        except Exception:
            drop()
            time.sleep(0.5 + attempt * 0.2)
    return (i, 'err')

t0 = time.time()
stats = {}
missing = []
done = 0
with ThreadPoolExecutor(max_workers=24) as ex:
    futs = [ex.submit(fetch, i) for i in ids]
    for f in as_completed(futs):
        i, st = f.result()
        stats[st] = stats.get(st, 0) + 1
        if st in ('404', 'bad', 'err'):
            missing.append(i)
        done += 1
        if done % 300 == 0:
            print('progress', done, '/', len(ids), stats, '%.0fs' % (time.time() - t0), flush=True)

json.dump(sorted(missing), open(os.path.join(ROOT, 'data', 'tt_missing.json'), 'w', encoding='utf-8'))
print('DONE', stats, 'missing', len(missing), '%.0fs' % (time.time() - t0), flush=True)
