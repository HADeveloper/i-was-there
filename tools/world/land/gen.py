"""Judea's ground. .venv/bin/python tools/world/land/gen.py  (about 10 s; rerun whenever judea.json or town-plots.json changes)
-> public/world/land/height.bin.gz (1281x1281 uint16 centimetre-and-a-half steps, row-delta coded), splat.webp (r rock, g grass, b path), land.json (walls, trees, scale)"""
import json, gzip, pathlib
import numpy as np, cv2
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as edt, map_coordinates as mc
ROOT = pathlib.Path(__file__).resolve().parents[3]; OUT = ROOT / "public/world/land"; J = json.loads((ROOT / "content/world/judea.json").read_text()); A = J["anchors"]
N, S, C = 1281, 960., .75; R = np.random.default_rng(11); ax = np.linspace(-480, 480, N); X, Z = np.meshgrid(ax, ax)      # row = z, column = x
ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); mix = lambda a, b, t: a + (b - a) * t
def noise(wl, seed):
    """unit-variance smooth noise with features about wl metres across"""
    r = np.random.default_rng(seed); n = int(S / wl * 2) + 8; g = r.standard_normal((n, n)).astype(np.float32); k = 2 / wl; o = mc(g, [(Z + 480) * k + 2, (X + 480) * k + 2], order=3, mode="nearest"); return o / o.std()
def at(h, x, z): return mc(h, [np.atleast_1d((np.asarray(z) + 480) / C), np.atleast_1d((np.asarray(x) + 480) / C)], order=1, mode="nearest")
def bump(x, z, rx, rz, a=0):
    c, s = np.cos(a), np.sin(a); u, v = (X - x) * c + (Z - z) * s, -(X - x) * s + (Z - z) * c; return np.exp(-((u / rx) ** 2 + (v / rz) ** 2))

# 1 the big shape: control points, then hills and valleys
P = [(0, 0, 40), (45, 0, 39), (-48, 4, 39), (215, 185, 12), (-150, -235, 30), (-335, 150, 48), (385, -300, 6), (120, 290, 10), (-95, 420, 14),       # anchors
     (0, 95, 27), (90, 80, 24), (-90, 95, 29), (0, -95, 30), (120, -20, 27), (170, 60, 20), (-75, -135, 40), (-130, -140, 42), (-60, -175, 37), (-200, 130, 57), (-215, 60, 52), (-190, 190, 44), (-140, 60, 40),
     (-270, 260, 38), (-420, 60, 46), (-420, 240, 40), (-360, 30, 44), (290, 100, 15), (300, 250, 2), (260, 260, 3), (400, 330, 0), (420, 120, 4), (330, 0, 10), (450, -120, 5), (230, -90, 16), (260, -210, 11), (460, -420, 8), (300, -430, 14), (120, -330, 24), (60, -200, 27), (-20, -400, 32), (-230, -420, 34), (-300, -260, 38), (-440, -420, 44), (-420, -120, 42), (-260, -80, 46),
     (20, 200, 14), (30, 390, 7), (-200, 350, 22), (-330, 430, 26), (220, 430, 0), (430, 440, -3), (-460, 460, 30), (460, -20, 4), (260, 150, 9.5), (180, 220, 9.5), (235, 172, 13.2), (250, 215, 7.5), (170, 150, 14)]
p = np.array(P, float); d = np.hypot(p[:, None, 0] - p[None, :, 0], p[:, None, 1] - p[None, :, 1]); phi = lambda r: np.sqrt(r * r + 55 ** 2) * -1.
M = np.block([[phi(d), np.ones((len(p), 1))], [np.ones((1, len(p))), np.zeros((1, 1))]]); w = np.linalg.solve(M, np.r_[p[:, 2], 0]); step = 8; xs, zs = X[::step, ::step], Z[::step, ::step]
H = sum(w[i] * phi(np.hypot(xs - p[i, 0], zs - p[i, 1])) for i in range(len(p))) + w[-1]; H = mc(H, [np.arange(N)[:, None] / step * np.ones((1, N)), np.arange(N)[None] / step * np.ones((N, 1))], order=3)
near = np.zeros((N, N)); pad = dict(town=(66, 46, 60), fold=(30, 26, 45), camp=(12, 12, 25), hills=(20, 18, 22), desert=(22, 22, 60), magicamp=(18, 18, 30), egypt=(16, 16, 30))
for k, (rx, rz, f) in pad.items():
    r = np.hypot((X - A[k]["x"]) / rx, (Z - A[k]["z"]) / rz); near = np.maximum(near, 1 - ss(1, 1 + f / min(rx, rz), r))
