"""STARLIGHT MALL overhaul, round 6b, the user's play-test report 13 ("these textures are very basic, they look like
cartoons", the upper gallery's shopfronts): the shop glass and the shutters' weathering.

    22030 glass_dark           a shop window's pane where no real window cuts the wall (the shopfronts' 'glass' bays):
                               dark smoked glass, no streaks.  Drawn over the interior as a translucent wall sprite,
                               it darkens what lies behind; its grain is the processed CC0 concrete photo (22702) at a
                               low contrast (dust and smears), dirt rising from the sill, a faint grey film at the top
                               (the arcade's light on it), squeegee arcs barely there.  Replaces the ROM's GLASS (503,
                               white diagonal streaks: the cartoon look) on those sprites.
    22031 glass_dark_cracked   the same pane, a stone's impact: a star of cracks and two broken rings.
    22032 glass_dark_broken    the same pane broken: a jagged hole (transparent: the interior plain through it), shards
                               left in the frame, cracks round it.
    22033 shutter_weather_a    a roll-down shutter's weathering, over the ROM's store shutter (3883, by number), sized to
    22034 shutter_weather_b    it: dirt splashed up its foot, rust bleeding from the slat joints, a lock box with a padlock
                               on the bottom rail; b has two dents and more rust.  Opaque marks on transparency (the
                               renderer's alpha is one bit), so the shutter shows between them.

Original and procedural (no ROM pixels); the grain from our processed CC0 tile (LICENSES.txt: the concrete photo)."""
import math
import os
import numpy as np
from PIL import Image
from make_textures import tex, R  # noqa: F401
from texlib import *  # noqa: F401,F403
from tex_remake import YX, nz  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))


def _cc0_luma(w, h, seed):
    """Luminance of the processed CC0 concrete tile (22702), rolled by seed, tiled to w x h, 0..1 around its mean."""
    im = Image.open(os.path.join(HERE, '..', 'textures', '22702_cc0_concrete.png')).convert('RGB')
    a = np.asarray(im, dtype=float).mean(axis=2)
    a = np.roll(np.roll(a, seed * 37 % a.shape[0], 0), seed * 53 % a.shape[1], 1)
    reps = (h // a.shape[0] + 1, w // a.shape[1] + 1)
    a = np.tile(a, reps)[:h, :w]
    a = (a - a.min()) / max(1e-6, a.max() - a.min())
    return a


def _glass_base(w, h, seed):
    """Smoked glass: dark blue-grey, the CC0 grain as dust, dirt from the sill up, a light film at the top."""
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    g = up_(_cc0_luma(w, h, seed), c)
    base = np.array([44.0, 52.0, 58.0])
    rgb = np.ones((c.H, c.W, 3)) * base
    rgb = rgb * (0.86 + 0.28 * g)[..., None]                               # dust, low contrast
    film = np.clip(1.0 - Y / (h * 0.45), 0, 1) ** 2                        # the arcade's light on the top
    rgb = rgb + film[..., None] * np.array([16.0, 17.0, 18.0])
    sill = np.clip((Y - h * 0.72) / (h * 0.28), 0, 1) ** 1.5               # dirt splashed up from the sill
    dirt = stretch(nz(c, 10, 3, rng), 0.35, 0.95)
    rgb = rgb + (sill * dirt)[..., None] * (np.array([70.0, 62.0, 50.0]) - rgb) * 0.55
    # squeegee arcs: two wide, faint, lighter bands
    for (cx, cy, r) in ((w * 0.3, h * 1.1, w * 0.7), (w * 0.78, h * 1.25, w * 0.85)):
        d = np.abs(np.hypot(X - cx, Y - cy) - r)
        rgb = rgb + (np.clip(1 - d / 2.5, 0, 1) * 5.0)[..., None]
    # faint runs down from the top frame
    runs = stretch(nz(c, 30, 2, rng, cy=1), 0.6, 0.95) * np.clip(1.0 - Y / h, 0, 1)
    rgb = rgb * (1 - 0.08 * runs)[..., None]
    c.put_rgb(np.clip(rgb, 0, 255))
    return c, rng, Y, X


def up_(a, c):
    return np.repeat(np.repeat(a, c.ss, 0), c.ss, 1)


@tex(22030, 'glass_dark', kind='sprite')
def glass_dark():
    c, rng, Y, X = _glass_base(128, 128, 3030)
    return c.result()


def _crack(c, rng, x, y, ang, L, width=0.6, step=1.4, jit=0.35):
    pts = [(x, y)]
    for _ in range(int(L / step)):
        ang += rng.uniform(-jit, jit)
        x += math.cos(ang) * step
        y += math.sin(ang) * step
        pts.append((x, y))
    return c.mask().line(pts, width).arr(), pts


def _star(c, rng, cx, cy, n, L, rings):
    m = np.zeros((c.H, c.W))
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.25, 0.25)
        mm, _ = _crack(c, rng, cx, cy, a, L * rng.uniform(0.55, 1.0))
        m = np.maximum(m, mm)
    for r in rings:
        a0 = rng.uniform(0, 2 * math.pi)
        pts = [(cx + r * math.cos(a0 + t * 0.12) * rng.uniform(0.92, 1.08),
                cy + r * math.sin(a0 + t * 0.12) * rng.uniform(0.92, 1.08)) for t in range(int(2 * math.pi / 0.12 * 0.7))]
        m = np.maximum(m, c.mask().line(pts, 0.6).arr())
    return m


