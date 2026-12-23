# -*- coding: utf-8 -*-
import json, csv, os, math
from collections import defaultdict, Counter

D = os.path.dirname(os.path.abspath(__file__))
api = json.load(open(os.path.join(D, 'all_vehicles.json'), encoding='utf-8'))
wt  = json.load(open(os.path.join(D, 'wtgrind_vehicles.json'), encoding='utf-8'))
A = {v['identifier']: v for v in api}

# ---------- localization ----------
rows = list(csv.reader(open(os.path.join(D, 'units_lang.csv'), encoding='utf-8'), delimiter=';'))
LANG = {}
for r in rows[1:]:
    if len(r) > 20:
        key = r[0].split('/')[-1]
        LANG[key] = {'zh': r[10], 'en': r[1], 'zh_tw': r[19]}

MANUAL = {
 'atomic_pchela_usa': ('Pchela 无人机(核)', 'Pchela UAV (Nuclear)'),
 'atomic_pchela_ussr': ('Pchela 无人机(核)', 'Pchela UAV (Nuclear)'),
 'atomic_pchela_lazer_usa': ('Pchela 激光无人机(核)', 'Pchela Laser UAV (Nuclear)'),
 'atomic_pchela_lazer_ussr': ('Pchela 激光无人机(核)', 'Pchela Laser UAV (Nuclear)'),
 'us_atomic_hedgie': ('Hedgie 核火箭炮', 'Hedgie Nuclear Rocket'),
 'ussr_atomic_hedgie': ('Hedgie 核火箭炮', 'Hedgie Nuclear Rocket'),
 'destroyer_heavy_tank_h': ('重型坦克歼击车(测试)', 'Heavy Tank Destroyer (Test)'),
 'sdi_minotaur': ('Minotaur 装甲车', 'Minotaur AFV'),
 'md_bosvark': ('Bosvark 装甲车', 'Bosvark AFV'),
 'md_bosvark_recoiless_rifle': ('Bosvark 无后坐力炮', 'Bosvark Recoilless'),
 'md_bosvark_uparmor': ('Bosvark 重装甲', 'Bosvark Up-armored'),
 'md_bosvark_uparmor_recoiless_rifle': ('Bosvark 重装甲无后坐力炮', 'Bosvark Up-armored Recoilless'),
 'md_btr_80a': ('BTR-80A', 'BTR-80A'),
 'md_btr_80a_projector': ('BTR-80A 火箭炮', 'BTR-80A Projector'),
 'md_btr_80a_uparmor': ('BTR-80A 重装甲', 'BTR-80A Up-armored'),
 'md_btr_80a_uparmor_projector': ('BTR-80A 重装甲火箭炮', 'BTR-80A Up-armored Projector'),
 'md_flarakrad': ('Flarakrad 防空车', 'Flarakrad SPAA'),
 'md_flarakrad_uparmor': ('Flarakrad 重装甲', 'Flarakrad Up-armored'),
 'md_m53_59': ('M53/59 自行高炮', 'M53/59 SPAA'),
 'md_m53_59_rocket': ('M53/59 火箭型', 'M53/59 Rocket'),
 'md_m53_59_uparmor': ('M53/59 重装甲', 'M53/59 Up-armored'),
 'md_m53_59_uparmor_rocket': ('M53/59 重装甲火箭型', 'M53/59 Up-armored Rocket'),
 'md_tgdgb_m40_lv': ('TGDGB M40 LV', 'TGDGB M40 LV'),
 'md_tgdgb_m40_lv_uparmor': ('TGDGB M40 LV 重装甲', 'TGDGB M40 LV Up-armored'),
 'md_vickers_mk_11': ('Vickers Mk.11', 'Vickers Mk.11'),
 'md_vickers_mk_11_rearmed': ('Vickers Mk.11 重装型', 'Vickers Mk.11 Rearmed'),
 'md_vickers_mk_11_uparmor': ('Vickers Mk.11 重装甲', 'Vickers Mk.11 Up-armored'),
 'md_vickers_mk_11_uparmor_rearmed': ('Vickers Mk.11 重装甲重装型', 'Vickers Mk.11 Up-armored Rearmed'),
 'md_ystervark_spaa': ('Ystervark 自行高炮', 'Ystervark SPAA'),
 'md_ystervark_spaa_flamer': ('Ystervark 喷火型', 'Ystervark Flamer'),
 'md_ystervark_spaa_uparmor': ('Ystervark 重装甲', 'Ystervark Up-armored'),
 'md_ystervark_spaa_uparmor_flamer': ('Ystervark 重装甲喷火型', 'Ystervark Up-armored Flamer'),
}

ZW = '\u200b\u200c\u200d\u200e\u200f\ufeff\u00a0\u2060'
def clean(s):
    if not s: return s
    for ch in ZW: s = s.replace(ch, '')
    return s.strip()

