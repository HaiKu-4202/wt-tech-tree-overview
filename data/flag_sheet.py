# -*- coding: utf-8 -*-
# crop rasterised flag textures (1040x400 -> 1040x260), build a 2x5 contact sheet 520x130 per flag
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_art import png_decode, png_encode

D = os.path.dirname(os.path.abspath(__file__))
PNG = os.path.join(D, 'flags_png')
NATS = ['usa','germany','ussr','britain','japan','china','italy','france','sweden','israel']
TW, TH = 520, 130

def load_tex(nat):
    w, h, ch, px = png_decode(os.path.join(PNG, nat + '.png'))
    assert w >= 1040 and h >= 260, (nat, w, h)
    # 2x2 box downscale of the top-left 1040x260 region
    out = bytearray(TW*TH*3)
    for y in range(TH):
        for x in range(TW):
            r = g = b = 0
            for dy in (0, 1):
                row = (y*2+dy)*w
                for dx in (0, 1):
                    i = (row + x*2 + dx)*ch
                    r += px[i]; g += px[i+1]; b += px[i+2]
            o = (y*TW + x)*3
            out[o] = r//4; out[o+1] = g//4; out[o+2] = b//4
    return out

if __name__ == '__main__':
    sheet = bytearray(1040*650*4)
    for k, nat in enumerate(NATS):
        tex = load_tex(nat)
        col = k % 2; row = k // 2
        for y in range(TH):
            for x in range(TW):
                si = (y*TW+x)*3
                di = ((row*TH + y)*1040 + col*TW + x)*4
                sheet[di] = tex[si]; sheet[di+1] = tex[si+1]; sheet[di+2] = tex[si+2]; sheet[di+3] = 255
    png_encode(os.path.join(D, 'flag_sheet.png'), 1040, 650, sheet, 6)
    print('sheet written')
