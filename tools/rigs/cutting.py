"""Lifts layers out of the original paintings. A layer is an outline traced by hand; whatever covers it in the painting is
filled from the nearest paint of the same layer, and the ink line is drawn on where the layer had been hidden.
Coordinates are in a 256-pixel cell: feet stand on y = 238, as in tiny-kingdom/tools/godot-art/citizens.py, whose
measurements these started from. The originals are only read, never written."""
import json, os
import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, '../../assets/medieval-paper-craft')
INK = np.array((20, 14, 16), np.float32)
N, Z = 256, 4
BY = {a['name']: a for a in json.load(open(os.path.join(PACK, 'manifest.json')))['assets']}
_cells = {}


def cell(name):
    """One figure of the pack, scaled into the cell and standing on its foot pivot."""
    if name in _cells:
        return _cells[name].copy()
    a = BY[name]
    im = Image.open(os.path.join(PACK, a['file'])).convert('RGBA')
    x, y, w, h = a['hitbox']
    im = im.crop((x - 3, y - 3, x + w + 3, y + h + 3))
    k = min(236 / h, 246 / w)
    im = im.convert('RGBa').resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).convert('RGBA')
    c = Image.new('RGBA', (N, N))
    foot = (a['pivot_px'][0] - x + 3) * k
    c.paste(im, (round(min(max(127 - foot, 2), 252 - im.width)), round(241 - (h + 3) * k)))
    _cells[name] = np.asarray(c).copy()
    return _cells[name].copy()


def disc(r):
    r = int(round(r))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def big_mask(polys, soft=1.6):
    """Outlines (one or several) at four times the size, corners rounded off."""
    if not polys:
        return np.zeros((N * Z, N * Z), bool)
    if not isinstance(polys[0][0], (tuple, list)):
        polys = [polys]
    m = np.zeros((N * Z, N * Z), np.uint8)
    for p in polys:
        cv2.fillPoly(m, [np.round(np.array(p, np.float32) * Z).astype(np.int32)], 255)
    return (cv2.GaussianBlur(m, (0, 0), soft * Z) > 127) if soft else m > 127


def small(m):
    return cv2.resize(m.astype(np.float32), (N, N), interpolation=cv2.INTER_AREA)


def grain(seed=3, amount=.035):
    return 1 + cv2.GaussianBlur(np.random.RandomState(seed).randn(N, N).astype(np.float32), (0, 0), .9)[..., None] * amount


