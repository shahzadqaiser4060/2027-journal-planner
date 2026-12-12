"""Quiet Line motif library.

Every motif is hand-written vector geometry in a 100 x 100 unit box (y grows downward).
A motif is a list of parts:
  ('o', path)  closed outline shape, drawn at 1.0 pt (colourable)
  ('d', path)  open inner detail stroke, drawn at 0.5 pt
  ('k', x, y)  solid dot (the only solid black allowed, kept under 1.5 mm)
A path is a list of segments: ('M',x,y) ('L',x,y) ('C',x1,y1,x2,y2,x,y) ('Z',).
Nothing here is traced or generated from an image; shapes are plain point lists and splines.
"""
import math


# ---------- path helpers ----------
def S(pts, closed=True):
    """Smooth Catmull-Rom spline through pts."""
    n = len(pts)
    if n < 3:
        return [('M',) + tuple(pts[0])] + [('L',) + tuple(p) for p in pts[1:]]
    segs = [('M', pts[0][0], pts[0][1])]
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        if closed:
            p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        else:
            p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        segs.append(('C', c1[0], c1[1], c2[0], c2[1], p2[0], p2[1]))
    if closed:
        segs.append(('Z',))
    return segs


def P(pts, closed=True):
    segs = [('M',) + tuple(pts[0])] + [('L',) + tuple(p) for p in pts[1:]]
    if closed:
        segs.append(('Z',))
    return segs


def D(s):
    """Parse a small absolute-coordinate SVG path string (M L C Z)."""
    out, tok, i = [], s.replace(',', ' ').split(), 0
    while i < len(tok):
        t = tok[i]
        if t == 'M' or t == 'L':
            out.append((t, float(tok[i + 1]), float(tok[i + 2]))); i += 3
        elif t == 'C':
            out.append(('C',) + tuple(float(v) for v in tok[i + 1:i + 7])); i += 7
        elif t == 'Z':
            out.append(('Z',)); i += 1
        else:
            raise ValueError(t)
    return out


def ell(cx, cy, rx, ry, rot=0, wob=(1, 1.04, 0.98, 1.03, 1, 0.97, 1.03, 0.99)):
    """Ellipse as a spline with a little wobble so it is never perfectly symmetric."""
    a = math.radians(rot)
    pts = []
    for i, w in enumerate(wob):
        t = 2 * math.pi * i / len(wob)
        x, y = rx * w * math.cos(t), ry * w * math.sin(t)
        pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    return S(pts)


def star(cx, cy, radii, inner, rot=-90):
    pts, n = [], len(radii)
    for i, R in enumerate(radii):
        a = math.radians(rot + 360 * i / n)
        pts.append((cx + R * math.cos(a), cy + R * math.sin(a)))
        a2 = math.radians(rot + 360 * (i + .5) / n)
        r = inner[i % len(inner)]
        pts.append((cx + r * math.cos(a2), cy + r * math.sin(a2)))
    return pts


def band(center, w):
    """Closed ribbon of width w around a centre line."""
    left, right = [], []
    for i, (x, y) in enumerate(center):
        x0, y0 = center[max(i - 1, 0)]
        x1, y1 = center[min(i + 1, len(center) - 1)]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        left.append((x + nx, y + ny)); right.append((x - nx, y - ny))
    return S(left + right[::-1])


def frond(spiky):
    """Fern frond / pine sprig silhouette: one closed shape built from a tapering row of lobes."""
    pts = [(48, 97)]
    ys = [84, 70, 56, 43, 31, 20]
    wl = [30, 34, 30, 25, 19, 12]
    wr = [34, 31, 33, 22, 20, 11]
    for y, w in zip(ys, wl):
        pts += [(50 - w, y - (10 if spiky else 4)), (45, y - 9)]
    pts.append((52, 3))
    for y, w in zip(ys[::-1], wr[::-1]):
        pts += [(56, y - 10), (52 + w, y - (12 if spiky else 5))]
    pts.append((54, 97))
    return P(pts) if spiky else S(pts)


