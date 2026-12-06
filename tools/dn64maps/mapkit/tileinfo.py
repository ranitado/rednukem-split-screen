"""Tile sizes (Build size, the size the game maps textures with): ROM tiles from the private catalogue
(..\\newepisode-shared\\tiles\\index.csv, if present), new-episode tiles from their PNG in
assets/newepisode/<group>/textures/ (times the "scale" option of textures.json)."""
import csv
import json
import os
import struct

_HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(_HERE, '..', '..', '..'))
CATALOGUE = os.path.normpath(os.path.join(REPO, '..', 'newepisode-shared', 'tiles', 'index.csv'))
ASSETS = os.path.join(REPO, 'assets', 'newepisode')

_sizes = None


def _png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    return struct.unpack('>II', head[16:24])


def sizes():
    global _sizes
    if _sizes is not None:
        return _sizes
    s = {}
    if os.path.exists(CATALOGUE):
        with open(CATALOGUE) as f:
            for r in csv.DictReader(f):
                s[int(r['picnum'])] = (int(r['width']), int(r['height']))
    if os.path.isdir(ASSETS):
        for group in os.listdir(ASSETS):
            d = os.path.join(ASSETS, group, 'textures')
            if not os.path.isdir(d):
                continue
            opts = {}
            jf = os.path.join(ASSETS, group, 'textures.json')
            if os.path.exists(jf):
                opts = json.load(open(jf))
            for fn in os.listdir(d):
                if fn.lower().endswith('.png') and fn.split('_')[0].isdigit():
                    t = int(fn.split('_')[0])
                    o = dict(opts.get('*', {}))
                    o.update(opts.get(str(t), {}))
                    k = int(o.get('scale', 1))
                    w, h = _png_size(os.path.join(d, fn))
                    s[t] = (w * k, h * k)
    _sizes = s
    return s


def tile_size(picnum, default=(64, 64)):
    return sizes().get(picnum, default)


_uscale = None


def u_scale(picnum):
    """The DN64 renderer's horizontal tile scale (globaltilescale.x in RT_SetTileGlobals): Build width / width
    stored in the ROM for ROM tiles (from the catalogue); 1 for new-episode tiles (20000 and up) and unknown
    tiles.  Wall texture U = 32 * (xpanning + 8 * xrepeat) / u_scale is stored in an int16."""
    global _uscale
    if _uscale is None:
        _uscale = {}
        if os.path.exists(CATALOGUE):
            with open(CATALOGUE) as f:
                for r in csv.DictReader(f):
                    try:
                        w, rw = int(r['width']), int(r['rom_width'])
                    except (KeyError, ValueError):
                        continue
                    if w > 0 and rw > 0:
                        _uscale[int(r['picnum'])] = w / float(rw)
    if picnum >= 20000:
        return 1.0
    return _uscale.get(picnum, 1.0)


_stored = None


def stored_scale(picnum):
    """(Build width / stored width, Build height / stored height): how many Build texels one stored texel
    covers.  ROM tiles: from the catalogue (many 128x128 walls are stored at 64x64); 1, 1 for new-episode tiles
    (the PNG is the texture) and unknown tiles."""
    global _stored
    if picnum >= 20000:
        return 1.0, 1.0
    if _stored is None:
        _stored = {}
        if os.path.exists(CATALOGUE):
            with open(CATALOGUE) as f:
                for r in csv.DictReader(f):
                    try:
                        w, h, rw, rh = int(r['width']), int(r['height']), int(r['rom_width']), int(r['rom_height'])
                    except (KeyError, ValueError):
                        continue
                    if w > 0 and h > 0 and rw > 0 and rh > 0:
                        _stored[int(r['picnum'])] = (w / float(rw), h / float(rh))
    return _stored.get(picnum, (1.0, 1.0))


_category = None


def category(picnum):
    """The catalogue's category of a ROM tile ('prop', 'screen', 'sign', ...; '' if none or unknown)."""
    global _category
    if _category is None:
        _category = {}
        if os.path.exists(CATALOGUE):
            with open(CATALOGUE) as f:
                for r in csv.DictReader(f):
                    try:
                        _category[int(r['picnum'])] = r.get('category') or ''
                    except (KeyError, ValueError):
                        continue
    return _category.get(picnum, '') if picnum < 20000 else ''


U_MAX = 1023        # (xpanning + 8 * xrepeat) / u_scale must stay at or below this (int16 U = 32 * that)


def wall_u(walls, i):
    """Largest (xpanning + 8 * xrepeat) / u_scale over the textures drawn on wall i (built wall records)."""
    w = walls[i]
    checks = [(w['picnum'], w['xpanning'])]
    if w['cstat'] & 16:
        checks.append((w['overpicnum'], w['xpanning']))
    if w['cstat'] & 2 and w['nextwall'] >= 0:
        nw = walls[w['nextwall']]
        checks.append((nw['picnum'], nw['xpanning']))
    return max((xpan + 8 * w['xrepeat']) / u_scale(pic) for pic, xpan in checks)