def spread(rgb, good, want, shade=.95):
    """Nearest paint, softened, so that a covered place continues the colors beside it."""
    if not good.any():
        return rgb
    _, lab = cv2.distanceTransformWithLabels((~good).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(good)
    table = np.zeros((lab.max() + 1, 3), np.float32)
    table[lab[ys, xs]] = rgb[ys, xs]
    near = cv2.GaussianBlur(cv2.medianBlur(table[lab].clip(0, 255).astype(np.uint8), 9).astype(np.float32), (0, 0), 3)
    out = rgb.copy()
    out[want] = (near * shade * grain())[want]
    return out


def layer(src, poly, holes=(), fill=None, line=4.6, minus=None, noink=None, paint=(), soft=1.6, clean=True, whole=False):
    """src: a cell. poly: the outline. holes: outlines of whatever lies on top. fill: a color for the holes instead of the
    nearest paint. noink: where the seam stays without a line and fades. paint: [(color, outline)] put on after filling."""
    P = big_mask(poly, soft)
    H = np.zeros_like(P)
    flats = []                  # holes with a color of their own: (outline, color)
    dark = cv2.resize((src[..., :3].max(-1) < 92).astype(np.uint8), (N * Z, N * Z), interpolation=cv2.INTER_NEAREST) > 0
    for h in holes:
        h, col = h if isinstance(h, dict) is False and len(h) == 2 and isinstance(h[1], tuple) and len(h[1]) == 3 else (h, None)
        q = big_mask(h, .8)
        q |= (cv2.dilate(q.astype(np.uint8), disc(5 * Z)) > 0) & dark      # its ink line goes with it
        H |= q
        if col is not None:
            flats.append((q, col))
    if minus is not None:
        P &= ~big_mask(minus, soft)
    a4 = cv2.resize(src[..., 3], (N * Z, N * Z), interpolation=cv2.INTER_CUBIC) > 120
    M = P if whole else P & (a4 | H)
    if clean:
        M = cv2.morphologyEx(M.astype(np.uint8), cv2.MORPH_OPEN, disc(6)) > 0
        n, lab, st, _ = cv2.connectedComponentsWithStats(M.astype(np.uint8), connectivity=8)
        if n > 2:
            big = st[1:, 4].max()
            M = np.isin(lab, [i for i in range(1, n) if st[i, 4] > big * .12])
    rgb = src[..., :3].astype(np.float32)
    lum = rgb.max(-1)
    inside = small(P & a4 & ~H) > .97
    good = inside & (cv2.erode((lum > 84).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    want = (small(H & P) > .02) | ((small(M) > .02) & (src[..., 3] < 200))
    if fill is not None:
        flat = np.zeros_like(rgb) + np.array(fill, np.float32) * grain()
        rgb = np.where((want & (small(H & P) > .02))[..., None], flat, rgb)
        want &= ~(small(H & P) > .02)
    for q, col in flats:
        e = small(q & P)[..., None]
        rgb = rgb * (1 - e) + np.array(col, np.float32) * grain() * e
        want &= ~(e[..., 0] > .02)
    rgb = spread(rgb, good, want)
    if H.any():         # the seam between paint and filling
        h = (small(H & P) > .5).astype(np.uint8)
        k = np.ones((3, 3), np.uint8)
        ring = (cv2.dilate(h, k) - cv2.erode(h, k)) > 0
        rgb = np.where(ring[..., None], cv2.medianBlur(rgb.clip(0, 255).astype(np.uint8), 5).astype(np.float32), rgb)
    for col, p in paint:
        q = big_mask(p, 1.2)
        e = small(cv2.dilate(q.astype(np.uint8), disc(1.1 * Z)) > 0)[..., None]
        q = small(q)[..., None]
        rgb = rgb * (1 - e) + INK * e
        rgb = rgb * (1 - q) + np.array(col, np.float32) * grain() * q
    if line:
        core = cv2.erode(cv2.copyMakeBorder(M.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_CONSTANT), disc(line * Z))[1:-1, 1:-1] > 0
        rim = M & ~core
        if noink is not None:
            rim &= ~big_mask(noink, 0)
        e = small(rim) / np.maximum(small(M), 1e-3)
        rgb = rgb * (1 - e[..., None]) + INK * e[..., None]
    alpha = small(M)
    if noink is not None:
        q = big_mask(noink, 0)
        inner = cv2.distanceTransform(M.astype(np.uint8), cv2.DIST_L2, 5) / Z
        alpha = np.where(small(q) > .5, np.minimum(alpha, small(np.clip(inner / 5, 0, 1))), alpha)
    out = np.zeros((N, N, 4), np.uint8)
    out[..., :3] = rgb.clip(0, 255)
    out[..., 3] = (alpha * 255).clip(0, 255)
    return out


def shape(items, line=4.6, soft=1.4, seed=5):
    """New pieces in the pack's manner: flat shapes with an ink line, lit from the upper left. items: [(color, outline)]"""
    out = np.zeros((N, N, 3), np.float32) + INK
    al = np.zeros((N, N), np.float32)
    for col, p in items:
        q = big_mask(p, soft)
        e = small(cv2.dilate(q.astype(np.uint8), disc(line * Z)) > 0) if line else small(q)
        f = small(q)
        pts = np.array(p if not isinstance(p[0][0], (tuple, list)) else p[0], np.float32)
        y, x = np.mgrid[0:N, 0:N]
        lit = 1.08 - .14 * (x - pts[:, 0].min()) / max(1, np.ptp(pts[:, 0])) - .1 * (y - pts[:, 1].min()) / max(1, np.ptp(pts[:, 1]))
        c = (np.array(col, np.float32) * lit[..., None] * grain(seed)).clip(0, 255)
        out = out * (1 - e[..., None]) + INK * e[..., None]
        out = out * (1 - f[..., None]) + c * f[..., None]
        al = np.maximum(al, e)
    return np.dstack([out, al * 255]).clip(0, 255).astype(np.uint8)


def over(a, b):
    """b laid over a."""
    A, B = a[..., 3:] / 255., b[..., 3:] / 255.
    al = B + A * (1 - B)
    rgb = (b[..., :3] * B + a[..., :3] * A * (1 - B)) / np.maximum(al, 1e-4)
    return np.dstack([rgb, al[..., 0] * 255]).clip(0, 255).astype(np.uint8)


def warp(im, joint=(0, 0), to=None, deg=0., sx=1., sy=1., flip=False):
    """Turns, stretches or mirrors a layer about a joint and sets it down somewhere else."""
    to = joint if to is None else to
    t = np.deg2rad(deg)
    f = -1. if flip else 1.
    A = np.array([[np.cos(t) * sx * f, -np.sin(t) * sy], [np.sin(t) * sx * f, np.cos(t) * sy]])
    b = np.array(to, float) - A @ np.array(joint, float)
    pre = im.astype(np.float32)
    pre[..., :3] *= pre[..., 3:] / 255.
    q = cv2.warpAffine(pre, np.float32(np.hstack([A, b[:, None]])), (N, N), flags=cv2.INTER_AREA if min(sx, sy) < .8 else cv2.INTER_LINEAR)
    q[..., :3] = np.where(q[..., 3:] > 0, q[..., :3] * 255. / np.maximum(q[..., 3:], 1e-3), INK)
    return q.clip(0, 255).astype(np.uint8)


def moved(p, joint, to=None, deg=0., sx=1., sy=1., flip=False):
    to = joint if to is None else to
    t = np.deg2rad(deg)
    f = -1. if flip else 1.
    x, y = (p[0] - joint[0]) * sx * f, (p[1] - joint[1]) * sy
    return (to[0] + np.cos(t) * x - np.sin(t) * y, to[1] + np.sin(t) * x + np.cos(t) * y)


def lab(rgb):
    return cv2.cvtColor(np.asarray(rgb, np.float32).reshape(1, -1, 3) / 255., cv2.COLOR_RGB2LAB)[0]


def sort_paint(im, refs):
    """Which paint each pixel is: refs {zone: color or list of colors}; zones that start with _ are kept as painted."""
    keys, cols = [], []
    for k, v in refs.items():
        for c in (v if isinstance(v, list) else [v]):
            keys.append(k)
            cols.append(c)
    w = np.array((.32, 1., 1.), np.float32)
    px, rf = lab(im[..., :3].reshape(-1, 3)) * w, lab(cols) * w
    best = np.argmin(((px[:, None] - rf[None]) ** 2).sum(-1), 1).reshape(N, N)
    lit = (im[..., 3] > 90) & (im[..., :3].max(-1) > 66)
    return {k: np.isin(best, [i for i, q in enumerate(keys) if q == k]) & lit for k in dict.fromkeys(keys) if not k.startswith('_')}


def settle(masks):
    """A face is one piece: skin-colored islands in the hair are highlights, and thin hair-colored lines on the skin its edge."""
    skin, hair = masks['skin'], masks['hair']
    n, at, st, _ = cv2.connectedComponentsWithStats(skin.astype(np.uint8), connectivity=4)
    if n > 1:
        face = at == 1 + int(np.argmax(st[1:, 4]))
        for i in range(1, n):
            near = cv2.dilate((at == i).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            if st[i, 4] < 260 and (near & hair).sum() > 3:
                hair |= at == i
        skin &= ~hair | face
    solid = cv2.morphologyEx(hair.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, at, st, _ = cv2.connectedComponentsWithStats(hair.astype(np.uint8), connectivity=8)
    for i in range(1, n):
        if not (solid[at == i]).any():
            hair &= at != i


def tint_layer(im, m, least=12):
    """The light and shade of one paint without its color. Drawn over the layer, multiplied by any color, it repaints it."""
    n, lab_, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=4)
    keep = np.zeros(n, bool)
    keep[1:] = st[1:, 4] >= least
    m = keep[lab_]
    if m.sum() < 25:
        return None
    lum = im[..., :3].astype(np.float32) @ np.array((.35, .5, .15), np.float32)
    g = np.clip(lum / max(30., np.percentile(lum[m], 92)), 0, 1.0)
    grown = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    dark = im[..., :3].max(-1) < 66
    a = cv2.GaussianBlur((grown & ~dark).astype(np.float32), (0, 0), .6) * (im[..., 3] / 255.) * grown
    out = np.zeros((N, N, 4), np.uint8)
    out[..., :3] = (g * 255)[..., None]
    out[..., 3] = (a * 255).clip(0, 255)
    return out


def eyes_of(im, boxes):
    """Takes the eyes off a face and leaves clean skin. boxes: [x0, y0, x1, y1] each. The eyes of the pack are upright
    lozenges of ink; hair often runs into one of them, so each is measured where it stands free and drawn again whole."""
    im = im.copy()
    top = im[..., :3].max(-1).astype(np.float32)
    found = []
    for x0, y0, x1, y1 in boxes:
        skin = float(np.percentile(top[y0:y1, x0:x1], 75))

        def run(y):
            xs = [x for x in range(x0, x1) if top[y, x] < min(100, skin * .55)]
            if not xs:
                return None
            groups = np.split(np.array(xs), np.nonzero(np.diff(xs) > 1)[0] + 1)
            g = min(groups, key=lambda g: abs(g.mean() - (x0 + x1 - 1) / 2))
            return (g[0], g[-1] + 1) if len(g) < (x1 - x0) * .85 else None
        mid = (y0 + y1) // 2 + 1
        rows = {}
        for d in (1, -1):
            y = mid
            while y0 <= y < y1 and run(y):
                rows[y] = run(y)
                y += d
        w = float(np.median([b - a for y, (a, b) in rows.items() if y >= mid - 2]))
        cx = float(np.median([(a + b) / 2 for y, (a, b) in rows.items() if y >= mid - 2]))
        found.append([cx, max(rows) + 1., w, len(rows), skin])
    w = min(f[2] for f in found) + .6
    h = min(min(f[3] for f in found), w * 3.1)
    out, y, x = [], *np.mgrid[0:N * Z, 0:N * Z] / float(Z)
    for cx, y1, _, _, skin in found:
        r = w / 2
        y1 += .3
        dist = np.hypot(x - cx, y - np.clip(y, y1 - h + r, y1 - r)) - r
        e = np.zeros_like(im)
        e[..., :3] = INK
        e[..., 3] = small(dist < 0) * 255
        gone = small((dist < 3.2) & (y > y1 - h - 1)) > .3
        good = (cv2.dilate(gone.astype(np.uint8), disc(5)) > 0) & ~gone & (top > skin * .8)
        im[..., :3] = spread(im[..., :3].astype(np.float32), good, gone, 1.).clip(0, 255)
        out.append((e, (cx, y1 - h / 2), h))
    return im, out
