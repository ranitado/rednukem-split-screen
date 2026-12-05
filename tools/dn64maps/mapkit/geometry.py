"""Plane geometry on Build coordinates (x grows east, y grows SOUTH, integer units).

Orientation convention (the one Build and the DN64 ROM maps use):
    signed_area(loop) > 0  -> outer loop of a sector (clockwise on screen, y down)
    signed_area(loop) < 0  -> hole (inner loop)
Walking along a wall a->b, the sector is on the side where cross(b - a, p - a) > 0.
"""
import math


def signed_area(pts):
    """Twice-free signed area with Build's sign: > 0 for outer loops."""
    n = len(pts)
    s = 0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2.0


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def on_segment(p, a, b):
    """True if p lies on the closed segment a-b (exact for integer input)."""
    if cross(a, b, p) != 0:
        return False
    return min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])


def strictly_inside_segment(p, a, b):
    return p != a and p != b and on_segment(p, a, b)


def point_in_polygon(p, pts):
    """1 inside, 0 outside, -1 on the boundary."""
    x, y = p
    n = len(pts)
    inside = False
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        if on_segment(p, a, b):
            return -1
        if (a[1] > y) != (b[1] > y):
            xi = a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x < xi:
                inside = not inside
    return 1 if inside else 0


def segments_cross(a, b, c, d):
    """True if the segments a-b and c-d cross at a point inside both (not at endpoints, not collinear)."""
    d1 = cross(c, d, a)
    d2 = cross(c, d, b)
    d3 = cross(a, b, c)
    d4 = cross(a, b, d)
    return ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0))


def collinear_overlap(a, b, c, d):
    """True if segments a-b and c-d are collinear and share more than one point."""
    if cross(a, b, c) != 0 or cross(a, b, d) != 0:
        return False
    if a[0] != b[0]:
        lo1, hi1 = sorted((a[0], b[0]))
        lo2, hi2 = sorted((c[0], d[0]))
    else:
        lo1, hi1 = sorted((a[1], b[1]))
        lo2, hi2 = sorted((c[1], d[1]))
    return min(hi1, hi2) > max(lo1, lo2)


def interior_point(pts):
    """A point strictly inside the polygon (float coordinates)."""
    ys = sorted(set(p[1] for p in pts))
    cands = []
    for i in range(len(ys) - 1):
        cands.append((ys[i] + ys[i + 1]) / 2.0)
    if not cands:
        return (float(pts[0][0]), float(pts[0][1]))
    cands.sort(key=lambda y: -min(y - ys[0], ys[-1] - y))
    for y in cands:
        xs = []
        n = len(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            if (a[1] > y) != (b[1] > y):
                xs.append(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
        xs.sort()
        best = None
        for j in range(0, len(xs) - 1, 2):
            w = xs[j + 1] - xs[j]
            if w > 0 and (best is None or w > best[0]):
                best = (w, (xs[j] + xs[j + 1]) / 2.0)
        if best:
            return (best[1], y)
    return (float(pts[0][0]), float(pts[0][1]))


def polygon_inside_polygon(inner, outer):
    """True if every vertex of inner is inside or on outer, and an interior point of inner is inside outer."""
    for p in inner:
        if point_in_polygon(p, outer) == 0:
            return False
    return point_in_polygon(interior_point(inner), outer) == 1


def self_intersections(pts):
    """List of (i, j) edge index pairs of a loop that cross or overlap."""
    n = len(pts)
    out = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        for j in range(i + 1, n):
            if j == i or (j + 1) % n == i or j == (i + 1) % n:
                continue
            c, d = pts[j], pts[(j + 1) % n]
            if segments_cross(a, b, c, d) or collinear_overlap(a, b, c, d):
                out.append((i, j))
    return out


def length(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def build_angle(dx, dy):
    """Build angle (0..2047, 0 = east, 512 = south) of a direction vector."""
    return int(round(math.atan2(dy, dx) * 1024.0 / math.pi)) & 2047


def angle_vector(ang):
    a = (ang & 2047) * math.pi / 1024.0
    return math.cos(a), math.sin(a)


def inward_normal(a, b):
    """Unit normal of wall a->b pointing into its sector."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    return -dy / L, dx / L


def rect(x1, y1, x2, y2):
    """Axis-aligned rectangle as an outer loop (Build orientation)."""
    xa, xb = sorted((x1, x2))
    ya, yb = sorted((y1, y2))
    return [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]


def regular_polygon(cx, cy, radius, sides, rotation=0.0):
    """Regular polygon (outer orientation), vertices rounded to integers."""
    pts = []
    for i in range(sides):
        a = rotation + 2 * math.pi * i / sides
        pts.append((int(round(cx + radius * math.cos(a))), int(round(cy + radius * math.sin(a)))))
    if signed_area(pts) < 0:
        pts.reverse()
    return pts