# ---------- motifs ----------
M = {}


def motif(fn):
    M[fn.__name__] = fn()
    return fn


# January: Citrus
@motif
def orange_slice():
    return [('o', ell(50, 50, 45, 44)),
            ('d', S([(9, 40), (50, 51), (91, 60)], False)),
            ('d', S([(30, 11), (50, 51), (67, 91)], False)),
            ('d', S([(73, 12), (50, 51), (29, 89)], False))]


@motif
def lemon():
    return [('o', S([(5, 53), (17, 34), (40, 22), (66, 23), (86, 38), (97, 49), (87, 61), (70, 77), (44, 81), (20, 71)])),
            ('d', S([(26, 42), (38, 33), (54, 30)], False))]


@motif
def leaf():
    return [('o', D('M 8 84 C 12 38 52 12 93 12 C 92 56 56 92 8 84 Z')),
            ('d', D('M 8 84 C 36 62 58 40 76 26'))]


@motif
def pip():
    return [('o', S([(52, 6), (68, 36), (73, 64), (53, 92), (31, 72), (36, 40)]))]


# February: Seeds and pods
@motif
def seed_head():
    return [('o', S([(50, 28), (73, 35), (81, 56), (67, 77), (50, 82), (34, 78), (21, 57), (27, 36)])),
            ('o', S([(26, 28), (36, 10), (49, 20), (63, 8), (76, 27), (51, 35)])),
            ('d', S([(50, 82), (52, 91), (48, 99)], False)),
            ('d', S([(41, 37), (37, 56), (43, 78)], False)),
            ('d', S([(60, 37), (65, 56), (58, 79)], False))]


@motif
def pod():
    return [('o', D('M 5 28 C 32 14 78 30 96 74 C 68 86 22 72 5 28 Z')),
            ('d', D('M 12 33 C 40 36 70 52 90 72')),
            ('d', D('M 30 44 C 38 38 48 42 50 52')),
            ('d', D('M 52 54 C 60 49 70 54 71 64'))]


@motif
def sprout():
    return [('o', D('M 50 62 C 30 60 10 46 7 22 C 32 22 49 38 50 62 Z')),
            ('o', D('M 51 52 C 54 28 70 10 94 6 C 95 32 78 50 51 52 Z')),
            ('d', D('M 50 52 C 52 68 47 84 50 98'))]


@motif
def small_pot():
    return [('o', P([(21, 38), (79, 38), (70, 94), (31, 94)])),
            ('o', P([(13, 16), (87, 17), (86, 39), (14, 38)])),
            ('d', D('M 31 50 C 30 62 34 76 37 86'))]


# March: Wind
@motif
def kite():
    return [('o', P([(51, 3), (86, 38), (45, 80), (16, 34)])),
            ('d', D('M 51 3 L 45 80')),
            ('d', D('M 16 34 L 86 38')),
            ('d', S([(45, 80), (55, 87), (43, 92), (53, 99)], False))]


@motif
def paper_plane():
    return [('o', P([(3, 44), (97, 12), (60, 90), (45, 60)])),
            ('d', D('M 97 12 L 45 60')),
            ('d', D('M 45 60 L 49 76'))]


@motif
def ribbon():
    return [('o', band([(8, 44), (27, 24), (50, 42), (72, 62), (93, 42)], 20)),
            ('d', S([(20, 42), (30, 34), (40, 40)], False))]


@motif
def cloud():
    return [('o', D('M 18 72 C 3 72 1 51 17 49 C 14 30 40 22 48 37 C 57 19 86 26 81 47 C 99 47 99 72 82 72 Z'))]


# April: Rain walk
@motif
def umbrella():
    return [('o', D('M 5 53 C 9 21 38 6 54 7 C 79 9 95 30 95 55 C 87 46 78 46 72 55 C 64 46 56 46 50 55 '
                    'C 42 46 34 46 28 55 C 21 46 12 46 5 53 Z')),
            ('d', D('M 50 55 L 50 84 C 50 97 35 97 35 86')),
            ('d', D('M 54 7 C 40 20 30 36 28 55')),
            ('d', D('M 54 7 C 64 20 71 36 72 55'))]


