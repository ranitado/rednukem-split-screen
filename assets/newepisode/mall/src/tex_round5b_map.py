"""STARLIGHT MALL overhaul, round 5b: the faces of props rebuilt as sectors (MEA-238): the old sprites' own art
(ours, tex_remake_b.py) laid on an opaque ground, so a block's face shows the picture with no see-through texels.
Original and procedural (no ROM pixels), through the overhaul grade (textures.json)."""
import numpy as np
from make_textures import tex, R, NCOL  # noqa: F401
from texlib import *  # noqa: F401,F403
from tex_remake import noise_rgb, nz, streaks
import tex_remake_b as RB


def _ground(w, h, rng, stops, cells=6, streak=0.0):
    """An opaque noisy ground (h, w, 3 floats) between two colours, optionally rain-streaked."""
    c = Canvas(w, h)
    c.put_rgb(noise_rgb(c, rng, stops, cells, 3))
    c.mul(0.94 + 0.1 * nz(c, 3, 2, rng))
    if streak:
        streaks(c, rng, k=streak)
    return c.result()[..., :3].astype(float)


def _on_ground(rgba, ground, y0=0):
    """rgba (h, w, 4) over the ground from row y0; the result opaque."""
    out = np.empty(ground.shape[:2] + (4,), np.uint8)
    g = ground.copy()
    h = rgba.shape[0]
    a = (rgba[..., 3:4] > 0).astype(float)
    g[y0:y0 + h] = rgba[..., :3] * a + g[y0:y0 + h] * (1 - a)
    out[..., :3] = np.clip(g, 0, 255).astype(np.uint8)
    out[..., 3] = 255
    return out


@tex(22707, 'pay_station_column', kind='sign')
def pay_station_column():
    """The garage pay station built into a concrete column (a solid hole floor to ceiling, 192 x 128): the old
    pay station sprite at the foot of a 32x128 face, rain-streaked concrete over it to the ceiling."""
    rng = R(707)
    g = _ground(32, 128, rng, [(0, (96, 96, 92)), (1, (118, 116, 110))], cells=5, streak=0.3)
    lr = np.random.default_rng(707)                     # (concrete grain: spreads the fine detail, gate hfconc)
    g *= (0.93 + 0.14 * lr.random((128, 32)))[..., None]
    g[60:64] *= 0.82                                    # a shadow line over the machine's head
    return _on_ground(RB.pay_station(), g, y0=64)


@tex(22708, 'taco_line_front', kind='sign')
def taco_line_front():
    """TACO TERROR's serving line as a block's face: the old sprite over the kitchen's steel backsplash."""
    rng = R(708)
    g = _ground(128, 40, rng, [(0, (70, 72, 72)), (1, (88, 90, 90))], cells=8)
    return _on_ground(RB.taco_line(), g)


@tex(22709, 'burger_grill_front', kind='sign')
def burger_grill_front():
    """BURGER BLAST's range as a block's face: the old sprite over the kitchen's steel backsplash."""
    rng = R(709)
    g = _ground(128, 40, rng, [(0, (70, 72, 72)), (1, (88, 90, 90))], cells=8)
    return _on_ground(RB.burger_grill(), g)


