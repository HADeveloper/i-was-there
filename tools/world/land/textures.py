"""ground textures: photographs from art/raw/land/*.png made seamless (or numpy stand-ins) -> public/world/land/tex/<name>_c.webp, <name>_n.webp (nx, nz, height). .venv/bin/python tools/world/land/textures.py [name...]"""
import pathlib, sys
import numpy as np, cv2
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[3]; RAW = ROOT / "art/raw/land"; OUT = ROOT / "public/world/land/tex"; OUT.mkdir(parents=True, exist_ok=True); R = np.random.default_rng(3); S = 1024
def wb(a, s): p = int(3 * s) + 1; q = np.pad(a, [(p, p), (p, p)] + [(0, 0)] * (a.ndim - 2), mode="wrap"); return cv2.GaussianBlur(q, (0, 0), s)[p:-p, p:-p]
def bl(a, s): return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT)
lum = lambda a: a @ np.array([.3, .59, .11], np.float32)
def nz(s, sh=(S, S)): n = wb(R.standard_normal(sh).astype(np.float32), s); return n / n.std()
def seamless(a, o=170):
    for ax in (0, 1):
        a = np.swapaxes(a, 0, ax); n = a.shape[0] - o; t = np.linspace(0, 1, o)[:, None]; m = nz(9, (o, a.shape[1])) * .1 + nz(30, (o, a.shape[1])) * .1; w = np.clip((t - .5 + m * .8) * 4 + .5, 0, 1); w[0] = 0; w[-1] = 1; w = w[..., None]; out = a[:n].copy(); out[:o] = a[:o] * w + a[n:n + o] * (1 - w); a = np.swapaxes(out, 0, ax)
    return a.astype(np.float32)
def grade(a, mean, sat, con): m = a.mean((0, 1)); g = lum(a)[..., None]; a = g + (a - g) * sat; m = a.mean((0, 1)); return np.clip((m + (a - m) * con) * (np.array(mean, np.float32) / 255 / m), 0, 1)
def pebbles(n, r0, r1, seed):
    """height of n scattered stones, wrapped"""
    r = np.random.default_rng(seed); h = np.zeros((S, S), np.float32); idc = np.zeros((S, S), np.float32)
    for _ in range(n):
        x, y = r.integers(0, S, 2); a = r0 * (r1 / r0) ** (r.random() ** 2.2); b = a * r.uniform(.55, 1); t = r.random() * 3.14; k = int(a * 1.3) + 2; yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; u = xx * np.cos(t) + yy * np.sin(t); v = -xx * np.sin(t) + yy * np.cos(t); p = r.uniform(1.4, 3); d = (np.abs(u / a) ** p + np.abs(v / b) ** p) ** (1 / p); z = np.clip(1 - d ** 3, 0, 1) * b * .8 * (1 + .25 * (u * r.normal() + v * r.normal()) / a); iy = (y + yy) % S; ix = (x + xx) % S; m = z > h[iy, ix]; h[iy, ix] = np.where(m, z, h[iy, ix]); idc[iy, ix] = np.where(m, r.random(), idc[iy, ix])
    return h, idc
