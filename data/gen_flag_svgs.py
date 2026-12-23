# -*- coding: utf-8 -*-
# Generate accurate vector SVGs for all 10 flags (canvas 400x100 == 4:1, shapes drawn with true proportions)
import math, os
D = os.path.dirname(os.path.abspath(__file__))
SVGDIR = os.path.join(D, 'flags_svg')
os.makedirs(SVGDIR, exist_ok=True)

def star_pts(cx, cy, R, rot_deg=0.0, inner=0.382, n=5):
    pts = []
    for k in range(n*2):
        ang = math.radians(-90 + rot_deg + k*180.0/n)
        r = R if k % 2 == 0 else R*inner
        pts.append('%.2f,%.2f' % (cx + r*math.cos(ang), cy + r*math.sin(ang)))
    return ' '.join(pts)

def svg(body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="260" viewBox="0 0 400 100">'
            + body + '</svg>')

FLAGS = {}

# ---------- USA ----------
b = ['<rect width="400" height="100" fill="#b31942"/>']
stripe = 100.0/13
for i in range(1, 13, 2):
    b.append('<rect x="0" y="%.3f" width="400" height="%.3f" fill="#ffffff"/>' % (i*stripe, stripe))
canton_w, canton_h = 160.0, 7*stripe
b.append('<rect x="0" y="0" width="%.2f" height="%.3f" fill="#3c3b6e"/>' % (canton_w, canton_h))
for r in range(9):
    n = 6 if r % 2 == 0 else 5
    cy = canton_h * (r + 0.5) / 9.0
    for i in range(n):
        cx = canton_w * ((i + 0.5)/6.0 if r % 2 == 0 else (i + 1.0)/6.0)
        b.append('<polygon points="%s" fill="#ffffff"/>' % star_pts(cx, cy, 3.15))
FLAGS['usa'] = svg(''.join(b))

# ---------- Germany ----------
FLAGS['germany'] = svg(
    '<rect width="400" height="33.34" fill="#000000"/>'
    '<rect y="33.33" width="400" height="33.34" fill="#dd0000"/>'
    '<rect y="66.66" width="400" height="33.34" fill="#ffce00"/>')

# ---------- USSR ----------
# accurate hammer & sickle paths (from circle-flags, MIT) mapped from 512 grid to the 400x100 canvas
import re
HAMMER = "m90 243l25 25l21-21l115 115l18-18l-115-115l29-29l-44-6z"
SICKLE = "M173 166a93 93 0 0 1 44 40c22 38 16 83-14 100c-22 13-52 7-75-15l-58 53l18 18l42-46c27 24 63 30 90 14c36-21 45-73 20-116a95 95 0 0 0-67-48z"
# emblem bbox in source coords ~ x 75..312, y 166..400 -> fit into our canvas at centre (55,56)
S = 0.30
TX = 55 - 169.5*S
TY = 55 - 264.0*S
ussr = ('<rect width="400" height="100" fill="#cd0000"/>'
        '<path transform="translate(%.2f,%.2f) scale(%.4f)" d="%s" fill="#ffd700"/>' % (TX, TY, S, HAMMER)
        + '<path transform="translate(%.2f,%.2f) scale(%.4f)" d="%s" fill="#ffd700"/>' % (TX, TY, S, SICKLE)
        + '<polygon points="%s" fill="#ffd700"/>' % star_pts(55, 11, 8.5))
FLAGS['ussr'] = svg(ussr)

# ---------- Britain ----------
uk = ['<rect width="400" height="100" fill="#012169"/>', '<g transform="translate(100,0)">']
# white saltire
uk.append('<path d="M0,0 L200,100 M200,0 L0,100" stroke="#ffffff" stroke-width="20" fill="none"/>')
# red saltire (counterchanged look: two offset bands)
uk.append('<path d="M0,0 L200,100" stroke="#c8102e" stroke-width="6.6" fill="none"/>')
uk.append('<path d="M200,0 L0,100" stroke="#c8102e" stroke-width="6.6" fill="none"/>')
# white cross + red cross
uk.append('<rect x="90" y="0" width="20" height="100" fill="#ffffff"/>')
uk.append('<rect x="0" y="40" width="200" height="20" fill="#ffffff"/>')
uk.append('<rect x="93.3" y="0" width="13.4" height="100" fill="#c8102e"/>')
uk.append('<rect x="0" y="43.3" width="200" height="13.4" fill="#c8102e"/>')
uk.append('</g>')
FLAGS['britain'] = svg(''.join(uk))

# ---------- Japan ----------
FLAGS['japan'] = svg('<rect width="400" height="100" fill="#ffffff"/>'
                     '<circle cx="200" cy="50" r="30" fill="#bc002d"/>')

# ---------- China ----------
cn = ['<rect width="400" height="100" fill="#de2910"/>']
big = (66.67, 25.0, 15.0)
cn.append('<polygon points="%s" fill="#ffde00"/>' % star_pts(*big))
for (cx, cy) in [(133.33, 10), (160, 20), (160, 35), (133.33, 45)]:
    rot = math.degrees(math.atan2(big[1]-cy, big[0]-cx)) + 90.0
    cn.append('<polygon points="%s" fill="#ffde00"/>' % star_pts(cx, cy, 5.0, rot))
FLAGS['china'] = svg(''.join(cn))

# ---------- Italy / France ----------
FLAGS['italy'] = svg('<rect width="133.34" height="100" fill="#008c45"/>'
                     '<rect x="133.33" width="133.34" height="100" fill="#ffffff"/>'
                     '<rect x="266.66" width="133.34" height="100" fill="#cd212a"/>')
FLAGS['france'] = svg('<rect width="133.34" height="100" fill="#002395"/>'
                      '<rect x="133.33" width="133.34" height="100" fill="#ffffff"/>'
                      '<rect x="266.66" width="133.34" height="100" fill="#ed2939"/>')

# ---------- Sweden ----------
FLAGS['sweden'] = svg('<rect width="400" height="100" fill="#006aa7"/>'
                      '<rect x="0" y="40" width="400" height="20" fill="#fecc00"/>'
                      '<rect x="115" y="0" width="20" height="100" fill="#fecc00"/>')

# ---------- Israel ----------
il = ['<rect width="400" height="100" fill="#ffffff"/>',
      '<rect x="0" y="9.4" width="400" height="16.2" fill="#0038b8"/>',
      '<rect x="0" y="74.4" width="400" height="16.2" fill="#0038b8"/>']
cx, cy, R = 200.0, 50.0, 23.0
up = [(cx + R*math.cos(math.radians(a)), cy + R*math.sin(math.radians(a))) for a in (-90, 30, 150)]
dn = [(cx + R*math.cos(math.radians(a)), cy + R*math.sin(math.radians(a))) for a in (90, 210, 330)]
for tri in (up, dn):
    pts = ' '.join('%.2f,%.2f' % p for p in tri)
    il.append('<polygon points="%s" fill="none" stroke="#0038b8" stroke-width="4.6"/>' % pts)
FLAGS['israel'] = svg(''.join(il))

NATS = ['usa','germany','ussr','britain','japan','china','italy','france','sweden','israel']
for n in NATS:
    svg_txt = FLAGS[n]
    open(os.path.join(SVGDIR, n + '.svg'), 'w', encoding='utf-8').write(svg_txt)
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;'
            'background:#000;overflow:hidden}svg{display:block}</style></head><body>'
            + svg_txt + '</body></html>')
    open(os.path.join(SVGDIR, n + '.html'), 'w', encoding='utf-8').write(html)
print('svg + html written:', len(NATS))