@motif
def boot():
    return [('o', D('M 33 7 L 63 8 C 60 30 62 50 65 58 C 81 60 95 66 95 79 L 95 88 L 29 88 C 29 60 36 40 33 7 Z')),
            ('d', D('M 34 22 C 44 26 54 25 62 22')),
            ('d', D('M 29 78 C 50 80 75 80 95 79'))]


@motif
def puddle_ring():
    return [('o', ell(50, 55, 46, 27)),
            ('d', S([(21, 55), (33, 43), (52, 40), (70, 45)], False)),
            ('d', S([(35, 66), (51, 71), (68, 66)], False))]


@motif
def drop():
    return [('o', S([(48, 5), (66, 38), (76, 64), (52, 93), (26, 68), (34, 38)])),
            ('d', S([(38, 62), (42, 74), (52, 80)], False))]


# May: Bees
@motif
def bee():
    return [('o', ell(36, 30, 17, 24, -24)),
            ('o', ell(63, 27, 18, 25, 22)),
            ('o', ell(50, 62, 36, 25, -6)),
            ('d', D('M 40 39 C 46 52 46 72 39 85')),
            ('d', D('M 59 38 C 65 51 65 71 60 86')),
            ('k', 78, 58)]


def _hex(cx, cy, r, skew=0):
    return P([(cx + (r + (skew if i == 1 else 0)) * math.cos(math.radians(60 * i - 90)),
               cy + r * math.sin(math.radians(60 * i - 90))) for i in range(6)])


@motif
def honeycomb():
    return [('o', _hex(28, 30, 24)), ('o', _hex(71, 31, 24, 1)), ('o', _hex(50, 68, 24))]


@motif
def hexcell():
    return [('o', _hex(50, 50, 46, 2)),
            ('d', S([(28, 40), (32, 30), (42, 24)], False))]


@motif
def daisy():
    parts = []
    for i, (rx, ry) in enumerate([(13, 22), (14, 21), (13, 23), (14, 22), (13, 21)]):
        a = math.radians(72 * i - 90 + 6)
        parts.append(('o', ell(50 + 27 * math.cos(a), 50 + 27 * math.sin(a), rx, ry, 72 * i + 6)))
    parts.append(('o', ell(50, 50, 13, 12.5)))
    return parts


@motif
def jar():
    return [('o', D('M 22 30 C 14 36 12 44 12 52 L 12 83 C 12 93 18 97 28 97 L 72 97 C 82 97 88 93 88 83 '
                    'L 88 52 C 88 44 86 36 78 30 Z')),
            ('o', P([(20, 8), (80, 9), (80, 30), (20, 30)])),
            ('d', D('M 12 58 C 38 62 62 62 88 58')),
            ('d', D('M 24 70 C 23 78 25 84 29 88'))]


# June: Shoreline
@motif
def shell():
    return [('o', D('M 50 92 C 30 90 5 62 7 40 C 11 16 36 7 50 7 C 67 7 91 18 93 42 C 95 62 70 90 50 92 Z')),
            ('d', D('M 50 90 C 40 66 30 44 24 24')),
            ('d', D('M 50 90 C 51 60 51 36 50 11')),
            ('d', D('M 50 90 C 61 66 72 46 79 27'))]


@motif
def pebble():
    return [('o', S([(8, 56), (20, 30), (48, 20), (76, 26), (93, 50), (80, 74), (50, 82), (22, 76)])),
            ('d', S([(24, 46), (34, 34), (50, 30)], False))]


@motif
def starfish():
    return [('o', S(star(50, 52, [46, 43, 47, 44, 45], [19, 20, 18, 20, 19]))),
            ('k', 50, 50), ('k', 50, 34), ('k', 64, 46)]


