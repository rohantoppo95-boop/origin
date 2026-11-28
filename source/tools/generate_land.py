"""Generate the Origin Carbon miniature farm as an embedded, Y-up GLB.

Requires Python 3, NumPy, SciPy, and Pillow. Run from any directory.
"""
from __future__ import annotations
import io
import json
import math
import random
import struct
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
OUTPUT = Path(__file__).resolve().parents[1] / 'public' / 'models' / 'land.glb'
rng = random.Random(70319)
np_rng = np.random.default_rng(70319)
TAU = 2 * math.pi

def point(x, y, z):
    return np.array([x, y, z], dtype=float)

def unit(p):
    return p / max(np.linalg.norm(p), 1e-08)

def hue(color, brightness=1.0):
    """Store sRGB authoring colors in a linear glTF vertex-color attribute."""
    a = np.array(tuple(bytes.fromhex(color))) if isinstance(color, str) else np.asarray(color)
    c = np.clip(a * brightness / 255, 0, 1)
    linear = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return tuple(np.round(linear * 255).astype(int)) + (255,)
WHITE = (255, 255, 255, 255)

class Mesh:

    def __init__(self):
        self.pos, self.norm, self.uv, self.color, self.idx = ([], [], [], [], [])

    def v(self, p, n, uv=(0, 0), color=WHITE):
        i = len(self.pos)
        self.pos.append(p)
        self.norm.append(n)
        self.uv.append(uv)
        self.color.append(color)
        return i

    def tri(self, a, b, c):
        pa, pb, pc = (np.asarray(self.pos[i]) for i in (a, b, c))
        desired = np.asarray(self.norm[a]) + self.norm[b] + self.norm[c]
        if np.dot(np.cross(pb - pa, pc - pa), desired) < 0:
            b, c = (c, b)
        self.idx.extend((a, b, c))

    def quad(self, a, b, c, d):
        self.tri(a, b, c)
        self.tri(a, c, d)
meshes = defaultdict(Mesh)
materials = {}
images = {}

def material(name, *, albedo=None, normal=None, roughness=0.88, metal=0, masked=False):
    materials[name] = dict(albedo=albedo, normal=normal, roughness=roughness, metal=metal, masked=masked)
    return name

def noise(h, w, cell=12):
    reduced = np_rng.random((math.ceil(h / cell) + 1, math.ceil(w / cell) + 1))
    im = Image.fromarray(np.uint8(reduced * 255)).resize((w, h), Image.Resampling.BICUBIC)
    return (np.asarray(im, dtype=float) / 255 - 0.5) * 2

def jpeg(name, arr, quality=85):
    out = io.BytesIO()
    Image.fromarray(np.uint8(np.clip(arr, 0, 255))).save(out, 'JPEG', quality=quality, optimize=True)
    images[name] = ('image/jpeg', out.getvalue())

