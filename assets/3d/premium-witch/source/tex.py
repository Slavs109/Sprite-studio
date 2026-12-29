"""Original procedural PBR textures (numpy). No third-party images except CC0 MPFB UV masks."""
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
rng = np.random.default_rng(7)
def lin(c): c = np.asarray(c, float); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def hexc(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def save(a, path): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8')).save(path, optimize=True); return path
def noise(n, sig, seed=0, m=None):
    r = np.random.default_rng(seed); a = gaussian_filter(r.standard_normal((n, m or n)), sig, mode='wrap'); a -= a.mean(); return a / (a.std() + 1e-9)
def normal(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k   # image y is down -> +green up
    n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5
def orm(ao, r, m): return np.stack(np.broadcast_arrays(ao, r, m), -1).astype(float)
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def iris(path, inner='9fd06a', mid='3f9a57', outer='12402f', n=512):
    """Painted eyeball: uv centre looks forward."""
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; y = -y + .05
    rx, rz = .70, .53; q = np.sqrt((x / rx) ** 2 + (y / rz) ** 2); a = np.arctan2(y / rz, x / rx)
    sc = np.ones((n, n, 3)) * hexc('f4efec'); sc *= (1 - .20 * smooth((q - 1.0) / .9))[..., None]
    sc *= 1 - .30 * smooth((y + .02) / .55)[..., None] * np.array([.8, 1, .95])   # lid shadow
    fib = np.random.default_rng(3).standard_normal(720); fib = gaussian_filter(fib, 1.6, mode='wrap'); fib /= fib.std()
    f = np.interp((a + np.pi) / (2 * np.pi) * 720, np.arange(720), fib)
    t = smooth((q - .35) / .5)[..., None]; c = hexc(mid) * (1 - t) + hexc(outer) * t
    low = smooth(.55 - y / rz * .75)[..., None]; c = c * (.55 + .75 * low) + hexc(inner) * low * np.exp(-((q - .62) / .20) ** 2)[..., None] * .62
    c *= (1 + .10 * f * smooth((q - .3) / .3) * smooth((1 - q) / .1))[..., None]
    c *= (1 - .72 * smooth((q - .84) / .13))[..., None]
    c = c * smooth((q - .36) / .07)[..., None] + hexc('0b0a0d') * (1 - smooth((q - .36) / .07))[..., None]
    c *= (1 - .45 * smooth((y / rz - .25) / .7))[..., None]
    k = smooth((1.0 - q) / .045 + .5)[..., None]; o = sc * (1 - k) + c * k
    for cx, cy, r, s in ((-.21, .20, .125, 1), (.24, -.21, .055, .75)):
        h = smooth((1 - np.sqrt(((x - cx * 1.05) / (r * 1.25)) ** 2 + ((y - cy) / r) ** 2)) / .22)[..., None] * s; o = o * (1 - h) + h
    return save(o, path)
def fabric(d, name, n=512, seed=1):
    """Fine twill weave with soft wear; neutral so material tint controls colour."""
    y, x = np.mgrid[0:n, 0:n]; p = 8
    w = np.sin((x + y) * 2 * np.pi / p) * .5 + np.sin((x - y) * 2 * np.pi / (p * 2)) * .25; j = noise(n, 1.0, seed); b = noise(n, 26, seed + 1); c = noise(n, 7, seed + 2)
    h = w * .5 + j * .22
    save(np.repeat(np.clip(.86 + .035 * w + .03 * j + .035 * b + .02 * c, 0, 1)[..., None], 3, 2), f'{d}/{name}_albedo.png')
    save(normal(h, .30), f'{d}/{name}_normal.png'); save(orm(1, np.clip(.80 + .04 * b + .03 * j - .03 * w, 0, 1), 0), f'{d}/{name}_orm.png')
def leather(d, name, n=512, seed=11):
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); p = r.random((1500, 2)) * n; P = np.concatenate([p + np.array([i, j]) * n for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[0:n, 0:n]; D, _ = cKDTree(P).query(np.stack([y.ravel(), x.ravel()], 1), k=2); e = (D[:, 1] - D[:, 0]).reshape(n, n)
    g = smooth(e / 5); b = noise(n, 22, seed); c = noise(n, 5, seed + 1); sc = smooth((noise(n, (1.2, 14), seed + 2) - 1.9) / .6)
    save(np.repeat(np.clip(.72 + .13 * g + .06 * b + .03 * c + .10 * sc, 0, 1)[..., None], 3, 2), f'{d}/{name}_albedo.png')
    save(normal(g * .8 + c * .15, .9), f'{d}/{name}_normal.png'); save(orm(1, np.clip(.60 - .10 * g + .05 * b - .06 * sc, 0, 1), 0), f'{d}/{name}_orm.png')
def hair(d, name, n=512, seed=21):
    """u across a lock, v along it: strand grooves only, colour comes from tint + vertex gradient."""
    r = np.random.default_rng(seed); s = sum(gaussian_filter(r.standard_normal(n), sg, mode='wrap') * a / 1. for sg, a in ((2, 1.0), (5, 2.4), (12, 4.6)))
    s /= s.std(); w = noise(n, (60, 6), seed + 1); y, x = np.mgrid[0:n, 0:n]
    h = map_coordinates(np.tile(s, (4, 1)), [np.zeros((n, n)), (x + w * 3.) % n], order=1, mode='grid-wrap')
    save(np.repeat(np.clip(.84 + .055 * h, 0, 1)[..., None], 3, 2), f'{d}/{name}_albedo.png')
    save(normal(gaussian_filter(h, 2.0, mode='wrap'), .75), f'{d}/{name}_normal.png'); save(orm(np.clip(.92 + .06 * h, 0, 1), np.clip(.46 - .05 * h, 0, 1), 0), f'{d}/{name}_orm.png')
def wood(d, name, n=512, seed=31):
    w = noise(n, (70, 9), seed); y, x = np.mgrid[0:n, 0:n]; s = np.random.default_rng(seed).standard_normal(n); s = gaussian_filter(s, 1.5, mode='wrap'); s /= s.std()
    h = map_coordinates(np.tile(s, (4, 1)), [np.zeros((n, n)), (x + w * 9) % n], order=1, mode='grid-wrap'); ring = np.sin((x / n * 10 + w * .9) * 2 * np.pi)
    save(np.repeat(np.clip(.72 + .10 * h + .10 * ring, 0, 1)[..., None], 3, 2), f'{d}/{name}_albedo.png')
    save(normal(h * .6 + ring * .5, 1.), f'{d}/{name}_normal.png'); save(orm(np.clip(.9 + .08 * h, 0, 1), np.clip(.72 - .05 * h, 0, 1), 0), f'{d}/{name}_orm.png')
def metal(d, name, n=512, seed=41):
    b = noise(n, 18, seed); c = noise(n, 2.2, seed + 1); s = smooth((noise(n, (.8, 16), seed + 2) - 1.7) / .7) + smooth((noise(n, (16, .8), seed + 3) - 1.8) / .7)
    save(np.repeat(np.clip(.84 + .06 * b + .02 * c + .08 * s, 0, 1)[..., None], 3, 2), f'{d}/{name}_albedo.png')
    save(normal(c * .25 + b * .4 - s * .4, .8), f'{d}/{name}_normal.png'); save(orm(1, np.clip(.36 + .09 * b + .03 * c, 0, 1), 1), f'{d}/{name}_orm.png')
def straw(d, name, n=256, seed=51): hair(d, name, n, seed)
def raster(VT, FT, attrs, n):
    """Rasterise per-corner attributes into UV space -> (n,n,k), mask."""
    out = np.zeros((n, n, attrs.shape[-1])); M = np.zeros((n, n), bool)
    for f, A in zip(FT, attrs):
        for t in ((0, 1, 2), (0, 2, 3)):
            p = VT[[f[i] for i in t]] * [n, -n] + [0, n]; a = A[list(t)]
            x0, y0 = np.floor(p.min(0)).astype(int) - 1; x1, y1 = np.ceil(p.max(0)).astype(int) + 1
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, n), min(y1, n)
            if x1 <= x0 or y1 <= y0: continue
            Y, X = np.mgrid[y0:y1, x0:x1]; X = X + .5; Y = Y + .5
            d = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
            if abs(d) < 1e-9: continue
            u = ((X - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (Y - p[0, 1])) / d; v = ((p[1, 0] - p[0, 0]) * (Y - p[0, 1]) - (X - p[0, 0]) * (p[1, 1] - p[0, 1])) / d
            k = (u >= -.06) & (v >= -.06) & (u + v <= 1.06)
            if k.any(): out[Y[k].astype(int), X[k].astype(int)] = a[0] + u[k][:, None] * (a[1] - a[0]) + v[k][:, None] * (a[2] - a[0]); M[Y[k].astype(int), X[k].astype(int)] = 1
    return out, M
def dilate(img, M, it=8):
    from scipy.ndimage import distance_transform_edt
    i = distance_transform_edt(~M, return_distances=False, return_indices=True); return img[tuple(i)]
def skin(b, path, tone='f3c3a4', n=1024):
    F = [(f, t) for f, t, g in zip(b.F, b.FT, b.G) if g == 'body']; P = np.stack([b.V[f] for f, _ in F]); N0 = b.normals(b.V[:13380], b.Fbody)
    W = b.WX[:, b.bn.index('head')]; A = np.concatenate([P, np.stack([N0[f] for f, _ in F]), np.stack([W[f] for f, _ in F])[..., None]], -1)
    img, M = raster(b.VT, [t for _, t in F], A, n); p = img[..., :3]; nn = img[..., 3:6]; head = img[..., 6]
    def mask(k): return np.array(Image.open(f"{os.environ.get('MPFB_DATA', 'mpfb2/src/mpfb/data')}/textures/mpfb_{k}.jpg").convert('L').resize((n, n), Image.LANCZOS)) / 255.
    c = np.ones((n, n, 3)) * hexc(tone); ez = b.eyeL[2]; ex = b.eyeL[0]; ax = np.abs(p[..., 0]); z = p[..., 2] - ez; front = smooth((-p[..., 1] - .03) / .05) * smooth(head)
    def mixin(c, col, k): k = np.clip(k, 0, 1)[..., None]; return c * (1 - k) + hexc(col) * k
    g = lambda cx, cz, rx, rz: np.exp(-(((ax - cx) / rx) ** 2 + ((z - cz) / rz) ** 2))
    c = mixin(c, 'e8866f', front * .46 * g(ex + .019, -.055, .026, .017)); c = mixin(c, 'e58a72', front * .42 * g(0, -.056, .015, .011)); c = mixin(c, 'eda68c', front * .25 * g(0, -.108, .02, .012))
    c = mixin(c, 'a4584c', front * .42 * np.exp(-(((ax - ex) / .043) ** 2 + ((z - .012) / .034) ** 2) ** 2)); c = mixin(c, '9c5160', front * .30 * g(ex + .02, .012, .024, .02))
    c = mixin(c, 'df8f78', mask('ears') * .35); c = mixin(c, 'e2937c', (1 - smooth(head)) * smooth((.71 - p[..., 2]) / .06) * .22)
    lm = mask('lips'); s_ = lambda a: lm if a else 1 - lm
    lip = lm if lm.mean() < .5 else 1 - lm
    c = mixin(c, 'c4545a', gaussian_filter(lip, 1.2) * .86); c = mixin(c, '6e2129', smooth((mask('inside-mouth') - .5) * 3 + .5) if mask('inside-mouth').mean() < .5 else 0 * lip)
    r = np.random.default_rng(5)   # freckles
    for _ in range(46):
        fx, fz = r.normal(ex * .72, .017), r.normal(-.047, .0075); sg = r.choice([-1, 1]); q = ((p[..., 0] - sg * fx) ** 2 + (z - fz) ** 2) / (r.uniform(.0007, .0013) ** 2)
        c = mixin(c, 'b9694a', front * np.exp(-q) * r.uniform(.25, .55) * (nn[..., 1] < 0))
    c *= (1 + .012 * noise(n, 9, 3) + .008 * noise(n, 2, 4))[..., None]
    M8 = M; c = dilate(c, M8); rough = np.clip(.56 - .06 * front - .14 * gaussian_filter(lip, 1.5), 0, 1)
    save(c, path + '_albedo.png'); save(orm(1, dilate(rough, M8), 0), path + '_orm.png'); return lip.mean(), lm.mean()
def all_shared(d):
    os.makedirs(d, exist_ok=True); fabric(d, 'cloth'); leather(d, 'leather'); hair(d, 'hair'); wood(d, 'wood'); metal(d, 'metal'); 
def trim(d, name, ground, gold='d9a441', w=1024, h=256, seed=61):
    """Embroidered border: crescent moons, stars and a vine between double gold lines. u repeats."""
    y, x = np.mgrid[0:h, 0:w].astype(float); y = y / h; X = x / h; P = w / h   # square units, period P=4
    g = np.zeros((h, w)); band = lambda c, t: smooth((t - np.abs(y - c)) / .012 + .5); g = np.maximum(g, np.maximum(band(.10, .022), band(.90, .022))); g = np.maximum(g, .75 * np.maximum(band(.175, .008), band(.825, .008)))
    vine = .5 + .13 * np.sin(X * 2 * np.pi / 2); g = np.maximum(g, smooth((.018 - np.abs(y - vine)) / .012 + .5))
    def blob(cx, cy, f):
        nonlocal g
        for o in (-P, 0, P): g = np.maximum(g, f(X - cx - o, y - cy))
    for i in range(16):   # leaves along the vine
        cx = (i + .5) * P / 16; s = 1 if i % 2 else -1; cy = .5 + .13 * np.sin(cx * np.pi); a = s * .95
        blob(cx, cy, lambda u, v: smooth((1 - (((u * np.cos(a) + v * np.sin(a) - .045) / .055) ** 2 + ((-u * np.sin(a) + v * np.cos(a)) / .019) ** 2)) / .35))
    for c in (.5, 2.5):
        clear = smooth((np.hypot((X - c), y - .5) - .20) / .02); g = np.minimum(g, np.maximum(clear, (np.abs(y - .5) > .3))); blob(c, .5, lambda u, v: np.minimum(smooth((.165 - np.hypot(u, v)) / .012 + .5), smooth((np.hypot(u - .075, v) - .135) / .012 + .5)))
        blob(c + .065, .5, lambda u, v: smooth((.062 * (.62 + .38 * np.cos(5 * np.arctan2(u, -v))) - np.hypot(u, v)) / .012 + .5))
    for c in (1.5, 3.5):
        clear = smooth((np.hypot((X - c), y - .5) - .17) / .02); g = np.minimum(g, np.maximum(clear, (np.abs(y - .5) > .3))); blob(c, .5, lambda u, v: smooth((.15 * (.50 + .50 * np.abs(np.cos(2 * np.arctan2(u, v))) ** 3) - np.hypot(u, v)) / .012 + .5))
    st = np.sin((x + y * h) * 2 * np.pi / 6); n = np.random.default_rng(seed).standard_normal((h, w)); n = gaussian_filter(n, 1, mode='wrap'); n /= n.std(); gg = g[..., None]
    c = lin(hexc(ground)) ** (1 / 2.2) * (.92 + .05 * n)[..., None] * (1 - gg) + hexc(gold) * (.86 + .10 * st + .04 * n)[..., None] * gg
    save(c, f'{d}/{name}_albedo.png'); H = gaussian_filter(g, 1.6, mode='wrap') * 3 + st * g * .35 + n * .12; save(normal(H, .9), f'{d}/{name}_normal.png'); save(orm(1, .80 - .42 * g, .85 * g), f'{d}/{name}_orm.png')
def stocking(d, name, n=256):
    y, x = np.mgrid[0:n, 0:n] / n; s = smooth((np.abs(((y * 2) % 1) - .5) - .25) / .02 + .5)[..., None]; k = np.sin(x * 2 * np.pi * 48); q = np.sin(y * 2 * np.pi * 48)
    save((hexc('2a2430') * (1 - s) + hexc('6f3fa3') * s) * (.92 + .06 * k)[..., None], f'{d}/{name}_albedo.png'); save(normal(k * .5 + q * .2, .5), f'{d}/{name}_normal.png'); save(orm(1, .84 + 0 * x, 0), f'{d}/{name}_orm.png')
def page(d, name, n=512, seed=71):
    r = np.random.default_rng(seed); c = np.ones((n, n, 3)) * hexc('e9d9b4'); c *= (1 + .03 * noise(n, 20, seed) + .02 * noise(n, 2, seed + 1))[..., None]; ink = np.zeros((n, n))
    for half in (0, 1):
        x0 = 28 + half * (n // 2)
        for l in range(22):
            yy = 46 + l * 20
            if half and 4 < l < 15: continue
            x = x0
            while x < x0 + 195: w = int(r.integers(8, 34)); ink[yy + r.integers(-1, 2):yy + 4, x:min(x + w, x0 + 200)] = r.uniform(.5, .8); x += w + 7
    Y, X = np.mgrid[0:n, 0:n]; q = np.hypot(X - 384, Y - 242)
    for rr in (78, 70, 34): ink = np.maximum(ink, .8 * smooth((1.6 - np.abs(q - rr)) + .5))
    for k in range(5):
        a, b = k * 4 * np.pi / 5 - np.pi / 2, (k + 1) * 4 * np.pi / 5 - np.pi / 2; p, e = np.array([384 + 70 * np.cos(a), 242 + 70 * np.sin(a)]), np.array([384 + 70 * np.cos(b), 242 + 70 * np.sin(b)]); v = e - p; t = np.clip(((X - p[0]) * v[0] + (Y - p[1]) * v[1]) / (v @ v), 0, 1); ink = np.maximum(ink, .8 * smooth(2 - np.hypot(X - p[0] - t * v[0], Y - p[1] - t * v[1])))
    ink = gaussian_filter(ink, .6)[..., None]; c = c * (1 - ink) + hexc('4b2a5e') * ink; save(c, f'{d}/{name}_albedo.png'); save(orm(1, .85 + 0 * q, 0), f'{d}/{name}_orm.png')
def all_shared(d):
    os.makedirs(d, exist_ok=True); fabric(d, 'cloth'); leather(d, 'leather'); hair(d, 'hair'); wood(d, 'wood'); metal(d, 'metal'); trim(d, 'trim', '55288a'); trim(d, 'trim_dark', '2b1a3d', 'b98ae0'); stocking(d, 'stocking'); page(d, 'page')
