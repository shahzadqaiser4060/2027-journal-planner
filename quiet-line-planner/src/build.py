"""Builds the 2027 Quiet Line printable planner (A4, black ink only) from src/content.json.

Run:  python3 src/build.py            -> out/2027-quiet-line-planner-A4.pdf + out/qa-report.json
All measurements are millimetres on the A4 master; y runs down from the top of the content area.
"""
import calendar, json, math, os, random, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import mm
from motifs import THEMES, NEUTRAL, placed

ROOT = os.path.dirname(HERE)
C = json.load(open(os.path.join(HERE, 'content.json'), encoding='utf-8'))
YEAR, MONTHS = C['Y'], C['MONTHS']
PG = {p['id']: p for p in C['PAGES']}
PAGE_COUNT = 198  # the page count the repo's START-HERE.html gives for this planner

for name, f in [('Title', 'DMSerifDisplay-Regular'), ('Body', 'Nunito-Regular'), ('Bold', 'Nunito-Bold'),
                ('Accent', 'Caveat-Regular')]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(ROOT, 'fonts', f + '.ttf')))

# ---- design constants (skill sections 2 to 6) ----
PW, PH = 210, 297
M_TOP, M_OUT, M_BIND = 14, 12, 18
CW, CH = 180, 269
HEAD, BODY_Y, BODY_H, FOOT_Y = 24, 29, 233, 265
COL, GUT = 12.25, 3
VGAP, PAD, RAD, PITCH = 4, 4, 2.5, 7
W_ART, W_BOX, W_CELL, W_WRITE = 1.0, 0.75, 0.5, 0.3
ALLOWED_W = {W_ART, W_BOX, W_CELL, W_WRITE}
ALLOWED_F = {('Title', 30), ('Title', 54), ('Bold', 11), ('Body', 9), ('Body', 7), ('Accent', 14)}
HALF, THIRD, QUARTER = 88.5, 58, 42.75
LABEL_BASE = 6.8          # label baseline below box top (4 mm padding + cap height)
START = LABEL_BASE + 6    # content starts 6 mm below the label baseline
COVER = {'cover': (45, 60), 'mcover': (40, 50), 'cal': (0, 10), 'weekly': (0, 8), 'tracker': (0, 35),
         'plain': (0, 5), 'colour': (80, 90)}

QA = dict(weights=set(), fonts=set(), out_of_area=[], coverage=[], small_shapes=[], text_overflow=[], notes=[])


def colx(c):
    return c * (COL + GUT)


def span(n):
    return n * (COL + GUT) - GUT


def seed(*a):
    return random.Random(zlib.crc32(repr(a).encode()))


def sw(s, font, size, track=0):
    return (pdfmetrics.stringWidth(s, font, size) + track * max(len(s) - 1, 0)) / mm


def wrap(s, font, size, w):
    out, cur = [], ''
    for word in s.split():
        t = (cur + ' ' + word).strip()
        if sw(t, font, size) <= w or not cur:
            cur = t
        else:
            out.append(cur); cur = word
    return out + ([cur] if cur else [])