@tex(22710, 'pizza_oven_front', kind='sign')
def pizza_oven_front():
    """PIZZA PALACE's oven as a block's face: the old sprite over sooty, dark brick (the oven's housing)."""
    rng = R(710)
    g = _ground(64, 48, rng, [(0, (70, 52, 44)), (1, (92, 68, 56))], cells=10)
    for y in range(0, 48, 4):                           # mortar courses, staggered joints
        g[y] *= 0.8
        for x in range((y // 4 % 2) * 4, 64, 8):
            g[y:y + 4, x] *= 0.85
    return _on_ground(RB.pizza_oven(), g)


@tex(22711, 'newsbox_front', kind='sign')
def newsbox_front():
    """The newspaper box as a block's face (32x48): the old sprite's box, its post cut off below it, on its own
    faded blue paint."""
    rng = R(711)
    g = _ground(32, 48, rng, [(0, (70, 84, 108)), (1, (86, 100, 122))], cells=6)
    box = RB.newspaper_box()[:46]
    return _on_ground(box, g)


@tex(22712, 'change_machine_front', kind='sign')
def change_machine_front():
    """ZAP ZONE's token changer as a block's face (FIX-204, 32x64): a dark blue-grey steel cabinet, its backlit
    CHANGE panel dead and yellowed, a bill slot and a dead price window, a coin-return cup at the foot, the paint
    worn to bare steel round the handle and the cup, kicked at the bottom."""
    w, h = 32, 64
    rng = R(712)
    c = Canvas(w, h)
    Y, X = RB.YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (58, 64, 76)), (1, (72, 78, 90))], 6, 3))
    c.mul(0.78, c.mask().rect(0, 0, 2, 64).arr())                      # (the cabinet's edges)
    c.mul(0.7, c.mask().rect(30, 0, 32, 64).arr())
    c.mul(1.1, c.mask().rect(2, 0, 3.2, 64).arr())
    panel = c.mask().rect(4, 4, 28, 15).arr()                           # the backlit header, dead
    c.over((150, 140, 104), panel)
    c.mul(0.8 + 0.25 * RB.nz(c, 5, 2, rng), panel)
    RB._paint_text(c, rng, 'CHANGE', 16, 7, 0.55, 0.5, 0.55, (70, 40, 34), spacing=1.25, flake=0.85)
    c.over((40, 42, 46), c.mask().rect(4, 4, 28, 4.8).arr())           # (the panel's frame)
    c.over((40, 42, 46), c.mask().rect(4, 14.2, 28, 15).arr())
    c.over((24, 26, 28), c.mask().rect(9, 19, 23, 23).arr())           # price window, dead
    c.over((60, 66, 64), c.mask().line([(10, 22.5), (13, 19.5)], 0.5).arr() * 0.5)
    c.over((30, 30, 32), c.mask().rect(10, 27, 22, 29).arr())          # the bill slot
    c.over((96, 100, 108), c.mask().rect(9, 26, 23, 26.8).arr() * 0.6)
    c.over((36, 36, 38), c.mask().rect(13, 32, 19, 34).arr())          # the coin slot
    c.over((110, 112, 116), c.mask().rect(24, 34, 26, 40).arr())       # the door handle, bare steel
    c.over((40, 40, 42), c.mask().rect(24.6, 35, 25.4, 39).arr() * 0.8)
    cup = c.mask().rect(10, 46, 22, 53).arr()                           # the coin-return cup
    c.over((26, 26, 28), cup)
    c.over((118, 120, 124), c.mask().rect(10, 46, 22, 46.8).arr() * 0.7)
    c.over((92, 90, 86), c.mask().rect(13, 51.5, 15, 52.5).arr())      # (one token left in it)
    wear = (RB.nz(c, 14, 3, rng) > 0.72).astype(float) * (1 - panel)
    c.over((104, 106, 110), wear * ((np.abs(X - 25) < 4) & (np.abs(Y - 37) < 6) |
                                    (np.abs(X - 16) < 8) & (np.abs(Y - 50) < 6)).astype(float))
    kick = c.mask().rect(2, 57, 30, 64).arr()                           # kicked and scuffed at the foot
    c.mul(0.82, kick)
    c.over((98, 100, 104), (RB.nz(c, 18, 3, rng) > 0.68).astype(float) * kick * 0.7)
    RB.rust_runs(c, rng, [(12, 53), (20, 54)], length=7, k=0.45, width=0.6)
    RB._sign_wear(c, rng, 0.08, (120, 124, 130), 0.25, 0.25)
    out = c.result()
    out[..., 3] = 255
    return out