def names(ident):
    for suf in ('_0', '_shop', '_1', '_2'):
        if ident + suf in LANG:
            L = LANG[ident + suf]
            zh = clean(L['zh']) or clean(L['en']); en = clean(L['en'])
            return zh, en
    if ident in MANUAL:
        return MANUAL[ident]
    pretty = ident.replace('_', ' ').strip()
    return pretty, pretty

# ---------- branch mapping ----------
TYPE2BRANCH = {}
for t in ['tank','light_tank','medium_tank','heavy_tank','tank_destroyer','spaa','lbv','mbv','hbv','exoskeleton']:
    TYPE2BRANCH[t] = 'army'
for t in ['fighter','assault','bomber']:
    TYPE2BRANCH[t] = 'aviation'
for t in ['attack_helicopter','utility_helicopter']:
    TYPE2BRANCH[t] = 'helicopters'
for t in ['ship','destroyer','light_cruiser','heavy_cruiser','battlecruiser','battleship','frigate','submarine']:
    TYPE2BRANCH[t] = 'ships'
for t in ['boat','heavy_boat','barge']:
    TYPE2BRANCH[t] = 'boats'

BR_ZH = {'army':'陆战','aviation':'航空','ships':'海军舰艇','boats':'海防快艇','helicopters':'直升机'}
NAT_ZH = {'usa':'美国','germany':'德国','ussr':'苏联','britain':'英国','japan':'日本','china':'中国','italy':'意大利','france':'法国','sweden':'瑞典','israel':'以色列'}
NAT_ORDER = ['usa','germany','ussr','britain','japan','china','italy','france','sweden','israel']
BR_ORDER = ['army','aviation','ships','boats','helicopters']

# ---------- kind classification ----------
GREATWAR = set(['germ_a7v','germ_beutepanzer_mk_iv','germ_garford_putilov','ussr_garford_putilov',
 'fr_saint_chamond','uk_mark_v','spad_13','fokker_d7','po-2','po-2_nw','zeppelin'])

def classify(v):
    i = v['identifier']
    if v['is_pack']: return 'pack'
    if v['is_premium']: return 'prem'
    if v['squadron_vehicle']: return 'sq'
    if v.get('event'): return 'event'
    if i.endswith('_event') or i in GREATWAR: return 'event'
    if v['on_marketplace']: return 'mkt'
    return 'tt'

# hidden detection for non-premium special & leftover tt
HIDDEN_SUFFIX = ('_tutorial','_promo','_nvidia','_race','_yt_cup_2019','_football','_snowball','_missile_test','_td','_tl','_rb')
HIDDEN_PREFIX = ('md_','nt_','sdi_','atomic_')
def is_hidden_id(i):
    if i.startswith(HIDDEN_PREFIX): return True
    if i.endswith(HIDDEN_SUFFIX): return True
    if i == 'destroyer_heavy_tank_h': return True
    return False

# ---------- load wtgrind layout ----------
WT = {}   # id -> {nation,branch,rank,col,row,req,rp,sl}
BR_META = {}  # (nation,branch) -> {numCols,rankUnlocks}
for n, nd in wt['nations'].items():
    for b, bd in nd['branches'].items():
        BR_META[(n,b)] = {'numCols': bd.get('numCols',1), 'rankUnlocks': bd.get('rankUnlocks',{})}
        for r, arr in bd.get('ranks', {}).items():
            for v in arr:
                nm = v.get('names', {})
                WT[v['id']] = {'nation':n,'branch':b,'rank':int(r),'col':v['col'],'row':v['rowInRank'],
                               'req':v['req'],'rp':v['rp'],'sl':v['sl'],
                               'zh':clean(nm.get('zh','')),'en':clean(nm.get('en',''))}

# ---------- new researchable vehicles ----------
NEW_WITH_REQ = ['cn_vn_20','f_35a','f_35a_finland','f_35a_germany','f_35a_italy','f_35a_japan',
 'f_35a_netherlands','f_35a_raaf','f_35i_adir','fr_destroyer_jurien_de_la_graviere_class_duchaffault',
 'germ_leopard_1a3','germ_sub_type_7c_41','germ_sub_type_9c_40','germ_type148_marder',
 'it_c1_ariete_hitfact_mk2','j_35','jp_destroyer_akizuki1959','jp_mmpm','su_35s',
 'us_cruiser_juneau_class','us_m1134','us_sub_dolphin','us_sub_porpoise','ussr_t_80bv_rm']
NEW_ROOTS = ['p_35a','germ_sub_type_21','germ_sub_type_7','us_sub_cachalot','us_sub_tang']
NEW_TT = set(NEW_WITH_REQ + NEW_ROOTS)

def detail_req(i):
    p = os.path.join(D, 'details', i + '.json')
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8')).get('required_vehicle')
    return None

