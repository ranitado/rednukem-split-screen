"""Objective texture metrics: DN64 ROM tiles vs the new mall textures (numbers only, no pixels are written).

Usage: python texmetrics.py [mall_textures_dir] [newep1.map]
Defaults: this worktree's assets/newepisode/mall/textures and assets/newepisode/maps/newep1.map.
Writes out/texmetrics_ours.csv and out/texmetrics_rom.csv next to this script (numbers only).
The group of each mall texture (surf / sign / sprite) comes from the "grp" field in
assets/newepisode/mall/textures.json; a texture without one falls back to the old guess (transparent ->
sprite, sign-like name -> sign, else surf) and is listed so it gets a grp.

All metrics are computed on the texels as STORED (ROM tiles: the ROM's dimx x dimy, recovered from the
catalogue PNG with the engine's own scaling formula; mall textures: the PNG, textures.json scale 1), on
opaque pixels only (alpha >= 128).

  outline   share of opaque pixels that are near-black (luma < 48) AND sit on a colour edge (a pixel in the
            3x3 around them is >= 80 luma brighter, or transparent)  -> cartoon ink lines
  inkline   share of opaque pixels that are 1-2 px wide near-black LINES (brighter by >= 60 on both sides,
            horizontally or vertically)
  ucol      unique colours after RGB555 quantisation (the N64's own depth; ROM 4-bit tiles are capped at 16)
  entropy   Shannon entropy (bits) of the RGB555 colour histogram (how evenly the colours are used)
  hf        high-frequency noise: RMS of (luma - 3x3 box mean), luma levels 0..255
  hfrac     hf^2 / total luma variance: share of the tile's contrast that is fine grain
  hfconc    share of the high-frequency energy held by the 10% strongest pixels (grain spread evenly ~0.4-0.6;
            energy only on hard drawn edges -> 0.8-1.0)
  sat       mean HSV saturation (0..1)
  flat      largest 4-connected region of one RGB555 colour / opaque pixels
  flat3     share of pixels whose whole 3x3 neighbourhood is one RGB555 colour
  luma      mean luma; lstd = luma standard deviation (global contrast)
  upx       world (xy) units per stored pixel at the default mapping (16 units per Build texel:
            ROM walls/floors at repeat 8; mall tiles scale 1).  ROM 128x128 walls stored 64x64 = 32.
  upx_map   (mall + ROM tiles used in newep1.map) median world units per stored pixel as actually mapped
"""
import csv
import math
import os
import re
import statistics as st
import struct
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
TILES = r'C:\Users\artur\Documents\Programacion\Dukenukem3DSplitScreen\newepisode-shared\tiles'
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
MALL = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, 'assets', 'newepisode', 'mall', 'textures')
MAP = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, 'assets', 'newepisode', 'maps', 'newep1.map')
GRP_JSON = os.path.join(os.path.dirname(MALL), 'textures.json')
OUT = os.path.join(HERE, 'out')

ROM_SURF = [0, 186, 189, 191, 216, 241, 352, 370, 380, 397, 417, 437, 461, 466, 474, 714, 720, 726, 741, 748, 750,
            754, 757, 763, 764, 767, 771, 790, 801, 814, 815, 821, 843, 857, 866, 870, 1105, 1182, 1189, 1191, 1204,
            1205, 3386, 3394, 3397, 3407, 3416, 3943, 4110, 4151, 4192, 4196, 4201, 4206, 4275, 4277, 4279, 4282,
            4320]
ROM_SIGN = [784, 826, 867, 872, 949, 961, 966, 980, 1042, 1212, 1215, 3391, 3585, 3586, 3587, 3590, 3610, 3760,
            3761, 3770, 4238, 4246, 4376, 4553, 4607]
ROM_SPRITE = [556, 680, 904, 908, 910, 916, 967, 978, 979, 981, 1025, 1026, 1037, 1062, 1222, 1232, 1240, 1343,
              3952, 4232, 4233, 4360, 4372, 4400, 4570]

SIGN_RE = re.compile(r'sign|poster|menu|banner|billboard|bus_ad|neon|directory|bay_\d|graffiti|standee|bays_|'
                     r'facade|marquee|box_office|crt_|tv_|magic_eye|arcade_(duke|pac|space|street)|zoltar')


