"""Draws the tiling fleece texture: small locks that coil on themselves, laid over each other. .venv/bin/python tools/world/things/curls.py
-> public/world/things/curls.webp (R height with fine hair lines in it, G and B its slope along x and y)."""
import os, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
N, S = 1024, 512; rng = np.random.default_rng(7); H = np.zeros((N, N), np.float32); G = np.full((N, N), .5, np.float32); T = np.zeros((N, N), np.float32)
base = gaussian_filter(rng.random((N, N)), 5, mode="wrap"); base = (base - base.min()) / np.ptp(base); H += .22 * base; line = rng.random((64, 64)).astype(np.float32)
W1, W2 = [(lambda q: q / np.abs(q).max())(gaussian_filter(rng.standard_normal((N, N)), 11, mode='wrap')) for _ in range(2)]; k = 17; pts = [((i + .5 * (j % 2) + rng.uniform(-.3, .3)) / k * N, (j + rng.uniform(-.3, .3)) / k * N) for j in range(k) for i in range(k)]; pts += [(rng.uniform(0, N), rng.uniform(0, N)) for _ in range(110)]
for n in rng.permutation(len(pts)):
    cx, cy = pts[n]; R = N / k * rng.uniform(.62, .95) * (1 if n < k * k else .7); m = int(R * 1.3); y, x = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32); x -= cx % 1; y -= cy % 1
    a = rng.uniform(0, 6.28); e = rng.uniform(1, 1.35); u, v = (x * np.cos(a) + y * np.sin(a)) / e, (-x * np.sin(a) + y * np.cos(a)) * e; s = rng.choice([-1, 1]); wx, wy = (x + cx).astype(int) % N, (y + cy).astype(int) % N; u, v = u + W1[wy, wx] * R * .5, v + W2[wy, wx] * R * .5; r = np.hypot(u, v) / R; th = np.arctan2(v, u) * s + rng.uniform(0, 6.28)
    p = r ** .85 * 1.75 - th / (2 * np.pi); f = p - np.round(p); turn = np.round(p); lock = np.sqrt(np.clip(1 - (2 * f) ** 2, 0, 1)); q = map_coordinates(line, [(f + turn * 3.1) * 11 % 64, (th * 1.1 + r * 3 + n) % 64], order=1, mode="wrap")
    h = np.where(r < 1.12, (.30 + .62 * lock * (.8 + .2 * q)) * np.clip((1.12 - r) / .45, 0, 1) ** .6 * rng.uniform(.8, 1.05) * (.82 + .25 * np.clip(1 - r, 0, 1)), 0)
    iy, ix = (int(cy) + np.arange(-m, m + 1)) % N, (int(cx) + np.arange(-m, m + 1)) % N; sel = np.ix_(iy, ix); on = h > H[sel] * .93; A = H[sel]; A[on] = h[on]; H[sel] = A; B = G[sel]; B[on] = q[on]; G[sel] = B
H = np.clip(gaussian_filter(H, .9, mode="wrap") + (gaussian_filter(G, .6, mode="wrap") - .5) * .16, 0, 1); K = gaussian_filter(H, 1.6, mode="wrap"); g = [np.clip(.5 + (np.roll(K, -1, x) - np.roll(K, 1, x)) * 5.5, 0, 1) for x in (1, 0)]; im = np.stack([H, *g], -1)
o = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../public/world/things/curls.webp"); Image.fromarray((im * 255).astype(np.uint8)).resize((S, S), Image.LANCZOS).save(o, quality=88, method=6); print(os.path.getsize(o) // 1024, "kB")
os.makedirs("art/tmp/things", exist_ok=True); Image.fromarray((H * 255).astype(np.uint8)).save("art/tmp/things/curls.png")