# Determine nation/branch for new tt from req chain or API country+type
def new_tt_meta(i):
    v = A[i]
    req = detail_req(i)
    if req and req in WT:
        return WT[req]['nation'], WT[req]['branch']
    if req and req in NEW_TT:
        return new_tt_meta(req)
    return v['country'], TYPE2BRANCH.get(v['vehicle_type'],'army')

# ---------- build per nation/branch vehicle lists ----------
# researchable base from WT, enriched with API
vehicles = defaultdict(list)   # (nation,branch) -> list of dict
seen = set()

def base_record(i, kind, rank, col, row, req, name_override=None):
    v = A.get(i, {})
    if name_override:
        zh, en = name_override
    else:
        zh, en = names(i)
    if not zh: zh = en
    if not en: en = zh
    br = [v.get('arcade_br'), v.get('realistic_br'), v.get('simulator_br')]
    # ground vehicles use realistic_ground_br for RB display sometimes; keep standard
    rec = {
        'id': i, 'n': zh, 'e': en, 'r': rank, 'c': col, 'w': row, 'q': req,
        'rp': v.get('req_exp', 0), 'sl': v.get('value', 0), 'br': br,
        'k': kind, 't': v.get('vehicle_type',''), 'g': v.get('ge_cost',0),
        'xm': v.get('exp_mul',1.0), 'mk': 1 if v.get('on_marketplace') else 0,
        'fg': None, 'fhead': None,
    }
    # modification RP from detail if available
    p = os.path.join(D,'details',i+'.json')
    if os.path.exists(p):
        dd = json.load(open(p,encoding='utf-8'))
        rec['m'] = sum(mm.get('req_exp',0) for mm in dd.get('modifications',[]))
    return rec

# 1) researchable from WT
for i, w in WT.items():
    v = A.get(i)
    if not v: continue
    kind = 'tt'
    fb_zh, fb_en = names(i)
    no = (w['zh'] or fb_zh, w['en'] or fb_en)
    rec = base_record(i, kind, w['rank'], w['col'], w['row'], w['req'], name_override=no)
    if v.get('req_exp') is not None: rec['rp'] = v['req_exp']
    if v.get('value') is not None: rec['sl'] = v['value']
    vehicles[(w['nation'], w['branch'])].append(rec)
    seen.add(i)

# patch p-36g to follow p_35a
for rec in vehicles[('usa','aviation')]:
    if rec['id'] == 'p-36g':
        rec['q'] = 'p_35a'

# 2) new researchable
# place roots and with-req; compute col/row after base is in
for i in NEW_TT:
    if i in seen: continue
    n, b = new_tt_meta(i)
    v = A[i]
    rank = v['era']
    req = detail_req(i)
    if i == 'p_35a':
        req = None
    # find placement
    group = vehicles[(n,b)]
    if req:
        # locate req record
        rr = next((x for x in group if x['id']==req), None)
        if rr:
            col = rr['c']
            if rank == rr['r']:
                row = max([x['w'] for x in group if x['r']==rank and x['c']==col], default=-1)+1
            else:
                row = max([x['w'] for x in group if x['r']==rank and x['c']==col], default=-1)+1
        else:
            col = BR_META[(n,b)]['numCols']; row = 0
    else:
        # root: place in a column; for p_35a use col 1 (p-36 line); subs new column
        if i == 'p_35a':
            col = 1
            row = max([x['w'] for x in group if x['r']==rank and x['c']==col], default=-1)+1
            # p-36g will be bumped; handle by shifting p-36g row
        else:
            col = BR_META[(n,b)]['numCols']  # new column at right of researchable
            # find a free column for this root line
            used_cols = set(x['c'] for x in group if x['r']==rank)
            while col in used_cols: col += 1
            row = 0
    rec = base_record(i, 'tt', rank, col, row, req)
    group.append(rec)
    seen.add(i)

# fix p-36g row bump (p_35a inserted at rank2 col1)
usa_av = vehicles[('usa','aviation')]
p35 = next((x for x in usa_av if x['id']=='p_35a'), None)
p36g = next((x for x in usa_av if x['id']=='p-36g'), None)
if p35 and p36g:
    # insert p_35a at top of rank2 col1; shift every existing rank2 col1 vehicle down by 1
    for x in usa_av:
        if x['r']==2 and x['c']==1 and x['id']!='p_35a':
            x['w'] = x['w'] + 1
    p35['c']=1; p35['w']=0; p35['q']=None
    p36g['q']='p_35a'

