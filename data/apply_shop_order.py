# -*- coding: utf-8 -*-
# Attach authentic War Thunder tech-tree special-column order (from char/config/shop.blkx)
# to merged.json:
#   non-hidden special (k != 'tt' and k != 'hidden'):
#     sc = visual special column (0 or 1), so = row order within that column for rank r
#   hidden special (k == 'hidden'):
#     (h1, h2, h3) = game-order sort key used only inside the hidden block on the right
import json, os, csv
from collections import defaultdict

D = os.path.dirname(os.path.abspath(__file__))
shop = json.load(open(os.path.join(D, 'shop.blkx'), encoding='utf-8'))
mg = json.load(open(os.path.join(D, 'merged.json'), encoding='utf-8'))

ZW = '\u200b\u200c\u200d\u200e\u200f\ufeff\u00a0\u2060'
def clean(s):
    if not s:
        return s
    for ch in ZW:
        s = s.replace(ch, '')
    return s.strip()

SHORT = {}
SHORT_EN = {}
with open(os.path.join(D, 'units_lang.csv'), encoding='utf-8') as f:
    for row in csv.reader(f, delimiter=';'):
        if len(row) <= 10:
            continue
        key = row[0].split('/')[-1]
        if key.endswith('_shop'):
            zh, en = clean(row[10]), clean(row[1])
            if zh or en:
                SHORT[key[:-5]] = zh or en
            if en:
                SHORT_EN[key[:-5]] = en

def short_name(v):
    i = v['id']
    s = SHORT.get(i)
    if not s and i.lower() != i:
        # units_lang keys are lowercase in most entries; try case-insensitive fallback map lazily
        pass
    return s

N2S = {'usa':'country_usa','germany':'country_germany','ussr':'country_ussr','britain':'country_britain',
       'japan':'country_japan','china':'country_china','italy':'country_italy','france':'country_france',
       'sweden':'country_sweden','israel':'country_israel'}

def leaves(col):
    out = []
    for k, v in col.items():
        if not isinstance(v, dict):
            continue
        sub = [(kk, vv) for kk, vv in v.items()
               if isinstance(vv, dict) and ('rank' in vv or 'rankPosXY' in vv)]
        if sub:
            for kk, vv in sub:
                out.append((kk, vv))
        elif 'rank' in v or 'rankPosXY' in v:
            out.append((k, v))
    return out

SHORT_LOWER = {k.lower(): v for k, v in SHORT.items()}
SHORT_EN_LOWER = {k.lower(): v for k, v in SHORT_EN.items()}

