"""The valley of Elah (1 Samuel 17:2-3): two slopes that face each other and a brook between them, laid into an empty part of the land, south-west of the town. Run it once after gen.py has made the land anew:
  python tools/world/land/elah.py [the height file to start from]   ->  public/world/land/height.bin.gz
Only heights change, and only inside x -455..-170, z 252..480; the masks stay as they are, because the scatter of stones over the whole land is drawn from them. src/world/war/elah.ts colours the valley while its story is told."""
import gzip, json, sys, numpy as np
from pathlib import Path
from scipy.ndimage import gaussian_filter as G
L = Path(__file__).resolve().parents[3] / "public/world/land"; m = json.load(open(L / "land.json")); n, k, lo = m["n"], m["k"], m["lo"]
def read(p): r = np.frombuffer(gzip.open(p).read(), np.uint8); d = (r[:n * n].astype(np.uint32) | r[n * n:].astype(np.uint32) << 8).reshape(n, n).copy(); d[:, 0] = np.cumsum(d[:, 0]) & 65535; return np.cumsum(d, 1) & 65535
q = read(sys.argv[1] if len(sys.argv) > 1 else L / "height.bin.gz"); H = q * k + lo; z, x = np.mgrid[0:n, 0:n] * m["cell"] - 480.; sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(np.clip((t - a) / (b - a), 0, 1))
v = z - 372; u = x + 310 - 6 * np.sin(v / 30) - 2.5 * np.sin(v / 11 + 1); wob = 5 * np.sin(v / 23 + .6) + 3 * np.sin(v / 13 + 2)
west, east = sm(22, 77, -u + wob * .5), sm(24, 80, u + wob * .5); floor = 21.5 - .012 * v
big = floor + 13.5 * west + 1.6 * sm(77, 125, -u) + 13.2 * east + .9 * sm(4, 24, np.abs(u))
rough = H - G(H, 7); damp = .30 * sm(5, 20, np.abs(u)) + .30 * np.maximum(west * (1 - west), east * (1 - east)) * 4
w_ = 2.15 + .35 * np.sin(v / 5.1) + .25 * np.sin(v / 2.3 + 2); bed = np.exp(-(np.abs(u) / w_) ** 3.2) * (.95 + .12 * np.sin(v / 3.7))
new = big + rough * damp - bed; w = sm(-145, -108, u) * sm(140, 92, u) * sm(-118, -82, v) * sm(108, 84, v)
pad = sm(9.5, 4.8, np.hypot(x + 412, z - 334)); new = new * (1 - pad) + 36.75 * pad          # level ground for the king's tent
H2 = H * (1 - w) + new * w; o = np.clip(np.round((H2 - lo) / k), 0, 65535).astype(np.int64); o[w == 0] = q[w == 0]
d = np.empty_like(o); d[:, 1:] = np.diff(o, axis=1); d[0, 0] = o[0, 0]; d[1:, 0] = np.diff(o[:, 0]); d &= 65535; raw = np.concatenate([(d & 255).astype(np.uint8).ravel(), (d >> 8).astype(np.uint8).ravel()]).tobytes()
(L / "height.bin.gz").write_bytes(gzip.compress(raw, 9, mtime=0)); assert (read(L / "height.bin.gz") == o).all(); print("changed", int((o != q).sum()), "points, steepest", round(float(np.max(np.hypot(*np.gradient(H2, m["cell"]))[w > .5])), 2))