@tex(22031, 'glass_dark_cracked', kind='sprite')
def glass_dark_cracked():
    c, rng, Y, X = _glass_base(128, 128, 3031)
    m = _star(c, rng, 82, 54, 11, 70, (7, 15))
    c.over((112, 118, 122), m * 0.85)
    c.over((150, 156, 160), c.mask().circle(82, 54, 2.2).arr())        # the impact's crushed spot
    return c.result()


@tex(22032, 'glass_dark_broken', kind='sprite')
def glass_dark_broken():
    c, rng, Y, X = _glass_base(128, 128, 3032)
    cx, cy = 58, 72
    pts = []
    n = 29
    a = 0.0
    for i in range(n):                  # a jagged hole: uneven bites, two long shards still pointing in from the frame
        a += 2 * math.pi / n * rng.uniform(0.5, 1.5)
        r = 40 * rng.choice([rng.uniform(0.25, 0.5), rng.uniform(0.55, 0.85), rng.uniform(0.85, 1.25)])
        pts.append((cx + r * math.cos(a) * 1.1, cy + r * 0.8 * math.sin(a)))
    hole = c.mask().poly(pts).arr()
    for (x0, y0, x1, y1, x2, y2) in ((cx - 30, cy - 34, cx - 6, cy - 4, cx - 18, cy - 30),
                                     (cx + 40, cy + 22, cx + 6, cy + 6, cx + 34, cy + 30)):
        hole = hole * (1 - c.mask().poly([(x0, y0), (x1, y1), (x2, y2)]).arr())
    edge = np.clip(dilate_(hole, c, 1.6) - hole, 0, 1)
    rim = np.clip(dilate_(hole, c, 0.8) - hole, 0, 1) * (stretch(nz(c, 24, 2, rng), 0, 1) > 0.25)
    m = _star(c, rng, cx, cy, 9, 66, ())
    c.over((128, 136, 138), m * 0.8 * (1 - hole))
    c.over((104, 114, 114), edge * 0.6)                                 # the glass's thickness round the hole
    c.over((158, 170, 166), rim)                                        # the broken edges catch the light
    c.a = c.a * (1 - hole)
    return c.result()


def _dilate_box(m, k):
    out = m.copy()
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            out = np.maximum(out, np.roll(np.roll(m, dy, 0), dx, 1))
    return out


def dilate_(m, c, r):
    return _dilate_box(m, max(1, int(round(r * c.ss))))