for n, nd in mg['nations'].items():
    for b, bd in nd['branches'].items():
        cols = shop[N2S[n]][b]['range']
        byid = {v['id']: v for v in bd['vehicles']}
        col_leaves = [leaves(col) for col in cols]
        pos = {}
        for ci, lv in enumerate(col_leaves):
            for li, (k, sv) in enumerate(lv):
                if k not in pos:
                    pos[k] = (ci, li, sv)

        # Identify trailing special columns in shop range (for non-helicopter branches)
        sp_cis = []
        if b != 'helicopters':
            for ci in range(len(cols) - 1, -1, -1):
                lv = col_leaves[ci]
                if not lv:
                    break
                ra = sum(1 for _, sv in lv if sv.get('reqAir') == '')
                nontt = sum(1 for k, _ in lv if k in byid and byid[k]['k'] not in ('tt', 'hidden'))
                if ra / len(lv) >= 0.5 or nontt / len(lv) >= 0.6:
                    sp_cis.insert(0, ci)
                else:
                    break

        # short game card names for all special (non-tt) vehicles
        for v in bd['vehicles']:
            if v['k'] != 'tt':
                sn = SHORT.get(v['id']) or SHORT_LOWER.get(v['id'].lower())
                if sn:
                    while sn and (sn[0] in '▃◍␗ ' or 0x1F1E6 <= ord(sn[0]) <= 0x1F1FF):
                        sn = sn[1:].lstrip()
                    if sn:
                        v['sn'] = sn
            if v['k'] != 'tt':
                sne = SHORT_EN.get(v['id']) or SHORT_EN_LOWER.get(v['id'].lower())
                if sne:
                    while sne and (sne[0] in '▃◍␗ ' or 0x1F1E6 <= ord(sne[0]) <= 0x1F1FF):
                        sne = sne[1:].lstrip()
                    if sne:
                        v['sn_en'] = sne

        # ---- non-hidden specials ----
        col_lists = {0: defaultdict(list), 1: defaultdict(list)}  # sc -> rank -> list of (sortKey, v)
        extras_by_rank = defaultdict(list)
        for v in bd['vehicles']:
            if v['k'] == 'tt' or v['k'] == 'hidden':
                continue
            placed = False
            if b == 'helicopters':
                sv = pos[v['id']][2] if v['id'] in pos else {}
                rpx = sv.get('rankPosXY') if sv else None
                if rpx and rpx[0] in (6, 7):
                    sc = 0 if rpx[0] == 6 else 1
                    col_lists[sc][v['r']].append((rpx[1], v))
                    placed = True
            else:
                if v['id'] in pos:
                    ci, li, sv = pos[v['id']]
                    if ci in sp_cis:
                        sc = sp_cis.index(ci)
                        if sc in (0, 1):
                            col_lists[sc][v['r']].append((li, v))
                            placed = True
            if not placed:
                extras_by_rank[v['r']].append(v)

        # build per-rank ordered lists for col 0 and col 1
        ordered = {0: defaultdict(list), 1: defaultdict(list)}
        for r in bd['ranks']:
            for sc in (0, 1):
                items = sorted(col_lists[sc][r], key=lambda t: t[0])
                ordered[sc][r] = [v for _, v in items]
            # distribute non-shop specials into whichever column is shorter (keeps 2 columns balanced)
            ext = sorted(extras_by_rank[r], key=lambda v: ((v['br'][1] if v.get('br') and v['br'][1] is not None else 99), v['n']))
            for v in ext:
                target_sc = 0 if len(ordered[0][r]) <= len(ordered[1][r]) else 1
                ordered[target_sc][r].append(v)
            for sc in (0, 1):
                for so, v in enumerate(ordered[sc][r]):
                    v['sc'] = sc
                    v['so'] = so

        # ---- hidden specials (game-order key, rendered in extra columns to the right) ----
        for v in bd['vehicles']:
            if v['k'] != 'hidden':
                continue
            if v['id'] in pos:
                ci, li, sv = pos[v['id']]
                if b != 'helicopters' and ci in sp_cis:
                    v['h1'], v['h2'], v['h3'] = 0, sp_cis.index(ci), li
                elif b == 'helicopters':
                    rpx = sv.get('rankPosXY') or [6, 0]
                    v['h1'], v['h2'], v['h3'] = 0, max(0, rpx[0] - 6), rpx[1]
                else:
                    v['h1'], v['h2'], v['h3'] = 1, ci, li
            else:
                brv = v['br'][1] if v.get('br') and v['br'][1] is not None else 99
                v['h1'], v['h2'], v['h3'] = 2, int(round(brv * 10)), 0

        # clean stale fields if rerun
        for v in bd['vehicles']:
            if v['k'] == 'tt':
                for f in ('sc', 'so', 'h1', 'h2', 'h3'):
                    v.pop(f, None)
            elif v['k'] == 'hidden':
                v.pop('sc', None); v.pop('so', None)
            else:
                for f in ('h1', 'h2', 'h3'):
                    v.pop(f, None)

mg['meta']['sources'] = [
    'War Thunder Vehicles API (Sgambe33)',
    'wtgrind.app 科技树布局',
    'gszabi99/War-Thunder-Datamine shop.blkx（高级/隐藏载具原生列与顺序）',
    'gszabi99/War-Thunder-Datamine 语言包',
    'wiki.warthunder.com 研发规则',
]
json.dump(mg, open(os.path.join(D, 'merged.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# verification
usa7 = [v for v in mg['nations']['usa']['branches']['army']['vehicles'] if v['r'] == 7 and v['k'] != 'tt' and v['k'] != 'hidden']
c0 = [v['n'] for v in sorted(usa7, key=lambda z: z['so']) if v['sc'] == 0]
c1 = [v['n'] for v in sorted(usa7, key=lambda z: z['so']) if v['sc'] == 1]
print('USA army rank7 col0:', c0)
print('USA army rank7 col1:', c1)
miss_sc = sum(1 for nd in mg['nations'].values() for bd in nd['branches'].values() for v in bd['vehicles']
              if v['k'] not in ('tt', 'hidden') and ('sc' not in v or 'so' not in v))
miss_h = sum(1 for nd in mg['nations'].values() for bd in nd['branches'].values() for v in bd['vehicles']
             if v['k'] == 'hidden' and 'h1' not in v)
print('missing sc/so:', miss_sc, 'missing h1..3:', miss_h)
