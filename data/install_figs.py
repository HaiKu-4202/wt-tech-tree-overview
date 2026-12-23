# -*- coding: utf-8 -*-
"""Install the newly generated oil-painting portraits as background figures.

Pipeline (mirrors build_art.process_figures):
  green-screen key -> alpha -> crop to subject bbox -> scale to a FIXED height
  (preserving each portrait's own aspect ratio) -> posterise -> assets/fig_<nat>_<k>.png
All 40 portraits share one target height, so every figure reads at the same
visual size in the page background.
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_art import png_decode, png_encode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, 'assets', 'raw', 'gen')
OUT = os.path.join(ROOT, 'assets')
FIG_H = 400          # identical pixel height for every figure
POSTER = 12

NATS = ['usa','germany','ussr','britain','japan','china','italy','france','sweden','israel']

def key_green(path):
    w, h, ch, px = png_decode(path)
    alpha = bytearray(w*h)
    rgb = bytearray(w*h*3)
    for i in range(w*h):
        r = px[i*ch]; g = px[i*ch+1]; b = px[i*ch+2]
        m = r if r > b else b
        e = g - m
        if e <= 22:
            a = 255
        elif e >= 62:
            a = 0
        else:
            a = (62 - e) * 255 // 40
        if e > 8 and g > m:
            g = m + min(g - m, 8)
        alpha[i] = a
        rgb[i*3] = r; rgb[i*3+1] = g; rgb[i*3+2] = b
    return w, h, alpha, rgb

def bbox(alpha, w, h):
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        row = y*w
        for x in range(w):
            if alpha[row+x] > 64:
                if x < x0: x0 = x
                if x > x1: x1 = x
                if y < y0: y0 = y
                if y > y1: y1 = y
    if x1 < 0:
        return None
    return x0, y0, x1+1, y1+1

def resize_crop(alpha, rgb, w, h, box, th):
    x0, y0, x1, y1 = box
    cw = x1 - x0; chh = y1 - y0
    tw = max(8, int(round(cw * th / chh)))
    out = bytearray(tw*th*4)
    sx = cw / tw; sy = chh / th
    for ty in range(th):
        ys = y0 + int(ty*sy); ye = y0 + int((ty+1)*sy)
        if ye <= ys: ye = ys + 1
        for tx in range(tw):
            xs = x0 + int(tx*sx); xe = x0 + int((tx+1)*sx)
            if xe <= xs: xe = xs + 1
            sr = sg = sb = sa = 0
            for y in range(ys, ye):
                base = y*w
                for x in range(xs, xe):
                    a = alpha[base+x]; i = base+x
                    if a:
                        sr += rgb[i*3]*a; sg += rgb[i*3+1]*a; sb += rgb[i*3+2]*a; sa += a
            o = (ty*tw+tx)*4
            if sa > 0:
                q = lambda v: min(255, ((v + POSTER//2)//POSTER)*POSTER)
                out[o] = q(sr//sa); out[o+1] = q(sg//sa); out[o+2] = q(sb//sa)
                a = min(255, sa // ((ye-ys)*(xe-xs)))
                out[o+3] = min(255, ((a + 16)//32)*32) if a < 255 else 255
    return tw, th, out

def main():
    missing = []
    stats = []
    for nat in NATS:
        for k in range(4):
            src = os.path.join(GEN, '%s_%d.png' % (nat, k))
            if not os.path.exists(src):
                missing.append(os.path.basename(src)); continue
            w, h, alpha, rgb = key_green(src)
            bb = bbox(alpha, w, h)
            if not bb:
                missing.append(os.path.basename(src) + ' (no subject)'); continue
            x0, y0, x1, y1 = bb
            tw, th, out = resize_crop(alpha, rgb, w, h, bb, FIG_H)
            dst = os.path.join(OUT, 'fig_%s_%d.png' % (nat, k))
            png_encode(dst, tw, th, out)
            stats.append((nat, k, tw, th, round((x1-x0)/(y1-y0), 3)))
    print('installed', len(stats), 'figures')
    print('missing:', missing if missing else 'none')
    widths = [s[2] for s in stats]
    print('width range:', min(widths), '-', max(widths))
    # per-nation strip sheet for visual review (4 columns)
    CW = 220; CH = 260
    sheet = bytearray(CW*4*CH*len(NATS)*4)
    for r, nat in enumerate(NATS):
        for k in range(4):
            p = os.path.join(OUT, 'fig_%s_%d.png' % (nat, k))
            if not os.path.exists(p): continue
            fw, fh, fch, fpx = png_decode(p)
            sc = min(CW/fw, (CH-6)/fh)
            dw = int(fw*sc); dh = int(fh*sc)
            ox = k*CW + (CW-dw)//2; oy = r*CH + (CH-dh)
            for y in range(dh):
                sy = int(y/sc)
                if sy >= fh: sy = fh-1
                for x in range(dw):
                    sx = int(x/sc)
                    if sx >= fw: sx = fw-1
                    si = (sy*fw+sx)*4; a = fpx[si+3]
                    if a == 0: continue
                    di = ((r*CH+y)*CW*4 + ox+x)*4
                    sheet[di] = fpx[si]; sheet[di+1] = fpx[si+1]; sheet[di+2] = fpx[si+2]; sheet[di+3] = 255
    png_encode(os.path.join(ROOT, 'data', 'figs_sheet.png'), CW*4, CH*len(NATS), sheet, 6)
    print('sheet -> data/figs_sheet.png')

main()