@motif
def wave_curl():
    return [('o', D('M 4 82 C 9 42 39 11 69 16 C 92 20 96 46 80 56 C 68 62 56 54 60 44 C 50 50 46 66 60 74 '
                    'C 74 82 90 78 96 81 L 96 91 L 4 91 Z')),
            ('d', D('M 16 78 C 22 54 40 32 62 30'))]


# July: Fruit stand
@motif
def berry():
    return [('o', D('M 50 95 C 26 85 9 58 15 36 C 21 21 79 22 85 37 C 91 58 74 86 50 95 Z')),
            ('o', P([(20, 30), (35, 15), (46, 25), (52, 6), (60, 25), (75, 16), (81, 32), (63, 37), (50, 44), (36, 37)])),
            ('k', 36, 56), ('k', 62, 54), ('k', 50, 70), ('k', 30, 44), ('k', 68, 70)]


@motif
def melon_wedge():
    return [('o', D('M 5 33 L 95 29 C 93 70 70 91 48 91 C 26 91 7 70 5 33 Z')),
            ('d', D('M 14 34 C 16 64 30 81 49 81 C 68 81 84 62 86 31')),
            ('k', 38, 52), ('k', 56, 60), ('k', 64, 44)]


@motif
def cherries():
    return [('o', ell(30, 72, 22, 21)), ('o', ell(71, 75, 20, 21)),
            ('o', D('M 55 14 C 62 -6 86 -4 97 6 C 90 28 66 28 55 14 Z')),
            ('d', D('M 31 51 C 36 34 46 22 55 14')),
            ('d', D('M 70 54 C 68 38 62 24 55 14'))]


@motif
def basket():
    return [('o', P([(13, 47), (87, 47), (78, 94), (23, 94)])),
            ('o', P([(7, 30), (93, 31), (92, 49), (8, 48)])),
            ('d', D('M 21 30 C 21 2 79 2 79 30')),
            ('d', D('M 17 63 C 40 66 62 66 83 63')),
            ('d', D('M 20 79 C 40 82 60 82 80 79'))]


# August: Sky
@motif
def balloon():
    return [('o', D('M 50 4 C 76 4 92 22 90 42 C 88 56 70 64 61 72 L 40 72 C 30 64 12 56 10 42 C 8 22 26 4 50 4 Z')),
            ('o', P([(37, 79), (63, 79), (61, 99), (39, 99)])),
            ('d', D('M 50 4 C 34 22 34 54 44 72')),
            ('d', D('M 50 4 C 66 22 66 54 57 72')),
            ('d', D('M 41 72 L 39 79')), ('d', D('M 60 72 L 61 79'))]


@motif
def sun_arc():
    return [('o', D('M 9 78 C 9 42 34 28 52 28 C 73 28 91 46 91 78 Z')),
            ('d', D('M 50 6 L 50 17')), ('d', D('M 16 20 L 24 30')), ('d', D('M 86 22 L 78 31'))]


@motif
def bird():
    return [('o', D('M 5 50 C 20 34 44 30 60 38 C 70 27 86 29 90 40 L 98 45 L 90 49 C 88 65 66 77 44 73 '
                    'C 30 71 16 62 5 50 Z')),
            ('d', D('M 34 48 C 44 61 58 61 66 50')),
            ('k', 81, 39)]


@motif
def cloud_b():
    return [('o', D('M 14 70 C 1 68 2 50 15 49 C 13 36 30 28 40 38 C 46 18 78 18 80 42 C 97 40 100 68 84 70 Z'))]


# September: Desk
@motif
def pencil():
    return [('o', P([(6, 38), (72, 37), (72, 63), (6, 62)])),
            ('o', P([(72, 37), (96, 50), (72, 63)])),
            ('d', D('M 20 38 L 20 62')), ('d', D('M 88 46 L 88 54'))]


@motif
def paper_clip():
    return [('o', D('M 28 30 C 28 2 72 2 72 30 L 72 70 C 72 98 28 98 28 70 Z')),
            ('d', D('M 60 34 L 60 68 C 60 84 40 84 40 68 L 40 26'))]