desert = ss(150, 330, X - Z * .45 + 40 * noise(180, 3)); wild = 1 - near
H += wild * (3.2 * noise(120, 1) + 1.5 * noise(48, 2) * (1 - .4 * desert) + .55 * noise(19, 4))
wad = np.abs(noise(190, 8) + .35 * noise(60, 9)); H -= wild * (3.2 + 1.2 * noise(90, 10)).clip(.6, 6) * np.exp(-(wad / .3) ** 2) * (.4 + .6 * desert)          # dry stream beds
H = G(H, 1.2)

# 2 roads: a smoothed profile cut into the slope
LANE = 1.0          # metres beyond a lane's edge that stay under it (a grid cell and a bit)
path = np.zeros((N, N)); wheel = np.zeros((N, N)); lanes = []
def line(pts, w, ys=None, soft=5., keep=None):
    global H
    q = np.array(pts, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]; t = np.arange(0, L[-1], .5); x, z = np.interp(t, L, q[:, 0]), np.interp(t, L, q[:, 1])
    if ys is None:
        for _ in range(2): x[1:-1], z[1:-1] = G(x, 14, mode="nearest")[1:-1], G(z, 14, mode="nearest")[1:-1]
        wob = np.sin(t / 9) * .5 + np.sin(t / 23 + 1) * .9; e = np.minimum(1, np.minimum(t, L[-1] - t) / 20); nx, nz = np.gradient(z), -np.gradient(x); nn = np.hypot(nx, nz) + 1e-6; x, z = x + nx / nn * wob * e, z + nz / nn * wob * e
        y = G(at(H, x, z), 9, mode="nearest")
    else: y = np.interp(t, L, ys)
    ii = np.full((N, N), 0, np.int32); m = np.ones((N, N), bool); c, r = np.round((x + 480) / C).astype(int), np.round((z + 480) / C).astype(int); ok = (c >= 0) & (c < N) & (r >= 0) & (r < N); m[r[ok], c[ok]] = False; ii[r[ok], c[ok]] = np.flatnonzero(ok)
    dd, (a, b) = edt(m, return_indices=True); idx = ii[a, b]; box = dd * C < w / 2 + soft + 8
    lo = np.full((N, N), 99.); X_, Z_ = X[box], Z[box]; best = np.full(X_.shape, 99.); yy = np.zeros(X_.shape)
    for k in range(-4, 5): j = np.clip(idx[box] + k, 0, len(t) - 1); dk = np.hypot(X_ - x[j], Z_ - z[j]); s = dk < best; best[s] = dk[s]; yy[s] = y[j][s]
    lo[box] = best; k = 1 - ss(w / 2, w / 2 + soft, lo); Y = H.copy(); Y[box] = yy; H = mix(H, Y, k); return lo
for r in J["roads"]:
    lo = line(r["pts"], r["w"]); e = .35 * noise(3.5, 21) + .3 * noise(9, 22); path[:] = np.maximum(path, 1 - ss(r["w"] * .32, r["w"] * .62, lo + e * .7)); H -= .05 * (1 - ss(0, r["w"] * .5, lo))

# 3 terraces round the town and Elisabeth's hill: level strips held by drystone walls
def terr(cx, cz, rin, rout, st, seed, squash=1., some=.0):
    """steps cut along smooth contours, so walls run long; only on some slopes, and broken down in places"""
    global H
    r = np.hypot(X - cx, (Z - cz) * squash) + 14 * noise(70, seed); Hs = G(H, 13); g = np.hypot(*np.gradient(Hs, C)); m = ss(rin, rin + 12, r) * (1 - ss(rout - 22, rout, r)) * (1 - ss(.02, .3, path)) * ss(some - .35, some + .15, noise(95, seed + 5)) * ss(.055, .10, g) * (1 - ss(.36, .5, g))
    q = Hs / st + .22 * noise(75, seed + 1) + .05 * noise(22, seed + 2); f = q - np.floor(q); keep = ss(-1.0, -.25, noise(17, seed + 3) + .45 * noise(6, seed + 4)); w = mix(.55, (1.0 * g / st).clip(.03, .3), keep)                 # keep 1: a sound wall; 0: slumped to a bank
    stair = .12 * f + .88 * ss(1 - w, 1, f) - f; big = .75 + .35 * noise(50, seed + 6).clip(-1, 1); H = H + m * st * (stair + .38) * big; return m, q + w / 2, keep, st
