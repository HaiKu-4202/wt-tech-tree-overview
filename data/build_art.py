# -*- coding: utf-8 -*-
# Zero-dependency art builder:
#   1) chroma-key the oil-painting montage, split into 4 figures, re-lay them out on an equal grid
#   2) procedural waving-flag GIFs with smooth 40-step shading and large, slow cloth waves
import zlib, struct, math, os, base64, json, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'assets', 'raw')
OUT = os.path.join(ROOT, 'assets')
os.makedirs(OUT, exist_ok=True)

NATS = ['usa','germany','ussr','britain','japan','china','italy','france','sweden','israel']

# ---------------- PNG decode (8-bit RGB/RGBA, non-interlaced) ----------------
def png_decode(path):
    d = open(path, 'rb').read()
    assert d[:8] == b'\x89PNG\r\n\x1a\n'
    pos = 8; idat = b''; w = h = None; ct = None; bd = None
    while pos < len(d):
        ln = struct.unpack('>I', d[pos:pos+4])[0]; typ = d[pos+4:pos+8]
        data = d[pos+8:pos+8+ln]
        if typ == b'IHDR':
            w, h, bd, ct, comp, filt, inter = struct.unpack('>IIBBBBB', data)
            assert bd == 8 and inter == 0, (bd, inter)
        elif typ == b'IDAT':
            idat += data
        elif typ == b'IEND':
            break
        pos += 12 + ln
    raw = zlib.decompress(idat)
    ch = {0:1, 2:3, 3:1, 4:2, 6:4}[ct]
    stride = w * ch
    out = bytearray(h * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]; p += 1
        line = bytearray(raw[p:p+stride]); p += stride
        if f == 1:
            for i in range(ch, stride): line[i] = (line[i] + line[i-ch]) & 255
        elif f == 2:
            for i in range(stride): line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i-ch] if i >= ch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i-ch] if i >= ch else 0
                b = prev[i]; c = prev[i-ch] if i >= ch else 0
                pp = a + b - c
                pa, pb, pc = abs(pp-a), abs(pp-b), abs(pp-c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        out[y*stride:(y+1)*stride] = line
        prev = line
    return w, h, ch, out

def png_encode(path, w, h, rgba, level=9):
    def chunk(typ, data):
        c = struct.pack('>I', len(data)) + typ + data
        return c + struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff)
    raw = bytearray()
    stride = w*4
    for y in range(h):
        raw.append(0)
        raw += rgba[y*stride:(y+1)*stride]
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(bytes(raw), level)) + chunk(b'IEND', b'')
    open(path, 'wb').write(png)

# ---------------- figures: chroma key -> split 4 -> normalize -> equal-height PNGs ----------------
FIG_H = 400   # output height of every figure (px)
POSTER = 12   # RGB posterize step (smaller PNG, invisible on a dimmed background)

def key_image(path):
    """Return (w,h,alpha,RGB) with soft chroma key + green despill."""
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
        if e > 8 and g > m:          # despill green fringe
            g = m + min(g - m, 8)
        alpha[i] = a
        rgb[i*3] = r; rgb[i*3+1] = g; rgb[i*3+2] = b
    return w, h, alpha, rgb

def find_runs(occ, min_gap=10, min_len=30):
    runs = []
    start = None
    for x in range(len(occ)):
        if occ[x] and start is None:
            start = x
        elif not occ[x] and start is not None:
            runs.append([start, x])
            start = None
    if start is not None:
        runs.append([start, len(occ)])
    # merge runs separated by small gaps
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < min_gap:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    # drop tiny noise runs
    merged = [r for r in merged if r[1] - r[0] >= min_len]
    return merged

def process_figures(nat):
    src = os.path.join(RAW, nat + '_figures_oil.png')
    w, h, alpha, rgb = key_image(src)
    # column occupancy
    occ = [0]*w
    for x in range(w):
        c = 0
        for y in range(h):
            if alpha[y*w+x] > 128:
                c += 1
                if c > 2: break
        occ[x] = 1 if c > 2 else 0
    runs = find_runs(occ)
    if len(runs) != 4:
        # fallback: split by quarters, then tighten each quarter
        q = w // 4
        runs = []
        for i in range(4):
            x0, x1 = i*q, (i+1)*q if i < 3 else w
            xs = [x for x in range(x0, x1) if occ[x]]
            if xs: runs.append([min(xs), max(xs)+1])
            else: runs.append([x0, x1])
    # per-figure crop boxes (top = first opaque row, bottom = canvas bottom)
    crops = []
    for (x0, x1) in runs:
        top = h
        for y in range(h):
            row = y*w
            found = False
            for x in range(x0, x1):
                if alpha[row+x] > 128:
                    found = True; break
            if found:
                top = y; break
        # trim top rows with < 2 opaque pixels to avoid dust
        crops.append((x0, top, x1, h))
    # normalise all 4 figures to the same pixel height FIG_H (alpha-aware box downscale)
    outs = []
    sizes = []
    for k, (x0, y0, x1, y1) in enumerate(crops):
        pad = 4
        x0 = max(0, x0 - pad); x1 = min(w, x1 + pad)
        cw = x1 - x0; chh = y1 - y0
        th = FIG_H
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
        dst = os.path.join(OUT, 'fig_%s_%d.png' % (nat, k))
        png_encode(dst, tw, th, out)
        outs.append(dst); sizes.append((tw, th, os.path.getsize(dst)))
    # keep a combined strip for reference (4 figures on equal grid, 960x300)
    return outs, sizes

