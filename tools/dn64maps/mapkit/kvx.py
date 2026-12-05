"""Voxel models (Build KVX files) for the new episode's 3D props, and the tile picture that goes with each.

    from mapkit.kvx import Voxels
    v = Voxels(12, 40, 14)                          # size: x (forward), y (to the right), z (height)
    v.box(0, 0, 4, 12, 40, 6, (110, 80, 50))        # x0 y0 z0 x1 y1 z1 (ends excluded, z0 = bottom), colour
    v.save('assets/newepisode/mall/voxels/22100_bench.kvx',
           png='assets/newepisode/mall/textures/22100_bench.png')

Axes as the game draws them (reality_render.cpp RT_DrawVoxelSprite): x points the way the sprite's angle
points, y to its right (Build angle + 512), z up from the bottom. The pivot (the point placed at the
sprite) is the middle of x and y; the model's bottom rests on the sprite's z (its middle with cstat 128).
At xrepeat = yrepeat = 64 and def scale 1 one voxel is 16 Build units every way (16 z units * 16 = 256).

The picture (png=) is the model seen from the front (from +x): the tile's own picture. Its size gives the
game the prop's height and width (hitscan, standing on it, clipping use the tile size), and it is drawn
instead of the model where voxels are off. Colours: up to 256 different ones per model (6 bits per
channel, as KVX stores them).
"""
import struct

from PIL import Image