walls = []
def contours(m, q, keep, st):
    """follow each terrace lip and lay wall pieces along it, rising and sagging with the ground"""
    if m.max() < .3: return
    for l in range(int(q[m > .3].min()) - 1, int(q[m > .3].max()) + 1):
        b = (q > l + 1).astype(np.uint8); cs, _ = cv2.findContours(b, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        for c in cs:
            c = c[:, 0].astype(float)
            if len(c) < 30: continue
            c = np.stack([G(c[:, 0], 2.0, mode="wrap"), G(c[:, 1], 2.0, mode="wrap")], 1); L = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T)) * C]; t = np.arange(0, L[-1], 1.9); x, z = np.interp(t, L, c[:, 0]) * C - 480, np.interp(t, L, c[:, 1]) * C - 480
            if len(t) < 4: continue
            nx, nz = -np.gradient(z), np.gradient(x); k = np.hypot(nx, nz) + 1e-6; nx, nz = nx / k, nz / k; o = np.linspace(-1.2, 1.2, 9)[:, None]; pr = at(H, x + nx * o, z + nz * o); side = np.sign(pr[0].mean() - pr[-1].mean()) or 1; top, foot = pr.max(0), pr.min(0)
            r_, c_ = np.clip(((z + 480) / C).astype(int), 0, N - 1), np.clip(((x + 480) / C).astype(int), 0, N - 1); K = keep[r_, c_]; ok = (m[r_, c_] > .5) & (path[r_, c_] < .03) & (np.abs(x) < 474) & (np.abs(z) < 474) & (top - foot > .42)
            wob = G(R.standard_normal(len(t)), 2.5, mode="wrap") * 2.2; top = G(top, 1.2, mode="nearest") + .05 + .10 * wob - (1 - K) * .85 * (top - foot); ox, oz = nx * side * .04, nz * side * .04
            for i in range(len(t) - 1):
                if not (ok[i] and ok[i + 1]) or min(K[i], K[i + 1]) < .22 or R.random() < .03: continue
                e = [(x[i] + ox[i], z[i] + oz[i], top[i]), (x[i + 1] + ox[i + 1], z[i + 1] + oz[i + 1], top[i + 1])]; e = e if side > 0 else e[::-1]; walls.append((*e[0], *e[1], min(foot[i], foot[i + 1]), 1))
TT = [terr(0, 0, 74, 150, 1.55, 31, 1.25, -.25), terr(A["hills"]["x"], A["hills"]["z"], 27, 95, 1.5, 41, 1., -.4), terr(-30, -10, 200, 262, 1.7, 51, 1., .35)]
for t_ in TT: contours(*t_)
terrace = np.maximum.reduce([t[0] for t in TT])

# 4 limestone: ledges on steep and convex ground, away from the paths
g = np.hypot(*np.gradient(G(H, 2), C)); n = noise(26, 61) + .6 * noise(9, 62); rock = ss(.62, 1.15, n + .35 * noise(4, 65) + 2.6 * (g - .20)) * (1 - ss(.05, .3, path)) * (1 - terrace * .75) * (1 - .8 * near) 
st = .55 + .25 * noise(70, 63); q = (H + .35 * noise(12, 64)) / np.clip(st, .3, 1); f = q - np.floor(q); H = mix(H, (np.floor(q) + ss(.62, .95, f)) * np.clip(st, .3, 1) - .35 * noise(12, 64), rock * .92 * wild)
fx, fz = A["fold"]["x"], A["fold"]["z"]

# 5 level places
def level(x, z, w, d, yaw, y, soft=2.2):
    global H
    c, s = np.cos(yaw), np.sin(yaw); u, v = (X - x) * c - (Z - z) * s, (X - x) * s + (Z - z) * c; r = np.hypot(np.maximum(np.abs(u) - w / 2, 0), np.maximum(np.abs(v) - d / 2, 0)); H = mix(H, y, 1 - ss(.4, soft + .4, r)); return r
