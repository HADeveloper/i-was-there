"""The dressed stone of Herod's Jerusalem: long squared blocks in even courses, each with a flat chiselled border round a rougher face.
  .venv/bin/python tools/world/things/ashlar.py   -> public/world/things/ashlar.webp, ashlar_n.webp (normal in red and green, hollows in blue); tiles, 4.4 m wide and 4.4 m high (five courses)"""
import os, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as DT
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); N = 1024; M = 4.4; rg = np.random.default_rng(31)
def wrap(a, s): return G(a, s, mode='wrap')
def fbm(s0, n=5, g=.55):
    o = np.zeros((N, N)); a = 1.
    for i in range(n): q = wrap(rg.standard_normal((N, N)), s0 / 2 ** i); o += a * q / q.std(); a *= g
    return o / o.std()
im = np.asarray(Image.open(f'{R}/public/world/town/limestone.webp').convert('RGB').resize((N, N), Image.LANCZOS)).astype(float) / 255; im = im ** 2.2; lum = im.mean(-1); im *= (lum.mean() / (wrap(lum, 90) + .01))[..., None] ** .7
px = N / M; H = np.zeros((N, N)); col = np.ones((N, N, 3)); joint = np.zeros((N, N)); rows = [0, 205, 410, 615, 820, 1024]; yy, xx = np.mgrid[0:N, 0:N]
rough, fine, broad = fbm(26), fbm(5, 4), fbm(120, 3); wob = fbm(40, 3) * 1.1
for r in range(5):
    y0, y1 = rows[r], rows[r + 1]; x = int(rg.integers(0, N)); cuts = []; left = N
    while left > 0: w = int(rg.uniform(1.0, 2.0) * px); w = left if left - w < .8 * px else w; cuts.append((x, w)); x += w; left -= w
    for (x, w) in cuts:
        u = (xx - x) % N; m = (yy >= y0) & (yy < y1) & (u < w); d = np.minimum(np.minimum(u, w - u), np.minimum(yy - y0, y1 - yy)) + wob * .5; marg = rg.uniform(15, 21); t = np.clip((d - marg) / 7, 0, 1); boss = t * t * (3 - 2 * t); e = np.clip(d / 3.2, 0, 1); face = boss * (5.5 + rg.uniform(-1.5, 3.5) + rough * 2.6 + fine * .7) + (1 - boss) * fine * .35
        H[m] = (face + e * 4 - 4)[m]; joint[m] = (1 - e)[m]; k = rg.uniform(.82, 1.13); tint = np.array([1, rg.uniform(.955, 1.0), rg.uniform(.86, .98)]) * k; sh = (int(rg.integers(0, N)), int(rg.integers(0, N))); s = np.roll(im, sh, (0, 1)); col[m] = (s * tint * (1 - .10 * (1 - boss))[..., None])[m]
        # combed strokes along the border
        comb = np.sin((np.where(np.minimum(u, w - u) < marg + 4, yy, xx)) * 1.15 + rough) * (1 - boss) * e; H[m] += (comb * .45)[m]
H = wrap(H, .8); gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2; n = np.dstack([-gx * .62, gy * .62, np.ones_like(H)]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
cav = np.clip(1 - (wrap(H, 7) - H) * .10 - joint * .55, .15, 1); weather = np.clip(.94 + broad * .06 + fine * .035, .6, 1.2); dark = np.clip((fbm(60, 4) - .9) * .9, 0, 1)[..., None]; col = col * weather[..., None] * (.35 + .65 * cav[..., None]) * (1 - dark * np.array([.30, .32, .36])); col *= .36 / col.mean()
Image.fromarray((np.clip(col, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)).save(f'{R}/public/world/things/ashlar.webp', quality=86, method=6)
Image.fromarray((np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, cav]) * 255 + .5).astype(np.uint8)).save(f'{R}/public/world/things/ashlar_n.webp', quality=88, method=6)