def standin(name):
    n = lambda s: nz(s)[..., None]; C = {"soil": (.46, .37, .27), "grass": (.56, .47, .29), "rock": (.62, .59, .52), "gravel": (.63, .55, .43), "desert": (.60, .50, .38), "bark": (.42, .37, .31), "drystone": (.62, .59, .51)}[name]; a = np.ones((S, S, 3), np.float32) * C * (1 + .07 * n(1) + .06 * n(6) + .05 * n(40))
    if name in ("soil", "gravel", "desert"): h, i = pebbles(*{"soil": (900, 2.5, 26), "gravel": (3600, 2, 14), "desert": (5200, 3, 18)}[name], 5); m = np.clip(h / 1.5, 0, 1)[..., None]; a = a * (1 - m) + m * np.array([.66, .61, .52]) * (.72 + .4 * i[..., None]) * (1 + .05 * n(1.2)); a *= 1 - .5 * np.clip(wb((h > .5).astype(np.float32), 3) - (h > .5), 0, 1)[..., None]; return a, h + nz(1.5) * .3 + nz(12) * 1.2
    if name == "bark": yy, xx = np.mgrid[:S, :S]; w = nz(60) * 26 + nz(16) * 7; u = (xx + w) / S * 2 * np.pi; q = np.abs(np.sin(u * 9 + nz(40) * .8)) * .6 + np.abs(np.sin(u * 23 + nz(22))) * .4; cr = np.abs(nz(8)); q = q ** .6; return a * (.45 + .65 * q[..., None]) * (1 - .25 * (cr < .06)[..., None]), q * 11 + nz(2) * .5
    if name == "drystone":
        h = np.zeros((S, S), np.float32); col = np.zeros((S, S), np.float32); y = 0; r = np.random.default_rng(4)
        while y < S:
            H_ = int(r.integers(70, 150)); H_ = S - y if S - y - H_ < 60 else H_; x = int(r.integers(0, 90)); x0 = x
            while x < x0 + S:
                W_ = int(r.integers(90, 260)); W_ = x0 + S - x if x0 + S - x - W_ < 80 else W_; yy, xx = np.mgrid[:H_, :W_]; u = (xx - W_ / 2) / (W_ / 2 - 5); v = (yy - H_ / 2) / (H_ / 2 - 5); d = (np.abs(u) ** 5 + np.abs(v) ** 5) ** .2 + .06 * np.sin(u * 3 + r.random() * 6) * np.cos(v * 3 + r.random() * 6); z = np.clip((1.02 - d) * 9, 0, 1) ** .6 * (16 + r.random() * 12 + 5 * u * r.normal() + 5 * v * r.normal()); h[y:y + H_, (x + xx[0]) % S] = z; col[y:y + H_, (x + xx[0]) % S] = r.uniform(.72, 1.15); x += W_
            y += H_
        m = np.clip(h / 6, .10, 1)[..., None]; return a * col[..., None] * m * (1 + .09 * n(5) + .10 * n(18)), h + nz(2) * .5 + nz(7) * 1.2
    if name == "grass":
        im = (a * 200).clip(0, 255).astype(np.uint8).copy()
        for _ in range(26000):
            x, y = R.integers(0, S, 2); t = R.random() * 6.28; L = R.uniform(10, 46); c = (np.array([.60, .51, .32]) * R.uniform(.55, 1.35) * 255).clip(0, 255); p = (int(x + np.cos(t) * L), int(y + np.sin(t) * L))
            for ox in (-S, 0, S):
                for oy in (-S, 0, S):
                    if -60 < x + ox < S + 60 and -60 < y + oy < S + 60: cv2.line(im, (int(x + ox), int(y + oy)), (p[0] + ox, p[1] + oy), c.tolist(), 1, cv2.LINE_AA)
        a = im.astype(np.float32) / 255; return a, lum(a) * 9
    c = np.abs(nz(26) + .5 * nz(9)); cr = np.exp(-(c / .05) ** 2); pit = np.clip(nz(3) - 1.2, 0, 1); a *= (1 - .45 * cr - .3 * pit)[..., None]; a *= 1 - .22 * np.clip(nz(18) - .4, 0, 1)[..., None]; return a, nz(20) * 4 + nz(5) * 1.2 - cr * 8 - pit * 4
def clean(a):
    # the rock photograph is spotted with lichen, which repeats as leopard spots: cover every blotch with bare stone from elsewhere in the picture
    r = np.random.default_rng(3); H, W = a.shape[:2]; l = lum(a); s = a.max(-1) - a.min(-1); m = ((s > .13) & (a[..., 2] < a[..., 0] - .10)) | (l < .62)
    k = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, k(5)); m = cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, k(9)), k(19)); base = cv2.inpaint((a * 255).astype(np.uint8), m, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255; lo = cv2.GaussianBlur(base, (0, 0), 14); hi = a - cv2.GaussianBlur(a, (0, 0), 14); free = 1 - cv2.dilate(m, k(25)); out = a.copy(); st = 48; w = np.zeros((H, W), np.float32); acc = np.zeros_like(a); win = np.outer(np.hanning(st * 2), np.hanning(st * 2)).astype(np.float32) + 1e-4
    spots = [(y, x) for y in range(0, H - 2 * st, 12) for x in range(0, W - 2 * st, 12)]; score = np.array([free[y:y + 2 * st, x:x + 2 * st].mean() for y, x in spots]); best = [spots[i] for i in np.argsort(-score)[:40]]; print("rock: %.0f%% covered, cleanest patch %.2f" % (m.mean() * 100, score.max()))
    for y in range(-st, H, st):
        for x in range(-st, W, st):
            sy, sx = best[r.integers(len(best))]; p = hi[sy:sy + 2 * st, sx:sx + 2 * st]; p = np.rot90(p, r.integers(4)); p = np.clip(p, -.16, .16); y0, y1, x0, x1 = max(0, y), min(H, y + 2 * st), max(0, x), min(W, x + 2 * st); q = p[y0 - y:y1 - y, x0 - x:x1 - x]; ww = win[y0 - y:y1 - y, x0 - x:x1 - x]; acc[y0:y1, x0:x1] += q * ww[..., None]; w[y0:y1, x0:x1] += ww
    f = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 4)[..., None]; f = np.clip(f * 1.6, 0, 1); return np.clip(a * (1 - f) + (lo + acc / w[..., None] * 1.25) * f, 0, 1)