def _weather(w, h, seed, dents, rust):
    """Marks only (alpha 0 elsewhere): dirt splashed up the foot, rust bleeding down from slat joints, dents, a lock
    box on the bottom rail.  The ROM's store shutter (3883, 107 x 82) has its slats over about rows 0.12-0.86 of its
    height and its bottom rail at 0.80-0.88: the marks are placed to that."""
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    g = up_(_cc0_luma(w, h, seed), c)
    a = np.zeros((c.H, c.W))
    rgb = np.zeros((c.H, c.W, 3))
    # dirt up the foot: a stipple, dense at the bottom, thinning to nothing by 0.55 h
    foot = np.clip((Y - h * 0.52) / (h * 0.36), 0, 1) ** 1.8
    n = stretch(nz(c, 18, 3, rng), 0, 1) * 0.5 + g * 0.3 + rng.random((c.H, c.W)) * 0.2
    dirt = (n < foot * 0.78).astype(float) * (Y < h * 0.9)
    dirt_rgb = np.array([62.0, 54.0, 44.0]) * (0.7 + 0.6 * g)[..., None]
    rgb = np.where(dirt[..., None] > 0, dirt_rgb, rgb)
    a = np.maximum(a, dirt)
    # rust: thin runs from slat joints, every so often
    runs = np.zeros((c.H, c.W))
    for i in range(rust):
        x0 = rng.uniform(w * 0.1, w * 0.9)
        y0 = h * rng.uniform(0.15, 0.6)
        L = h * rng.uniform(0.08, 0.3)
        wid = rng.uniform(0.6, 1.6)
        pts = [(x0 + rng.uniform(-0.6, 0.6) * k / 6.0, y0 + L * k / 6.0) for k in range(7)]
        fade = rng.random((c.H, c.W)) > np.clip((Y - y0) / L, 0, 1) ** 1.6     # thins out down the run
        runs = np.maximum(runs, (c.mask().line(pts, wid).arr() > 0.5) * fade)
        smear = c.mask().rect(x0 - rng.uniform(2, 6), y0 - 0.6, x0 + rng.uniform(2, 6), y0 + 0.6).arr()
        runs = np.maximum(runs, (smear > 0.5) * (rng.random((c.H, c.W)) > 0.4))   # along the slat joint
    rust_rgb = np.array([78.0, 50.0, 34.0]) * (0.75 + 0.5 * g)[..., None]
    runs = (runs > 0.5).astype(float) * (stretch(nz(c, 20, 2, rng), 0, 1) > 0.2)
    rgb = np.where(runs[..., None] > 0, rust_rgb, rgb)
    a = np.maximum(a, runs)
    # dents: a dark crescent under a light one, across two or three slats
    for (dx, dy, r) in dents:
        x0, y0, rr = w * dx, h * dy, w * r
        d = np.hypot((X - x0) / 1.8, Y - y0)
        ring = (d < rr) & (d > rr * 0.7)
        lo = ring & (Y > y0 + rr * 0.25)                    # the dent's shadow under its lower lip
        hi = ring & (Y < y0 - rr * 0.45)                    # a thin catch of light on its upper lip
        rgb = np.where(lo[..., None], np.array([44.0, 42.0, 42.0]), rgb)
        rgb = np.where(hi[..., None], np.array([116.0, 114.0, 110.0]), rgb)
        a = np.maximum(a, (lo | hi).astype(float) * (rng.random((c.H, c.W)) > 0.35))
    # the lock box on the bottom rail: a steel box, its hasp and a brass padlock
    bx0, bx1, by0, by1 = w * 0.44, w * 0.56, h * 0.78, h * 0.90
    box = c.mask().rect(bx0, by0, bx1, by1).arr()
    rgb = np.where(box[..., None] > 0.5, np.array([62.0, 64.0, 64.0]) * (0.85 + 0.3 * g)[..., None], rgb)
    a = np.maximum(a, box)
    edge = c.mask().rect(bx0, by0, bx1, by0 + 0.8).arr()
    rgb = np.where(edge[..., None] > 0.5, np.array([118.0, 120.0, 118.0]), rgb)
    shackle = c.mask().ellipse(w * 0.475, h * 0.835, w * 0.525, h * 0.905).arr() - \
        c.mask().ellipse(w * 0.485, h * 0.85, w * 0.515, h * 0.89).arr()
    body = c.mask().rect(w * 0.468, h * 0.87, w * 0.532, h * 0.935).arr()
    lock = np.clip(shackle, 0, 1) + body
    rgb = np.where(np.clip(shackle, 0, 1)[..., None] > 0.5, np.array([140.0, 140.0, 136.0]), rgb)
    rgb = np.where(body[..., None] > 0.5, np.array([120.0, 96.0, 48.0]) * (0.8 + 0.4 * g)[..., None], rgb)
    a = np.maximum(a, np.clip(lock, 0, 1))
    c.rgb, c.a = rgb, (a > 0.5).astype(float)
    return c.result()


@tex(22033, 'shutter_weather_a', kind='sprite')
def shutter_weather_a():
    return _weather(128, 96, 3033, dents=(), rust=6)


@tex(22034, 'shutter_weather_b', kind='sprite')
def shutter_weather_b():
    return _weather(128, 96, 3034, dents=((0.28, 0.42, 0.07), (0.7, 0.6, 0.055)), rust=10)
