"""Weathered mudbrick, laid in courses with straw-flecked mud between, and its relief: four metres to a side, no seams.   python tools/world/things/mudbrick.py -> public/world/things/mudbrick.webp, mudbrick_n.webp"""
import numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import gaussian_filter as G, map_coordinates
N, M = 1024, 4.; R = np.random.default_rng(6); out = Path(__file__).resolve().parents[3] / "public/world/things"
def cloud(s, a=1.): g = G(R.standard_normal((N, N)), s, mode="wrap"); return a * g / g.std()
y, x = np.mgrid[0:N, 0:N] / N * M; wx, wy = x + cloud(26, .010) + cloud(7, .0035), y + cloud(30, .012) + cloud(7, .0035)
rows, per = 32, 10; ch, cw = M / rows, M / per; j = np.floor(wy / ch).astype(int) % rows; off = R.uniform(-.06, .06, rows) + np.arange(rows) % 2 * .5; u = wx / cw + off[j]; i = np.floor(u).astype(int) % per
fx, fy = u % 1, (wy / ch) % 1; e = np.minimum(np.minimum(fx, 1 - fx) * cw, np.minimum(fy, 1 - fy) * ch); r_ = .016 + .010 * R.random((rows, per))[j, i]; body = np.clip((e - .009) / r_, 0, 1); body = body * body * (3 - 2 * body)
lost = R.random((rows, per))[j, i]; deep = np.where(lost < .06, .45, np.where(lost < .22, .8, 1.)); tilt = (fx - .5) * R.uniform(-.25, .25, (rows, per))[j, i] + (fy - .5) * R.uniform(-.3, .1, (rows, per))[j, i]
grit, pit = cloud(1.1), cloud(3.2); h = body * deep * (1 + tilt * .5) * .032 + .0022 * grit + .0042 * pit + .006 * cloud(16) - .012 * (cloud(5) > 1.9) * body
tone = R.normal(0, 1, (rows, per))[j, i]; warm = R.normal(0, 1, (rows, per))[j, i]; base = np.stack([.455 + .035 * tone + .010 * warm, .345 + .030 * tone, .232 + .024 * tone - .012 * warm], -1); mortar = np.array([.50, .40, .285])
c = base * body[..., None] + mortar * (1 - body[..., None]); cav = np.clip((G(h, 9, mode="wrap") - h) / .014, -1, 1); c *= (1 - .30 * np.clip(cav, 0, 1) + .10 * np.clip(-cav, 0, 1))[..., None] * (1 + .045 * grit + .055 * pit + .075 * cloud(60) + .05 * cloud(20))[..., None]
im = Image.new("L", (N, N), 0); from PIL import ImageDraw; D = ImageDraw.Draw(im)
for _ in range(2600): a, b, t, l = R.uniform(0, N), R.uniform(0, N), R.uniform(0, 3.14), R.uniform(3, 11); [D.line([a + ox, b + oy, a + ox + l * np.cos(t), b + oy + l * np.sin(t)], fill=int(R.uniform(90, 230))) for ox in (0, -N, N) for oy in (0, -N, N) if -20 < a + ox < N + 20 and -20 < b + oy < N + 20]
s = np.asarray(im, float)[..., None] / 255 * .55; c = c * (1 - s) + np.array([.66, .56, .36]) * s; h += s[..., 0] * .002
Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(out / "mudbrick.webp", quality=84, method=6)
px = N / M; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * px / 2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * px / 2; n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(out / "mudbrick_n.webp", quality=88, method=6); print("mudbrick", [(out / f).stat().st_size // 1024 for f in ("mudbrick.webp", "mudbrick_n.webp")], "kB")