def normal_image(name, h, strength):
    dy, dx = np.gradient(h)
    n = np.stack((-dx * strength, dy * strength, np.ones_like(dx)), axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    jpeg(name, 127.5 * (n + 1), 88)

def mix(arr, col, m):
    return arr * (1 - m[..., None]) + np.asarray(col)[None, None, :] * m[..., None]

def make_textures():
    """Bake the base-color, normal and cutout foliage textures directly into image buffers."""
    w, h = (1088, 816)
    yy, xx = np.mgrid[0:h, 0:w]
    x = (xx / (w - 1) - 0.5) * 20
    z = (yy / (h - 1) - 0.5) * 15
    m1 = noise(h, w, 61)
    m2 = noise(h, w, 14)
    detail = np_rng.normal(0, 1, (h, w))
    base = np.broadcast_to([118, 127, 64], (h, w, 3)).astype(float).copy()
    base += (18 * m1 + 7 * m2 + 4 * detail)[..., None] * (1, 0.96, 0.61)
    road_x = -0.12 + 0.22 * np.sin((z + 3) / 2.9) - 0.28 * np.sin(z / 1.8)
    road_z = 0.13 + 0.2 * np.sin(x / 2.65) + 0.12 * np.sin(x / 1.29)
    d = np.minimum(np.abs(x - road_x), np.abs(z - road_z))
    cross = np.where(x > 0.12, np.abs(z - 2.62 - 0.09 * np.sin(x * 0.85)) + 0.08, 8)
    d = np.minimum(d, cross)
    paths = np.clip((0.68 + 0.06 * m2 - d) * 5, 0, 1)
    base = mix(base, [172, 147, 96], paths * 0.92)
    base += ((12 * m1 + 5 * m2 + 4 * detail) * paths)[..., None]
    base = mix(base, [130, 106, 70], np.exp(-((d - 0.28) / 0.075) ** 2) * paths * 0.37)
    yard = np.minimum.reduce((x - 0.7, 9.35 - x, -1.28 - z, z + 6.65))
    yard = np.clip((yard + 0.4 * m1) * 2.8, 0, 0.92)
    base = mix(base, [151, 133, 91], yard)
    base += ((10 * m1 + 5 * m2 + 3.5 * detail) * yard)[..., None]
    edge = np.minimum(10 - np.abs(x), 7.5 - np.abs(z))
    base = mix(base, [113, 103, 63], np.clip((0.32 + 0.17 * m1 - edge) * 4.3, 0, 0.75))
    jpeg('Farmyard and cart tracks', base)
    normal_image('Fine ground relief', gaussian_filter(m2, 1.2) + 0.2 * detail, 0.42)
    w, h = (640, 320)
    yy, xx = np.mgrid[0:h, 0:w]
    warp = 6 * np.sin(xx / 72) + 3 * np.cos(xx / 29) + 2.1 * noise(h, w, 35)
    depth = (yy + warp) / h
    knots = [0, 0.09, 0.115, 0.21, 0.3, 0.38, 0.415, 0.46, 0.63, 0.67, 0.76, 0.82, 1]
    cols = [[65, 57, 40], [74, 63, 42], [92, 75, 48], [100, 79, 53], [113, 86, 54], [130, 95, 62], [94, 74, 52], [141, 107, 71], [132, 100, 66], [153, 119, 82], [130, 101, 73], [119, 97, 74], [129, 105, 78]]
    strata = np.stack([np.interp(depth, knots, np.asarray(cols)[:, i]) for i in range(3)], -1)
    rough = 5 * noise(h, w, 26) + 4 * noise(h, w, 8) + np_rng.normal(0, 4.5, (h, w))
    fine = gaussian_filter(np_rng.normal(0, 1, (h, w)), (1.0, 5))
    strata += (rough + 9 * fine)[..., None]
    pil = Image.fromarray(np.uint8(np.clip(strata, 0, 255)))
    d = ImageDraw.Draw(pil)
    for _ in range(1250):
        px, py = (rng.randint(0, w), rng.randint(0, h))
        width = rng.choices([1, 2, 3, 4, 6, 9], [12, 9, 6, 2, 0.7, 0.2])[0]
        height = max(1, int(width * rng.uniform(0.32, 0.83)))
        col = tuple((max(0, min(255, c + rng.choice([-1, 1]) * rng.randint(8, 25))) for c in pil.getpixel((min(w - 1, px), min(h - 1, py)))))
        d.ellipse([px, py, px + width, py + height], fill=col)
    jpeg('Exposed alluvial strata', np.asarray(pil), 88)
    normal_image('Stratified soil relief', gaussian_filter(rough, 0.7) + fine * 10, 0.19)
    h, w = (256, 384)
    yy, xx = np.mgrid[0:h, 0:w]
    rip = np.sin(yy * 0.48 + 2.9 * np.sin(xx / 48) + noise(h, w, 45) * 2.4) * 0.48
    rip += noise(h, w, 17) + noise(h, w, 62) * 1.2
    jpeg('Floodwater ripples', np.zeros((h, w, 3)) + [100, 138, 118] + rip[..., None] * [4.3, 5, 5.8])
    normal_image('Floodwater surface', rip, 0.3)
    h, w = (192, 256)
    dirt = noise(h, w, 18) * 0.7 + noise(h, w, 4) * 0.4 + np_rng.normal(0, 0.22, (h, w))
    jpeg('Worked soil and furrows', np.zeros((h, w, 3)) + [107, 78, 48] + dirt[..., None] * [19, 16, 12])
    normal_image('Loam granules', dirt, 0.57)
    h = w = 256
    leaf_noise = noise(h, w, 15) + 0.45 * noise(h, w, 4)
    base = np.zeros((h, w, 3)) + [194, 200, 152] + leaf_noise[..., None] * [17, 16, 13]
    foliage = Image.fromarray(np.uint8(np.clip(base, 0, 255)))
    d = ImageDraw.Draw(foliage)
    for _ in range(2700):
        px, py = (rng.uniform(-5, w + 5), rng.uniform(-4, h + 4))
        a = rng.uniform(0, TAU)
        length = rng.uniform(1.3, 5.8)
        wid = length * rng.uniform(0.25, 0.5)
        dx, dy = (math.cos(a) * length, math.sin(a) * length)
        tx, ty = (-math.sin(a) * wid, math.cos(a) * wid)
        f = rng.uniform(0.7, 1.17)
        c = tuple((int(min(255, k * f)) for k in (195, 201, 154)))
        d.polygon([(px - dx, py - dy), (px + tx * 0.85, py + ty * 0.85), (px + dx, py + dy), (px - tx * 0.8, py - ty * 0.8)], fill=c)
    jpeg('Tea and tree leaf canopy', np.asarray(foliage))
    # Compound leaf silhouette, with a branching rachis and fine central veins.
    size = 384
    spray = Image.new('RGBA', (size, size))
    draw = ImageDraw.Draw(spray)

    def leaf(px, py, tx, ty, width, shade):
        a = np.array((px, py))
        b = np.array((tx, ty))
        v = b - a
        v = v / max(np.linalg.norm(v), 1e-08)
        side = np.array((-v[1], v[0])) * width
        verts = [a, a + (b - a) * 0.23 + side * 0.82, a + (b - a) * 0.5 + side, a + (b - a) * 0.8 + side * 0.43, b, a + (b - a) * 0.69 - side * 0.64, a + (b - a) * 0.37 - side * 0.94, a + (b - a) * 0.14 - side * 0.56]
        fill = tuple((int(np.clip(t * shade, 0, 255)) for t in (172, 191, 133))) + (255,)
        draw.polygon([tuple(y) for y in verts], fill=fill)
        draw.line([tuple(a), tuple(b - v * 3)], fill=tuple((int(min(255, k * 1.08)) for k in fill[:3])) + (255,), width=1)
    trunk = [(190, 385), (191, 315), (185, 250), (197, 192), (185, 132), (197, 74), (190, 17)]
    draw.line(trunk, fill=(146, 147, 91, 255), width=3)
    for k in range(6):
        b0 = trunk[k]
        b1 = trunk[k + 1]
        for sign in [-1, 1]:
            tip = np.array((b0[0] + sign * (98 - 7 * k + rng.uniform(-18, 8)), b1[1] - 28 + rng.uniform(-10, 8)))
            b = np.array(b0) + (np.array(b1) - np.array(b0)) * 0.24
            draw.line([tuple(b), tuple(tip)], fill=(132, 154, 101, 255), width=2)
            vector = tip - b
            side = np.array((-vector[1], vector[0])) / np.linalg.norm(vector)
            for f in [0.3, 0.55, 0.76]:
                v = b + f * vector
                for sg in [-1, 1]:
                    end = v + vector * 0.26 + side * sg * rng.uniform(20, 33)
                    leaf(*v, *end, rng.uniform(6, 8), rng.uniform(0.83, 1.15))
            leaf(*tuple(tip - vector * 0.16), *tuple(tip + vector * 0.16), 8, rng.uniform(0.9, 1.2))
    out = io.BytesIO()
    spray.save(out, 'PNG', optimize=True)
    images['Branch leaf spray'] = ('image/png', out.getvalue())
ground = material('Farm | mossy ground and farm lanes', albedo='Farmyard and cart tracks', normal='Fine ground relief')
cut = material('Earth | textured alluvial strata', albedo='Exposed alluvial strata', normal='Stratified soil relief')
earth = material('Field | worked loam', albedo='Worked soil and furrows', normal='Loam granules', roughness=0.96)
water = material('Field | shallow flooded paddy', albedo='Floodwater ripples', normal='Floodwater surface', roughness=0.27, metal=0.12)
leafmat = material('Crops | cut leaves and stems', roughness=0.78)
seedmat = material('Crops | grain, blossom and fruit', roughness=0.78)
hedges = material('Plants | tea and tree canopies', albedo='Tea and tree leaf canopy', roughness=0.89)
bark = material('Trees | branching timber and roots', roughness=0.95)
spraymat = material('Trees | individual leaf sprays', albedo='Branch leaf spray', roughness=0.83, masked=True)
stones = material('Earth | cut stones and mineral grains', roughness=0.96)
pathmat = material('Farm | stones, fibres and worn earth', roughness=0.91)

def ellipsoid(mat, center, radius, color, rings=4, seg=7, jitter=0, organic=False):
    m = meshes[mat]
    c = point(*center)
    r = point(*radius)
    rows = []
    phase = rng.uniform(0, TAU)
    for i in range(rings + 1):
        lat = -math.pi / 2 + math.pi * i / rings
        row = []
        for j in range(seg + 1):
            a = TAU * j / seg
            direction = point(math.cos(lat) * math.cos(a), math.sin(lat), math.cos(lat) * math.sin(a))
            amp = 1 + jitter * (0.72 * math.sin(3 * a + phase) * math.cos(lat) ** 2 + 0.57 * math.sin(4 * lat + 1.1) * math.cos(a + phase) * math.cos(lat))
            n = unit(direction / np.maximum(r, 1e-05))
            shade = 1 if not organic else 0.88 + 0.15 * (direction[1] + 1) * 0.5 + 0.025 * math.sin(a * 3 + lat * 2)
            row.append(m.v(c + direction * r * amp, n, (j / seg, 1 - i / rings), hue(color, shade)))
        rows.append(row)
    for i in range(rings):
        for j in range(seg):
            a, b, c0, d = (rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j])
            if i > 0:
                m.tri(a, b, c0)
            if i < rings - 1:
                m.tri(a, c0, d)