def process_strip(nat, tw=1200, th=300):
    """Also bake a 4-equal-column strip: each column same width, figure bottom-aligned & same height."""
    figs = [png_decode(os.path.join(OUT, 'fig_%s_%d.png' % (nat, k))) for k in range(4)]
    colw = tw // 4
    strip = bytearray(tw*th*4)
    fh = th - 6
    for k, (fw, fh0, fch, fpx) in enumerate(figs):
        ratio = fh / fh0
        fw2 = int(fw * ratio)
        if fw2 > colw - 8:
            ratio = (colw - 8) / fw
            fw2 = colw - 8
            fh2 = int(fh0 * ratio)
        else:
            fh2 = fh
        ox = k*colw + (colw - fw2)//2
        oy = th - fh2 - 4
        # nearest-neighbour resize into strip (only for preview/reference)
        for y in range(fh2):
            sy = min(fh0-1, y*fh0//fh2)
            for x in range(fw2):
                sx = min(fw-1, x*fw//fw2)
                si = (sy*fw+sx)*4; di = ((oy+y)*tw + ox+x)*4
                a = fpx[si+3]
                if a == 0: continue
                strip[di] = fpx[si]; strip[di+1] = fpx[si+1]; strip[di+2] = fpx[si+2]; strip[di+3] = a
    dst = os.path.join(OUT, 'strip_' + nat + '.png')
    png_encode(dst, tw, th, strip, 6)
    return dst

# ---------------- GIF encoder ----------------
def lzw_encode(min_code_size, indices):
    clear = 1 << min_code_size; eoi = clear + 1
    out = bytearray(); acc = 0; nbits = 0
    code_size = min_code_size + 1
    next_code = eoi + 1
    def emit(code):
        nonlocal acc, nbits
        acc |= code << nbits; nbits += code_size
        while nbits >= 8:
            out.append(acc & 255); acc >>= 8; nbits -= 8
    emit(clear)
    dict_ = {bytes([i]): i for i in range(clear)}
    cur = b''
    for px in indices:
        nxt = cur + bytes([px])
        if nxt in dict_:
            cur = nxt
        else:
            emit(dict_[cur])
            dict_[nxt] = next_code; next_code += 1
            if next_code > (1 << code_size) and code_size < 12:
                code_size += 1
            if next_code >= 4096:
                emit(clear); dict_ = {bytes([i]): i for i in range(clear)}
                next_code = eoi + 1; code_size = min_code_size + 1
            cur = bytes([px])
    if cur: emit(dict_[cur])
    emit(eoi)
    if nbits: out.append(acc & 255)
    return bytes(out)

def write_gif(path, w, h, palette, frames, delay=9):
    n = len(palette)
    bits = max(2, (n-1).bit_length())
    gct_size = 1 << bits
    pal = list(palette) + [(0,0,0)]*(gct_size-n)
    d = bytearray(b'GIF89a')
    d += struct.pack('<HHBBB', w, h, 0xF0 | (bits-1), 0, 0)
    for (r,g,b) in pal: d += bytes((r,g,b))
    d += b'\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00'
    for fr in frames:
        d += b'\x21\xF9\x04\x04' + struct.pack('<H', delay) + b'\x00\x00'
        d += b'\x2C' + struct.pack('<HHHH', 0, 0, w, h) + b'\x00'
        mcs = max(2, bits)
        d += bytes([mcs])
        comp = lzw_encode(mcs, fr)
        for i in range(0, len(comp), 255):
            blk = comp[i:i+255]; d += bytes([len(blk)]) + blk
        d += b'\x00'
    d += b'\x3B'
    open(path, 'wb').write(bytes(d))

# ---------------- flag geometry ----------------
def star5(px, py, cx, cy, R):
    dx = px-cx; dy = py-cy
    r = math.hypot(dx, dy)
    if r > R: return False
    th = math.atan2(dy, dx) + math.pi/2
    k = th % (2*math.pi/5)
    bound = R*math.cos(math.pi/5)/math.cos(k-math.pi/5)
    return r <= bound

def in_tri(px, py, ax, ay, bx, by, cx, cy):
    d1 = (px-bx)*(ay-by)-(ax-bx)*(py-by)
    d2 = (px-cx)*(by-cy)-(bx-cx)*(py-cy)
    d3 = (px-ax)*(cy-ay)-(cx-ax)*(py-ay)
    neg = (d1<0) or (d2<0) or (d3<0); pos = (d1>0) or (d2>0) or (d3>0)
    return not (neg and pos)

USA_STARS = []
for rr in range(9):
    n = 6 if rr % 2 == 0 else 5
    for i in range(n):
        ux = 0.4*((i+0.5)/6 if rr % 2 == 0 else (i+1)/6)
        vy = 0.538*((rr+0.5)/9)
        USA_STARS.append((ux, vy))
CN_SMALL = [(0.30,0.10),(0.36,0.20),(0.36,0.33),(0.30,0.43)]

def flag_color(nat, u, v, W, H):
    x = u*W; y = v*H
    if nat == 'usa':
        if u < 0.4 and v < 0.538:
            for (su, sv) in USA_STARS:
                if star5(x, y, su*W, sv*H, H*0.030): return (255,255,255)
            return (60,59,110)
        return (179,25,66) if int(v*13) % 2 == 0 else (255,255,255)
    if nat == 'germany':
        return (0,0,0) if v < 1/3 else ((221,0,0) if v < 2/3 else (255,206,0))
    if nat == 'ussr':
        if star5(x, y, 0.10*W, 0.22*H, H*0.10): return (255,215,0)
        return (205,0,0)
    if nat == 'britain':
        diag = min(abs(y - x*H/W), abs(y - (W-x)*H/W)) / math.sqrt(1+(H/W)**2)
        if abs(x-W/2) < W*0.06 or abs(y-H/2) < H*0.10: return (200,16,46)
        if abs(x-W/2) < W*0.10 or abs(y-H/2) < H*0.16: return (255,255,255)
        if diag < H*0.045: return (200,16,46)
        if diag < H*0.10: return (255,255,255)
        return (1,33,105)
    if nat == 'japan':
        return (188,0,45) if math.hypot(x-W/2, y-H/2) < H*0.30 else (255,255,255)
    if nat == 'china':
        if star5(x, y, 0.17*W, 0.25*H, H*0.15): return (255,222,0)
        for (su, sv) in CN_SMALL:
            if star5(x, y, su*W, sv*H, H*0.05): return (255,222,0)
        return (222,41,16)
    if nat == 'italy':
        return (0,140,69) if u < 1/3 else ((255,255,255) if u < 2/3 else (205,33,42))
    if nat == 'france':
        return (0,35,149) if u < 1/3 else ((255,255,255) if u < 2/3 else (237,41,57))
    if nat == 'sweden':
        if 0.25 < u < 0.375 or 0.40 < v < 0.60: return (254,204,0)
        return (0,106,167)
    if nat == 'israel':
        if 0.125 < v < 0.25 or 0.75 < v < 0.875: return (0,56,184)
        R = H*0.22; cx = W/2; cy = H/2
        up = in_tri(x,y, cx,cy-R, cx-R*0.866,cy+R*0.5, cx+R*0.866,cy+R*0.5)
        dn = in_tri(x,y, cx,cy+R, cx-R*0.866,cy-R*0.5, cx+R*0.866,cy-R*0.5)
        if up != dn: return (0,56,184)
        return (255,255,255)
    return (128,128,128)

BASE_COLORS = {
 'usa': [(179,25,66),(255,255,255),(60,59,110)],
 'germany': [(0,0,0),(221,0,0),(255,206,0)],
 'ussr': [(205,0,0),(255,215,0)],
 'britain': [(1,33,105),(255,255,255),(200,16,46)],
 'japan': [(255,255,255),(188,0,45)],
 'china': [(222,41,16),(255,222,0)],
 'italy': [(0,140,69),(255,255,255),(205,33,42)],
 'france': [(0,35,149),(255,255,255),(237,41,57)],
 'sweden': [(0,106,167),(254,204,0)],
 'israel': [(255,255,255),(0,56,184)],
}

FLAG_PNG = os.path.join(ROOT, 'data', 'flags_png')

def flag_tex_map(nat):
    """Rasterised vector flag (1040x260) -> 520x130 map of base-colour indices."""
    w, h, ch, px = png_decode(os.path.join(FLAG_PNG, nat + '.png'))
    bases = BASE_COLORS[nat]
    TW, TH = FLAG_W, FLAG_H
    cmap = bytearray(TW*TH)
    for y in range(TH):
        for x in range(TW):
            sr = sg = sb = 0
            for dy in (0, 1):
                row = (y*2+dy)*w
                for dx in (0, 1):
                    i = (row + x*2 + dx)*ch
                    sr += px[i]; sg += px[i+1]; sb += px[i+2]
            r = sr/4.0; g = sg/4.0; b = sb/4.0
            best = 0; bd = 1e18
            for k, (br, bg, bb) in enumerate(bases):
                d = (r-br)*(r-br) + (g-bg)*(g-bg) + (b-bb)*(b-bb)
                if d < bd: bd = d; best = k
            cmap[y*TW+x] = best
    return cmap

SHADES = 40            # 40 brightness steps per base colour -> smooth, no visible bands
FLAG_W, FLAG_H = 520, 130
FLAG_FRAMES = 20       # 20 frames x 100 ms = 2.0 s per loop (slow, smooth)
FLAG_DELAY = 10

def make_flag(nat, W=FLAG_W, H=FLAG_H, frames=FLAG_FRAMES, delay=FLAG_DELAY):
    bases = BASE_COLORS[nat]
    palette = []
    for (r,g,b) in bases:
        for s in range(SHADES):
            # wider brightness range (0.44x shadow .. 1.12x highlight) so folds stay visible on solid-color flags
            f = 0.44 + 0.68*(s/(SHADES-1))
            palette.append((min(255,int(r*f)), min(255,int(g*f)), min(255,int(b*f))))
    cmap = flag_tex_map(nat)    # accurate vector artwork baked by headless browser
    TW, TH = FLAG_W, FLAG_H
    K = 2*math.pi*1.65          # waves across the length (spatial freq -> time loop stays seamless)
    AMP = 0.24                  # vertical wave amplitude (fraction of flag height)
    TWO_PI = 2*math.pi
    frs = []
    for t in range(frames):
        ph0 = TWO_PI * t / frames
        idxs = bytearray(W*H)
        # per-column precomputed phase & envelope (hoist pinned, fly end swings widest)
        cols = []
        for xx in range(W):
            u = xx / W
            A = 0.26 + 0.74*u
            ku = K*u - ph0
            cols.append((u, A, ku))
        for yy in range(H):
            v = yy / H
            row = yy*W
            vterm = 0.55*math.sin(TWO_PI*0.8*v + 0.5)   # fabric diagonal undulation
            vbend = 0.85*v                              # vertical stripes bend in an S curve
            vshade = 0.14*math.sin(TWO_PI*v + 0.9)
            for xx in range(W):
                u, A, ku = cols[xx]
                p = ku + vterm
                # vertical fold wave (integer harmonics -> 100% seamless loop)
                w = 0.78*math.sin(p) + 0.22*math.sin(2*p + 0.6)
                stretch = 1.0 + 0.20*u*math.cos(p)      # cloth perspective: stripes compress & expand
                vv = 0.5 + (v - AMP*A*w - 0.5)/stretch
                if vv < 0.0: vv = 0.0
                elif vv > 0.999: vv = 0.999
                # horizontal sway + curvature -> vertical tricolours (FR/IT) visibly ripple too
                uu = u - 0.065*A*math.sin(p + vbend)
                if uu < 0.0: uu = 0.0
                elif uu > 0.999: uu = 0.999
                tx = int(uu*(TW-1) + 0.5)
                ty = int(vv*(TH-1) + 0.5)
                ci = cmap[ty*TW + tx]
                # fold lighting tied to wave slope + second harmonic
                sh = 0.50 + 0.50*(0.80*math.cos(p) + 0.24*math.cos(2*p + 0.6) + vshade)
                if sh < 0.0: sh = 0.0
                elif sh > 1.0: sh = 1.0
                idxs[row+xx] = ci*SHADES + int(sh*(SHADES-1))
        frs.append(idxs)
    dst = os.path.join(OUT, 'flag_' + nat + '.gif')
    write_gif(dst, W, H, palette, frs, delay=delay)
    return dst

if __name__ == '__main__':
    import sys
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    t0 = time.time()
    if what in ('all', 'fig'):
        for n in NATS:
            outs, sizes = process_figures(n)
            print('fig', n, sizes, flush=True)
        print('fig done %.1fs' % (time.time()-t0), flush=True)
    if what in ('all', 'flag'):
        for n in NATS:
            t1 = time.time()
            p = make_flag(n)
            print('flag', n, round(os.path.getsize(p)/1024), 'KB', '%.1fs' % (time.time()-t1), flush=True)