class Voxels(object):
    def __init__(self, xsize, ysize, zsize):
        if not (1 <= xsize <= 256 and 1 <= ysize <= 256 and 1 <= zsize <= 255):
            raise ValueError('voxel model size %dx%dx%d: 1-256 x 1-256 x 1-255' % (xsize, ysize, zsize))
        self.size = (xsize, ysize, zsize)
        self.vox = {}   # (x, y, z) -> (r, g, b), z up

    # ---- drawing
    def set(self, x, y, z, color):
        if 0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]:
            if color is None:
                self.vox.pop((x, y, z), None)
            else:
                self.vox[(x, y, z)] = tuple(int(c) for c in color[:3])

    def box(self, x0, y0, z0, x1, y1, z1, color):
        """Fill x0 <= x < x1, y0 <= y < y1, z0 <= z < z1 (color None: empty it). color may be a function
        (x, y, z) -> colour."""
        for x in range(max(0, x0), min(self.size[0], x1)):
            for y in range(max(0, y0), min(self.size[1], y1)):
                for z in range(max(0, z0), min(self.size[2], z1)):
                    self.set(x, y, z, color(x, y, z) if callable(color) else color)

    def cylinder(self, cx, cy, r, z0, z1, color):
        """Upright cylinder: centre (cx, cy) (voxel units, may be .5), radius r, z0 <= z < z1."""
        for x in range(self.size[0]):
            for y in range(self.size[1]):
                if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                    for z in range(max(0, z0), min(self.size[2], z1)):
                        self.set(x, y, z, color(x, y, z) if callable(color) else color)

    def sphere(self, cx, cy, cz, r, color):
        for x in range(self.size[0]):
            for y in range(self.size[1]):
                for z in range(self.size[2]):
                    if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 + (z + 0.5 - cz) ** 2 <= r * r:
                        self.set(x, y, z, color(x, y, z) if callable(color) else color)

    # ---- output
    def palette(self):
        """The model's colours at 6 bits per channel, and colour -> index."""
        cols = sorted(set((r >> 2, g >> 2, b >> 2) for r, g, b in self.vox.values()))
        if len(cols) > 256:
            raise ValueError('voxel model has %d colours (6 bits per channel); at most 256' % len(cols))
        return cols, dict((c, i) for i, c in enumerate(cols))

    def kvx_bytes(self, pivot=None):
        xs, ys, zs = self.size
        cols, index = self.palette()
        if pivot is None:
            pivot = (xs / 2.0, ys / 2.0, zs / 2.0)    # Build: middle; the game puts the bottom on the floor
        solid = self.vox
        # KVX: z grows downwards; every solid voxel is stored (runs of solid voxels down each column), so
        # the gap above each run is air (visibility bit 16) and nothing has to be filled in by the loader
        columns = []
        for x in range(xs):
            row = []
            for y in range(ys):
                data = bytearray()
                kz = 0
                while kz < zs:
                    if (x, y, zs - 1 - kz) not in solid:
                        kz += 1
                        continue
                    top = kz
                    while kz < zs and (x, y, zs - 1 - kz) in solid and kz - top < 255:
                        kz += 1
                    vis = 16 | 32   # the run's top and bottom are air (or the model's edge)
                    for k in range(top, kz):
                        z = zs - 1 - k
                        for bit, (dx, dy) in ((1, (-1, 0)), (2, (1, 0)), (4, (0, -1)), (8, (0, 1))):
                            if (x + dx, y + dy, z) not in solid:
                                vis |= bit
                    if kz < zs and (x, y, zs - 1 - kz) in solid:
                        vis &= ~32  # a run cut at 255 voxels goes on below
                    data += bytes((top, kz - top, vis))
                    for k in range(top, kz):
                        r, g, b = solid[(x, y, zs - 1 - k)]
                        data.append(index[(r >> 2, g >> 2, b >> 2)])
                row.append(bytes(data))
            columns.append(row)
        table = (xs + 1) * 4 + xs * (ys + 1) * 2
        xoffset, xyoffset, voxdata = [], [], bytearray()
        for x in range(xs):
            xoffset.append(table + len(voxdata))
            off = 0
            for y in range(ys):
                xyoffset.append(off)
                off += len(columns[x][y])
                voxdata += columns[x][y]
            xyoffset.append(off)
        xoffset.append(table + len(voxdata))
        if max(xyoffset) > 65535:
            raise ValueError('voxel model too big for KVX (a row of columns over 65535 bytes)')
        out = bytearray()
        numbytes = 24 + table + len(voxdata)
        out += struct.pack('<7i', numbytes, xs, ys, zs, int(round(pivot[0] * 256)), int(round(pivot[1] * 256)),
                           int(round(pivot[2] * 256)))
        out += struct.pack('<%di' % len(xoffset), *xoffset)
        out += struct.pack('<%dH' % len(xyoffset), *xyoffset)
        out += voxdata
        pal = bytearray()
        for i in range(256):
            pal += bytes(cols[i]) if i < len(cols) else bytes((0, 0, 0))
        out += pal
        return bytes(out)

    def front_view(self):
        """The model seen from the front (from +x looking back): ysize x zsize RGBA picture, transparent
        where there is no voxel. Left of the picture = the model's +y side (its right)."""
        xs, ys, zs = self.size
        im = Image.new('RGBA', (ys, zs), (0, 0, 0, 0))
        px = im.load()
        for c in range(ys):
            y = ys - 1 - c
            for row in range(zs):
                z = zs - 1 - row
                for x in range(xs - 1, -1, -1):
                    col = self.vox.get((x, y, z))
                    if col is not None:
                        px[c, row] = (col[0], col[1], col[2], 255)
                        break
        return im

    def save(self, path, png=None, pivot=None):
        with open(path, 'wb') as f:
            f.write(self.kvx_bytes(pivot))
        if png:
            self.front_view().save(png)
        return path


def read_kvx(path):
    """(size, pivot, voxels {(x, y, z up): (r, g, b)}) from a KVX file (first mip level), for checks."""
    b = open(path, 'rb').read()
    numbytes, xs, ys, zs, px, py, pz = struct.unpack_from('<7i', b, 0)
    p = 28 + (xs + 1) * 4
    xyoffset = struct.unpack_from('<%dH' % (xs * (ys + 1)), b, p)
    p += xs * (ys + 1) * 2
    pal = b[-768:]
    vox = {}
    for x in range(xs):
        for y in range(ys):
            n = xyoffset[x * (ys + 1) + y + 1] - xyoffset[x * (ys + 1) + y]
            end = p + n
            while p < end:
                top, length, vis = b[p], b[p + 1], b[p + 2]
                p += 3
                for k in range(length):
                    ci = b[p + k]
                    vox[(x, y, zs - 1 - (top + k))] = (pal[ci * 3] * 4, pal[ci * 3 + 1] * 4, pal[ci * 3 + 2] * 4)
                p += length
    return (xs, ys, zs), (px / 256.0, py / 256.0, pz / 256.0), vox