for k, r0, r1 in (("camp", 5, 14), ("desert", 6, 30), ("magicamp", 8, 20), ("egypt", 5, 20), ("hills", 13, 20)):
    r = np.hypot(X - A[k]["x"], Z - A[k]["z"]); H = mix(H, A[k]["y"], 1 - ss(r0, r1, r))
r = np.hypot(X - fx, Z - fz); H = mix(H, 12 + (-(X - fx) * .035 - (Z - fz) * .05) + .05 * noise(4, 71), 1 - ss(5, 24, r)); H = mix(H, 12., 1 - ss(1.6, 4, r))
penc = (fx + 12.7, fz - 12.7); pen = level(*penc, 13, 10, -.45, 12.9, 6)
# the hill the cave is cut into, west of the fire (behind you when you look out to the south-east)
cave = (fx - 16.5, fz + 6.5); ca = -.375          # opening faces the fire
u = (X - cave[0]) * np.cos(ca) + (Z - cave[1]) * np.sin(ca); v = -(X - cave[0]) * np.sin(ca) + (Z - cave[1]) * np.cos(ca); hump = 3.1 * (1 - ss(-7.4, -5.6, u + .4 * noise(5, 72))) * ss(-30, -12, u) * (1 - ss(5, 14, np.abs(v) + 1.5 * noise(8, 73)))
base = float(at(G(H, 4), cave[0], cave[1])[0]); H = mix(H, base, (1 - ss(1, 7, u)) * ss(-9, -6, u) * (1 - ss(5, 12, np.abs(v)))); H += hump; rock = np.maximum(rock, ss(1.0, 2.6, hump) * .8)
tp = ROOT / "content/world/town-plots.json"; plots = []
if tp.exists():
    T = json.loads(tp.read_text()); plots = T if isinstance(T, list) else T.get("plots", []); L = [] if isinstance(T, list) else T.get("lanes", [])
    for l in L:
        pts = l["pts"] if isinstance(l, dict) else l; w_ = l.get("w", 2.4) if isinstance(l, dict) else 2.4; ys = [q[1] for q in pts]; lo = line([(q[0], q[2]) for q in pts], w_, ys, 2.5); path[:] = np.maximum(path, 1 - ss(w_ * .45, w_ * .7, lo))
    for q in plots: r = level(q["x"], q["z"], q["w"] + .6, q["d"] + .6, q.get("yaw", 0), q["y"], 1.3); path[:] = np.maximum(path, (1 - ss(.3, 2.2, r)) * .8)
yard = 1 - ss(.75, 1.25, np.hypot(X / 60, Z / 42) + .1 * noise(14, 81)); path = np.maximum(path, yard * (.42 + .16 * noise(11, 84) + .12 * noise(4, 85)).clip(.05, .7))
for k, r0 in (("fold", 3.4), ("camp", 2.8), ("magicamp", 4), ("hills", 9)): path = np.maximum(path, .75 * (1 - ss(r0 * .5, r0, np.hypot(X - A[k]["x"], Z - A[k]["z"]) + noise(3, 82) * .9 + noise(1.6, 83) * .4)))
path = np.maximum(path, .85 * (1 - ss(0, 1.5, pen)))
H += (.25 + .75 * wild) * (1 - path) * (1 - .7 * terrace) * (.11 * noise(5.5, 95) + .05 * np.abs(noise(3.4, 96))) + wild * (1 - path) * (.05 * noise(2.6, 91) + .02 * noise(1.6, 92)); rock *= 1 - path

# the lanes have the last word: no earth above the paving, whatever the houses beside them did
if tp.exists():
    for l in L:
        q, w_ = [list(v) for v in l["pts"]], l.get("w", 2.4)
        for end in (0, -1):          # where a lane leaves the town the ground climbs or falls away gently from its last stone
            a, b = q[end], q[1 if end == 0 else -2]; n = np.hypot(a[0] - b[0], a[2] - b[2]); ux, uz = (a[0] - b[0]) / n, (a[2] - b[2]) / n
            if np.hypot(a[0], a[2] * 1.3) > 27: e = [[a[0] + ux * d_, a[1] + max(0, d_ - 1.5) * .2, a[2] + uz * d_] for d_ in (1.5, 16)]; q = e[::-1] + q if end == 0 else q + e
        for a, b in zip(q[:-1], q[1:]):
            dx, dz = b[0] - a[0], b[2] - a[2]; t = (((X - a[0]) * dx + (Z - a[2]) * dz) / (dx * dx + dz * dz)).clip(0, 1); r = np.hypot(X - a[0] - t * dx, Z - a[2] - t * dz) - w_ / 2 - LANE
            H = np.where(r < 4, np.minimum(H, a[1] + (b[1] - a[1]) * t - .06 + np.maximum(r, 0) * 1.1), H)
    r = np.hypot(np.maximum(np.abs(X) - 7.3, 0), np.maximum(np.abs(Z - .25) - 5.95, 0)) - LANE; H = np.where(r < 1.6, np.minimum(H, 41.75 - .05 + np.maximum(r, 0) * 1.5), H)

