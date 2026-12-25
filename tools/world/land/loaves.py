"""The grassy hillside by the lake, for the story `loaves` (John 6:3, 6:10): a wide hollow slope that rises from the water, laid into the empty west edge of the land, south of Capernaum. Run it after gen.py and elah.py:
  python tools/world/land/loaves.py [the height file to start from]   ->  public/world/land/height.bin.gz
Only heights change, and only inside x -480..-270, z -272..-50; the masks stay as they are. src/world/loaves colours the slope green while its story is told."""
import gzip, json, sys, numpy as np
from pathlib import Path
from scipy.ndimage import gaussian_filter as G
L = Path(__file__).resolve().parents[3] / "public/world/land"; m = json.load(open(L / "land.json")); n, k, lo = m["n"], m["k"], m["lo"]
def read(p): r = np.frombuffer(gzip.open(p).read(), np.uint8); d = (r[:n * n].astype(np.uint32) | r[n * n:].astype(np.uint32) << 8).reshape(n, n).copy(); d[:, 0] = np.cumsum(d[:, 0]) & 65535; return np.cumsum(d, 1) & 65535
q = read(sys.argv[1] if len(sys.argv) > 1 else L / "height.bin.gz"); H = q * k + lo; z, x = np.mgrid[0:n, 0:n] * m["cell"] - 480.; sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(np.clip((t - a) / (b - a), 0, 1))
ZC, WATER = -165., 38.
shore = -467 + 2.4 * np.sin(z / 17) + 1.2 * np.sin(z / 7.3 + 1) + 5 * sm(-215, -262, z); s = x - shore          # s: how far inland
lane = lambda t: np.interp(t, [-60, -14, -5, 0, 4, 9, 20, 60, 86, 104, 113, 121, 135, 150, 200], [28, 35.4, 36.9, 37.98, 38.7, 39.5, 41.1, 47.0, 51.2, 55.9, 59.0, 60.3, 60.9, 59.6, 50])
base = lane(s); base = sum(lane(s + d) for d in (-3, -1.5, 0, 1.5, 3)) / 5 * sm(3, 9, s) + base * (1 - sm(3, 9, s))
side = np.abs(z - ZC); wob = 7 * np.sin(x / 31 + 1) + 4 * np.sin(x / 13.7); arm = side + wob * sm(40, 90, side)
hollow = 5.5 * sm(24, 66, arm) * sm(8, 70, s) * (1 - .5 * sm(100, 130, s)); fall = 1 - .62 * sm(58, 118, arm)                     # the arms of the hollow, and how they run out
knoll = np.exp(-((s - 118) / 15) ** 2 - ((z - ZC) / 24) ** 2) * 1.3
swell = (.55 * np.sin(x / 13 + 1.3 * np.sin(z / 19)) * np.sin(z / 15 + .7) + .28 * np.sin(x / 5.7 + 2) * np.sin(z / 6.9 + x / 21)) * sm(4, 22, s)
rough = (H - G(H, 5)) * .22 * sm(2, 14, s); new = np.where(s > 8, 39.3 + (base + hollow - 39.3) * fall, base) + knoll + swell * (1 - .75 * np.exp(-((s - 112) / 10) ** 2 - ((z - ZC) / 14) ** 2)) + rough
# level ground to sit on, where He sits with his disciples
pad = sm(6.2, 2.2, np.hypot((x + 352.5) / 1.2, z - ZC)); i0, j0 = int((-352.5 + 480) / m["cell"]), int((ZC + 480) / m["cell"]); lv = new[j0, i0]; new = new * (1 - pad * .85) + lv * pad * .85
zz = z + wob * .8; near = sm(-462, -446, x); w = (sm(-272, -258, z) * (1 - near) + sm(-272, -224, zz) * near) * (sm(-50, -66, z) * (1 - near) + sm(-44, -96, zz) * near) * sm(-262, -322, x + 9 * np.sin(z / 27) + 4 * np.sin(z / 11)); H2 = H * (1 - w) + new * w; o = np.clip(np.round((H2 - lo) / k), 0, 65535).astype(np.int64); o[w == 0] = q[w == 0]
d = np.empty_like(o); d[:, 1:] = np.diff(o, axis=1); d[0, 0] = o[0, 0]; d[1:, 0] = np.diff(o[:, 0]); d &= 65535; raw = np.concatenate([(d & 255).astype(np.uint8).ravel(), (d >> 8).astype(np.uint8).ravel()]).tobytes()
(L / "height.bin.gz").write_bytes(gzip.compress(raw, 9, mtime=0)); assert (read(L / "height.bin.gz") == o).all(); g = np.hypot(*np.gradient(H2, m["cell"])); print("changed", int((o != q).sum()), "points, steepest", round(float(g[w > .5].max()), 2), "seat", round(float(lv), 2), (L / "height.bin.gz").stat().st_size)
if "--map" in sys.argv: np.save("/tmp/lv/H2.npy", H2)
