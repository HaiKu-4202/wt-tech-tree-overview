# -*- coding: utf-8 -*-
import base64, json, os
ROOT = os.path.dirname(os.path.abspath(__file__))
tpl = open(os.path.join(ROOT, 'index_template.html'), encoding='utf-8').read()
data = open(os.path.join(ROOT, 'data', 'merged.json'), encoding='utf-8').read()
json.loads(data)
NATS = ['usa','germany','ussr','britain','japan','china','italy','france','sweden','israel']
def b64(path):
    return base64.b64encode(open(path, 'rb').read()).decode()
art = {}
for n in NATS:
    flag = b64(os.path.join(ROOT, 'assets', 'flag_' + n + '.gif'))
    # Built-in background strip (4 figures in one painting, transparent PNG).
    # Per-slot uploads (IndexedDB) still override it at runtime.
    art[n] = {
        'flag': 'data:image/gif;base64,' + flag,
        'figs': [],
        'strip': 'assets/figs/strip_' + n + '.png',
    }
artjson = json.dumps(art, ensure_ascii=False)
out = tpl.replace('__DATA__', data).replace('__ART__', artjson)
assert '__DATA__' not in out and '__ART__' not in out
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(out)
print('index.html bytes:', len(out.encode('utf-8')))
for n in NATS:
    print(n, 'flagKB', round(len(art[n]['flag'])/1024))