# 6 write
lo_, hi = float(H.min()) - .5, float(H.max()) + .5; K = (hi - lo_) / 65535; I = np.round((H - lo_) / K).astype(np.uint16); H = I * K + lo_; D = I.copy(); D[:, 1:] = I[:, 1:] - I[:, :-1]; D[1:, 0] = I[1:, 0] - I[:-1, 0]; b = D.tobytes(); by = np.frombuffer(b, np.uint8).reshape(-1, 2); z = gzip.compress(by[:, 0].tobytes() + by[:, 1].tobytes(), 9); (OUT / "height.bin.gz").write_bytes(z)
grass = np.clip(.62 + .33 * noise(22, 93) + .22 * noise(7, 94), 0, 1) * (1 - .93 * desert) * (1 - path) * (1 - .8 * rock); im = np.stack([rock, grass, path], -1); im = np.clip(im * 255 + .5, 0, 255).astype(np.uint8)
from PIL import Image; Image.fromarray(im).save(OUT / "splat.webp", quality=90, method=6)
hh = lambda x, z: float(at(H, x, z)[0]); trees = []
def tree(k, x, z, s, y=None): trees.append([k, round(x, 2), round(z, 2), round(s, 2), round(R.random() * 6.283, 2)])
tx = lambda a, x, z: float(at(a, x, z)[0]); free = lambda x, z, d: all((x - t[1]) ** 2 + (z - t[2]) ** 2 > d * d for t in trees)
pm = np.zeros((N, N), np.float32)
for q in plots: pm = np.maximum(pm, (np.hypot(X - q["x"], Z - q["z"]) < max(q["w"], q["d"]) * .8 + 2).astype(np.float32))
for _ in range(9000):
    x, z = R.uniform(-470, 470, 2)
    if tx(terrace, x, z) > .35 and tx(path, x, z) < .05 and tx(pm, x, z) < .1 and tx(g, x, z) < .5 and free(x, z, 6.5) and R.random() < .55: tree(0, x, z, R.uniform(.75, 1.25))
nT = len(trees); k = 0
while k < 46:
    x, z = R.uniform(-470, 300), R.uniform(-470, 470)
    if tx(desert, x, z) < .3 and tx(path, x, z) < .02 and tx(near, x, z) < .3 and tx(terrace, x, z) < .1 and free(x, z, 14): tree(0 if R.random() < .6 else 1, x, z, R.uniform(.6, 1.05)); k += 1
for a, x, z, s in ((1, -146.4, -239.4, 1.15), (0, -325.5, 158.5, 1.2), (2, -349, 139, 1.0), (2, -351.5, 143, .85), (2, 66, 38, 1.05), (2, -66, -12, .95), (1, 194, 179, .95), (0, 239, 158, 1.0), (1, 128, 281, .9)): tree(a, x, z, s)
out = list(walls)
cs_, sn_ = np.cos(-.45), np.sin(-.45); loc = lambda u, v: (penc[0] + u * cs_ + v * sn_, penc[1] - u * sn_ + v * cs_); pw, pd = 6., 4.5; gate = (-1.5, pd); LAMB = (228.04, 177.53)          # the wall has fallen where the lamb got out
wh = lambda p: hh(*p) + .58 + .52 * float(ss(1.4, 5.5, min(np.hypot(p[0] - loc(*gate)[0], p[1] - loc(*gate)[1]), np.hypot(p[0] - LAMB[0], p[1] - LAMB[1]) - .6)))          # worn low beside the gate, so you see in as you come
for (u0, v0), (u1, v1) in (((-pw, -pd), (pw, -pd)), ((pw, -pd), (pw, pd)), ((pw, pd), (gate[0] + .75, pd)), ((gate[0] - .75, pd), (-pw, pd)), ((-pw, pd), (-pw, -pd))):
    n_ = max(1, round(np.hypot(u1 - u0, v1 - v0) / 1.95))
    for i in range(n_): p0, p1 = loc(u0 + (u1 - u0) * i / n_, v0 + (v1 - v0) * i / n_), loc(u0 + (u1 - u0) * (i + 1) / n_, v0 + (v1 - v0) * (i + 1) / n_); np.hypot((p0[0] + p1[0]) / 2 - LAMB[0], (p0[1] + p1[1]) / 2 - LAMB[1]) > 2.4 and out.append((*p0, wh(p0), *p1, wh(p1), min(hh(*p0), hh(*p1)), 2))