def tube(mat, pts, radii, color, sides=6, varying=False):
    m = meshes[mat]
    pts = [np.asarray(p) for p in pts]
    rows = []
    axis = unit(pts[-1] - pts[0])
    ref = point(1, 0, 0) if abs(axis[0]) < 0.75 else point(0, 0, 1)
    for i, p in enumerate(pts):
        tangent = unit(pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)])
        ax = unit(np.cross(tangent, ref))
        ay = unit(np.cross(tangent, ax))
        row = []
        for j in range(sides):
            a = TAU * j / sides
            normal = math.cos(a) * ax + math.sin(a) * ay
            tint = 0.92 + 0.11 * math.sin(a + 1.4) if varying else 1
            row.append(m.v(p + normal * radii[i], normal, (j / sides, i / (len(pts) - 1)), hue(color, tint)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(sides):
            m.quad(a[j], a[(j + 1) % sides], b[(j + 1) % sides], b[j])

def ribbon(mat, pts, widths, side, color, folded=0):
    """A tapered blade with two lit faces meeting along the central vein."""
    m = meshes[mat]
    pts = [np.asarray(p) for p in pts]
    side = unit(np.asarray(side))
    rows = []
    for i, p in enumerate(pts):
        tangent = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        n = unit(np.cross(side, tangent))
        if n[1] < 0:
            n = -n
        n = unit(n + point(0, 0.23, 0))
        t = i / (len(pts) - 1)
        w = widths[i]
        base = 0.84 + 0.16 * math.sin(t * 1.7)
        if folded:
            row = [m.v(p - side * w * 0.5, unit(n - side * 0.24), (0, t), hue(color, base * 0.95)), m.v(p + n * w * folded, n, (0.5, t), hue(color, base * 1.06)), m.v(p + side * w * 0.5, unit(n + side * 0.24), (1, t), hue(color, base))]
        else:
            row = [m.v(p - side * w * 0.5, n, (0, t), hue(color, base)), m.v(p + side * w * 0.5, n, (1, t), hue(color, base * 1.04))]
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(len(a) - 1):
            m.quad(a[j], a[j + 1], b[j + 1], b[j])

def strip(mat, line, offsets, heights, color, repeat=1, tint=False):
    """Sweep a cross section along a path drawn in the XZ plane."""
    m = meshes[mat]
    rows = []
    distance = 0
    for i, c in enumerate(line):
        c = np.asarray(c, float)
        if i:
            distance += np.linalg.norm(c - np.asarray(line[i - 1]))
        tang = unit(np.asarray(line[min(i + 1, len(line) - 1)]) - np.asarray(line[max(i - 1, 0)]))
        side = unit(point(-tang[2], 0, tang[0]))
        row = []
        for j, (off, dy) in enumerate(zip(offsets, heights)):
            j0 = max(0, j - 1)
            j1 = min(len(heights) - 1, j + 1)
            n = unit(point(0, offsets[j1] - offsets[j0], 0) - side * (heights[j1] - heights[j0]))
            vv = j / (len(offsets) - 1)
            shade = 0.88 + 0.18 * max(0, n[1]) + 0.035 * math.sin(distance * 2.4 + vv) if tint else 1
            row.append(m.v(c + side * off + point(0, dy, 0), n, (distance * repeat, vv), hue(color, shade)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(len(a) - 1):
            m.quad(a[j], a[j + 1], b[j + 1], b[j])

def farm_base():
    """Form the soil slice, including the stratified profile, cut roots, and stones."""
    # The cut terrain has winding edges and a series of distinct geological layers.
    perimeter = []
    corners = [(-9.12, -7.34), (8.88, -7.34), (9.78, -6.35), (9.79, 6.31), (8.86, 7.34), (-8.97, 7.34), (-9.81, 6.46), (-9.81, -6.45)]
    for side, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        aa = np.array(a)
        bb = np.array(b)
        vec = bb - aa
        ll = np.linalg.norm(vec)
        nn = np.array((vec[1], -vec[0])) / ll
        count = max(3, int(ll / 0.47))
        for j in range(count):
            t = j / count
            variation = math.sin(math.pi * t) * (0.062 * math.sin(t * 16 + side) + 0.038 * rng.uniform(-1, 1))
            p = aa + vec * t + nn * variation
            perimeter.append((p[0], p[1]))
    m = meshes[ground]
    center = m.v((0, -0.058, 0), (0, 1, 0), (0.5, 0.5))
    top = []
    for x, z in perimeter:
        top.append(m.v((x, -0.058, z), (0, 1, 0), (x / 20 + 0.5, z / 15 + 0.5)))
    for i in range(len(top)):
        m.tri(center, top[i], top[(i + 1) % len(top)])
    m = meshes[cut]
    sides = []
    lengths = [0]
    for p, q in zip(perimeter, (perimeter + perimeter[:1])[1:]):
        lengths.append(lengths[-1] + math.dist(p, q))
    ratios = [0, 0.033, 0.102, 0.167, 0.26, 0.375, 0.42, 0.56, 0.685, 0.78, 0.875, 1]
    for i, (x, z) in enumerate(perimeter + perimeter[:1]):
        k = i % len(perimeter)
        prev = np.array(perimeter[k - 1])
        nxt = np.array(perimeter[(k + 1) % len(perimeter)])
        tangent = unit(nxt - prev)
        n = point(tangent[1], 0, -tangent[0])
        row = []
        for j, d in enumerate(ratios):
            relief = (0.08 * math.sin(x * 1.37 + z * 0.67) + 0.06 * math.sin(x * 0.49 - z * 2.3)) * d ** 0.65
            relief += 0.026 * math.sin(x * 1.9 + z * 0.44 + 6.1 * j) * min(1, d * 16)
            inset = np.interp(d, [0, 0.04, 0.13, 0.5, 0.85, 1], [0, 0.035, 0.05, 0.07, 0.13, 0.26])
            inset += 0.04 * math.sin(x * 0.74 + z * 0.55 + d * 14) * min(d * 13, 1)
            y = -0.058 - 2.02 * d + relief
            normal = unit(n + point(0, 0.11 * math.cos(d * 22) - 0.025, 0))
            row.append(m.v(point(x, y, z) - n * inset, normal, (lengths[i] / 5.4, d)))
        sides.append(row)
    for a, b in zip(sides, sides[1:]):
        for j in range(len(ratios) - 1):
            m.quad(a[j], b[j], b[j + 1], a[j + 1])
    center = m.v((0, -2.16, 0), (0, -1, 0), (0.5, 0.97))
    for j in range(len(perimeter)):
        m.tri(center, sides[j][-1], sides[j + 1][-1])
    for i in range(len(perimeter)):
        x, z = perimeter[i]
        xx, zz = perimeter[(i + 1) % len(perimeter)]
        tang = unit(point(xx - x, 0, zz - z))
        side = point(tang[2], 0, -tang[0])
        if rng.random() < 0.72:
            for _ in range(rng.randrange(1, 4)):
                t = rng.random()
                depth = rng.uniform(0.2, 1.94)
                size = rng.uniform(0.024, 0.084)
                c = point(x + (xx - x) * t, -depth, z + (zz - z) * t) - side * (0.04 + 0.075 * depth)
                rad = np.array([0.05, 0.052, 0.05]) * size / 0.06
                rad += np.abs(tang) * size * 0.8
                ellipsoid(stones, c, rad * rng.uniform(0.75, 1.26), rng.choice(['897860', 'aa9472', '716950', 'a48b62', '756449']), 3, 5, jitter=0.15)
        if rng.random() < 0.27:
            p = point(x, -0.055, z) + side * 0.006
            depth = rng.uniform(0.13, 0.51)
            pts = [p, p - side * 0.019 + point(0.027, -depth * 0.36, -0.017), p - side * 0.03 + point(-0.018, -depth * 0.72, 0.012), p - side * 0.033 + point(0.015, -depth, 0)]
            tube(bark, pts, [0.011, 0.009, 0.005, 0.0015], rng.choice(['9d8b60', '9a7f50', '7d6b4b']), 4)

def water_plot(x0, x1, z0, z1, offset=0):
    m = meshes[water]
    rows = []
    for j in range(6):
        row = []
        for i in range(8):
            x = x0 + (x1 - x0) * i / 7
            z = z0 + (z1 - z0) * j / 5
            y = 0.0015 + 0.0015 * math.sin(2 * x + z)
            row.append(m.v((x, y, z), (0, 1, 0), (x / 2.2, z / 1.65), hue((239, 248, 241), 1 + 0.012 * math.sin(x + z + offset))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(7):
            m.quad(a[i], a[i + 1], b[i + 1], b[i])

def bund(x0, x1, z0, z1, width=0.22, shade='c1ae76'):
    line = []
    a = point(x0, 0, z0)
    b = point(x1, 0, z1)
    tang = unit(b - a)
    side = point(-tang[2], 0, tang[0])
    for t in np.linspace(0, 1, max(3, int(np.linalg.norm(b - a) * 3))):
        line.append(a + (b - a) * t + side * 0.026 * math.sin(t * 14 + 0.3) * math.sin(math.pi * t))
    w = width
    strip(leafmat, line, [-w, -0.71 * w, -0.27 * w, 0.36 * w, 0.76 * w, w], [-0.025, 0.053, 0.1, 0.096, 0.048, -0.025], shade, tint=True)

def rice():
    """Build individual rice clumps and grain heads across three irrigated plots."""
    x0, x1, z0, z1 = (-9.1, -1.25, 1.04, 6.75)
    water_plot(x0, x1, z0, z1)
    for a, b in [((x0, z0), (x1, z0)), ((x0, z1), (x1, z1)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1))]:
        bund(a[0], b[0], a[1], b[1], 0.17, '908657')
    bund(-5.86, -5.61, z0 + 0.09, z1 - 0.06, 0.13, 'a6935c')
    bund(-5.63, x1, 3.85, 3.74, 0.12, '9d9059')
    coords = []
    for i, x in enumerate(np.arange(x0 + 0.24, x1 - 0.15, 0.35)):
        for j, z in enumerate(np.arange(z0 + 0.24, z1 - 0.15, 0.39)):
            qx = x + 0.057 * math.sin(z * 0.95 + i * 0.33) + rng.uniform(-0.045, 0.045)
            qz = z + 0.035 * math.sin(x * 1.55) + rng.uniform(-0.042, 0.042)
            split = -5.86 + 0.25 * (qz - z0) / (z1 - z0)
            if abs(qx - split) < 0.2 or (qx > split and abs(qz - (3.85 - 0.11 * (qx + 5.63) / 4.4)) < 0.17):
                continue
            if qx > -3.05 and qz < 3.64 and (rng.random() < 0.4):
                continue
            coords.append((qx, qz, i, j))
    for x, z, i, j in coords:
        mature = x < -5.71 or (z > 3.85 and x < -3.05)
        size = rng.uniform(0.39, 0.67) if mature else rng.uniform(0.29, 0.53)
        green = rng.choice(['9fac47', 'a5ac4a', 'a8a449', 'b4ad4b', '9da34a']) if mature else rng.choice(['759443', '849e46', '789b43', '68853e', '9bad4a'])
        count = rng.choice([8, 9, 10]) if mature else rng.choice([6, 7, 8])
        for n in range(count):
            a = TAU * (n / count + rng.uniform(-0.075, 0.075))
            d = point(math.cos(a), 0, math.sin(a))
            side = point(-d[2], 0, d[0])
            length = size * rng.uniform(0.73, 1.2)
            spread = size * rng.uniform(0.23, 0.55)
            p = point(x, 0.021, z) + d * rng.uniform(0, 0.027)
            pts = [p, p + d * spread * 0.13 + point(0, length * 0.44, 0), p + d * spread * 0.55 + point(0, length * 0.83, 0), p + d * spread + point(0, length * (0.84 + rng.uniform(-0.05, 0.17)), 0)]
            w = rng.uniform(0.047, 0.077) if mature else rng.uniform(0.026, 0.045)
            ribbon(leafmat, pts, [w * 0.23, w, w * 0.68, 0.002], side, green)
        if mature and rng.random() < 0.93:
            a = rng.uniform(0, TAU)
            d = point(math.cos(a), 0, math.sin(a))
            side = point(-d[2], 0, d[0])
            p = point(x, 0.02, z)
            bend = size * rng.uniform(0.13, 0.3)
            tip = p + point(0, size * 0.98, 0) + d * bend
            pts = [p, p + point(0, 0.72 * size, 0), tip, tip + d * 0.09 - point(0, 0.055, 0)]
            ribbon(seedmat, pts, [0.012, 0.017, 0.016, 0.005], side, 'a9a257')
            for k in range(4):
                p0 = tip + d * (k * 0.02) - point(0, 0.013 * k, 0)
                e = p0 + side * ((1 if k % 2 else -1) * rng.uniform(0.03, 0.065)) + d * 0.052 - point(0, rng.uniform(0.075, 0.128), 0)
                ribbon(seedmat, [p0, (p0 + e) / 2 + point(0, 0.012, 0), e], [0.009, 0.049, 0.008], side, rng.choice(['ddbd62', 'd3b052', 'd7bd65', 'e0c676']))

def tea_bed():
    """Sweep planted tea hedges over six curved terraces and model their eroded banks."""
    x0, x1 = (-9.12, -1.52)

    def zcoord(x, t):
        u = (x - x0) / (x1 - x0)
        envelope = math.sin(math.pi * t) ** 0.8
        return -6.68 + 5.72 * t + envelope * (0.36 * math.sin(4.0 * u + 0.52) + 0.33 * (u - 0.4) ** 2)

    def terrace_height(row, x):
        return 0.16 + (5 - row) * 0.151 + 0.1 * math.cos((x - x0) * 0.7 + 0.3)
    for k in range(6):
        nx = 29
        t0 = k / 6
        t1 = (k + 1) / 6
        line = []
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            y = terrace_height(k, x)
            line.append(point(x, y, zcoord(x, (t0 + t1) * 0.5)))
        m = meshes[earth]
        rows = []
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            y = terrace_height(k, x)
            zt = zcoord(x, t0)
            zb = zcoord(x, t1)
            rows.append([m.v((x, y, zt), (0, 1, 0), (x / 1.6, zt / 1.6)), m.v((x, y, zb - 0.065), (0, 0.996, 0.09), (x / 1.6, (zb - 0.065) / 1.6)), m.v((x, y - 0.16 if k < 5 else -0.01, zb), (0, 0.21, 0.98), (x / 1.6, zb / 1.6))])
        for a, b in zip(rows, rows[1:]):
            m.quad(a[0], a[1], b[1], b[0])
            m.quad(a[1], a[2], b[2], b[1])
        for i in [0, nx - 1]:
            x, y, z = line[i]
            sign = -1 if i == 0 else 1
            n = (sign, 0.15, 0)
            zt, zb = (zcoord(x, t0), zcoord(x, t1))
            aa = m.v((x, y, zt), n, (zt / 1.6, 0))
            bb = m.v((x, y, zb), n, (zb / 1.6, 0))
            cc = m.v((x, -0.04, zb), n, (zb / 1.6, 0.6))
            dd = m.v((x, -0.04, zt), n, (zt / 1.6, 0.6))
            m.quad(aa, bb, cc, dd)
        if k == 0:
            for a, b in zip(range(nx - 1), range(1, nx)):
                x, y, z = line[a]
                xx, yy, zz = line[b]
                za = zcoord(x, 0)
                zb = zcoord(xx, 0)
                n = (0, 0, -1)
                aa = m.v((x, y, za), n, (x, 0))
                bb = m.v((xx, yy, zb), n, (xx, 0))
                cc = m.v((xx, -0.04, zb), n, (xx, 0.6))
                dd = m.v((x, -0.04, za), n, (x, 0.6))
                m.quad(aa, bb, cc, dd)
        trimmed = line[1:-1]
        shade = ['729346', '829d4a', '749946', '799245', '8a9e49', '6d9145'][k]
        for i, p in enumerate(trimmed):
            p[1] += 0.02 * math.sin(i * 0.77 + k)
        strip(hedges, trimmed, [-0.31, -0.29, -0.2, -0.1, 0.09, 0.2, 0.29, 0.31], [0.1, 0.21, 0.3, 0.35, 0.35, 0.31, 0.22, 0.1], shade, repeat=1.3, tint=True)
        for i in range(23):
            x = x0 + 0.32 + i * (x1 - x0 - 0.64) / 22 + rng.uniform(-0.055, 0.055)
            y = terrace_height(k, x)
            z = zcoord(x, (t0 + t1) * 0.5) + rng.uniform(-0.07, 0.07)
            bush_col = tuple((int(c * rng.uniform(0.97, 1.045)) for c in bytes.fromhex(shade)))
            ellipsoid(hedges, (x, y + 0.3, z), (rng.uniform(0.234, 0.34), rng.uniform(0.165, 0.245), rng.uniform(0.285, 0.36)), bush_col, 5, 8, jitter=0.19, organic=True)
            for j in range(2):
                sx = x + rng.uniform(-0.18, 0.18)
                sz = z + (-1 if j == 0 else 1) * rng.uniform(0.14, 0.23)
                ellipsoid(hedges, (sx, y + rng.uniform(0.25, 0.33), sz), (rng.uniform(0.15, 0.23), rng.uniform(0.135, 0.177), rng.uniform(0.145, 0.22)), bush_col, 4, 6, jitter=0.23, organic=True)
        for i in range(100):
            x = rng.uniform(x0 + 0.26, x1 - 0.26)
            off = rng.uniform(-0.31, 0.31)
            z = zcoord(x, (t0 + t1) * 0.5) + off
            y = terrace_height(k, x) + 0.49 - 0.12 * (abs(off) / 0.29) ** 2 + rng.uniform(-0.025, 0.066)
            p = point(x, y, z)
            a = rng.uniform(0, TAU)
            for j in range(2):
                aa = a + j * 2.4
                d = point(math.cos(aa), 0, math.sin(aa))
                side = point(-d[2], 0, d[0])
                length = rng.uniform(0.075, 0.14)
                ribbon(leafmat, [p, p + d * length * 0.56 + point(0, 0.045, 0), p + d * length + point(0, 0.05, 0)], [0.005, 0.045, 0.002], side, rng.choice(['829e4c', '92a65a', '95a955', '769348']))
        # Steep hill margins receive banked soil and tufts of wild ground cover.
        for sign in (-1, 1):
            edge_x = x0 if sign < 0 else x1
            ytop = terrace_height(k, edge_x)
            outward = rng.uniform(0.28, 0.39)
            edge_z0 = zcoord(edge_x, t0)
            edge_z1 = zcoord(edge_x, t1)
            bank = meshes[earth]
            bank_rows = []
            for u in (0, 0.5, 1):
                zz = edge_z0 + (edge_z1 - edge_z0) * u
                nodes = []
                for width, h in [(0, ytop - 0.012), (0.22 * sign, ytop * 0.39), (outward * sign, -0.015)]:
                    n = unit(point(sign, 0.56, 0))
                    nodes.append(bank.v((edge_x + width, h, zz), n, (zz / 1.7, h / 1.7), hue('ecd7aa')))
                bank_rows.append(nodes)
            for aa, bb in zip(bank_rows, bank_rows[1:]):
                bank.quad(aa[0], bb[0], bb[1], aa[1])
                bank.quad(aa[1], bb[1], bb[2], aa[2])
            for _ in range(17):
                zz = rng.uniform(edge_z0, edge_z1)
                f = rng.uniform(0.01, 0.98)
                qx = edge_x + sign * f * outward
                qy = ytop * max(0, 1 - f ** 0.71) - 0.013
                origin = point(qx, qy, zz)
                d = unit(point(sign, rng.uniform(0.4, 0.92), rng.uniform(-0.9, 0.9)))
                length = rng.uniform(0.055, 0.14)
                side = unit(np.cross(d, point(0, 1, 0)))
                ribbon(leafmat, [origin, origin + d * length * 0.55, origin + d * length], [0.006, 0.025, 0.001], side, rng.choice(['859049', '8e9955', '808543']))

def vegetated_row(x0, x1, z, amplitude=0.2):
    line = [point(x, 0, z + 0.025 * math.sin(x * 0.86)) for x in np.linspace(x0, x1, 25)]
    strip(earth, line, [-amplitude, -0.72 * amplitude, 0, 0.72 * amplitude, amplitude], [-0.035, 0.058, 0.086, 0.052, -0.03], 'efddc4', repeat=1.2)

def bed_surface(x0, x1, z0, z1):
    m = meshes[earth]
    inds = []
    for x, z in [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]:
        inds.append(m.v((x, -0.012, z), (0, 1, 0), (x / 1.4, z / 1.4)))
    m.quad(*inds)

def maize():
    """Model each maize stalk with swept leaves, ears, and an individual tassel."""
    x0, x1, z0, z1 = (4.12, 9.05, -0.96, 2.17)
    bed_surface(x0, x1, z0, z1)
    for row, z in enumerate(np.linspace(z0 + 0.25, z1 - 0.23, 6)):
        vegetated_row(x0 + 0.07, x1 - 0.07, z, 0.16)
        for i, x in enumerate(np.linspace(x0 + 0.26, x1 - 0.25, 12)):
            x += rng.uniform(-0.075, 0.075)
            zp = z + rng.uniform(-0.055, 0.055)
            h = rng.uniform(0.89, 1.27) * (1.04 if row == 0 else 1)
            lean = point(rng.uniform(-0.045, 0.045), 0, rng.uniform(-0.055, 0.055))
            p = point(x, 0.052, zp)
            p1 = p + point(0, h * 0.58, 0) + lean * 0.4
            p2 = p + point(0, h, 0) + lean
            tube(leafmat, [p, p1, p2], [0.023, 0.021, 0.009], '98a258', 5)
            start = rng.uniform(0, TAU)
            for level in range(7):
                t = 0.17 + level * 0.108
                origin = p + (p2 - p) * t
                a = start + level * 2.66 + rng.uniform(-0.31, 0.31)
                d = point(math.cos(a), 0, math.sin(a))
                s = point(-d[2], 0, d[0])
                length = h * rng.uniform(0.26, 0.43) * (1 - 0.35 * level / 7)
                lift = h * (0.22 - 0.012 * level)
                tip = origin + d * length + point(0, lift * 0.21, 0)
                pts = [origin, origin + d * length * 0.27 + point(0, lift * 0.67, 0), origin + d * length * 0.64 + point(0, lift, 0), tip]
                w = rng.uniform(0.072, 0.106)
                ribbon(leafmat, pts, [0.019, w, w * 0.72, 0.002], s, rng.choice(['628543', '739448', '719a49', '819e4b', '75903e', '87a34f']), 0.2)
            if rng.random() < 0.49:
                ear = p + point(0, h * 0.49, 0) + lean * 0.5 + point(0.032, 0, 0.0)
                ellipsoid(seedmat, ear, (0.046, 0.092, 0.044), 'a6ae5b', 3, 5, jitter=0.1)
            for k in range(4):
                a = start + TAU * k / 4
                d = point(math.cos(a), 0, math.sin(a))
                s = point(-d[2], 0, d[0])
                q = p2 + point(0, -0.028, 0)
                l = rng.uniform(0.081, 0.145)
                ribbon(seedmat, [q, q + d * l * 0.55 + point(0, 0.1, 0), q + d * l + point(0, rng.uniform(0.12, 0.195), 0)], [0.011, 0.029, 0.003], s, rng.choice(['c6b662', 'c4b06c', 'd2bd76']))

def cabbage(c, r, variant):
    x, y, z = c
    a0 = rng.uniform(0, TAU)
    if variant == 0:
        palette = ['698a61', '799b70', '71976d', '86a674']
        heart = 'a9bd8f'
    elif variant == 1:
        palette = ['638b4c', '7d9c57', '90ae68', '79a064']
        heart = 'a2b97a'
    else:
        palette = ['7c6d7d', '7f7588', '777e8a', '716e80']
        heart = '998799'
    ellipsoid(leafmat, (x, y + r * 0.42, z), (r * 0.46, r * 0.49, r * 0.43), heart, 4, 7, jitter=0.08)
    for k in range(8):
        angle = a0 + k * 2.4
        d = point(math.cos(angle), 0, math.sin(angle))
        s = point(-d[2], 0, d[0])
        length = r * (1.1 if k < 5 else 0.72) * rng.uniform(0.9, 1.2)
        start = point(x, y + 0.022, z) + d * length * 0.11
        tip = start + d * length + point(0, r * (0.34 if k < 5 else 0.62), 0)
        ribbon(leafmat, [start, start + d * length * 0.33 + point(0, r * 0.37, 0), start + d * length * 0.72 + point(0, r * 0.62, 0), tip], [0.018, length * 0.57, length * 0.68, 0.014], s, rng.choice(palette), 0.27)

def vegetables():
    """Plant alternating rows of cabbage, squash vines and ripening fruit."""
    x0, x1, z0, z1 = (1.32, 8.98, 3.13, 6.73)
    bed_surface(x0, x1, z0, z1)
    for k, z in enumerate(np.linspace(3.42, 6.44, 7)):
        vegetated_row(x0 + 0.03, x1 - 0.01, z, 0.215)
        variant = [0, 1, 2, 1, 0, 1, 0][k]
        for i, x in enumerate(np.linspace(x0 + 0.24, x1 - 0.22, 19)):
            if rng.random() < 0.034:
                continue
            x += rng.uniform(-0.043, 0.043)
            zc = z + rng.uniform(-0.042, 0.042) + 0.015 * math.sin(x)
            r = rng.uniform(0.145, 0.211)
            if k in [1, 5]:
                a0 = rng.uniform(0, TAU)
                p = point(x, 0.084, zc)
                for j in range(6):
                    a = a0 + j * 2.42
                    d = point(math.cos(a), 0, math.sin(a))
                    s = point(-d[2], 0, d[0])
                    l = r * rng.uniform(0.82, 1.44)
                    pts = [p, p + d * l * 0.47 + point(0, l * 0.34, 0), p + d * l * 0.79 + point(0, l * 0.61, 0), p + d * l * 1.12 + point(0, l * 0.36, 0)]
                    ribbon(leafmat, pts, [0.008, 0.029, 0.13, 0.003], s, rng.choice(['5f8146', '76944e', '658b47', '79964d']), 0.2)
                if i % 3 != 1:
                    f = p + point(rng.uniform(-0.09, 0.09), 0.05, rng.uniform(-0.07, 0.09))
                    ellipsoid(seedmat, f, (0.069, 0.057, 0.067), rng.choice(['c38340', 'c49d49', 'd4a143']), 4, 7, jitter=0.11)
            else:
                cabbage((x, 0.089, zc), r, variant)

def leaf_card(base, forward, span, color):
    m = meshes[spraymat]
    forward = np.asarray(forward)
    base = np.asarray(base)
    direction = unit(forward)
    q = unit(np.cross(direction, point(0, 1, 0)))
    if np.linalg.norm(q) < 0.1:
        q = point(1, 0, 0)
    angle = rng.uniform(-0.75, 0.75)
    side = unit(q * math.cos(angle) + unit(np.cross(q, direction)) * math.sin(angle)) * span
    n = unit(np.cross(side, forward))
    if n[1] < 0:
        n = -n
    n = unit(n + point(0, 0.48, 0))
    rows = []
    for f in (0, 0.57, 1.0):
        q0 = base + forward * f + point(0, span * 0.15 * math.sin(f * math.pi), 0)
        rows.append([m.v(q0 - side * 0.52, n, (0, 1 - f), hue(color, 0.96)), m.v(q0 + side * 0.52, n, (1, 1 - f), hue(color, 1.02))])
    for a, b in zip(rows, rows[1:]):
        m.quad(a[0], a[1], b[1], b[0])

def tree(x, z, height, spread, colors, twist=0):
    """Grow primary and secondary boughs from the trunk to clustered foliage and cutout leaf sprays."""
    base = point(x, -0.055, z)
    trunk_col = rng.choice(['817257', '75684e', '827258'])
    offset = point(0.13 * math.cos(twist), 0, 0.13 * math.sin(twist))
    top = base + offset + point(0, height * 0.67, 0)
    radius = height * 0.041
    tube(bark, [base, base + point(0, height * 0.16, 0) + offset * 0.25, base + point(0, height * 0.45, 0) - offset * 0.52, top], [radius * 1.32, radius * 0.91, radius * 0.65, radius * 0.18], trunk_col, 9, True)
    for j in range(6):
        a = TAU * j / 6 + 0.52
        d = point(math.cos(a), 0, math.sin(a))
        tube(bark, [base + d * radius * 0.32 + point(0, radius * 1.9, 0), base + d * radius * 1.28 + point(0, 0.04, 0), base + d * radius * 2.75 + point(0, 0.0, 0)], [radius * 0.62, radius * 0.45, 0.006], trunk_col, 6, True)
    clusters = []
    for j in range(11):
        level = j / 10
        a = twist + j * 2.36 + rng.uniform(-0.29, 0.29)
        d = point(math.cos(a), 0, math.sin(a))
        side = point(-d[2], 0, d[0])
        root = base + point(0, height * (0.32 + 0.29 * level), 0) + offset * (level - 0.15)
        radial = spread * (1 - 0.6 * level) * rng.uniform(0.73, 1.0)
        rise = height * (0.31 + 0.04 * level) * rng.uniform(0.82, 1.14)
        fork = root + d * radial * 0.47 + point(0, rise * 0.5, 0) + side * rng.uniform(-0.1, 0.1)
        tip = root + d * radial + point(0, rise, 0)
        tube(bark, [root, fork, tip], [radius * 0.52 * (1 - 0.32 * level), radius * 0.26, 0.018], trunk_col, 6, True)
        for q in range(2):
            sg = 1 if q == 0 else -1
            fork2 = fork + (tip - fork) * rng.uniform(0.26, 0.79)
            bt = tip + side * sg * rng.uniform(0.17, 0.42) * spread + point(0, rng.uniform(0.12, 0.25) * height, 0) - d * 0.12 * radial
            middle = (fork2 + bt) * 0.5 + d * 0.06
            tube(bark, [fork2, middle, bt], [radius * 0.23, radius * 0.12, 0.008], trunk_col, 5)
            clusters.append((bt, level))
        clusters.append((tip + point(0, height * 0.042, 0), level))
    for loc, level in clusters:
        size = spread * rng.uniform(0.22, 0.33) * (1 - 0.1 * level)
        shade = rng.choice(colors)
        ellipsoid(hedges, loc, (size * 0.92, size * rng.uniform(0.52, 0.74), size * 0.86), shade, 5, 9, jitter=0.33, organic=True)
        for j in range(17):
            a = rng.uniform(0, TAU)
            e = rng.uniform(-0.55, 1.4)
            d = point(math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e))
            start = loc + d * size * 0.52
            tilt = point(0, rng.uniform(-0.28, 0.33), 0)
            leaf_card(start, (d + tilt) * size * rng.uniform(0.91, 1.6), size * rng.uniform(0.82, 1.24), shade)

def banana(x, z, h):
    p = point(x, -0.035, z)
    bend = point(rng.uniform(-0.1, 0.1), 0, rng.uniform(-0.1, 0.1))
    top = p + point(0, h * 0.63, 0) + bend
    tube(bark, [p, p + point(0, h * 0.33, 0), top], [0.078, 0.075, 0.043], 'a49d63', 7, True)
    for k in range(9):
        a = k * 2.4 + rng.uniform(-0.26, 0.26)
        d = point(math.cos(a), 0, math.sin(a))
        s = point(-d[2], 0, d[0])
        l = h * rng.uniform(0.36, 0.57)
        base = top + point(0, -0.035 * (k % 3), 0)
        pts = [base + d * l * t + point(0, l * (1.05 * t - 1.13 * t * t + 0.13 * math.sin(t * math.pi)), 0) for t in [0, 0.25, 0.49, 0.72, 0.89, 1]]
        ribbon(leafmat, pts, [0.02, l * 0.17, l * 0.26, l * 0.23, l * 0.15, 0.009], s, rng.choice(['70a04d', '7eaa58', '72a453', '628c48']), 0.2)
        for j in [2, 3]:
            mid = pts[j]
            for sg in [-1, 1]:
                q = mid + s * [0.02, l * 0.17, l * 0.26, l * 0.23, l * 0.15, 0.009][j] * 0.5 * sg
                ribbon(leafmat, [q, q + s * 0.025 * sg + d * 0.09, q + s * 0.035 * sg + d * 0.15 - point(0, 0.05, 0)], [0.025, 0.038, 0.004], d, rng.choice(['769e52', '719c4f']))

def groundwork():
    """Place sparse field-edge ground cover, road gravel, and young banana plants."""
    patches = [(-9.38, 2.8, 0.24, 3.01), (-9.14, -0.03, 0.75, 0.34), (-0.82, 4.08, 0.3, 2.41), (-5.6, 7.03, 3.65, 0.18), (-4.6, 0.67, 3.64, 0.17), (4.95, 7.02, 4.45, 0.18), (9.33, 4.5, 0.2, 1.9), (9.29, -0.12, 0.25, 1.36), (4.4, -7.01, 3.1, 0.14), (-0.88, -4.2, 0.18, 2.32), (3.14, 2.15, 0.72, 0.2), (2.62, -0.75, 0.95, 0.17), (1.24, 5.13, 0.13, 1.54)]
    for x, z, rx, rz in patches:
        for _ in range(int(24 + rx * rz * 11)):
            qx = x + rng.uniform(-rx, rx)
            qz = z + rng.uniform(-rz, rz)
            h = rng.uniform(0.065, 0.2)
            p = point(qx, -0.045, qz)
            shade = rng.choice(['889358', '8a9656', '8b9d53', 'a1a864', 'aba46a', '849354'])
            for i in range(rng.randrange(3, 6)):
                a = rng.uniform(0, TAU)
                d = point(math.cos(a), 0, math.sin(a))
                s = point(-d[2], 0, d[0])
                sp = h * rng.uniform(0.25, 0.74)
                ribbon(leafmat, [p, p + d * sp * 0.33 + point(0, h * 0.7, 0), p + d * sp + point(0, h * 0.71, 0)], [0.01, h * 0.19, 0.002], s, shade)
    for _ in range(137):
        if rng.random() < 0.53:
            z = rng.uniform(-6.9, 7.0)
            x = -0.12 + 0.22 * math.sin((z + 3) / 2.9) - 0.28 * math.sin(z / 1.8) + rng.choice([-1, 1]) * rng.uniform(0.4, 0.64)
        else:
            x = rng.uniform(-9.3, 9.4)
            z = 0.13 + 0.2 * math.sin(x / 2.65) + 0.12 * math.sin(x / 1.29) + rng.choice([-1, 1]) * rng.uniform(0.32, 0.56)
        size = rng.uniform(0.026, 0.075)
        ellipsoid(pathmat, (x, -0.035, z), (size * 1.3, size * 0.43, size * 0.79), rng.choice(['b09e78', '9b8967', 'c2b48b', '968b6b']), 3, 5, jitter=0.19)
    for x, z, sc in [(-9.22, -0.86, 0.96), (-8.78, 0.53, 0.76), (8.74, -6.62, 0.95)]:
        for j in range(2):
            banana(x + rng.uniform(-0.2, 0.2), z + rng.uniform(-0.1, 0.1), sc * rng.uniform(1.05, 1.57))

def write_glb(path):
    """Serialize geometry by material with embedded PBR textures and indexed triangles."""
    names = list(materials)
    doc = {'asset': {'version': '2.0', 'generator': 'Origin Carbon / original farm model generator'}, 'scene': 0, 'scenes': [{'name': 'Darjeeling foothills agricultural landscape', 'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [], 'textures': [], 'images': [], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}], 'bufferViews': [], 'accessors': [], 'buffers': []}
    binary = bytearray()

    def buffer(data, target=None):
        while len(binary) % 4:
            binary.append(0)
        offset = len(binary)
        binary.extend(data)
        o = {'buffer': 0, 'byteOffset': offset, 'byteLength': len(data)}
        if target:
            o['target'] = target
        doc['bufferViews'].append(o)
        return len(doc['bufferViews']) - 1

    def accessor(values, dt, component, type_, target, normalized=False, bounds=False):
        arr = np.ascontiguousarray(values, dtype=dt)
        b = buffer(arr.tobytes(), target)
        o = {'bufferView': b, 'componentType': component, 'count': len(arr), 'type': type_}
        if normalized:
            o['normalized'] = True
        if bounds:
            o.update(min=arr.min(axis=0).tolist(), max=arr.max(axis=0).tolist())
        doc['accessors'].append(o)
        return len(doc['accessors']) - 1
    tex = {}
    for name, (mime, payload) in images.items():
        i = len(doc['images'])
        doc['images'].append({'name': name, 'bufferView': buffer(payload), 'mimeType': mime})
        doc['textures'].append({'source': i, 'sampler': 0})
        tex[name] = i
    for name, props in materials.items():
        pbr = {'metallicFactor': props['metal'], 'roughnessFactor': props['roughness']}
        if props['albedo']:
            pbr['baseColorTexture'] = {'index': tex[props['albedo']]}
        mat = {'name': name, 'pbrMetallicRoughness': pbr, 'doubleSided': True}
        if props['normal']:
            mat['normalTexture'] = {'index': tex[props['normal']], 'scale': 0.63}
        if props['masked']:
            mat.update(alphaMode='MASK', alphaCutoff=0.43)
        doc['materials'].append(mat)
    labels = {ground: 'Farmyard and lanes', cut: 'Exposed soil profile', water: 'Irrigated rice paddies', earth: 'Tea terraces and vegetable furrows', leafmat: 'Rice, maize, vegetables and grasses', seedmat: 'Harvest and produce', hedges: 'Tea gardens and shade canopy', bark: 'Boughs, trunks and roots', spraymat: 'Canopy leaf sprays', stones: 'Stone inclusions', pathmat: 'Path gravel'}
    for name, m in meshes.items():
        if not m.idx:
            continue
        attrs = {'POSITION': accessor(m.pos, '<f4', 5126, 'VEC3', 34962, bounds=True), 'NORMAL': accessor(m.norm, '<f4', 5126, 'VEC3', 34962)}
        if any((x != WHITE for x in m.color)):
            attrs['COLOR_0'] = accessor(m.color, 'u1', 5121, 'VEC4', 34962, normalized=True)
        if materials[name]['albedo'] or materials[name]['normal']:
            attrs['TEXCOORD_0'] = accessor(m.uv, '<f4', 5126, 'VEC2', 34962)
        dt, component = ('<u2', 5123) if len(m.pos) < 65536 else ('<u4', 5125)
        indices = accessor(m.idx, dt, component, 'SCALAR', 34963)
        prim = {'mode': 4, 'attributes': attrs, 'indices': indices, 'material': names.index(name)}
        k = len(doc['meshes'])
        label = labels.get(name, name)
        doc['meshes'].append({'name': label, 'primitives': [prim]})
        doc['nodes'].append({'name': label, 'mesh': k})
        doc['scenes'][0]['nodes'].append(k)
    while len(binary) % 4:
        binary.append(0)
    doc['buffers'] = [{'byteLength': len(binary)}]
    js = json.dumps(doc, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    payload = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(binary)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(binary), b'BIN\x00') + binary
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(payload)
    print(f'{path}: {len(payload):,} bytes, {len(meshes)} batches, {sum((len(m.idx) // 3 for m in meshes.values())):,} triangles.')

def main():
    make_textures()
    farm_base()
    rice()
    tea_bed()
    maize()
    vegetables()
    tree(-8.81, -6.22, 3.98, 1.59, ['749355', '839d5b', '69874d', '869b5e'], 0.31)
    tree(-8.89, -0.02, 3.18, 1.35, ['789655', '839f57', '779248', '8f9e53'], 1.18)
    tree(8.82, -6.16, 4.14, 1.57, ['779551', '86a15a', '708a4e', '849751'], 0.84)
    groundwork()
    write_glb(OUTPUT)
if __name__ == '__main__':
    main()
