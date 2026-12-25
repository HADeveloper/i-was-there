"""The plain of Jericho (Joshua 2-6): level ground under the city, then the plain falling gently east to the river, laid into an empty part of the land east of Bethlehem. Run it once after gen.py (and elah.py, loaves.py) have made the land anew:
  python tools/world/land/jericho.py [the height file to start from]   ->  public/world/land/height.bin.gz
Only heights change, and only inside x 200..480, z -200..150; the masks stay as they are, because the scatter of stones over the whole land is drawn from them. src/world/war/jericho.ts builds the city and colours the plain while its story is told."""
import gzip, json, sys, numpy as np
from pathlib import Path
from scipy.ndimage import gaussian_filter as G
L = Path(__file__).resolve().parents[3] / "public/world/land"; m = json.load(open(L / "land.json")); n, k, lo = m["n"], m["k"], m["lo"]
def read(p): r = np.frombuffer(gzip.open(p).read(), np.uint8); d = (r[:n * n].astype(np.uint32) | r[n * n:].astype(np.uint32) << 8).reshape(n, n).copy(); d[:, 0] = np.cumsum(d[:, 0]) & 65535; return np.cumsum(d, 1) & 65535
q = read(sys.argv[1] if len(sys.argv) > 1 else L / "height.bin.gz"); H = q * k + lo; z, x = np.mgrid[0:n, 0:n] * m["cell"] - 480.; sm = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(np.clip((t - a) / (b - a), 0, 1))
v = z + 20; river = 436 + 7 * np.sin(v / 34) + 3 * np.sin(v / 13 + 1); u = x - river
rough = H - G(H, 9); plain = 6 - 3.4 * sm(312, 428, x) - 1.5 * sm(26, 5, np.abs(u)) + 1.6 * sm(12, 60, u) + .22 * np.sin(x / 17 + np.sin(v / 23)) * np.sin(v / 19) * sm(312, 340, x) + rough * .14 * sm(308, 330, x)
plain -= 1.5 * np.exp(-(np.abs(u) / 6.2) ** 4)                                       # the bed of the Jordan
pad = sm(1.12, 1.0, np.hypot((x - 262) / 56, v / 82)); plain = plain * (1 - pad) + 6 * pad     # dead level under the city and its walls
w = sm(203, 232, x) * sm(-176, -132, v) * sm(168, 122, v); w = np.maximum(w, pad)
H2 = H * (1 - w) + plain * w; o = np.clip(np.round((H2 - lo) / k), 0, 65535).astype(np.int64); o[w == 0] = q[w == 0]
d = np.empty_like(o); d[:, 1:] = np.diff(o, axis=1); d[0, 0] = o[0, 0]; d[1:, 0] = np.diff(o[:, 0]); d &= 65535; raw = np.concatenate([(d & 255).astype(np.uint8).ravel(), (d >> 8).astype(np.uint8).ravel()]).tobytes()
(L / "height.bin.gz").write_bytes(gzip.compress(raw, 9, mtime=0)); assert (read(L / "height.bin.gz") == o).all(); print("changed", int((o != q).sum()), "points, steepest", round(float(np.max(np.hypot(*np.gradient(H2, m["cell"]))[w > .5])), 2))