# nothing stands between the fire and Bethlehem
see = lambda x, z: (lambda a, b: 0 < a < 170 and abs(b) < .06 * a + 3)(-((x - 215) * 215 + (z - 185) * 185) / 283.6, ((x - 215) * 185 - (z - 185) * 215) / 283.6); trees = [t for t in trees if not see(t[1], t[2])]
json.dump(dict(n=N, cell=C, lo=lo_, k=K, trees=[[float(v) for v in t] for t in trees], walls=[[round(float(v), 2) for v in w] for w in out], gate=[*loc(*gate), -.45], lamps=[[round(float(q['x'] + np.sin(q['yaw']) * q['d'] * .5), 2), round(float(q['y'] + R.uniform(1.3, 4.6)), 2), round(float(q['z'] + np.cos(q['yaw']) * q['d'] * .5), 2), round(R.uniform(.35, 1), 2)] for q in plots if q['id'] != 'hills'], pen=dict(x=penc[0], z=penc[1], w=12, d=9, yaw=-.45), cave=dict(x=cave[0], z=cave[1], yaw=ca, y=base)), open(OUT / "land.json", "w"), separators=(",", ":"))
print("height", round(lo_, 1), round(hi, 1), (OUT / "height.bin.gz").stat().st_size // 1024, "KB; walls", len(out), "trees", nT, len(trees), "plots", len(plots)); [print(k, round(hh(a["x"], a["z"]), 2), "want", a["y"]) for k, a in A.items()]
def prof(a, b, n=20): t = np.linspace(0, 1, n); return at(H, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t).round(1).tolist()
def sees(a, b, ea=1.5, eb=3): t = np.linspace(.01, .97, 400); return bool((at(H, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) < (hh(*a) + ea) * (1 - t) + (hh(*b) + eb) * t).all())
P2 = lambda k: (A[k]["x"], A[k]["z"]); print(prof(P2("fold"), (45, 25))); print("fold sees town", sees(P2("fold"), (45, 25)), "| camp sees town", sees(P2("camp"), (0, 0), 1.5, 6), "| hills sees town", sees(P2("hills"), (-40, 0), 1.5, 6), "| town edge sees fire", sees((54, 28), P2("fold"), 1.5, .5))
# a shaded map to look at
gy, gx = np.gradient(H, C); sh = np.clip((.55 - gx * .6 - gy * .5) / np.sqrt(1 + gx ** 2 + gy ** 2), 0, 1)[..., None]; base_ = np.array([170, 150, 115.])[None, None]; col = base_ * (1 - rock[..., None]) + 215 * rock[..., None]; col = mix(col, np.array([225, 205, 160.]), path[..., None]); col = (col * (.35 + sh)).clip(0, 255).astype(np.uint8).copy()
px = lambda x, z: (int((x + 480) / C), int((z + 480) / C)); [cv2.line(col, px(w[0], w[1]), px(w[3], w[4]), (90, 40, 30), 1) for w in walls]; [cv2.circle(col, px(t[1], t[2]), 3, ((70, 100, 50), (120, 90, 30), (20, 60, 30))[t[0]], -1) for t in trees]
for i in range(int(lo_) // 4 * 4, int(hi), 4): cs, _ = cv2.findContours((H > i).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(col, cs, -1, (120, 100, 90), 1)
[cv2.putText(col, k, px(a["x"], a["z"]), 0, .7, (200, 0, 0), 2) for k, a in A.items()]; (ROOT / "tools/world/land/shots").mkdir(exist_ok=True); cv2.imwrite(str(ROOT / "tools/world/land/shots/map.jpg"), col[..., ::-1])
import runpy; runpy.run_path(str(pathlib.Path(__file__).with_name("lamps.py")))   # the lamps again, on the real houses