@motif
def notebook():
    return [('o', P([(17, 7), (85, 9), (83, 93), (15, 91)])),
            ('o', P([(42, 24), (72, 25), (72, 47), (42, 46)])),
            ('d', D('M 29 8 L 27 92')),
            ('d', D('M 42 60 C 52 61 62 61 72 60'))]


@motif
def fallen_leaf():
    return [('o', S([(50, 97), (40, 80), (21, 79), (28, 62), (9, 52), (26, 42), (17, 23), (38, 28), (51, 5),
                     (60, 28), (83, 21), (74, 42), (93, 55), (72, 63), (81, 81), (60, 80)])),
            ('d', D('M 50 97 C 53 70 48 40 51 16'))]


# October: Forest floor
@motif
def mushroom():
    return [('o', D('M 37 48 C 40 70 34 84 31 93 L 71 93 C 66 82 60 70 62 48 Z')),
            ('o', D('M 5 54 C 5 22 30 7 52 7 C 77 7 97 26 95 55 C 70 61 30 61 5 54 Z')),
            ('d', D('M 24 34 C 28 26 36 22 44 22')),
            ('d', D('M 62 26 C 70 28 76 34 78 42'))]


@motif
def acorn():
    return [('o', D('M 25 44 C 23 70 40 93 52 95 C 64 93 79 70 77 44 Z')),
            ('o', D('M 17 45 C 15 24 36 13 50 13 C 67 13 87 24 85 46 C 62 52 40 52 17 45 Z')),
            ('d', D('M 50 13 C 50 8 54 4 59 2')),
            ('d', D('M 28 34 C 42 28 60 28 74 34'))]


@motif
def fern():
    return [('o', frond(False)), ('d', D('M 51 95 C 53 66 49 36 52 10'))]


@motif
def pine_cone():
    return [('o', S([(50, 5), (72, 20), (85, 46), (76, 75), (52, 95), (27, 77), (17, 48), (30, 20)])),
            ('d', D('M 23 36 C 40 48 62 48 81 34')),
            ('d', D('M 19 57 C 38 69 64 69 83 56')),
            ('d', D('M 30 78 C 44 86 60 86 73 77'))]


# November: Evening light
@motif
def lantern():
    return [('o', P([(25, 32), (75, 32), (81, 92), (19, 92)])),
            ('o', P([(31, 11), (69, 12), (80, 32), (20, 32)])),
            ('d', D('M 38 11 C 38 1 62 1 62 12')),
            ('d', D('M 42 32 L 40 92')), ('d', D('M 59 32 L 62 92'))]


@motif
def candle_jar():
    return [('o', D('M 17 42 L 83 42 L 83 85 C 83 95 76 97 68 97 L 32 97 C 24 97 17 95 17 85 Z')),
            ('o', D('M 50 1 C 68 14 70 28 51 37 C 30 29 33 14 50 1 Z')),
            ('d', D('M 51 37 L 50 46')),
            ('d', D('M 17 58 C 40 62 60 62 83 58'))]


@motif
def evening_star():
    return [('o', P(star(50, 53, [47, 44, 46, 45, 43], [20, 19, 21, 19, 20])))]


@motif
def mug():
    return [('o', D('M 68 36 C 97 33 99 74 68 73 Z')),
            ('o', D('M 13 23 L 75 24 L 71 85 C 71 91 64 93 58 93 L 30 93 C 24 93 18 91 18 85 Z')),
            ('d', D('M 24 36 C 23 50 25 64 27 76'))]


# December: Knit and snow
@motif
def mitten():
    return [('o', D('M 29 78 L 28 56 C 13 54 7 40 15 32 C 21 26 30 30 32 38 C 30 17 44 5 58 7 '
                    'C 79 9 87 30 83 56 L 81 78 Z')),
            ('o', P([(23, 74), (87, 74), (86, 97), (24, 97)])),
            ('d', D('M 44 22 C 50 16 58 15 64 18'))]