def joints(a, h):
    # limestone breaks along angular joints: blocks a little apart in tone and tilt, open cracks that come and go
    r = np.random.default_rng(8); yy, xx = np.mgrid[:S, :S].astype(np.float32); xx = xx + nz(26) * 9 + nz(5) * 1.6; yy = yy + nz(26) * 9 + nz(5) * 1.6; n = 17; px, py = r.random((2, n)) * S; d = np.full((3, S, S), 1e9, np.float32); idx = np.zeros((S, S), int)
    for i in range(n):
        dx = (xx - px[i] + S / 2) % S - S / 2; dy = (yy - py[i] + S / 2) % S - S / 2; q = np.hypot(dx * 1.0, dy * 1.45); near = q < d[0]; d[1] = np.where(near, d[0], np.minimum(d[1], q)); d[0] = np.where(near, q, d[0]); idx = np.where(near, i, idx)
    e = d[1] - d[0]; open_ = np.clip(.55 + nz(55) * .55, 0, 1); wide = 2.2 + 3.2 * open_; cr = np.exp(-(e / wide) ** 2) * (.25 + .75 * open_); lip = np.exp(-(e / 26) ** 2); tone = r.uniform(.93, 1.07, n)[idx]; tone = wb(tone.astype(np.float32), 3); tilt = (r.uniform(-1, 1, n)[idx] * ((xx - px[idx] + S / 2) % S - S / 2) + r.uniform(-1, 1, n)[idx] * ((yy - py[idx] + S / 2) % S - S / 2)) * .035
    rough = nz(3.2) * .45 + nz(9) * 1.0 + nz(24) * 2.0; a = a * (tone * (1 + .035 * nz(5) + .05 * nz(20)) * (1 - .50 * cr) * (1 - .10 * lip))[..., None]; return a, h * .8 + rough + wb(tilt.astype(np.float32), 2.5) - cr * 11 - lip * 2.5
def chips(n, r0, r1, seed, where):
    """n broken stones, convex with 5 to 8 straight edges and a tilted top, thicker where `where` is high; wrapped. Height, tone per stone, how much is stone"""
    r = np.random.default_rng(seed); h = np.zeros((S, S), np.float32); tone = np.zeros((S, S), np.float32); hue = np.zeros((S, S), np.float32)
    for _ in range(n):
        x, y = r.integers(0, S, 2); a = r0 * (r1 / r0) ** (r.random() ** 2.6)
        if r.random() > where[y, x]: continue
        k = int(a * 1.5) + 2; yy, xx = np.mgrid[-k:k + 1, -k:k + 1].astype(np.float32); m = r.integers(5, 9); an = (np.arange(m) + r.uniform(-.32, .32, m)) / m * 6.283 + r.random() * 6.28; sq = r.uniform(.55, 1); t = r.random() * 3.14; u = xx * np.cos(t) + yy * np.sin(t); v = (-xx * np.sin(t) + yy * np.cos(t)) / sq
        d = np.max([(u * np.cos(q) + v * np.sin(q)) / (a * w) for q, w in zip(an, r.uniform(.72, 1.08, m))], 0); z = np.clip((1 - d) * 3.2, 0, 1) ** .7 * a * sq * .62 * (1 + (u * r.normal() + v * r.normal()) / a * .28); iy = (y + yy.astype(int)) % S; ix = (x + xx.astype(int)) % S; o = z > h[iy, ix]; h[iy, ix] = np.where(o, z, h[iy, ix]); tone[iy, ix] = np.where(o, r.normal(), tone[iy, ix]); hue[iy, ix] = np.where(o, r.random(), hue[iy, ix])
    return h, tone, hue