def rom_index():
    return {int(r['picnum']): r for r in csv.DictReader(open(os.path.join(TILES, 'index.csv')))}


def stored_axis(siz, dim):
    """Indices (into the Build-size PNG) of one sample per stored texel, using the engine's scaling
    tx = dim-1-((siz-x-1)*dim)//siz (RT_TileLoad / DAMETH_N64_SCALED)."""
    if dim >= siz:
        return list(range(siz))
    first = {}
    for x in range(siz):
        tx = dim - 1 - ((siz - x - 1) * dim) // siz
        first.setdefault(tx, x)
    return [first[t] for t in sorted(first)]


def load_rom(p, idx):
    r = idx[p]
    im = np.asarray(Image.open(os.path.join(TILES, 'png', '%d.png' % p)).convert('RGBA'))
    w, h = int(r['width']), int(r['height'])
    rw, rh = int(r['rom_width']), int(r['rom_height'])
    xs, ys = stored_axis(w, rw), stored_axis(h, rh)
    st_im = im[np.ix_(ys, xs)]
    upx = 16.0 * math.sqrt((w / float(len(xs))) * (h / float(len(ys))))
    return st_im, upx, (w, h), (len(xs), len(ys)), r['format']


def metrics(rgba):
    a = rgba[..., 3] >= 128
    n = int(a.sum())
    if n < 16:
        return None
    rgb = rgba[..., :3].astype(np.float64)
    Y = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    H, W = Y.shape
    # neighbourhood max luma (transparent pixels count as "bright" edges for the outline test)
    Yt = np.where(a, Y, 255.0)
    ymax = ndimage.maximum_filter(Yt, size=3, mode='nearest')
    dark = (Y < 48) & a
    outline = dark & (ymax - Y >= 80)
    # thin ink lines: brighter by >= 60 on both sides (1 px), or 2 px wide
    P = np.pad(Yt, 2, mode='edge')

    def sh(dy, dx):
        return P[2 + dy:2 + dy + H, 2 + dx:2 + dx + W]
    L1h = (sh(0, -1) - Y >= 60) & (sh(0, 1) - Y >= 60)
    L1v = (sh(-1, 0) - Y >= 60) & (sh(1, 0) - Y >= 60)
    L2h = ((sh(0, -1) - Y >= 60) & (sh(0, 1) < 48) & (sh(0, 2) - Y >= 60)) | \
          ((sh(0, 1) - Y >= 60) & (sh(0, -1) < 48) & (sh(0, -2) - Y >= 60))
    L2v = ((sh(-1, 0) - Y >= 60) & (sh(1, 0) < 48) & (sh(2, 0) - Y >= 60)) | \
          ((sh(1, 0) - Y >= 60) & (sh(-1, 0) < 48) & (sh(-2, 0) - Y >= 60))
    inkline = dark & (L1h | L1v | L2h | L2v)
    # colours (RGB555)
    q = (rgba[..., 0].astype(np.int32) >> 3) << 10 | (rgba[..., 1].astype(np.int32) >> 3) << 5 | \
        (rgba[..., 2].astype(np.int32) >> 3)
    qv = q[a]
    vals, counts = np.unique(qv, return_counts=True)
    pr = counts / float(n)
    entropy = float(-(pr * np.log2(pr)).sum())
    # high-frequency energy, on pixels whose 3x3 is fully opaque
    full = ndimage.minimum_filter(a.astype(np.uint8), size=3, mode='nearest').astype(bool)
    box = ndimage.uniform_filter(Y, size=3, mode='reflect')
    res = (Y - box)[full]
    hf = float(np.sqrt((res ** 2).mean())) if res.size else 0.0
    r2 = np.sort(res ** 2)[::-1]
    hfconc = float(r2[:max(1, r2.size // 10)].sum() / r2.sum()) if r2.size and r2.sum() > 0 else 1.0
    var = float(Y[a].var())
    hfrac = (hf ** 2) / var if var > 1e-6 else 0.0
    # saturation
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    # flat fill: largest 4-connected region of one colour
    qa = np.where(a, q, -1)
    largest = 0
    for v in vals[np.argsort(-counts)][:24]:          # the largest region is in one of the most used colours
        lab, nl = ndimage.label(qa == v)
        if nl:
            largest = max(largest, int(np.bincount(lab.ravel())[1:].max()))
    Pq = np.pad(qa, 1, mode='edge')
    same = np.ones_like(a)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            same &= Pq[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] == qa
    flat3 = float((same & a).sum()) / n
    return dict(outline=float(outline.sum()) / n, inkline=float(inkline.sum()) / n, ucol=int(len(vals)),
                entropy=entropy, hf=hf, hfrac=hfrac, hfconc=hfconc, sat=float(sat[a].mean()), flat=largest / float(n),
                flat3=flat3, luma=float(Y[a].mean()), lstd=float(Y[a].std()), npx=n,
                transp=1.0 - n / float(a.size))


# ---------------------------------------------------------------------------------------------- map density
def read_map(path):
    b = open(path, 'rb').read()
    ver, x, y, z, ang, sect, nsec = struct.unpack_from('<iiiihhH', b, 0)
    p = 22
    SEC = struct.Struct('<hhiihhhhbBBBhhbBBBBBhhh')
    WAL = struct.Struct('<iihhhhhhbBBBBBhhh')
    SPR = struct.Struct('<iiihhbBBBBBbbhhhhhhhhhh')
    secs = [SEC.unpack_from(b, p + i * 40) for i in range(nsec)]
    p += nsec * 40
    nw, = struct.unpack_from('<H', b, p)
    p += 2
    walls = [WAL.unpack_from(b, p + i * 32) for i in range(nw)]
    p += nw * 32
    ns, = struct.unpack_from('<H', b, p)
    p += 2
    sprs = [SPR.unpack_from(b, p + i * 44) for i in range(ns)]
    return secs, walls, sprs


def map_density(path, tile_dims):
    """tile -> list of world units per stored pixel (geometric mean of the two axes), one per use.
    tile_dims(p) -> ((build w, h), (stored w, h)) or None."""
    secs, walls, sprs = read_map(path)
    out = {}

    def add(p, ux, uy):
        out.setdefault(p, []).append(math.sqrt(ux * uy))
    for s in secs:
        for pic, stat in ((s[12], s[5]), (s[6], s[4])):
            d = tile_dims(pic)
            if d:
                u = 8.0 if stat & 8 else 16.0
                add(pic, u * d[0][0] / d[1][0], u * d[0][1] / d[1][1])
    for i, w in enumerate(walls):
        x, y, p2 = w[0], w[1], w[2]
        L = math.hypot(walls[p2][0] - x, walls[p2][1] - y)
        cstat, pic, opic, xr, yr = w[5], w[6], w[7], w[10], w[11]
        for pp in ((pic, opic) if cstat & (16 | 32) else (pic,)):
            d = tile_dims(pp)
            if d and xr and yr and L > 0:
                add(pp, L / (xr * 8.0) * d[0][0] / d[1][0], 128.0 / yr * d[0][1] / d[1][1])
    for s in sprs:
        cstat, pic, xr, yr = s[3], s[4], s[9], s[10]
        if cstat & 32768:
            continue
        d = tile_dims(pic)
        if d and xr and yr:
            add(pic, xr / 4.0 * d[0][0] / d[1][0], yr / 4.0 * d[0][1] / d[1][1])
    return out


def q(vals, f):
    v = sorted(vals)
    if not v:
        return float('nan')
    k = (len(v) - 1) * f
    lo = int(math.floor(k))
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


KEYS = ['outline', 'inkline', 'ucol', 'entropy', 'hf', 'hfrac', 'hfconc', 'sat', 'flat', 'flat3', 'luma', 'lstd', 'upx']
# direction in which a value looks "cartoon": +1 high is bad, -1 low is bad
BAD = {'outline': 1, 'inkline': 1, 'entropy': -1, 'hf': -1, 'hfrac': -1, 'hfconc': 1, 'sat': 1, 'flat': 1,
       'flat3': 1, 'lstd': 1, 'luma': 1}


def main():
    os.makedirs(OUT, exist_ok=True)
    idx = rom_index()
    rom = {}
    for grp, lst in (('surf', ROM_SURF), ('sign', ROM_SIGN), ('sprite', ROM_SPRITE)):
        for p in lst:
            im, upx, bsz, ssz, fmt = load_rom(p, idx)
            m = metrics(im)
            m.update(upx=upx, grp=grp, fmt=fmt, bsz=bsz, ssz=ssz)
            rom[p] = m
    ours = {}
    import json
    opts = json.load(open(GRP_JSON)) if os.path.exists(GRP_JSON) else {}
    nogrp = []
    for fn in sorted(os.listdir(MALL)):
        mt = re.match(r'^(\d+)_(.+)\.png$', fn)
        if not mt:
            continue
        im = np.asarray(Image.open(os.path.join(MALL, fn)).convert('RGBA'))
        m = metrics(im)
        if m is None:
            continue
        name = mt.group(2)
        grp = opts.get(mt.group(1), {}).get('grp')
        if grp not in ('surf', 'sign', 'sprite'):
            grp = 'sprite' if m['transp'] > 0.05 else ('sign' if SIGN_RE.search(name) else 'surf')
            nogrp.append('%s_%s' % (mt.group(1), name))
        m.update(upx=16.0, grp=grp, name=name, bsz=(im.shape[1], im.shape[0]))
        ours[int(mt.group(1))] = m

    def dims(p):
        if p in ours:
            return (ours[p]['bsz'], ours[p]['bsz'])
        if 0 <= p < 20000 and p in idx and idx[p]['width']:
            r = idx[p]
            w, h = int(r['width']), int(r['height'])
            return ((w, h), (min(w, int(r['rom_width'])), min(h, int(r['rom_height']))))
        return None
    dens = map_density(MAP, dims)
    for p, m in ours.items():
        m['upx_map'] = st.median(dens[p]) if p in dens else float('nan')
        m['uses'] = len(dens.get(p, []))
    rom_used = {p: (st.median(v), len(v)) for p, v in dens.items() if p < 20000}

    # ------------------------------------------------------------------ summary tables
    def summ(rows, k):
        v = [r[k] for r in rows if not (isinstance(r[k], float) and math.isnan(r[k]))]
        return '%8.3f [%7.3f..%7.3f] P10 %7.3f P90 %7.3f' % (st.median(v), min(v), max(v), q(v, .1), q(v, .9)) \
            if v else 'n/a'
    print('Texture metrics: DN64 ROM vs new mall textures\n')
    if nogrp:
        print('NO grp in textures.json (guessed): %s\n' % ', '.join(nogrp))
    print('counts: ROM surf %d, sign %d, sprite %d; ours surf %d, sign %d, sprite %d' % tuple(
        [sum(1 for m in rom.values() if m['grp'] == g) for g in ('surf', 'sign', 'sprite')] +
        [sum(1 for m in ours.values() if m['grp'] == g) for g in ('surf', 'sign', 'sprite')]))
    print('ROM formats in the sample: %s' % sorted(set(m['fmt'] for m in rom.values())))
    for g in ('surf', 'sign', 'sprite'):
        R = [m for m in rom.values() if m['grp'] == g]
        O = [m for m in ours.values() if m['grp'] == g]
        print('\n== group %s  (ROM n=%d, ours n=%d)   median [min..max] P10 P90' % (g, len(R), len(O)))
        for k in KEYS:
            print('  %-8s ROM  %s' % (k, summ(R, k)))
            print('  %-8s OURS %s' % ('', summ(O, k)))
        if g == 'surf':
            print('  %-8s OURS %s   (as mapped in newep1.map)' % ('upx_map', summ([m for m in O if m['uses']],
                                                                                  'upx_map')))
    print('\n== side by side: median (P10-P90) [min-max]')
    for g in ('surf', 'sign', 'sprite'):
        R = [m for m in rom.values() if m['grp'] == g]
        O = [m for m in ours.values() if m['grp'] == g]
        print('-- %s: ROM n=%d | ours n=%d' % (g, len(R), len(O)))
        for k in KEYS + ['upx_map']:
            def f(rows):
                v = [r[k] for r in rows if k in r and r[k] == r[k] and not (k == 'upx_map' and not r.get('uses'))]
                if not v:
                    return '-'
                return '%.3g (%.3g-%.3g) [%.3g-%.3g]' % (st.median(v), q(v, .1), q(v, .9), min(v), max(v))
            print('   %-8s ROM %-38s ours %s' % (k, f(R), f(O)))
    allO = list(ours.values())
    print('\n== ALL ours (n=%d)' % len(allO))
    for k in KEYS[:-1]:
        print('  %-8s OURS %s' % (k, summ(allO, k)))
    print('  %-8s OURS %s' % ('upx_map', summ([m for m in allO if m['uses']], 'upx_map')))

    # ------------------------------------------------------------------ worst 30
    ref = {}
    for g in ('surf', 'sign', 'sprite'):
        R = [m for m in rom.values() if m['grp'] == g]
        ref[g] = {k: (q([m[k] for m in R], .1), st.median([m[k] for m in R]), q([m[k] for m in R], .9),
                      max(1e-6, q([m[k] for m in R], .75) - q([m[k] for m in R], .25))) for k in BAD}
    for p, m in ours.items():
        sc, flags = 0.0, []
        for k, d in BAD.items():
            p10, med, p90, iqr = ref[m['grp']][k]
            if d > 0 and m[k] > p90:
                e = (m[k] - p90) / iqr
            elif d < 0 and m[k] < p10:
                e = (p10 - m[k]) / iqr
            else:
                continue
            e = min(e, 6.0)
            sc += e
            flags.append((e, k))
        if m['grp'] != 'sprite' and m['upx_map'] == m['upx_map'] and m['upx_map'] < 8.0:
            e = (8.0 - m['upx_map']) / 4.0
            sc += e
            flags.append((e, 'dense'))
        m['score'] = sc
        m['flags'] = [k for e, k in sorted(flags, reverse=True)]
    worst = sorted(ours.items(), key=lambda kv: -kv[1]['score'])[:30]
    print('\n== 30 worst mall textures (score = sum over flagged metrics of the distance beyond the ROM group\'s '
          'P90/P10, in ROM IQRs, capped 6 per metric)')
    print('%5s %-26s %-6s %5s  %-44s %5s %5s %5s %5s %5s %4s %5s %5s %4s %4s %5s' % (
        'tile', 'name', 'grp', 'score', 'flags (worst first)', 'outl', 'ink', 'hf', 'hfcon', 'sat', 'flat', 'flat3',
        'luma', 'lstd', 'ent', 'upxM'))
    for p, m in worst:
        print('%5d %-26s %-6s %5.1f  %-44s %5.3f %5.3f %5.1f %5.2f %5.2f %4.2f %5.2f %5.0f %4.0f %4.2f %5.1f' % (
            p, m['name'][:26], m['grp'], m['score'], ','.join(m['flags'])[:44], m['outline'], m['inkline'],
            m['hf'], m['hfconc'], m['sat'], m['flat'], m['flat3'], m['luma'], m['lstd'], m['entropy'], m['upx_map']))
    # flag frequency over all ours
    print('\n== how many mall textures fail each metric vs their ROM group (P90/P10)')
    for k in list(BAD) + ['dense']:
        print('  %-8s %3d / %d' % (k, sum(1 for m in ours.values() if k in m['flags']), len(ours)))
    print('\n== ROM tiles used in newep1.map: median world units per stored pixel as mapped (uses)')
    print('  ' + ', '.join('%d:%.0f(%d)' % (p, u, n) for p, (u, n) in sorted(rom_used.items())))
    # per-texture CSV
    with open(os.path.join(OUT, 'texmetrics_ours.csv'), 'w', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['tile', 'name', 'grp', 'score', 'flags'] + KEYS + ['upx_map', 'uses', 'transp'])
        for p, m in sorted(ours.items()):
            wr.writerow([p, m['name'], m['grp'], round(m['score'], 2), ' '.join(m['flags'])] +
                        [round(m[k], 4) if isinstance(m[k], float) else m[k] for k in KEYS] +
                        [round(m['upx_map'], 1), m['uses'], round(m['transp'], 3)])
    with open(os.path.join(OUT, 'texmetrics_rom.csv'), 'w', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['picnum', 'grp', 'fmt', 'build', 'stored'] + KEYS)
        for p, m in sorted(rom.items()):
            wr.writerow([p, m['grp'], m['fmt'], '%dx%d' % m['bsz'], '%dx%d' % m['ssz']] +
                        [round(m[k], 4) if isinstance(m[k], float) else m[k] for k in KEYS])


if __name__ == '__main__':
    main()