@motif
def scarf():
    return [('o', P([(58, 34), (86, 42), (79, 95), (53, 91)])),
            ('o', band([(12, 34), (38, 22), (64, 26), (88, 40)], 24)),
            ('d', D('M 60 80 L 58 91')), ('d', D('M 68 82 L 67 93')), ('d', D('M 75 84 L 74 94'))]


@motif
def snowflake():
    pts = []
    for k, L in enumerate([46, 43, 45, 47, 44, 45]):
        a = math.radians(60 * k - 90)
        n = math.radians(60 * k - 120)
        pts.append((50 + 15 * math.cos(n), 50 + 15 * math.sin(n)))
        px, py = -math.sin(a) * 7, math.cos(a) * 7
        pts.append((50 + (L - 6) * math.cos(a) - px, 50 + (L - 6) * math.sin(a) - py))
        pts.append((50 + L * math.cos(a), 50 + L * math.sin(a)))
        pts.append((50 + (L - 6) * math.cos(a) + px, 50 + (L - 6) * math.sin(a) + py))
    return [('o', P(pts))]


@motif
def pine_sprig():
    return [('o', frond(True)), ('d', D('M 51 95 C 53 66 49 36 52 10'))]


# Neutral set
@motif
def leaf_b():
    return [('o', D('M 50 96 C 18 78 12 40 46 5 C 86 36 84 76 50 96 Z')),
            ('d', D('M 50 96 C 52 66 48 36 47 14'))]


@motif
def pebble_b():
    return [('o', S([(12, 48), (30, 22), (62, 16), (88, 38), (90, 64), (66, 84), (34, 82), (14, 68)])),
            ('d', S([(66, 30), (76, 40), (79, 52)], False))]


@motif
def bead():
    return [('o', ell(50, 50, 46, 45))]


@motif
def spark():
    return [('o', P(star(50, 50, [47, 44, 46, 45], [15, 14, 16, 15])))]


THEMES = [
    dict(name='Citrus', main=['orange_slice', 'lemon', 'leaf', 'pip'], simple=['lemon', 'orange_slice', 'leaf', 'pip']),
    dict(name='Seeds and pods', main=['seed_head', 'pod', 'sprout', 'small_pot'], simple=['pod']),
    dict(name='Wind', main=['kite', 'paper_plane', 'ribbon', 'cloud'], simple=['cloud', 'paper_plane', 'ribbon']),
    dict(name='Rain walk', main=['umbrella', 'boot', 'puddle_ring', 'drop'], simple=['drop', 'puddle_ring', 'boot']),
    dict(name='Bees', main=['bee', 'honeycomb', 'daisy', 'jar'], simple=['hexcell']),
    dict(name='Shoreline', main=['shell', 'pebble', 'starfish', 'wave_curl'], simple=['pebble', 'shell', 'starfish']),
    dict(name='Fruit stand', main=['berry', 'melon_wedge', 'cherries', 'basket'], simple=['melon_wedge']),
    dict(name='Sky', main=['balloon', 'sun_arc', 'bird', 'cloud_b'], simple=['cloud_b', 'bird', 'sun_arc']),
    dict(name='Desk', main=['pencil', 'paper_clip', 'notebook', 'fallen_leaf'], simple=['fallen_leaf', 'paper_clip']),
    dict(name='Forest floor', main=['mushroom', 'acorn', 'fern', 'pine_cone'], simple=['pine_cone', 'fern']),
    dict(name='Evening light', main=['lantern', 'candle_jar', 'evening_star', 'mug'], simple=['evening_star']),
    dict(name='Knit and snow', main=['mitten', 'scarf', 'snowflake', 'pine_sprig'], simple=['pine_sprig', 'snowflake']),
]
NEUTRAL = dict(name='Neutral', main=['leaf', 'pebble', 'leaf_b', 'pebble_b', 'spark'],
               simple=['leaf', 'pebble', 'leaf_b', 'pebble_b', 'spark'])