# 3) special vehicles (prem/pack/sq/event/mkt) + hidden leftovers
for v in api:
    i = v['identifier']
    if i in seen: continue
    kind = classify(v)
    if kind == 'tt':
        # leftover not in WT and not NEW_TT -> hidden
        kind = 'hidden'
    if is_hidden_id(i) and kind in ('tt','event','mkt'):
        # mode variants / legacy always hidden unless premium
        if kind != 'prem' and kind != 'pack':
            kind = 'hidden'
    n = v['country']; b = TYPE2BRANCH.get(v['vehicle_type'],'army')
    rank = v['era']
    rec = base_record(i, kind, rank, 0, 0, None)
    vehicles[(n,b)].append(rec)
    seen.add(i)

# ---------- layout: compute x,y grid coords ----------
KIND_ORDER = {'prem':0,'pack':1,'sq':2,'event':3,'mkt':4,'hidden':5}
SPECIAL_W = 6
out_nations = {}
stats = Counter()

def expand_folders(tt):
    by_rc = defaultdict(list)
    for x in tt:
        x['fg'] = None; x['fhead'] = None
        by_rc[(x['r'], x['c'])].append(x)
    for (r, c), lst in by_rc.items():
        slots = defaultdict(list)
        for x in lst: slots[x['w']].append(x)
        ordered = []
        for slot in sorted(slots.keys()):
            members = slots[slot]
            if len(members) == 1:
                ordered.append(members[0]); continue
            ids = set(m['id'] for m in members)
            remaining = list(members); placed = set(); seq = []; progress = True
            while remaining and progress:
                progress = False
                for m in list(remaining):
                    if (m['q'] not in ids) or (m['q'] in placed):
                        seq.append(m); placed.add(m['id']); remaining.remove(m); progress = True
            seq.extend(remaining)
            head = seq[0]['id']
            for m in seq:
                m['fg'] = f"{r}|{c}|{slot}"
                m['fhead'] = head if m['id'] != head else None
            ordered.extend(seq)
        for idx, x in enumerate(ordered):
            x['w'] = idx

for n in NAT_ORDER:
    branches = {}
    for b in BR_ORDER:
        group = vehicles.get((n,b), [])
        if not group: continue
        meta = BR_META.get((n,b), {'numCols':1,'rankUnlocks':{}})
        numCols = meta['numCols']
        tt = [x for x in group if x['k']=='tt']
        expand_folders(tt)
        if tt: numCols = max(numCols, max(x['c'] for x in tt)+1)
        specials = [x for x in group if x['k']!='tt']
        ranks = sorted(set(x['r'] for x in group))
        researchRows = {r:1 for r in ranks}
        for x in tt:
            researchRows[x['r']] = max(researchRows[x['r']], x['w']+1)
        specialByRank = defaultdict(list)
        for x in specials:
            specialByRank[x['r']].append(x)
        for r in specialByRank:
            specialByRank[r].sort(key=lambda z:(KIND_ORDER.get(z['k'],9), z['n']))
        specialRows = {r: math.ceil(len(specialByRank[r])/SPECIAL_W) if specialByRank[r] else 0 for r in ranks}
        bandH = {r: max(researchRows[r], specialRows[r], 1) for r in ranks}
        rankY = {}; y=0
        for r in ranks:
            rankY[r]=y; y += bandH[r]+1
        for x in tt:
            x['x']=x['c']; x['y']=rankY[x['r']]+x['w']
        for r in ranks:
            for idx,x in enumerate(specialByRank.get(r,[])):
                x['x']=numCols+1+(idx % SPECIAL_W)
                x['y']=rankY[r]+(idx//SPECIAL_W)
        totalW = max([x['x'] for x in group], default=0)+1
        totalH = y
        branches[b] = {'zh':BR_ZH[b],'numCols':numCols,'rankUnlocks':meta['rankUnlocks'],
                       'specialW':SPECIAL_W,'ranks':ranks,'rankY':rankY,'bandH':bandH,
                       'totalW':totalW,'totalH':totalH,'vehicles':group}
        for x in group: stats[x['k']]+=1
    out_nations[n] = {'zh':NAT_ZH[n],'branches':branches}

meta = {'version':'2.63 "Spectre 35"','generated':'2026-12-22',
        'sources':['War Thunder Vehicles API (Sgambe33)','wtgrind.app 科技树布局','gszabi99/War-Thunder-Datamine 语言包','wiki.warthunder.com 研发规则'],
        'total':len(seen),'kindCounts':dict(stats)}
out = {'meta':meta,'nations':out_nations}
json.dump(out, open(os.path.join(D,'merged.json'),'w',encoding='utf-8'), ensure_ascii=False)
print('total vehicles:', len(seen))
print('kind counts:', dict(stats))
# sanity: per nation/branch counts
for n in NAT_ORDER:
    line=[]
    for b in BR_ORDER:
        if b in out_nations[n]['branches']:
            g=out_nations[n]['branches'][b]['vehicles']
            line.append(f"{b}:{len(g)}")
    print(n, ' '.join(line))