def _binary(c, m, h, w, seed, lo=0.35, jit=0.3):
    """c's result with a hard alpha from the coverage m (canvas res), jittered at its edge."""
    out = c.result()
    s = c.ss
    mf = m.reshape(h, s, w, s).mean((1, 3))
    lr = np.random.default_rng(seed)
    out[..., 3] = np.where(mf > lo + jit * lr.random((h, w)), 255, 0)
    return out


@tex(22713, 'asphalt_crack', kind='sprite')
def asphalt_crack():
    """A crack across old asphalt (EXT-234, a floor decal 128x32): a wandering dark split with a branch or two,
    sealed in places with a wider band of shiny black crack filler, crumbled grit along its edges."""
    w, h = 128, 32
    rng = R(713)
    c = Canvas(w, h)
    Y, X = RB.YX(c)
    lr = np.random.default_rng(713)
    pts, y = [], 16.0
    for x in np.linspace(2, 126, 24):
        y = float(np.clip(y + lr.normal(0, 1.6), 6, 26))
        pts.append((float(x), y))
    split = c.mask().line(pts, 1.8).arr()
    br = []
    for (i0, dy) in ((7, -1), (15, 1)):
        px, py = pts[i0]
        b = [(px, py)]
        for k in range(5):
            px += 3.2
            py += dy * (1.4 + lr.random())
            b.append((px, float(np.clip(py, 1, 31))))
        br.append(c.mask().line(b, 1.0).arr())
    seal = c.mask().line(pts[3:11], 3.0).arr()
    ink = np.clip(split + sum(br), 0, 1)
    core = np.clip(ink + seal, 0, 1)
    # (a crumbled asphalt rim round every dark line, so no dark texel touches the transparent ground: a thin dark
    # line against the ground is the ink line the gates refuse; the rim is the lot's asphalt tone, ragged)
    # (and a smear of old crack sealer 8-12 texels wide along it, smooth, so the decal is a band with a split in
    # it rather than a pen line)
    rim = np.clip(RB.blur(RB.dilate(core, 5), 3) * 1.6 - 0.35 * nz(c, 10, 2, rng), 0, 1)
    rim = np.clip(np.maximum(rim, RB.dilate(core, 2)) - core, 0, 1)
    m = np.clip(core + rim, 0, 1)
    c.put_rgb((66, 64, 62))
    c.mul(0.72 + 0.56 * nz(c, 3, 2, rng))                  # (broad patches: worn and patched asphalt)
    c.over((40, 39, 40), np.clip(RB.blur(seal, 4) * 1.3, 0, 1))
    c.over((30, 29, 29), np.clip(RB.blur(ink, 4) * 1.4, 0, 1))     # (soft-edged: no pen line)
    rimf = np.clip(rim - core, 0, 1)
    lum = 0.299 * c.rgb[..., 0] + 0.587 * c.rgb[..., 1] + 0.114 * c.rgb[..., 2]
    lift = np.where((rimf > 0) & (lum < 56), 56.0 / np.maximum(lum, 1.0), 1.0)   # (no dark texel at the edge)
    c.rgb = c.rgb * lift[..., None]
    return _binary(c, m, h, w, 713, lo=0.25, jit=0.15)


@tex(22714, 'stall_paint_faded', kind='sprite')
def stall_paint_faded():
    """A faded stretch of parking stall line (EXT-234, a floor decal 16x128): the white paint worn to a chalky
    grey, gone in patches and along the tyre path, dirt in its grain."""
    w, h = 16, 128
    rng = R(714)
    c = Canvas(w, h)
    Y, X = RB.YX(c)
    band = c.mask().rect(3, 0, 13, 128).arr()
    keep = (nz(c, 10, 3, rng) > 0.38).astype(float)
    keep *= 1 - ((Y > 70) & (Y < 92)).astype(float) * (nz(c, 6, 2, rng) > 0.3)       # (the tyre path)
    c.put_rgb((150, 148, 140))
    c.mul(0.8 + 0.3 * nz(c, 5, 3, rng))
    c.mul(0.8 + 0.25 * (Y / 128.0))
    return _binary(c, band * keep, h, w, 714)
