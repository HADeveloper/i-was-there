"""Draws the tiling short coat of ox, donkey and goat: thousands of single hairs lying one way (along u), in loose clumps. .venv/bin/python tools/world/things/hair.py
-> public/world/things/hair.webp (R how high and light each hair lies, G and B its slope along u and v). One tile covers about 20 cm, so a hair is 1.5 to 2 mm wide."""
import os, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
N, S = 1024, 512; rng = np.random.default_rng(11); H = np.zeros((N, N), np.float32)
W = (lambda q: q / np.abs(q).max())(gaussian_filter(rng.standard_normal((N, N)), 46, mode="wrap")); T = (lambda q: q / np.abs(q).max())(gaussian_filter(rng.standard_normal((N, N)), (12, 40), mode="wrap"))
n = 9000; X, Y, Z = rng.uniform(0, N, n), rng.uniform(0, N, n), np.sort(rng.uniform(.25, 1, n))                  # the lower hairs first
for x0, y0, z in zip(X, Y, Z):
    L = int(rng.uniform(110, 270)); w = rng.uniform(2.2, 3.9); s = np.arange(L); a = W[int(y0), int(x0)] * .26 + rng.normal(0, .055); bend = rng.normal(0, .0007); y = y0 + np.tan(a) * s + bend * s * s; t = s / L; ww = w * np.minimum(1, (1 - t) * 3 + .12) * np.minimum(1, t * 8 + .4); lift = z * (.62 + .38 * T[int(y0), int(x0)]) * (.72 + .28 * np.sin(np.pi * np.minimum(1, t * 1.15)))
    for k in range(-5, 6):
        yy = np.round(y).astype(int) + k; d = np.abs(yy - y) / ww; on = d < 1; h = lift * np.sqrt(np.clip(1 - d * d, 0, 1)) * .30 + lift * .70; xi, yi = (int(x0) + s[on]) % N, yy[on] % N; H[yi, xi] = np.where(h[on] > H[yi, xi] * .80, h[on], H[yi, xi])
H = gaussian_filter(H, .8, mode="wrap"); H -= .85 * gaussian_filter(H, 26, mode="wrap"); H = np.interp(H, np.quantile(H, np.linspace(0, 1, 33)), np.linspace(0, 1, 33) * .8 + .5 * .2); K = gaussian_filter(H, 1.2, mode="wrap"); g = [np.clip(.5 + (np.roll(K, -1, x) - np.roll(K, 1, x)) * 1.6, 0, 1) for x in (1, 0)]; im = np.stack([H, *g], -1)
o = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../public/world/things/hair.webp"); Image.fromarray((im * 255).astype(np.uint8)).resize((S, S), Image.LANCZOS).save(o, quality=80, method=6); print(os.path.getsize(o) // 1024, "kB", H.mean())
Image.fromarray((H * 255).astype(np.uint8)).save("art/tmp/things/hair.png")