# ---------- geometry ----------
def _bez(p0, p1, p2, p3, n=10):
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        yield (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
               u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])


def path_points(path):
    pts, cur = [], None
    for s in path:
        if s[0] in 'ML':
            cur = (s[1], s[2]); pts.append(cur)
        elif s[0] == 'C':
            for p in _bez(cur, (s[1], s[2]), (s[3], s[4]), (s[5], s[6])):
                pts.append(p)
            cur = (s[5], s[6])
    return pts


def transform(path, f):
    out = []
    for s in path:
        if s[0] in 'ML':
            out.append((s[0],) + f(s[1], s[2]))
        elif s[0] == 'C':
            out.append(('C',) + f(s[1], s[2]) + f(s[3], s[4]) + f(s[5], s[6]))
        else:
            out.append(s)
    return out


# Inner contours that split a shape into extra colourable bands ("rich" drawing, used at large sizes).
NO_INSET = {'boot', 'wave_curl', 'ribbon', 'scarf', 'paper_plane', 'bird', 'pencil', 'bead', 'spark', 'sprout',
            'snowflake', 'fern', 'pine_sprig', 'fallen_leaf', 'starfish', 'evening_star', 'honeycomb', 'daisy'}
DOUBLE = {'pebble', 'pebble_b', 'cloud', 'cloud_b', 'drop', 'pip', 'lemon', 'hexcell', 'puddle_ring', 'pine_cone',
          'orange_slice', 'shell'}


def _inset(path, k):
    q = path_points(path)
    mx = (min(a[0] for a in q) + max(a[0] for a in q)) / 2
    my = (min(a[1] for a in q) + max(a[1] for a in q)) / 2
    return transform(path, lambda x, y: (mx + (x - mx) * k, my + (y - my) * k))


def rich_parts(name):
    out = []
    for p in M[name]:
        out.append(p)
        if p[0] == 'o':
            q = path_points(p[1])
            small = min(max(a[0] for a in q) - min(a[0] for a in q), max(a[1] for a in q) - min(a[1] for a in q)) < 34
            if name in ('honeycomb', 'daisy', 'snowflake', 'starfish', 'evening_star', 'spark', 'fallen_leaf'):
                out.append(('i', _inset(p[1], 0.58)))
            elif name not in NO_INSET and not small:
                out.append(('i', _inset(p[1], 0.78)))
                if name in DOUBLE:
                    out.append(('i', _inset(p[1], 0.5)))
    return out


def placed(name, cx, cy, size, rot=0, fit='max', rich=False):
    """Return the motif's parts moved so its rotated bounding box is centred on (cx, cy) in mm.
    size is the bounding box's longest side (fit='max') or a (w, h) box to fit inside."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    r = lambda x, y: ((x - 50) * ca - (y - 50) * sa, (x - 50) * sa + (y - 50) * ca)
    parts = rich_parts(name) if rich else M[name]
    pts = []
    for p in parts:
        if p[0] == 'k':
            pts.append(r(p[1], p[2]))
        else:
            pts += [r(*q) for q in path_points(p[1])]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    bw, bh = x1 - x0, y1 - y0
    k = size / max(bw, bh) if fit == 'max' else min(size[0] / bw, size[1] / bh)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    f = lambda x, y: (cx + (r(x, y)[0] - mx) * k, cy + (r(x, y)[1] - my) * k)
    out, mind = [], 1e9
    for p in parts:
        if p[0] == 'k':
            out.append(('k',) + f(p[1], p[2]))
        else:
            tp = transform(p[1], f)
            out.append((p[0], tp))
            if p[0] == 'o':
                q = path_points(tp)
                mind = min(mind, min(max(a[0] for a in q) - min(a[0] for a in q),
                                     max(a[1] for a in q) - min(a[1] for a in q)))
    return dict(parts=out, bbox=(cx - bw * k / 2, cy - bh * k / 2, bw * k, bh * k), min_shape=mind, name=name)