def dirt():
    # earth trodden hard: a crust with soft swells, crumbs, hairline cracks, bits of chaff and a few buried chips
    h = nz(.7) * .22 + nz(1.5) * .30 + nz(3.4) * .38 + nz(8) * .6 + nz(20) * 1.0 + nz(48) * 1.4; crumb = np.clip(nz(2.2) + .5 * nz(30) - 1.0, 0, 2); h += crumb * 1.3; c = np.abs(nz(34) + .42 * nz(11) + .16 * nz(4)); on = np.clip(nz(80) - .1, 0, 1); cr = np.exp(-(c / .022) ** 2) * on; h -= cr * 2.6
    a = np.ones((S, S, 3), np.float32) * (.55, .455, .35) * (1 + .075 * nz(.6) + .055 * nz(1.4) + .035 * nz(4) + .030 * nz(14) + .035 * nz(60) + .05 * crumb - .34 * cr)[..., None]; w = np.clip(nz(70) * .5 + .5, 0, 1)[..., None]; a = a * (1 - w * .10) + np.array([.62, .55, .45], np.float32) * w * .10
    s, t, u = chips(15000, .9, 7.5, 21, np.clip(.42 + .34 * nz(46) + .2 * nz(9), .04, 1)); m = np.clip(s / 1.1, 0, 1)[..., None]; a = a * (1 - m) + m * (np.array([.585, .505, .405]) * (1 + .11 * t[..., None])); a *= (1 - .30 * np.clip(wb((s > .4).astype(np.float32), 2.2) - (s > .4), 0, 1))[..., None]; h = h + s * .8
    im = (a.clip(0, 1) * 255).astype(np.uint8).copy(); r = np.random.default_rng(6)
    for _ in range(420):
        x, y = r.integers(12, S - 12, 2); q = r.random() * 6.28; L = r.uniform(4, 15); f = r.uniform(.75, 1.25) if r.random() < .75 else .45; cv2.line(im, (int(x), int(y)), (int(np.clip(x + np.cos(q) * L, 1, S - 2)), int(np.clip(y + np.sin(q) * L, 1, S - 2))), (np.array([.66, .57, .41]) * f * 255).clip(0, 255).tolist(), 1, cv2.LINE_AA)
    return im.astype(np.float32) / 255, h
def grit():
    # fine broken limestone lying loose on sand, in drifts
    where = np.clip(.62 + .42 * nz(70) + .16 * nz(22), .06, 1); s, t, u = chips(42000, 1.0, 9.5, 31, where); m = np.clip(s / .8, 0, 1)[..., None]; sand = np.ones((S, S, 3), np.float32) * (.60, .51, .39) * (1 + .055 * nz(.6) + .05 * nz(1.5) + .04 * nz(24))[..., None]
    col = np.where((u < .10)[..., None], [.47, .41, .345], np.where((u < .5)[..., None], [.61, .515, .405], [.665, .60, .505])) * (1 + .085 * t + .03 * nz(1.2))[..., None]; a = sand * (1 - m) + col * m; near = wb((s > .5).astype(np.float32), 2.4); a *= (1 - .46 * np.clip(near - (s > .5), 0, 1))[..., None]; a *= (.90 + .10 * np.clip(s / 4, 0, 1))[..., None]
    return a.astype(np.float32), s * .95 + nz(1) * .15 + nz(5) * .35 + nz(30) * 1.4
def make(name, mean, sat, con, k, f=(1., 1., .6), rough=.0):
    p = RAW / ("none" if name == "drystone" else f"{name}.png"); a = None
    if p.exists(): a = np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255; a = clean(a) if name == "rock" else a; b = bl(a, 130); a = np.clip(a * (.12 + .88 * b.mean((0, 1)) / np.maximum(b, .03)), 0, 1); a = cv2.resize(seamless(a), (S, S), interpolation=cv2.INTER_AREA); l = lum(a); h = ((l - wb(l, 2.5)) * f[0] + (wb(l, 1.2) - wb(l, 9)) * 1.6 * f[1] + (wb(l, 6) - wb(l, 40)) * 2 * f[2]) * 26
    elif name in ("dirt", "grit"): a, h = {"dirt": dirt, "grit": grit}[name](); h = h.astype(np.float32)
    else: a, h = standin(name); h = h.astype(np.float32)
    if name == "rock": a, h = joints(a, h.astype(np.float32))
    a = grade(a.astype(np.float32), mean, sat, con); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5; n = np.stack([-gx * k, -gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); hh = np.clip((h - np.median(h)) / (np.quantile(h, .99) - np.quantile(h, .01)) * .8 + .5, 0, 1)
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / f"{name}_c.webp", quality=84, method=6); Image.fromarray((np.clip(np.stack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, hh], -1), 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / f"{name}_n.webp", quality=88, method=6); print(name, "photo" if p.exists() else "stand-in")
SOFT = (.16, .75, .7)   # the photographs' finest grain pressed into relief looks like snakeskin: keep the stones, drop the grain
L = dict(soil=((134, 116, 92), .8, .85, .5, SOFT), grass=((140, 122, 88), .78, 1.0, .5), rock=((146, 137, 121), .5, .9, .36), gravel=((153, 136, 112), .9, .8, .4, SOFT), dirt=((150, 133, 109), .9, 1., .34), grit=((149, 133, 109), .85, .72, .42), bark=((104, 95, 84), .6, 1.0, .8), drystone=((150, 142, 124), .8, 1., .6))
for k, v in L.items():
    if len(sys.argv) < 2 or k in sys.argv[1:]: make(k, *v)