class Page:
    def __init__(self, c, spec):
        self.c, self.s, self.n = c, spec, spec['n']
        self.odd = self.n % 2 == 1
        self.x0 = M_BIND if self.odd else M_OUT     # odd pages bind on the left
        self.art_area = 0.0
        self.theme = THEMES[spec['theme']] if spec.get('theme') is not None else NEUTRAL

    # --- low level, every primitive is recorded for the QA report ---
    def X(self, x): return (self.x0 + x) * mm
    def Y(self, y): return (PH - M_TOP - y) * mm

    def ext(self, x0, y0, x1, y1, what, tab=False):
        if tab:
            ok = min(self.x0 + x0, PW - self.x0 - x1) >= -M_BIND and 5 - 1e-6 <= self.x0 + x0 and self.x0 + x1 <= PW - 5 + 1e-6
        else:
            ok = x0 >= -0.3 and x1 <= CW + 0.3 and y0 >= -0.3 and y1 <= CH + 0.3
        if not ok:
            QA['out_of_area'].append((self.n, what, round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)))

    def stroke(self, w, gray=0.0):
        QA['weights'].add(w)
        self.c.setLineWidth(w); self.c.setStrokeGray(gray); self.c.setLineCap(1); self.c.setLineJoin(1)

    def line(self, x1, y1, x2, y2, w, gray=0.0):
        self.stroke(w, gray); self.c.line(self.X(x1), self.Y(y1), self.X(x2), self.Y(y2))
        self.ext(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2), 'line')

    def wline(self, x1, x2, y):
        self.line(x1, y, x2, y, W_WRITE, 0.5)

    def rect(self, x, y, w, h, wt, r=0, tab=False):
        self.stroke(wt)
        if r:
            self.c.roundRect(self.X(x), self.Y(y + h), w * mm, h * mm, r * mm, stroke=1, fill=0)
        else:
            self.c.rect(self.X(x), self.Y(y + h), w * mm, h * mm, stroke=1, fill=0)
        self.ext(x, y, x + w, y + h, 'rect', tab)

    def text(self, x, y, s, font='Body', size=9, align='l', track=0, maxw=None, tab=False):
        QA['fonts'].add((font, size))
        w = sw(s, font, size, track)
        if maxw is not None and w > maxw + 0.05:
            QA['text_overflow'].append((self.n, s, round(w, 1), round(maxw, 1)))
        if align == 'r': x -= w
        elif align == 'c': x -= w / 2
        self.c.setFillGray(0)
        t = self.c.beginText(self.X(x), self.Y(y)); t.setFont(font, size); t.setCharSpace(track); t.textOut(s)
        self.c.drawText(t); self.c.setFillGray(0)
        self.ext(x, y - size * 0.26, x + w, y + size * 0.08, 'text:' + s[:20], tab)
        return w

    def fit(self, x, y, s, w, align='l'):
        """Body text at 9 pt, dropping to the 7 pt micro size when it would not fit."""
        size = 9 if sw(s, 'Body', 9) <= w else 7
        self.text(x, y, s, 'Body', size, align, maxw=w)

    def para(self, x, y, s, w, size=9, lead=None, font='Body', maxlines=99):
        lead = lead or size * 0.47
        for i, ln in enumerate(wrap(s, font, size, w)[:maxlines]):
            self.text(x, y + i * lead, ln, font, size, maxw=w)
        return y + len(wrap(s, font, size, w)[:maxlines]) * lead

    def dot(self, x, y, d):
        self.c.setFillGray(0); self.c.circle(self.X(x), self.Y(y), d / 2 * mm, stroke=0, fill=1)

    def link(self, x, y, w, h, key):
        self.c.linkRect('', key, (self.X(x), self.Y(y + h), self.X(x + w), self.Y(y)), relative=0, thickness=0)

    # --- art ---
    def art(self, pl, minimum=4.0, count=True):
        for p in pl['parts']:
            if p[0] == 'k':
                self.dot(p[1], p[2], 1.0); continue
            self.stroke(W_ART if p[0] == 'o' else W_CELL)
            self.c.setFillGray(1)
            closed = p[0] in 'oi'
            pa = self.c.beginPath()
            for s in p[1]:
                if s[0] == 'M': pa.moveTo(self.X(s[1]), self.Y(s[2]))
                elif s[0] == 'L': pa.lineTo(self.X(s[1]), self.Y(s[2]))
                elif s[0] == 'C': pa.curveTo(self.X(s[1]), self.Y(s[2]), self.X(s[3]), self.Y(s[4]), self.X(s[5]), self.Y(s[6]))
                else: pa.close()
            self.c.drawPath(pa, stroke=1, fill=1 if closed else 0)   # white fill only hides overlaps
            self.c.setFillGray(0)
        x, y, w, h = pl['bbox']
        self.ext(x, y, x + w, y + h, 'art:' + pl['name'])
        if count:
            self.art_area += w * h
        if pl['min_shape'] < minimum - 0.05:
            QA['small_shapes'].append((self.n, pl['name'], round(pl['min_shape'], 2), minimum))

    def spacer(self, kind, x, y, r):
        if kind == 0:
            self.dot(x, y, 1.2)
        elif kind == 1:   # short dash
            a = r.uniform(-0.6, 0.6)
            self.line(x - 1.6 * math.cos(a), y - 1.6 * math.sin(a), x + 1.6 * math.cos(a), y + 1.6 * math.sin(a), W_CELL)
        else:             # small four-point spark
            self.art(placed('spark', x, y, 4.2, r.uniform(-12, 12)), minimum=0, count=False)

    def cluster(self, x, y, w, h, names, sizes, pos, key, spacers=5, minimum=4.0):
        """Odd number of main elements plus up to five tiny spacers inside the box x, y, w, h."""
        r = seed(key)
        boxes = []
        for nm, sz, (fx, fy) in zip(names, sizes, pos):
            pl = placed(nm, x + fx * w, y + fy * h, sz, r.uniform(-16, 16), rich=sz >= 30)
            self.art(pl, minimum); boxes.append(pl['bbox'])
        done = tries = 0
        while done < spacers and tries < 80:
            tries += 1
            sx, sy = x + r.uniform(0.06, 0.94) * w, y + r.uniform(0.08, 0.92) * h
            if all(not (b[0] - 2.5 < sx < b[0] + b[2] + 2.5 and b[1] - 2.5 < sy < b[1] + b[3] + 2.5) for b in boxes):
                self.spacer(done % 3, sx, sy, r); boxes.append((sx - 2, sy - 2, 4, 4)); done += 1

    # --- components (skill section 6) ---
    def header(self, title, sub=None, art=True, label_style=False):
        tx = 0 if self.odd else CW
        al = 'l' if self.odd else 'r'
        if label_style:
            self.text(tx, 16, title.upper(), 'Bold', 11, al, 0.88, maxw=CW)
        else:
            self.text(tx, 16, title, 'Title', 30, al, maxw=CW - 44)
        if sub:
            self.text(tx, 22, sub, 'Body', 9, al, maxw=CW - 44)
        self.line(0, HEAD, CW, HEAD, W_BOX)
        if art:
            ax = CW - 40 if self.odd else 0
            r = seed('head', self.s['key'])
            main = r.choice(self.theme['main']); small = self.theme['simple']
            flip = self.odd
            xs = (27, 9, 8.5) if flip else (13, 31, 31.5)
            self.art(placed(main, ax + xs[0], 11.2, (24, 19.5), r.uniform(-8, 8), fit='box'))
            self.art(placed(small[r.randrange(len(small))], ax + xs[1], 6.6, (10.5, 9.5), r.uniform(-14, 14), fit='box'))
            self.art(placed(small[r.randrange(len(small))], ax + xs[2], 17.2, (9.5, 8.5), r.uniform(-14, 14), fit='box'))
            for i, (dx, dy) in enumerate([(17.5, 2.2), (16.5, 12.2), (18.5, 21.2)]):
                self.spacer(i % 2, ax + (dx if flip else 40 - dx), dy, r)

    def footer(self):
        bx, ox = (0, CW) if self.odd else (CW, 0)
        self.text(bx, FOOT_Y + 3.2, self.s['sec'], 'Body', 7, 'l' if self.odd else 'r')
        self.text(ox, FOOT_Y + 3.2, str(self.n), 'Body', 7, 'r' if self.odd else 'l')

    def tab(self):
        i = self.s.get('tab')
        if i is None:
            return
        x = CW + 2 if self.odd else -7           # 5 mm from the paper edge, 2 mm from the content area
        y = BODY_Y + i * 19.5
        self.rect(x, y, 5, 17.5, W_BOX, tab=True)
        lab = MONTHS[i][:3].upper()
        self.c.saveState(); self.c.translate(self.X(x + 3.4), self.Y(y + 8.75)); self.c.rotate(90)
        QA['fonts'].add(('Body', 7)); self.c.setFont('Body', 7); self.c.setFillGray(0)
        self.c.drawCentredString(0, 0, lab); self.c.restoreState()
        self.link(x, y, 5, 17.5, 'sec-m%d' % i)

    def box(self, x, y, w, h, label=None):
        self.rect(x, y, w, h, W_BOX, RAD)
        if label:
            self.text(x + PAD, y + LABEL_BASE, label.upper(), 'Bold', 11, track=0.88, maxw=w - 2 * PAD)
            return y + START
        return y + PAD

    def check(self, x, yline):
        self.rect(x, yline - 4.9, 4, 4, W_BOX, 0.8)

    def rows(self, y_start, y_bottom):
        out, y = [], y_start + PITCH
        while y <= y_bottom - PAD + 0.01:
            out.append(y); y += PITCH
        return out

    def lined(self, x, y, w, h, label=None, items=(), checks=False, dots=False, prompts=None, numbered=False):
        ys = self.rows(self.box(x, y, w, h, label), y + h)
        if dots:
            self.dotgrid(x, (y + START if label else y + PAD), w, y + h)
            return ys
        if prompts:
            return self.prompt_rows(x, w, ys, prompts)
        for i, yl in enumerate(ys):
            tx = x + PAD
            if checks:
                self.check(tx, yl); tx += 6.5
            if numbered:
                self.text(tx, yl - 1.6, '%d.' % (i + 1), 'Body', 9); tx += 5
            if i < len(items):
                self.fit(tx, yl - 1.6, items[i], x + w - PAD - tx)
            self.wline(tx, x + w - PAD, yl)
        if len(items) > len(ys):
            QA['notes'].append('p%d: %d list items did not fit' % (self.n, len(items) - len(ys)))
        return ys

    def prompt_rows(self, x, w, ys, prompts):
        n, p = len(ys), len(prompts)
        per = [max(1, (n - p) // p)] * p
        for i in range(n - p - sum(per)):
            per[i % p] += 1
        i = 0
        for q, k in zip(prompts, per):
            if i >= n: QA['notes'].append('p%d: prompt dropped: %s' % (self.n, q)); break
            self.fit(x + PAD, ys[i] - 1.6, q, w - 2 * PAD); i += 1
            for _ in range(k):
                if i < n: self.wline(x + PAD, x + w - PAD, ys[i]); i += 1
        return ys

    def dotgrid(self, x, ytop, w, ybot):
        nx, ny = int((w - 2 * PAD) // 5), int((ybot - PAD - ytop) // 5)
        ox = x + (w - nx * 5) / 2
        for i in range(nx + 1):
            for j in range(ny + 1):
                self.dot(ox + i * 5, ytop + j * 5, 0.4)

    def field(self, x, w, yl, label):
        tw = self.text(x, yl - 1.6, label, 'Body', 9)
        self.wline(x + tw + 2, x + w, yl)

    def table(self, x, y, w, h, cols, prefill=(), label=None, cw_check=13):
        top = self.box(x, y, w, h, label)
        inner = w - 2 * PAD
        fixed = sum(cw_check for c in cols if c[1] == 'c')
        wt = dict(t=3, l=3.5, d=1.7, n=1.4, s=1.6)
        wt['$'] = 1.7
        tot = sum(wt[c[1]] for c in cols if c[1] != 'c') or 1
        widths = [cw_check if c[1] == 'c' else (inner - fixed) * wt[c[1]] / tot for c in cols]
        ys = self.rows(top + 8 - PITCH + PITCH, y + h)
        bottom = ys[-1] if ys else top + 8
        cx = x + PAD
        for (name, typ), cwid in zip(cols, widths):
            self.fit(cx + (0 if cx == x + PAD else 1.5), top + 5.4, name, cwid - 2)
            if cx > x + PAD:
                self.line(cx, top, cx, bottom, W_CELL)
            cx += cwid
        self.line(x + PAD, top + 8, x + w - PAD, top + 8, W_CELL)
        for i, yl in enumerate(ys):
            self.wline(x + PAD, x + w - PAD, yl)
            cx = x + PAD
            for j, ((name, typ), cwid) in enumerate(zip(cols, widths)):
                if typ == 'c':
                    self.check(cx + (cwid - 4) / 2, yl - 0.5)
                elif i < len(prefill) and j < len(prefill[i]) and prefill[i][j]:
                    self.fit(cx + (0 if j == 0 else 1.5), yl - 1.6, prefill[i][j], cwid - 2)
                cx += cwid
        return ys

    def cellgrid(self, x, y, cw, chh, ncols, n, fn):
        for i in range(n):
            cx, cy = x + (i % ncols) * cw, y + (i // ncols) * chh
            self.rect(cx, cy, cw, chh, W_CELL)
            fn(i, cx, cy)

    def finish(self, kind):
        pct = self.art_area / (CW * CH) * 100
        QA['coverage'].append((self.n, kind, round(pct, 1)))


def pack(pg, region, tiers, key, obstacles=(), keep=(), minimum=3.0, rich_from=24, count=True):
    """Fill a region with motifs of falling size (large first), never leaving the region."""
    x0, y0, w, h = region
    r = seed(key)
    circles, items = list(obstacles), []
    for names, size, tries in tiers:
        fails = 0
        while fails < tries:
            nm = r.choice(names)
            cx, cy = x0 + r.uniform(0, w), y0 + r.uniform(0, h)
            pl = placed(nm, cx, cy, size * r.uniform(0.9, 1.08), r.uniform(-35, 35), rich=size >= rich_from)
            b = pl['bbox']
            rad = 0.5 * max(b[2], b[3]) * 0.88 if size >= 20 else 0.5 * math.sqrt(b[2] * b[3])
            ok = b[0] >= x0 and b[1] >= y0 and b[0] + b[2] <= x0 + w and b[1] + b[3] <= y0 + h
            ok = ok and all(math.hypot(cx - ox, cy - oy) >= rad + orad + 1.3 for ox, oy, orad in circles)
            ok = ok and all(not (b[0] < kx + kw + 3 and b[0] + b[2] > kx - 3 and b[1] < ky + kh + 3 and b[1] + b[3] > ky - 3)
                            for kx, ky, kw, kh in keep)
            if ok:
                circles.append((cx, cy, rad)); items.append(pl); fails = 0
            else:
                fails += 1
    used = 0
    for pl in items[::-1]:
        pg.art(pl, minimum=minimum if pl['name'] not in ('bead', 'spark') else 0, count=count)
        used += pl['bbox'][2] * pl['bbox'][3]
    return used / (w * h) * 100


def polar(cx, cy, r, a):
    return (cx + r * math.cos(a), cy + r * math.sin(a))


def draw_mandala(pg, cx, cy, R, key, nrings=5):
    """A real radial mandala: rings of petals, scallops and beads, drawn from the outside in."""
    r = seed(key)
    edges = [R * f for f in ([0.13, 0.3, 0.5, 0.72, 1.0] if nrings == 5 else [0.3, 0.62, 1.0])]
    base = r.choice([6, 8, 10])
    shapes = []
    for k in range(len(edges) - 1, 0, -1):
        ra, rb = edges[k - 1], edges[k]
        n = base * (1 if k == 1 else 2 if k < 4 else r.choice([2, 3]))
        while 2 * math.pi * ra / n < 3.4 and n > base:
            n //= 2
        style = r.choice(['petal', 'round', 'bead'] if k > 1 else ['petal', 'round'])
        off = r.choice([0, 0.5])
        da = math.pi / n
        layers = [(0.5, 1.0), (0, 0.93)] if style != 'bead' else [(0, 1)]
        for shift, reach in layers:
            for i in range(n):
                a = 2 * math.pi * (i + off + shift) / n
                tip = ra + (rb - ra) * reach
                if style == 'bead':
                    d = min(rb - ra, 2 * math.pi * (ra + rb) / 2 / n) * 0.8
                    c0 = polar(cx, cy, (ra + rb) / 2, a)
                    pts = [polar(c0[0], c0[1], d / 2, t * math.pi / 4) for t in range(8)]
                    from motifs import S as _S
                    shapes.append(('o', _S(pts)))
                    continue
                bulge = 1.25 if style == 'round' else 0.75
                mid = ra + (tip - ra) * (0.72 if style == 'round' else 0.45)
                p0, p3 = polar(cx, cy, ra, a - da), polar(cx, cy, ra, a + da)
                t = polar(cx, cy, tip, a)
                c1, c2 = polar(cx, cy, mid, a - da * bulge), polar(cx, cy, tip, a - da * (0.55 if style == 'round' else 0.08))
                c3, c4 = polar(cx, cy, tip, a + da * (0.55 if style == 'round' else 0.08)), polar(cx, cy, mid, a + da * bulge)
                shapes.append(('o', [('M',) + p0, ('C',) + c1 + c2 + t, ('C',) + c3 + c4 + p3, ('Z',)]))
        if style == 'bead':
            shapes.insert(len(shapes) - n, ('o', circle_path(cx, cy, rb)))
        shapes.append(('o', circle_path(cx, cy, ra)))
    shapes.append(('i', circle_path(cx, cy, edges[0] * 0.5)))
    pg.art(dict(parts=shapes, bbox=(cx - R, cy - R, 2 * R, 2 * R), min_shape=9, name='mandala'), minimum=3.0)


def circle_path(cx, cy, rad):
    k = 0.5523 * rad
    return [('M', cx + rad, cy), ('C', cx + rad, cy + k, cx + k, cy + rad, cx, cy + rad),
            ('C', cx - k, cy + rad, cx - rad, cy + k, cx - rad, cy), ('C', cx - rad, cy - k, cx - k, cy - rad, cx, cy - rad),
            ('C', cx + k, cy - rad, cx + rad, cy - k, cx + rad, cy), ('Z',)]


FILL = (['bead', 'spark'], 6.5, 500)


def big(nm, x, y, area, cap, r):
    """Place a motif so its bounding box covers `area` mm2 (longest side capped), choosing the rotation
    that makes the bounding box squarest."""
    best = None
    for rot in (-40, -25, -12, 0, 12, 25, 40):
        b = placed(nm, x, y, 100, rot + r.uniform(-4, 4))
        fill = b['bbox'][2] * b['bbox'][3] / 1e4
        if best is None or fill > best[0]:
            best = (fill, rot)
    return placed(nm, x, y, min(cap, math.sqrt(area / best[0])), best[1], rich=True)


# ================= page renderers =================
def month_sub(s):
    return '%s %d' % (MONTHS[s['theme']], YEAR)


def p_cover(pg, s):
    pg.text(CW / 2, 34, str(YEAR), 'Title', 54, 'c')
    pg.text(CW / 2, 56, 'Journal Planner', 'Title', 54, 'c', maxw=CW)
    r = seed('cover')
    names = ['leaf', 'pebble', 'leaf_b', 'pebble_b', 'leaf']
    pos = [(45, 108), (135, 104), (90, 166), (42, 224), (138, 226)]
    pos = [(40, 110), (140, 108), (90, 168), (40, 228), (140, 229)]
    obs = []
    for nm, (x, y) in zip(names, pos):
        pl = big(nm, x, y, 4500, 76, r)
        pg.art(pl); obs.append((x, y, 0.5 * math.sqrt(pl['bbox'][2] * pl['bbox'][3]) * 1.0))
    pack(pg, (0, 66, CW, CH - 66), [(NEUTRAL['main'], 24, 300), (NEUTRAL['main'], 14, 400), FILL], 'coverfill', obs, minimum=4.0)
    return 'cover'


def p_owner(pg, s):
    pg.header('This journal belongs to')
    fields = ['Name', 'Phone', 'Email', 'Address', 'Birthday', 'Emergency contact', 'Reward if found',
              'If found, please…', 'A quote I live by']
    y = BODY_Y
    h1 = START + PITCH * len(fields) + PAD
    for f, yl in zip(fields, pg.rows(pg.box(0, y, CW, h1, 'This journal belongs to'), y + h1)):
        pg.field(PAD, CW - 2 * PAD, yl, f)
    y += h1 + VGAP
    h2 = 86
    top = pg.box(0, y, CW, h2, 'How to use')
    how = ['Print on A4 paper at 100% scale (no “fit to page”). Odd pages bind on the left and even pages on the right, so the wider margin always sits at the binding.',
           'Each month has its own tab on the outer edge and its own line-art theme. Every drawing is an empty outline, so you can colour it in.',
           'Write on the grey lines. Tick the small square boxes when something is done. In the trackers, fill one small cell per day.',
           'Pick a colour for each mood in the colour key below, then use the same colours on every mood tracker.',
           'On a tablet, tap an index line or an edge tab to jump to that section.']
    ty = top + 3.2
    for line in how:
        pg.dot(PAD + 0.8, ty - 1.1, 1.0)
        ty = pg.para(PAD + 4, ty, line, CW - 2 * PAD - 4, lead=4.4) + 2.2
    y += h2 + VGAP
    h3 = BODY_Y + BODY_H - y
    ys = pg.rows(pg.box(0, y, CW, h3, 'Colour key'), y + h3)
    moods = [m[0] for m in C['MOODS']]
    for i, yl in enumerate(ys):
        for j in range(3):
            x = PAD + j * 58
            pg.check(x, yl)
            k = i * 3 + j
            if k < len(moods):
                pg.text(x + 6.5, yl - 1.6, moods[k])
            pg.wline(x + 6.5, x + 52, yl)
    return 'plain'


def p_index(pg, s):
    pg.header('Index')
    entries = s['entries']
    per = int((BODY_H - START - PAD) // 5.1)
    x, col, y0 = 0, 0, None
    k = 0
    for col in range(3):
        x = colx(col * 4)
        top = pg.box(x, BODY_Y, THIRD, BODY_H, 'Index' if col == 0 else 'Continued')
        y = top + 2.6
        n = 0
        while k < len(entries) and n < per:
            e = entries[k]
            if e[0] == 'h':
                if n and n + 3 > per: break
                if n: y += 2;
                pg.text(x + PAD, y, e[1].upper(), 'Body', 7, track=0.4)
            else:
                pg.fit(x + PAD, y, e[1], THIRD - 2 * PAD - 8)
                pg.text(x + THIRD - PAD, y, str(e[2]), 'Body', 9, 'r')
                pg.link(x + PAD, y - 3.6, THIRD - 2 * PAD, 4.8, e[3])
            y += 5.1; n += 1; k += 1
            if y > BODY_Y + BODY_H - PAD: break
    if k < len(entries):
        QA['notes'].append('index overflow: %d entries not placed' % (len(entries) - k))
    return 'plain'


def month_grid(m):
    first = calendar.monthrange(YEAR, m + 1)[0]      # Monday = 0, the app's default week start
    return first, calendar.monthrange(YEAR, m + 1)[1]


def p_glance(pg, s):
    pg.header('%d at a glance' % YEAR)
    bh = (BODY_H - 3 * VGAP) / 4
    for m in range(12):
        x, y = colx((m % 3) * 4), BODY_Y + (m // 3) * (bh + VGAP)
        top = pg.box(x, y, THIRD, bh, MONTHS[m])
        cw = (THIRD - 2 * PAD) / 7
        for i, d in enumerate('MTWTFSS'):
            pg.text(x + PAD + (i + .5) * cw, top + 2.4, d, 'Body', 7, 'c')
        first, n = month_grid(m)
        for d in range(1, n + 1):
            k = first + d - 1
            pg.text(x + PAD + (k % 7 + .5) * cw, top + 2.4 + (k // 7 + 1) * 5.3, str(d), 'Body', 7, 'c')
        pg.link(x, y, THIRD, bh, 'sec-m%d' % m)
    return 'plain'


def p_mcover(pg, s):
    m = s['theme']
    pg.text(CW / 2, 62, MONTHS[m], 'Title', 54, 'c')
    q = C['MT'][m]['q']
    if len(q.split()) <= 6:
        pg.text(CW / 2, 74, q, 'Accent', 14, 'c')
    else:
        pg.text(CW / 2, 73, q, 'Body', 9, 'c')
    pg.text(CW / 2, 40, str(YEAR), 'Body', 9, 'c')
    r = seed('mcover', m)
    names = pg.theme['main'][:]
    r.shuffle(names)
    names = names + [names[0]]
    pos = [(36, 116), (144, 116), (35, 185), (145, 185), (90, 237)]
    obs = []
    for k, (nm, (x, y)) in enumerate(zip(names, pos)):
        pl = big(nm, x, y, 2900 if k == 4 else 4380, 54 if k == 4 else 70, r)
        pg.art(pl); obs.append((x, y, 0.5 * math.sqrt(pl['bbox'][2] * pl['bbox'][3]) * 1.0))
    pack(pg, (0, 80, CW, CH - 84), [(pg.theme['main'], 26, 300), (pg.theme['simple'], 15, 400), FILL], ('mcoverfill', m), obs, minimum=4.0)
    return 'mcover'


def p_cal(pg, s):
    m = s['theme']
    pg.header('Monthly planner', month_sub(s))
    cw = CW / 7
    names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    for i, d in enumerate(names):
        pg.rect(i * cw, BODY_Y, cw, 8, W_CELL)
        pg.text((i + .5) * cw, BODY_Y + 5.3, d, 'Body', 7, 'c')
    first, n = month_grid(m)
    for k in range(42):
        x, y = (k % 7) * cw, BODY_Y + 8 + (k // 7) * 30
        pg.rect(x, y, cw, 30, W_CELL)
        d = k - first + 1
        if 1 <= d <= n:
            pg.text(x + 2, y + 2 + 2.0, str(d), 'Body', 7)
            hol = C['HOL'].get('%02d-%02d' % (m + 1, d))
            if hol:
                for i, ln in enumerate(wrap(hol, 'Body', 7, cw - 9)):
                    pg.text(x + 7, y + 4.0 + i * 3, ln, 'Body', 7)
    r = seed('cal', m)
    for k in list(range(first)) + list(range(first + n, 42)):
        nm = pg.theme['simple'][k % len(pg.theme['simple'])]
        pg.art(placed(nm, (k % 7 + .5) * cw, BODY_Y + 8 + (k // 7) * 30 + 15, (cw - 7, 23), r.uniform(-12, 12), fit='box', rich=True))
    pg.lined(0, BODY_Y + 192, CW, 41, 'Notes')
    return 'cal'


def p_tracker(pg, s):
    m = s['theme']
    pg.header('Monthly trackers', month_sub(s))
    y = BODY_Y
    ys = pg.rows(pg.box(0, y, HALF, 55.25, 'Focus'), y + 55.25)
    pg.field(PAD, HALF - 2 * PAD, ys[0], 'Focus word')
    pg.text(PAD, ys[1] - 1.6, 'Goals this month')
    for yl in ys[2:5]:
        pg.check(PAD, yl); pg.wline(PAD + 6.5, HALF - PAD, yl)
    x2 = colx(6)
    pg.lined(x2, y, HALF, 55.25, 'This month', prompts=['Looking forward to', 'Birthdays & events'])
    first, n = month_grid(m)
    ty = y + 55.25 + VGAP + 5
    for d in range(1, n + 1):
        pg.text(40.5 + (d - .5) * 4.5, ty - 1.2, str(d), 'Body', 7, 'c')
    yt = {t[0]: t[1] for t in C['YT']}
    labels = [yt[i] for i in ['water', 'workout', 'read', 'sleep', 'skin', 'nospend']] + [''] * 6
    for i, lab in enumerate(labels):
        ry = ty + i * 4.5
        if lab:
            pg.text(0, ry + 3.4, lab, 'Body', 9, maxw=39)
        else:
            pg.wline(0, 38.5, ry + 4.0)
        for d in range(n):
            pg.rect(40.5 + d * 4.5, ry, 4.5, 4.5, W_CELL)
    cy = ty + 12 * 4.5 + 5
    r = seed('trk', m)
    names = pg.theme['main'][:]; r.shuffle(names)
    hgt = BODY_Y + BODY_H - cy
    pg.cluster(0, cy, CW, hgt, names[:3], (62, 50, 46), [(0.24, 0.5), (0.6, 0.36), (0.84, 0.68)], ('trk', m))
    return 'tracker'


def p_mood(pg, s):
    m = s['theme']
    pg.header('Mood tracker', month_sub(s))
    first, n = month_grid(m)
    cw, rh = CW / 7, 36
    r = seed('mood', m)
    simple = pg.theme['simple']
    for d in range(1, n + 1):
        k = d - 1
        cx, cy = (k % 7 + .5) * cw, BODY_Y + (k // 7) * rh + 15
        pg.art(placed(simple[k % len(simple)], cx, cy, (20, 20), r.uniform(-10, 10), fit='box'))
        pg.text(cx, cy + 16.5, str(d), 'Body', 7, 'c')
    y = BODY_Y + 5 * rh + VGAP
    h = BODY_Y + BODY_H - y
    ys = pg.rows(pg.box(0, y, CW, h, 'Mood key'), y + h)
    moods = [mm_[0] for mm_ in C['MOODS']]
    for i, yl in enumerate(ys[:3]):
        for j in range(3):
            k = i * 3 + j
            x = PAD + j * 58
            pg.check(x, yl)
            if k < len(moods): pg.text(x + 6.5, yl - 1.6, moods[k])
            else: pg.wline(x + 6.5, x + 52, yl)
    return 'tracker'


def bingo_page(pg, cells):
    cs = CW / 5
    def cell(i, x, y):
        t = cells[i]
        if t == 'FREE':
            pg.text(x + cs / 2, y + cs / 2 + 1.4, 'FREE', 'Bold', 11, 'c', 0.88)
            return
        lines = wrap(t, 'Body', 9, cs - 6)
        for j, ln in enumerate(lines):
            pg.text(x + cs / 2, y + cs / 2 + 1.2 + (j - (len(lines) - 1) / 2) * 4.4, ln, 'Body', 9, 'c', maxw=cs - 4)
    pg.cellgrid(0, BODY_Y, cs, cs, 5, 25, cell)
    y = BODY_Y + 5 * cs + VGAP
    pg.lined(0, y, CW, BODY_Y + BODY_H - y, 'Bingos scored')


def p_bingo(pg, s):
    pg.header('Monthly bingo', month_sub(s) + ' · Complete a line to score a bingo.')
    bingo_page(pg, C['bingo'][s['theme']])
    return 'plain'


def p_doodle(pg, s):
    m = s['theme']
    pg.header('Doodle of the day', month_sub(s))
    first, n = month_grid(m)
    cw, rh = CW / 5, BODY_H / 7
    def cell(i, x, y):
        pg.text(x + 2, y + 4, str(i + 1), 'Body', 7)
        for j, ln in enumerate(wrap(C['DOODLE'][(i + m * 3) % 31], 'Body', 7, cw - 9)):
            pg.text(x + 7, y + 4 + j * 3, ln, 'Body', 7, maxw=cw - 8)
    pg.cellgrid(0, BODY_Y, cw, rh, 5, n, cell)
    return 'plain'


def p_grat(pg, s):
    m = s['theme']
    pg.header('Gratitude & highlights', month_sub(s) + ' · one line a day')
    first, n = month_grid(m)
    pre = [['%d %s' % (d, 'Mon Tue Wed Thu Fri Sat Sun'.split()[(first + d - 1) % 7])] for d in range(1, n + 1)]
    top = BODY_Y
    pg.table(0, top, CW, BODY_H, [('Day', 'n'), ('Grateful for…', 'l'), ('Highlight of the day…', 'l')], pre)
    return 'plain'


def p_budget(pg, s):
    pg.header('Monthly budget', month_sub(s))
    y = BODY_Y
    ys = pg.rows(pg.box(0, y, CW, 27, 'Summary'), y + 27)
    for j, f in enumerate(['Income', 'Spent / budgeted', 'Left over']):
        pg.field(PAD + j * 58, 52, ys[0], f)
    y += 27 + VGAP
    h = BODY_Y + BODY_H - y
    pg.table(0, y, HALF, h, [('Source', 't'), ('Amount', '$')], [['Salary'], ['Side income']], 'Income')
    pg.table(colx(6), y, HALF, h, [('Category', 't'), ('Budget', '$'), ('Actual', '$')],
             [[e] for e in C['BUDGET_EXP']], 'Expenses')
    return 'plain'


def p_review(pg, s):
    pg.header('Monthly review', month_sub(s))
    q = C['REVIEW_Q']
    groups = [('Went well', [q[0], q[3], q[4]]), ('To improve', [q[1], q[2], q[5]]), ('Next month', [q[6], q[7]])]
    for i, (lab, pr) in enumerate(groups):
        pg.lined(0, BODY_Y + i * 79, CW, 75, lab, prompts=pr)
    return 'plain'


COL_REGION = (10, BODY_Y + 10, CW - 20, BODY_H - 20)


def colour_note(pg, pct):
    QA['notes'].append('p%d colouring: art fills %.0f%% of the bordered area' % (pg.n, pct))


def p_colour(pg, s):
    pg.header('%s colouring page' % MONTHS[s['theme']], art=False, label_style=True)
    t = pg.theme
    colour_note(pg, pack(pg, COL_REGION, [(t['main'], 50, 250), (t['main'], 34, 400), (t['main'], 22, 500),
                                          (t['simple'], 13, 600), FILL], ('col', s['theme'])))
    return 'colour'


def p_mandala(pg, s):
    i = s['i']
    pg.header('Mandala colouring %d' % (i + 1), art=False, label_style=True)
    x0, y0, w, h = COL_REGION
    cx, cy = x0 + w / 2, y0 + h / 2
    draw_mandala(pg, cx, cy, 79, ('mandala', i))
    obs = [(cx, cy, 80)]
    for j, (dx, dy) in enumerate([(-62, -88), (62, -88), (-62, 88), (62, 88)]):
        draw_mandala(pg, cx + dx, cy + dy, 17, ('rosette', i, j), nrings=3); obs.append((cx + dx, cy + dy, 18))
    pct = pack(pg, COL_REGION, [(['leaf', 'leaf_b'], 15, 500), FILL], ('mandalafill', i), obs, count=False)
    colour_note(pg, pct + (math.pi * 79 * 79 + 4 * math.pi * 17 * 17) / (w * h) * 100)
    pg.art_area += 0
    return 'colour'


def p_colcover(pg, s):
    pg.header('Colour your cover', art=False, label_style=True)
    x0, y0, w, h = COL_REGION
    bx, by = colx(4), y0 + h / 2 - 17
    t = NEUTRAL['main']
    colour_note(pg, pack(pg, COL_REGION, [(t, 48, 250), (t, 32, 400), (t, 21, 500), (t, 13, 600), FILL], 'colcover',
                         keep=[(bx, by, THIRD, 34)]))
    ys = pg.rows(pg.box(bx, by, THIRD, 34, str(YEAR)), by + 34)
    pg.text(bx + PAD, ys[0] - 1.6, 'Journal Planner')
    pg.wline(bx + PAD, bx + THIRD - PAD, ys[1])
    return 'colour'


def p_daily(pg, s):
    pg.header('Daily planner')
    pg.field(0 if pg.odd else CW - 62, 62, 22.4, 'Date')
    y = BODY_Y
    pg.lined(0, y, HALF, 38, 'Top 3 priorities', numbered=True); y += 42
    pg.lined(0, y, HALF, 44, 'To-do', checks=True); y += 48
    top = pg.box(0, y, HALF, 24, 'Water')
    for i in range(8):
        pg.rect(PAD + i * 6, top + 0.5, 6, 6, W_CELL)
    y += 28
    ys = pg.rows(pg.box(0, y, HALF, 31, 'Mood'), y + 31)
    moods = [m[0] for m in C['MOODS']]
    for i, yl in enumerate(ys[:2]):
        for j in range(3):
            pg.check(PAD + j * 27, yl); pg.text(PAD + j * 27 + 6.5, yl - 1.6, moods[i * 3 + j])
    y += 35
    ys = pg.rows(pg.box(0, y, HALF, 38, 'Meals'), y + 38)
    for yl, f in zip(ys, ['Breakfast', 'Lunch', 'Dinner']):
        pg.field(PAD, HALF - 2 * PAD, yl, f)
    y += 42
    pg.lined(0, y, HALF, BODY_Y + BODY_H - y, 'Grateful for', numbered=True)
    x = colx(6)
    y = BODY_Y
    ys = pg.rows(pg.box(x, y, HALF, 136, 'Schedule'), y + 136)
    for yl, hr in zip(ys, range(6, 23)):
        lab = '%d am' % hr if hr < 12 else '12 pm' if hr == 12 else '%d pm' % (hr - 12)
        pg.text(x + PAD, yl - 1.6, lab); pg.wline(x + PAD + 12, x + HALF - PAD, yl)
    y += 140
    pg.lined(x, y, HALF, 31, 'Highlight of the day'); y += 35
    pg.lined(x, y, HALF, BODY_Y + BODY_H - y, 'Notes')
    return 'plain'


def p_week_l(pg, s):
    pg.header('Weekly layout')
    pg.field(0 if pg.odd else CW - 62, 62, 22.4, 'Week of')
    for i, d in enumerate(['Monday', 'Tuesday', 'Wednesday', 'Thursday']):
        pg.lined(0, BODY_Y + i * 59.25, CW, 55.25, d)
    return 'weekly'


def p_week_r(pg, s):
    pg.header('Weekly layout', art=False)
    for i, d in enumerate(['Friday', 'Saturday', 'Sunday']):
        pg.lined(0, BODY_Y + i * 59.25, CW, 55.25, d)
    y = BODY_Y + 3 * 59.25
    bx, ox = (0, colx(6)) if pg.odd else (colx(6), 0)      # THIS WEEK sits on the binding side
    ys = pg.rows(pg.box(bx, y, HALF, 55.25, 'This week'), y + 55.25)
    pg.field(bx + PAD, HALF - 2 * PAD, ys[0], 'Weekly focus')
    pg.text(bx + PAD, ys[1] - 1.6, 'This week’s to-do')
    for yl in ys[2:]:
        pg.check(bx + PAD, yl); pg.wline(bx + PAD + 6.5, bx + HALF - PAD, yl)
    pg.box(ox, y, HALF, 55.25, 'Notes')
    names = NEUTRAL['main']
    cxo = ox + HALF - PAD - 45 if pg.odd else ox + PAD
    pg.cluster(cxo, y + 55.25 - PAD - 38, 45, 38, ['leaf', 'pebble', 'leaf_b'], (24, 15, 17),
               [(0.3, 0.55), (0.76, 0.3), (0.78, 0.78)], 'weekcorner', spacers=3)
    return 'weekly'


def p_prompts(pg, s, qs=None, y=BODY_Y, h=BODY_H):
    if qs is None:
        pg.header(s['title'], s.get('sub'))
        qs = s['parts'][0]['q']
    two = len(qs) > 6
    n = math.ceil(len(qs) / 2) if two else len(qs)
    bh = (h - (n - 1) * VGAP) / n
    for i, q in enumerate(qs):
        if two:
            last_alone = len(qs) % 2 == 1 and i == len(qs) - 1
            pg.lined(0 if i % 2 == 0 else colx(6), y + (i // 2) * (bh + VGAP), CW if last_alone else HALF, bh, q)
        else:
            pg.lined(0, y + i * (bh + VGAP), CW, bh, q)
    return 'plain'


def half_prompts(pg, qs, y, bh):
    for i, q in enumerate(qs):
        pg.lined(0 if i % 2 == 0 else colx(6), y + (i // 2) * (bh + VGAP), HALF, bh, q)
    return y + math.ceil(len(qs) / 2) * (bh + VGAP)


def cols_of(part):
    return [(c[0], c[1]) for c in part['cols']]


def p_auto(pg, s):
    """Pages that map straight from the app's page definition (tables, lists, routines, challenges...)."""
    pid, parts = s['id'], s['parts']
    pg.header(s['title'], s.get('sub'))
    kinds = [p['type'] for p in parts]
    B, H = BODY_Y, BODY_H
    if pid == 'ygoals':
        y = half_prompts(pg, parts[0]['q'], B, 40)
        pg.table(0, y, CW, B + H - y, cols_of(parts[1]), label=parts[1]['h'])
    elif pid == 'weight':
        for i, q in enumerate(parts[0]['q']):
            pg.lined(0, B + i * 31, CW, 27, q)
        pg.table(0, B + 93, CW, H - 93, cols_of(parts[1]), label=parts[1]['h'])
    elif pid == 'goals':
        pg.table(0, B, CW, 121, cols_of(parts[0]))
        for i, q in enumerate(parts[1]['q']):
            pg.lined(0, B + 125 + i * 56, CW, 52, q)
    elif pid == 'braindump':
        pg.lined(0, B, CW, 140, parts[0]['q'][0])
        pg.lined(0, B + 144, CW, H - 144, parts[1]['h'], checks=True)
    elif pid == 'ybudget':
        pre = [[m] for m in MONTHS] + [['Total']]
        pg.table(0, B, CW, 111, [('Month', 't'), ('Income', '$'), ('Budget', '$'), ('Actual', '$'), ('Left over', '$')], pre)
        for i, q in enumerate(parts[1]['q']):
            pg.lined(0, B + 115 + i * 40, CW, 38 if i == 2 else 36, q)
    elif kinds == ['countdown']:
        pg.table(0, B, CW, H, [('Event', 't'), ('Date', 'd'), ('Days to go', 'n')], parts[0]['rows'])
    elif kinds == ['table'] and parts[0].get('cards'):
        cols = cols_of(parts[0])
        bh = (H - VGAP) / 2
        for k in range(2):
            ys = pg.rows(pg.box(0, B + k * (bh + VGAP), CW, bh, '%s %d' % (s['card'], k + 1)), B + k * (bh + VGAP) + bh)
            i = 0
            longs = [c for c in cols if c[1] == 'l']
            extra = max(0, (len(ys) - len(cols)) // max(len(longs), 1))
            for name, typ in cols:
                if i >= len(ys): QA['notes'].append('p%d: field dropped: %s' % (pg.n, name)); break
                pg.field(PAD, CW - 2 * PAD, ys[i], name); i += 1
                if typ == 'l':
                    for _ in range(extra):
                        if i < len(ys): pg.wline(PAD, CW - PAD, ys[i]); i += 1
    elif kinds == ['table']:
        p = parts[0]
        cols = cols_of(p)
        pg.table(0, B, CW, H, cols, p.get('rows', ()), cw_check=7.2 if len(cols) > 10 else 13)
    elif all(k == 'list' for k in kinds):
        n = len(parts)
        if n == 1:
            items = parts[0].get('items', [])
            per = len(pg.rows(B + START, B + H))
            pg.lined(0, B, HALF, H, 'Checklist', items[:per], checks=True)
            pg.lined(colx(6), B, HALF, H, 'More', items[per:], checks=True)
        else:
            w = HALF if n == 2 else THIRD
            for i, p in enumerate(parts):
                pg.lined(colx(i * (6 if n == 2 else 4)), B, w, H, p['h'], p.get('items', []), checks=True)
    elif kinds == ['routine']:
        items = parts[0]['items']
        need = START + 4 + 6 * len(items) + PAD
        r = int((H + VGAP) // (need + VGAP))
        bh = (H - (r - 1) * VGAP) / r
        for k in range(r * 2):
            x, y = (0 if k % 2 == 0 else colx(6)), B + (k // 2) * (bh + VGAP)
            top = pg.box(x, y, HALF, bh, 'Week of')
            pg.wline(x + PAD + sw('WEEK OF', 'Bold', 11, 0.88) + 3, x + HALF - PAD, y + LABEL_BASE + 0.6)
            gx = x + HALF - PAD - 42
            for d, ch in enumerate('MTWTFSS'):
                pg.text(gx + d * 6 + 3, top + 2.6, ch, 'Body', 7, 'c')
            for i, it in enumerate(items):
                ry = top + 4 + i * 6
                pg.fit(x + PAD, ry + 4.2, it, gx - x - PAD - 1.5)
                for d in range(7):
                    pg.rect(gx + d * 6, ry, 6, 6, W_CELL)
    elif kinds == ['challenge']:
        p = parts[0]
        items, lab = p['items'], p.get('lab', 'Day')
        r = math.ceil(len(items) / 4)
        bh = (H - (r - 1) * VGAP) / r
        for i, it in enumerate(items):
            x, y = colx((i % 4) * 3), B + (i // 4) * (bh + VGAP)
            pg.rect(x, y, QUARTER, bh, W_BOX, RAD)
            pg.text(x + PAD, y + 6.4, ('%s %d' % (lab, i + 1)).upper(), 'Body', 7, track=0.4)
            pg.check(x + QUARTER - PAD - 4, y + 8.9)
            for j, ln in enumerate(wrap(it, 'Body', 9, QUARTER - 2 * PAD)):
                pg.text(x + PAD, y + 13.4 + j * 4.3, ln, 'Body', 9, maxw=QUARTER - 2 * PAD)
    elif kinds == ['savegrid']:
        p = parts[0]
        ys = pg.rows(pg.box(0, B, CW, 27, 'Progress'), B + 27)
        for j, f in enumerate(['Base amount', 'Goal', 'Saved']):
            pg.field(PAD + j * 58, 52, ys[0], f)
        n = p['n']
        nc = 8 if n == 52 else 10
        nr = math.ceil(n / nc)
        gh = (H - 31) / nr
        def cell(i, x, y):
            pg.text(x + 2, y + 4, '%s %d' % (p['lab'], i + 1), 'Body', 7)
            pg.text(x + CW / nc - 2, y + gh - 2.5, '× %d' % (i + 1), 'Body', 9, 'r')
        pg.cellgrid(0, B + 31, CW / nc, gh, nc, n, cell)
    elif pid == 'meal':
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        for i, d in enumerate(days + ['Prep notes']):
            x, y = (0 if i % 2 == 0 else colx(6)), B + (i // 2) * 59.25
            if i < 7:
                ys = pg.rows(pg.box(x, y, HALF, 55.25, d), y + 55.25)
                for yl, f in zip(ys, ['Breakfast', 'Lunch', 'Dinner', 'Snacks']):
                    pg.field(x + PAD, HALF - 2 * PAD, yl, f)
            else:
                pg.lined(x, y, HALF, 55.25, d)
    elif pid == 'vision':
        bh = (H - 2 * VGAP) / 3
        for i in range(9):
            x, y = colx((i % 3) * 4), B + (i // 3) * (bh + VGAP)
            pg.box(x, y, THIRD, bh)
            pg.wline(x + PAD, x + THIRD - PAD, y + bh - PAD - 3)
            pg.text(x + PAD, y + bh - PAD, 'Word or dream', 'Body', 7)
    elif pid == 'positive':
        notes = ['You are doing better than you think.', 'Small steps still count.']
        bh = (H - 2 * VGAP) / 3
        for i in range(6):
            x, y = (0 if i % 2 == 0 else colx(6)), B + (i // 2) * (bh + VGAP)
            ys = pg.rows(pg.box(x, y, HALF, bh, 'Note'), y + bh)
            for j, yl in enumerate(ys):
                if i < 2 and j == 0: pg.text(x + PAD, yl - 1.6, notes[i], maxw=HALF - 2 * PAD)
                pg.wline(x + PAD, x + HALF - PAD, yl)
    elif pid == 'scbingo':
        bingo_page(pg, C['scbingo'])
    elif pid == 'pixels':
        top = pg.box(0, B, HALF, H, 'Year in pixels')
        gx, gy = PAD + 8, top + 5
        for m in range(12):
            pg.text(gx + (m + .5) * 4.5, gy - 1.3, MONTHS[m][0], 'Body', 7, 'c')
            for d in range(month_grid(m)[1]):
                pg.rect(gx + m * 4.5, gy + d * 4.5, 4.5, 4.5, W_CELL)
        for d in range(31):
            pg.text(gx - 1.5, gy + d * 4.5 + 3.3, str(d + 1), 'Body', 7, 'r')
        ky = gy + 31 * 4.5 + 6
        pg.field(PAD, HALF - 2 * PAD, ky + 5, 'Tracking')
        pg.text(PAD, ky + 12 - 1.6, 'Key')
        for i in range(5):
            pg.check(PAD, ky + 19 + i * 7); pg.wline(PAD + 6.5, HALF - PAD, ky + 19 + i * 7)
        x = colx(6)
        top = pg.box(x, B, HALF, H, 'Trackers to try')
        names = [t[1] for t in C['YT']]
        for i, nm in enumerate(names):
            pg.text(x + PAD, top + 2.8 + i * 4.62, nm, 'Body', 9)
    elif pid == 'tetris':
        for k in range(4):
            x, y = (0 if k % 2 == 0 else colx(6)), B + (k // 2) * 84.5
            top = pg.box(x, y, HALF, 80.5, 'Tracker')
            pg.wline(x + PAD + sw('TRACKER', 'Bold', 11, 0.88) + 3, x + HALF - PAD, y + LABEL_BASE + 0.6)
            for i in range(40):
                pg.rect(x + PAD + 4.25 + (i % 8) * 9, top + 2 + (i // 8) * 9, 9, 9, W_CELL)
            pg.field(x + PAD, HALF - 2 * PAD, top + 2 + 45 + 9, '1 block =')
        y = B + 169
        top = pg.box(0, y, CW, H - 169, 'Trackers to try')
        for i, t in enumerate(C['TT']):
            pg.text(PAD + (i % 2) * 88, top + 2.8 + (i // 2) * 4.5, '%s: %s' % (t[1], t[3]), 'Body', 9)
    else:
        raise SystemExit('no layout for ' + pid)
    return 'plain'


def p_notes(pg, s):
    pg.header('Notes')
    pg.lined(0, BODY_Y, CW, BODY_H, 'Notes', dots=s['dots'])
    return 'plain'


# ================= page plan (skill sections 8 and 9) =================
def sentence(t):
    t = t[0] + t[1:].lower()
    for a, b in [('christmas', 'Christmas'), ('tetris', 'Tetris')]:
        t = t.replace(a, b)
    return t


SUBS = {'bills': None, 'save52': None, 'vision': None, 'tetris': None, 'scbingo': 'Complete a line to score a bingo.'}
CARD = {'reviews': 'Review', 'trips': 'Trip'}


def plan():
    P = []
    add = lambda fn, sec, title, key, **k: P.append(dict(fn=fn, sec=sec, title=title, key=key, **k))
    cat = {c[0]: c[1] for c in C['CATS']}
    G = cat['start']
    add(p_cover, G, 'Planner cover', 'cover')
    add(p_owner, G, 'This journal belongs to, how to use, colour key', 'owner')
    add(p_index, G, 'Index', 'index')
    add(p_glance, G, '%d at a glance' % YEAR, 'glance')
    for pid in ['ygoals', 'word', 'yreview']:
        add(p_auto if pid == 'ygoals' else p_prompts, G, sentence(PG[pid]['t']), pid, id=pid, parts=PG[pid]['parts'])
    month_pages = [(p_mcover, 'Cover'), (p_cal, 'Monthly planner'), (p_tracker, 'Monthly trackers'),
                   (p_mood, 'Mood tracker'), (p_bingo, 'Monthly bingo'), (p_doodle, 'Doodle of the day'),
                   (p_grat, 'Gratitude & highlights'), (p_budget, 'Monthly budget'), (p_review, 'Monthly review'),
                   (p_colour, 'Colouring page')]
    for m in range(12):
        for fn, t in month_pages:
            add(fn, MONTHS[m], t, 'm%d-%s' % (m, fn.__name__), theme=m, tab=m)
    for i in range(6):
        add(p_mandala, cat['colour'], 'Mandala colouring %d' % (i + 1), 'mandala%d' % i, i=i)
    add(p_colcover, cat['colour'], 'Colour your cover', 'colcover')
    order = [('plan', ['daily', 'weekly', 'morning', 'evening', 'todo']), ('year', None), ('health', None),
             ('read', None), ('money', None), ('home', None), ('travel', None), ('habit', None), ('season', None)]
    for c, ids in order:
        ids = ids or [p['id'] for p in C['PAGES'] if p['c'] == c and not p.get('pm')]
        for pid in ids:
            pg = PG[pid]
            t = sentence(pg['t'])
            if pid == 'daily':
                add(p_daily, cat[c], t, pid)
            elif pid == 'weekly':
                if (len(P) + 1) % 2 == 1:      # a weekly spread must start on an even page
                    add(p_notes, cat[c], 'Notes', 'pad-notes', dots=False)
                add(p_week_l, cat[c], t, pid); add(p_week_r, cat[c], t + ' (right page)', pid + '-r')
            else:
                kinds = [x['type'] for x in pg['parts']]
                sub = SUBS.get(pid, None)
                if pid in SUBS and sub is None:
                    sub = pg.get('d')
                fn = p_prompts if kinds == ['prompts'] else p_auto
                add(fn, cat[c], t, pid, id=pid, parts=pg['parts'], sub=sub, card=CARD.get(pid))
    fill = PAGE_COUNT - len(P)
    assert fill >= 0, 'content needs %d pages' % len(P)
    for i in range(fill):                       # fillers: lined notes first, then dot notes
        add(p_notes, 'Notes', 'Notes (dot grid)' if i >= (fill + 1) // 2 else 'Notes (lined)', 'notes%d' % i, dots=i >= (fill + 1) // 2)
    for i, s in enumerate(P):
        s['n'] = i + 1
    return P


def index_entries(P):
    E, sec = [], None
    seen_month = False
    for s in P:
        if s['key'] in ('cover', 'index'):
            continue
        if s.get('tab') is not None:
            if not seen_month:
                E.append(('h', 'Months (10 pages each)')); seen_month = True
            if s['fn'] is p_mcover:
                E.append(('e', '%s · tab %d' % (s['sec'], s['tab'] + 1), s['n'], s['key']))
            sec = 'months'
            continue
        if s['sec'] != sec:
            sec = s['sec']; E.append(('h', sec))
        if s['key'].endswith('-r') or (s['fn'] is p_notes and E[-1][0] == 'e' and E[-1][1] == s['title']):
            continue
        E.append(('e', s['title'] if s['key'] != 'owner' else 'This journal belongs to', s['n'], s['key']))
    return E


def build(out):
    P = plan()
    for s in P:
        if s['key'] == 'index':
            s['entries'] = index_entries(P)
    c = canvas.Canvas(out, pagesize=(PW * mm, PH * mm), pageCompression=1, initialFontName='Body')
    c.setTitle('%d Journal Planner · Quiet Line edition' % YEAR)
    c.setAuthor(''); c.setSubject('A4 printable planner, black ink only'); c.setCreator('quiet-line-planner/src/build.py')
    sec = None
    for s in P:
        pg = Page(c, s)
        c.bookmarkPage(s['key'])
        if s.get('tab') is not None and s['fn'] is p_mcover:
            c.bookmarkPage('sec-m%d' % s['tab'])
        if s['sec'] != sec:
            sec = s['sec']; c.addOutlineEntry(sec, s['key'], 0)
        kind = s['fn'](pg, s)
        if s['key'] != 'cover':
            pg.footer()
        pg.tab()
        pg.finish(kind)
        c.showPage()
    c.save()
    return P


def report(P, out):
    R = dict(pages=len(P), requested=PAGE_COUNT,
             line_weights=sorted(QA['weights']), weights_ok=QA['weights'] <= ALLOWED_W,
             fonts=sorted(QA['fonts']), fonts_ok=QA['fonts'] <= ALLOWED_F,
             out_of_area=QA['out_of_area'], text_overflow=QA['text_overflow'], small_shapes=QA['small_shapes'],
             notes=QA['notes'])
    cov = {}
    for n, kind, pct in QA['coverage']:
        lo, hi = COVER[kind]
        d = cov.setdefault(kind, dict(limit=[lo, hi], min=pct, max=pct, pages=0, outside=[]))
        d['min'], d['max'], d['pages'] = min(d['min'], pct), max(d['max'], pct), d['pages'] + 1
        if not lo - 0.05 <= pct <= hi + 0.05:
            d['outside'].append((n, pct))
    R['art_coverage_pct_of_content_area'] = cov
    R['plan'] = [dict(page=s['n'], type=s['title'], section=s['sec'],
                      theme=THEMES[s['theme']]['name'] if s.get('theme') is not None else 'Neutral') for s in P]
    json.dump(R, open(out, 'w'), indent=1, ensure_ascii=False)
    return R


if __name__ == '__main__':
    os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
    pdf = os.path.join(ROOT, 'out', '%d-quiet-line-planner-A4.pdf' % YEAR)
    P = build(pdf)
    R = report(P, os.path.join(ROOT, 'out', 'qa-report.json'))
    # A5 (70.7%) and US Letter (94%, centred) are straight reductions of the A4 master
    from pypdf import PdfReader, PdfWriter, Transformation, PageObject
    for tag, k, (w, h) in [('A5', 0.707, (148, 210)), ('Letter', 0.94, (215.9, 279.4))]:
        wr = PdfWriter()
        for src in PdfReader(pdf).pages:
            dx, dy = (w - PW * k) / 2 * mm, (h - PH * k) / 2 * mm
            page = PageObject.create_blank_page(width=w * mm, height=h * mm)
            page.merge_transformed_page(src, Transformation().scale(k).translate(dx, dy))
            wr.add_page(page)
        wr.compress_identical_objects()
        wr.write(pdf.replace('A4', tag))
    print('pages', R['pages'], 'weights', R['line_weights'], R['weights_ok'], 'fonts_ok', R['fonts_ok'])
    print('out_of_area', len(R['out_of_area']), R['out_of_area'][:12])
    print('text_overflow', len(R['text_overflow']), R['text_overflow'][:30])
    print('small_shapes', len(R['small_shapes']), sorted(set((a[1], a[2]) for a in R['small_shapes']))[:30])
    for k, v in R['art_coverage_pct_of_content_area'].items():
        print(k, v['limit'], v['min'], v['max'], v['pages'], v['outside'][:6])
    print([n for n in R['notes'] if 'colouring' not in n])
