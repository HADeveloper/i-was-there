"""Capernaum, for the story `roof` (Mark 2) -> public/world/town/capernaum.bin.gz + capernaum.json, a pack of its own that is fetched only when somebody goes there.
.venv/bin/python tools/world/town/capernaum.py [--fast]
It stands in the dip at the map's west edge behind a ridge. The land there cannot be lowered, only built upon: `ground` below is the village's own earth, laid over it."""
import math, sys, json
import numpy as np, kit
WATER = 38.0; HILL = kit.land; ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def wall_x(z): return np.where(np.asarray(z) > -300.2, -452.2, -449.4)      # the terrace wall under the lane
HERO = (-437.65, 43.6, -331.8); FLAT = [(-428.0, -326.5, 7.2, 6.6, 45.4), (-427.5, -311.5, 7.6, 6.6, 47.4), (-446.4, -342.0, 7, 6.6, 43.0), (-436.4, -343.4, 7.4, 6.6, 44.7)]
def ground(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float); b = HILL(x, z); w = wall_x(z)
    low = np.interp(x, [-480, -471, -465.2, -461.5, -459.6, -452], [35.8, 36.9, 37.95, 39.2, 40.15, 40.4]); up = 43.4 + np.maximum(x + 433.6, 0) * .33
    d = np.where(x < w + .1, low, up); n = kit.fbm(np.stack([x, x * 0, z], -1) * .22, 3) * .10; d = d + n * (1 - ss(x, -452, -449) * .6)
    st = ss(z, -321.0, -320.6) * (1 - ss(z, -316.4, -316.0)); d = np.where((x < -445.2) & (x > -450.1), d * (1 - st) + (np.interp(x, [-450.0, -445.4], [40.4, 43.4]) - .20 * ss(x, -450.0, -449.5) * (1 - ss(x, -445.9, -445.4))) * st, d)      # the stepped way down to the water
    for a, c, ww, dd, y in FLAT: r = np.hypot(np.maximum(abs(x - a) - ww / 2, 0), np.maximum(abs(z - c) - dd / 2, 0)); k = 1 - ss(r, .5, 3.2); d = d * (1 - k) + y * k
    m = ss(x, -482, -478) * (1 - ss(x, -426, -419) * (1 - .0)) * ss(z, -357, -347) * (1 - ss(z, -283, -273)); return np.maximum(b - .25, (b - .25) * (1 - m) + d * m)
kit.land = ground; kit.TILE["rubble"] = kit.TILE["basalt"]; kit.TILE["limestone"] = kit.TILE["basalt"]; kit._H["rubble"] = np.load(kit.WORK / "h_basalt.npy").astype(np.float32) if (kit.WORK / "h_basalt.npy").exists() else None
import build
from build import *
R = np.random.default_rng(208); H = 2.8; HX, HZ = .75, -.25

# ---------------------------------------------------------------- the roof that opens
def outline(n=132):
    t = np.linspace(0, 2 * pi, n, endpoint=False); c, s = np.cos(t), np.sin(t); r = (np.abs(c / .57) ** 2.7 + np.abs(s / 1.03) ** 2.7) ** (-1 / 2.7); q = np.stack([c * 1.7, s * 1.7, 0 * t], -1); r = r * (1 + .10 * fbm(q * 1.6 + 4, 3) + .05 * noise3(q * 6)); r = np.minimum(r, .585 / np.maximum(abs(c), 1e-6)); return HX + r * c, HZ + r * s
RECT = (HX - 1.5, HX + 1.5, HZ - 1.75, HZ + 1.75)
CR = np.array([(-1.30, 1.52), (-.98, 1.21), (-.74, 1.13), (-.42, .74), (-.30, .52), (-.06, .30), (.02, -.04), (.21, -.30), (.17, -.58), (.36, -.86), (.62, -1.10), (.70, -1.38), (1.02, -1.60)]) + [HX, HZ]
def crack(x, z):
    """distance to the long crack, and how far along it you are (0..1)"""
    best = np.full(np.shape(x), 9.); al = np.zeros(np.shape(x)); j = .035 * noise3(np.stack([x * 7, x * 0, z * 7], -1)) + .014 * noise3(np.stack([x * 23, x * 0, z * 23], -1))
    for i, (a, b) in enumerate(zip(CR, CR[1:])): d = b - a; t = np.clip(((x - a[0]) * d[0] + (z - a[1]) * d[1]) / (d @ d), 0, 1); q = np.hypot(x - a[0] - d[0] * t, z - a[1] - d[1] * t); al = np.where(q < best, (i + t) / (len(CR) - 1), al); best = np.minimum(best, q)
    return np.abs(best + j), al
def top(x, z):
    w = toworld(np.stack([x, x * 0, z], -1)); T = TILE["mudroof"]; y = H + .05 * fbm(w * .8, 2) + .02 * (height("mudroof", x / T, -z / T) - .5); d, al = crack(x, z); wide = .034 * np.sin(np.clip(al, .02, .98) * pi) ** .6 + .004; k = np.exp(-(d / wide) ** 2); return y - .075 * k + .012 * np.exp(-((d - wide * 2.1) / .03) ** 2), k
def ring_to(P0, P1, ys, mat, down=False, ns=9, tint=1., **kw):
    S = np.linspace(0, 1, ns) ** 1.3; x = P0[0][None] * (1 - S[:, None]) + P1[0][None] * S[:, None]; z = P0[1][None] * (1 - S[:, None]) + P1[1][None] * S[:, None]; x, z = (np.concatenate([a, a[:, :1]], 1) for a in (x, z)); y, k = ys(x, z); T = TILE[mat]; tn = np.asarray(tint) * (1 - .72 * k)
    grid(mat, np.stack([x, y, z], -1), np.stack([x / T, -z / T], -1), flip=down, tint=tn.ravel()); return x, z
def to_rect(ox, oz):
    a = np.arctan2(oz - HZ, ox - HX); c, s = np.cos(a), np.sin(a); k = np.minimum(1.5 / np.maximum(abs(c), 1e-6), 1.75 / np.maximum(abs(s), 1e-6)); i = [int(np.argmin(np.hypot(HX + c * k - x, HZ + s * k - z))) for x in RECT[:2] for z in RECT[2:]]; X, Z = HX + c * k, HZ + s * k
    for q, (x, z) in zip(i, [(x, z) for x in RECT[:2] for z in RECT[2:]]): X[q], Z[q] = x, z
    return X, Z
def frame_slabs(mat, x0, x1, z0, z1, y, down=False, **k):
    a, b, c, d = RECT[0] + .06, RECT[1] - .06, RECT[2] + .06, RECT[3] - .06      # they lap over a little: no light through the joint
    for q in ((x0, a, z0, z1), (b, x1, z0, z1), (a, b, z0, c), (a, b, d, z1)): slab(mat, *q, y, down=down, **k)
def order(v): BAG[(kit.Frame.stack[-1][0], BAGMAT[0])][-1][5][:, 3] = np.clip(v, .04, 1).ravel()
BAGMAT = ["mudroof"]
def roof(x0, x1, z0, z1):
    ox, oz = outline(); rx, rz = to_rect(ox, oz); frame_slabs("mudroof", x0, x1, z0, z1, H, cell=.3, amp=.05, depth=.02); ring_to((ox, oz), (rx, rz), top, "mudroof", ns=26)
    # the broken edge: packed mud in its layers, straw sticking out
    V = np.linspace(0, 1, 7); n = len(ox); x = np.concatenate([ox, ox[:1]]); z = np.concatenate([oz, oz[:1]]); y0 = top(x, z)[0]; dx, dz = x - HX, z - HZ; L = np.hypot(dx, dz); q = np.stack([x * 6, x * 0, z * 6], -1); P = []
    for v in V: o = (.05 * noise3(q + v * 5) - .03 * math.sin(v * pi)) * (v > 0); P.append(np.stack([x - dx / L * o, y0 - v * .25, z - dz / L * o], -1))
    P = np.stack(P); al = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))]); grid("mudroof", P, np.stack(np.broadcast_arrays(al[None] / 2.6, V[:, None] * .1), -1), flip=True, tint=np.repeat(.62 + .2 * np.sin(V * 19), n + 1))
    a = R.integers(0, n, 260); e = R.uniform(-.23, -.01, 260); strands("straw", 260, lambda m: (ox[a] - (ox[a] - HX) * .02, oz[a] - (oz[a] - HZ) * .02), H, R, (.06, .20), .003, .3, (.8, .7, .5), fn=lambda X, Z: e)
    for k in range(46): i = R.integers(0, n); s = R.uniform(1.04, 1.32); rr = R.uniform(.015, .055); X, Z = HX + (ox[i] - HX) * s, HZ + (oz[i] - HZ) * s; CLODS.append((X, Z, rr))
CLODS = []
def ceiling_(x0, x1, z0, z1):
    ox, oz = outline(); rx, rz = to_rect(ox, oz); y = H - .27; under = lambda X, Z: (y + .03 * fbm(np.stack([X, X * 0, Z], -1) * 2, 2), X * 0); frame_slabs("mudroof", x0 - .2, x1 + .2, z0 - .2, z1 + .2, y, down=True, cell=.25, amp=.03, tint=.5); ring_to((ox, oz), (rx, rz), under, "mudroof", down=True, ns=9, tint=.5)
    for x in np.arange(HX - .64 - 1.27 * 3, x1 + .1, 1.27): 
        if x > x0 + .1: r = .105 + .015 * math.sin(x * 9); beam((x, y - .135, z0 - .2), (x + .03, y - .135, z1 + .2), r, 12, tint=.62)
    m = int((z1 - z0) / .088)      # poles and split sticks across the beams
    for k in range(m):
        z = z0 + (k + .5) * (z1 - z0) / m; t = R.uniform(-.02, .02); r = R.uniform(.013, .024); col = R.uniform(.45, .8); inn = np.abs(oz - z) < .045
        if inn.sum() >= 2 and abs(z - HZ) < .97: lo, hi = ox[inn].min(), ox[inn].max(); segs = [(x0, lo + R.uniform(-.02, .13)), (hi - R.uniform(-.02, .13), x1)]      # broken off short, ends hanging into the hole
        else: segs = [(x0, x1)]
        for a, b in segs: tube("planks", [(a, y - .012, z + t), ((a + b) / 2, y - .014, z), (b, y - .012, z - t)], r, 6, amp=.05, tint=col, captint=1.25)
def plugs():
    ox, oz = outline(); n = len(ox); c = (np.full(n, HX), np.full(n, HZ))
    with Frame("x_mud", *HERO): 
        S = np.linspace(0, 1, 30); X = np.concatenate([c[0][None] * (1 - S[:, None]) + ox[None] * S[:, None]] ); Z = c[1][None] * (1 - S[:, None]) + oz[None] * S[:, None]; X, Z = (np.concatenate([a, a[:, :1]], 1) for a in (X, Z)); Y, k = top(X, Z); T = TILE["mudroof"]; d, _ = crack(X, Z)
        o = .10 + .55 * np.clip(d / .5, 0, 1) + .30 * np.broadcast_to(S[:, None], X.shape) ** 3 + .10 * fbm(np.stack([X * 5, X * 0, Z * 5], -1), 3)
        for yy, fl, tn in ((Y, False, 1 - .72 * k), (Y * 0 + H - .22, True, .5 + 0 * k)): grid("mudroof", np.stack([X, yy, Z], -1), np.stack([X / T, -Z / T], -1), flip=fl, tint=tn.ravel()); order(o)
    BAGMAT[0] = "planks"
    with Frame("x_sticks", *HERO):
        for k in range(34):
            z = HZ - 1.0 + (k + .5) * 2.0 / 34; r = R.uniform(.010, .022); a = R.uniform(-.09, .09); tube("planks", [(HX - .66, H - .275, z - a), (HX + R.uniform(-.1, .1), H - .262 + R.uniform(-.02, .02), z + R.uniform(-.02, .02)), (HX + .66, H - .275, z + a)], r, 6, amp=.10, tint=R.uniform(.6, 1.1)); v = R.uniform(.08, .95); [BAG[("x_sticks", "planks")][-q][5].__setitem__((slice(None), 3), v) for q in (1, 2, 3)]
    BAGMAT[0] = "straw"
    with Frame("x_sticks", *HERO):
        for k in range(9): v = .08 + .1 * k; strands("straw", 85, (HX - .56, HX + .56, HZ - .98, HZ + .98), H - .243, R, (.35, .9), .0065, .06, (.80, .70, .46)); order(np.full(85 * 5, v))
    with Frame("x_clods", *HERO):      # crumbs, once somebody has begun to dig
        for X, Z, r in CLODS: rbox("mudroof", (X, H + r * .5, Z), (r * 2, r * 1.3, r * 1.7), yaw=X * 9, r=.3, n=3, amp=.012, tint=.85)
    BAGMAT[0] = "mudroof"
    with Frame("x_new", *HERO):      # the mended patch, trowelled a little proud of the old roof
        S = np.concatenate([np.linspace(0, .9, 12), [.97, 1.03, 1.08]]); X = HX + (ox - HX)[None] * S[:, None] * 1.10; Z = HZ + (oz - HZ)[None] * S[:, None] * 1.06; X, Z = (np.concatenate([a, a[:, :1]], 1) for a in (X, Z)); w = toworld(np.stack([X, X * 0, Z], -1)); Y = H + .05 * fbm(w * .8, 2) + np.interp(S, [0, .9, 1.03, 1.08], [.030, .026, .012, -.03])[:, None] + .007 * np.sin((X * .8 + Z) * 11 + 2 * fbm(np.stack([X, X * 0, Z], -1) * 2, 2)); grid("mudroof", np.stack([X, Y, Z], -1), np.stack([X / 2.6, -Z / 2.6], -1), flip=False, tint=1.)

# ---------------------------------------------------------------- the house
def shard(x, y, z):
    a = np.linspace(0, 2 * pi, 29); r = np.interp(a, np.array([0, .5, 1.3, 1.9, 2.9, 3.6, 4.6, 5.5, 6.29]), [.10, .125, .085, .12, .10, .13, .09, .115, .10]); S = np.linspace(0, 1, 7)[:, None]
    for up, dy in ((1, 0), (-1, -.013)): X, Z = S * r * np.cos(a) * 1.15, S * r * np.sin(a); Y = -(X ** 2) * 2.6 - Z ** 2 * .7 + dy; grid("terracotta", np.stack([x + X * .8 - Z * .6, y + Y, z + X * .6 + Z * .8], -1), np.stack([X, Z], -1) * 2, flip=up > 0, tint=.78)
    X, Z = r * np.cos(a) * 1.15, r * np.sin(a); Y = -(X ** 2) * 2.6 - Z ** 2 * .7; P = np.stack([np.stack([x + X * .8 - Z * .6, y + Y + d, z + X * .6 + Z * .8], -1) for d in (0, -.013)]); grid("terracotta", P, np.stack(np.broadcast_arrays(a[None], np.array([0, .02])[:, None]), -1), tint=1.15)
def coil(x, y, z, r=.2, turns=5):
    t = np.linspace(0, 2 * pi * turns, turns * 20); q = r * (.55 + .45 * np.abs(((t / (2 * pi)) % 2) - 1)); tube("weave", np.stack([x + np.cos(t) * q, y + .018 + t / (2 * pi) * .021, z + np.sin(t) * q], 1), .013, 6, tint=(.85, .72, .5))
def hero():
    X0, X1, Z0, Z1 = -4.25, 4.25, -3.4, 3.4; x0, x1, z0, z1 = X0 + .5, X1 - .5, Z0 + .5, Z1 - .5; DX, DW, DH = -1.6, .98, 1.78; WX = -3.15
    with Frame("h_cap", *HERO):
        kit.WEAR.update(plaster=-1., y0=0.); G = (0, .2 - X0, 1.35 - X0); outer(X0, X1, Z0, Z1, H, .27, [(0, DX - X0, DW, DH, 0)], [], [G], beams=(0, 1), mat="basalt", cell=.13, roof=False, extra=[(0, WX - .17 - X0, WX + .17 - X0, 1.86, 2.2)]); roof(X0 + .26, X1 - .26, Z0 + .26, Z1 - .26)
        frame_stones(DX, Z1, DW, DH, wood=True, seed=2); rbox("basalt", (DX, -.07, Z1 + .05), (DW + .4, .2, 1.0), r=.12, amp=.015, tint=1.35); rbox("planks", (WX, 2.25, Z1 - .13), (.66, .1, .34), r=.16, amp=.01, grain=0, tint=.6)
        n = 12; stairs("basalt", 1.35 + n * .29, Z1 + .5, pi / 2, n, H / n, .29, .95, base=-.7); [rbox("basalt", (1.35 + (n - k - .5) * .29 - .012, H / n * (k + 1) - .045, Z1 + .51), (.36, .10, 1.04), r=.16, n=5, amp=.012, tint=2.1 + .25 * math.sin(k * 2.7)) for k in range(n)]; rbox("basalt", (.78, H / 2 - .8, Z1 + .5), (1.16, H + 1.6, .94), r=.04, n=6, amp=.012, tint=1.); solid(.78, Z1 + .5, 1.16, .94, -1.6, H - .1); floor(.78, Z1 + .32, 1.16, 1.4, H)
        for a, b, n_ in (((X0, Z1), (DX - .7, Z1), (0, 1)), ((DX + .7, Z1), (.2, Z1), (0, 1)), ((X0, Z0), (X0, Z1), (-1, 0)), ((X1, Z1), (X1, Z0), (1, 0))): skirt(a, b, n_)
        for q in ((X0, x0, Z0, Z1), (x1, X1, Z0, Z1), (X0, X1, Z0, z0), (X0, DX - DW / 2, z1, Z1), (DX + DW / 2, X1, z1, Z1)): wallsolid(*q, -1.6, H - .05)
        # what lies about on the roof
        for x, z, h, r in ((-3.5, -2.7, .62, .2), (-3.0, -2.85, .42, .14)): jar(x, H, z, h, r, .95, n=18); solidr(x, z, r, H - .1, H + h)
        mat_(-2.5, H + .01, .9, 1.5, 1.0, .15, .02, (.92, .82, .64)); lathe("floor", (-2.5, H + .03, .9), [(0, 0), (.52, 0), (.4, .03), (.2, .05), (0, .06)], n=24, amp=.14, tint=(1.35, 1.05, .62), sx=.75); basket(-3.45, H, .35, .2, .18); coil(2.95, H + .01, -2.3)
        shard(HX - .62, H + .062, HZ + 1.38)      # a thick piece of a broken pot
        place("cap_door", DX + .15, 0, Z1 + 6.6, 0); place("cap_threshold", DX, 0, Z1 + .7, 0); place("cap_stair", 1.35 + n * .29 + .75, 0, Z1 + .5, pi / 2); place("cap_stair_mid", 1.35 + n * .145, H * .5, Z1 + .5, pi / 2); place("cap_stair_top", .75, H, Z1 + .25, 0)
        place("cap_roof", 2.3, H, 2.0, face(2.3, 2.0, -8, 6.2)); place("cap_hole", HX, H, HZ, 0); place("cap_dig", HX, H, HZ + 1.52, 0); place("cap_rope_e", HX + 1.05, H, HZ + .75, pi / 2); place("cap_rope_w", HX - 1.05, H, HZ + .75, -pi / 2); place("cap_rope_n", HX - .9, H, HZ - 1.1, face(HX - .9, HZ - 1.1, HX, HZ)); place("cap_mend", HX + .9, H, HZ - 1.45, face(HX + .9, HZ - 1.45, HX - 1.4, HZ + 2.1))
    build.ROOFS[-1] = (*build.ROOFS[-1][:4], (G,))
    with Frame("r_cap", *HERO):
        ring("dark", [(x0 - .16, z1 + .16), (x1 + .16, z1 + .16), (x1 + .16, z0 - .16), (x0 - .16, z0 - .16)], -.2, H - .02, [(0, DX - DW / 2 - x0 + .16, DX + DW / 2 - x0 + .16, -.2, DH), (0, WX - .17 - x0 + .16, WX + .17 - x0 + .16, 1.86, 2.2)], cell=.8, depth=0, wob=0, inward=True, topwob=0, thick=0)      # nothing shines through a crack
        room("basalt", x0, x1, z0, z1, 0, H - .36, [(0, DX - DW / 2 - x0, DX + DW / 2 - x0, -.1, DH), (0, WX - .17 - x0, WX + .17 - x0, 1.86, 2.2)], cell=.10, depth=.10, tint=1.05); ceiling_(x0, x1, z0, z1)
        for w, h, x, y in ((DW, DH, DX, 0), (.34, .34, WX, 1.86)):      # the wall's thickness round door and window
            for s in (-1, 1): grid("basalt", np.array([[(x + s * w / 2, y, z1 - .02), (x + s * w / 2, y, Z1 - .30)], [(x + s * w / 2, y + h, z1 - .02), (x + s * w / 2, y + h, Z1 - .30)]]), np.array([[[0, 0], [.1, 0]], [[0, h / 2.5], [.1, h / 2.5]]]), flip=s > 0)
            for yy, f in ((y + h, False), (y, True)): 
                if yy > .1: grid("planks", np.array([[(x - w / 2, yy, z1 - .02), (x + w / 2, yy, z1 - .02)], [(x - w / 2, yy, Z1 - .3), (x + w / 2, yy, Z1 - .3)]]), np.array([[[0, 0], [w, 0]], [[0, .3], [w, .3]]]), flip=f, tint=.6)
        for a, b, w, d in ((x1 - .21, -.1, .42, 4.4), (.2, z0 + .2, 6.0, .4)):      # stone benches along the east and north walls
            nn = int(max(w, d) / .62)
            for k in range(nn): t = (k + .5) / nn - .5; L = max(w, d) / nn; rbox("basalt", (a + (t * w if w > d else 0), .21, b + (t * d if d > w else 0)), (L - .012 if w > d else w, .42, L - .012 if d > w else d), r=.10, n=5, amp=.018, tint=1.1 + .12 * math.sin(k * 4.1))
            solid(a, b, w, d, -.1, .42)
        for x, z, h, r in ((-3.35, -2.0, .85, .27), (-3.4, -1.35, .6, .2), (-3.42, -.9, .42, .14)): jar(x, 0, z, h, r, .85, n=22); solidr(x, z, r, 0, h)
        rbox("basalt", (x0 + .10, 1.18, 1.0), (.36, .09, .44), r=.18, amp=.01, tint=1.3); oil_lamp("cap", x0 + .17, 1.225, 1.0, 0, 9, 7, (-2.2, 1.4, .8, .8)); mat_(-2.6, .02, -.2, 1.5, 1.0, 1.5, .025, (.78, .66, .5)); strands("straw", 220, (x0 + .2, x1 - .5, z0 + .5, z1 - .2), .012, R, (.04, .13), .003, .12, (.8, .7, .5))
        for k in range(60): a, q = R.uniform(0, 2 * pi), R.uniform(.1, 1.2); r = R.uniform(.012, .05); rbox("mudroof", (HX + math.cos(a) * q * .8, r * .5, HZ + math.sin(a) * q), (r * 2, r * 1.2, r * 1.6), yaw=a * 3, r=.3, n=2, amp=0, tint=.8)
        for i, (y, z) in enumerate(((1.75, -1.6), (1.72, -.9))): tube("planks", [(x0 + .02, y, z), (x0 + .22, y + .03, z)], .016, 6, tint=.7)
        cloth((x0 + .14, 1.74, -1.75), (x0 + .14, 1.72, -1.2), .7, (.75, .62, .46), .03, 3); floor(0, 0, x1 - x0, z1 - z0, 0); floor(DX, (z1 + Z1) / 2 + .15, DW + .2, .9, .01)
        place("cap_in", DX, 0, z1 - .5, face(DX, z1 - .5, HX, HZ)); place("cap_floor", HX + .2, 0, HZ - .1, 0); place("cap_jesus", HX + .12, 0, HZ - 1.32, pi); place("cap_bench", x1 - .28, .42, -.6, pi / 2); place("cap_window", WX, 1.86, z1, 0)
    kit.SKYHOLE = dict(room="r_cap", d=[-.20, 1., .13], at=[HERO[0] + HX, HERO[1] + H - .1, HERO[2] + HZ])      # which room daylight falls into, and from where

# ---------------------------------------------------------------- court, lane, neighbours, shore
def boat(ch, x, y, z, yaw, L=7.4, B=2.2, mast=True, roll=0.):
    """a Galilee fishing boat: clinker-free planks over ribs, high at both ends"""
    with Frame(ch, x, y, z, yaw):
        S = np.linspace(-1, 1, 25); K = np.linspace(-1, 1, 15); half = B / 2 * np.clip(1 - np.abs(S) ** 2.6, 0, 1) ** .72; keel = -.38 + .62 * np.abs(S) ** 4.5; rim = .62 + .42 * np.abs(S) ** 2.6
        def hull(t): U = np.sign(K) * np.abs(K) ** .8; P = np.stack(np.broadcast_arrays((half[:, None] - t) * np.sign(U) * np.sin(np.abs(U) * pi / 2) ** .75, keel[:, None] + t + (rim - keel - t)[:, None] * (1 - np.cos(np.abs(U) * pi / 2)) ** .85, (S * (L / 2 - t))[:, None]), -1); P[..., 0] = np.where(half[:, None] < t, 0, P[..., 0]); return P
        for t, f, tn in ((0, False, .55), (.045, True, .8)): P = hull(t); grid("planks", P, np.stack(np.broadcast_arrays(K[None] * 1.6 + t * 9, S[:, None] * L / 2.2), -1), flip=f, tint=tn)
        a, b = hull(0), hull(.045)
        for e in (0, -1): tube("planks", a[:, e] * .5 + b[:, e] * .5 + [0, .01, 0], .038, 7, tint=.62)
        Pb = np.stack([np.stack([-half * .72, S * 0 + .10, S * L / 2], -1), np.stack([half * .72, S * 0 + .10, S * L / 2], -1)])[:, 3:-3]; grid("planks", Pb, np.stack(np.broadcast_arrays(np.array([0, 1.4])[:, None], S[3:-3][None] * 3), -1), flip=True, tint=.6); grid("planks", Pb, np.stack(np.broadcast_arrays(np.array([0, 1.4])[:, None], S[3:-3][None] * 3), -1), tint=.6)
        for s in (-.55, -.15, .3, .62): w = B / 2 * (1 - abs(s) ** 2.6) ** .72; rbox("planks", (0, .46, s * L / 2), (w * 1.86, .05, .26), r=.15, grain=0, tint=.85)
        for s in (-.12, .14): beam((s * 2.0, .5, -1.4), (s * 7.5, .74, 2.2), .022, 6, tint=1.0)
        if mast: beam((0, .1, -.55), (0, 4.6, -.62), .055, 9, tint=.8); beam((-1.9, 3.95, -.75), (1.9, 4.25, -.70), .036, 7, tint=.8); tube("weave", [(-1.75, 3.90, -.78), (-.9, 3.88, -.80), (0, 3.98, -.80), (.9, 4.03, -.79), (1.75, 4.16, -.74)], [.05, .10, .09, .10, .05], 9, amp=.14, tint=(1.0, .93, .78)); tube("straw", [(0, 4.5, -.6), (0, .8, 3.3)], .008, 4, tint=.6, caps_=False)
def pebbles(n):
    a = np.linspace(0, 2 * pi, 7)[:-1]; pr = [(0, .55), (.72, .38), (1, 0), (.6, -.4)]; F = []
    for i in range(6): j = (i + 1) % 6; F += [(0, 1 + j, 1 + i), (1 + i, 1 + j, 7 + i), (1 + j, 7 + j, 7 + i), (7 + i, 7 + j, 13 + i), (7 + j, 13 + j, 13 + i)]
    base_ = np.vstack([[0, .55, 0]] + [np.stack([r * np.cos(a), a * 0 + y, r * np.sin(a)], 1) for r, y in pr[1:]]); 
    for k in range(6):
        with Frame(f"lane_beach{k}"):
            for m, tn in (("basalt", (1.0, 1.0, 1.05)), ("plaster", (.62, .56, .48))):
                c = int(n / 6 * (.72 if m == "basalt" else .28)); z = R.uniform(-338 + k * 10, -328 + k * 10, c); x = -466.4 + R.beta(1.3, 2.0, c) * 8.5; g = ground(x, z); s = R.uniform(.02, .055, c) * (1 + 2.2 * (R.random(c) < .10)); q = R.uniform(0, 6.28, c); f = R.uniform(.6, 1, c)
                P = np.stack([x[:, None] + s[:, None] * (base_[None, :, 0] * np.cos(q)[:, None] + base_[None, :, 2] * (f * np.sin(q))[:, None]), g[:, None] + s[:, None] * (base_[None, :, 1] * .8 + .12), z[:, None] + s[:, None] * (-base_[None, :, 0] * np.sin(q)[:, None] + base_[None, :, 2] * (f * np.cos(q))[:, None])], -1); bn = unit(base_ * [1, 2, 1]); N = np.stack([bn[None, :, 0] * np.cos(q)[:, None] + bn[None, :, 2] * np.sin(q)[:, None], np.broadcast_to(bn[None, :, 1], (c, 19)), -bn[None, :, 0] * np.sin(q)[:, None] + bn[None, :, 2] * np.cos(q)[:, None]], -1); add(m, P.reshape(-1, 3), (np.array(F)[None] + np.arange(c)[:, None, None] * 19).reshape(-1, 3), (P[..., [0, 2]] * 1.3).reshape(-1, 2), N.reshape(-1, 3), np.repeat(R.uniform(.55, 1.45, c), 19)[:, None] * np.array(tn))
def earth_sheet():
    for i, (a, b) in enumerate(((-480, -465), (-465, -452), (-452, -437), (-437, -419))):
        for j in range(6):
            z0 = -357 + j * 14; X = lines(a, b, .5 if -460 < a < -430 else .75, [-452.2, -451.95, -449.4, -449.15, -450.1, -445.2]); Z = lines(z0, z0 + 14, .5 if 1 < j < 5 else .75, [-300.32, -300.1, -316.0, -316.4, -320.6, -321.0])[::-1]; X, Z = np.meshgrid(X, Z)
            with Frame(f"lane_cap{i}{j}"): Y = ground(X, Z); beach = np.exp(-((X + 462.5) / 3.2) ** 2); earth(np.stack([X, Y, Z], -1), stones=1., relief=.8, tint=1 - .18 * (Y < WATER + .22) - .1 * beach)
HOUSES = [("h61", -438.1, -290.6, 7.4, 6.4, -pi / 2, 43.5, "low"), ("h62", -438.0, -298.9, 7.0, 6.2, -pi / 2, 43.55, "low"), ("h63", -438.2, -307.2, 7.6, 6.4, -pi / 2, 43.5, "low"), ("h64", -437.6, -315.0, 6.4, 5.8, -pi / 2, 43.6, "low"),
    ("h65", -447.9, -288.2, 6.8, 5.8, pi / 2, 43.5, "low"), ("h66", -447.8, -296.0, 6.6, 5.6, pi / 2, 43.5, "low"), ("h67", -456.0, -311.4, 6.8, 6.0, -pi / 2, 40.4, "low"), ("h68", -455.8, -324.2, 6.8, 6.2, -pi / 2, 40.4, "low"), ("h69", -455.9, -334.0, 7.4, 6.2, -pi / 2, 40.4, "low"),
    ("h70", *FLAT[0][:4], -pi / 2 - .1, FLAT[0][4], "low"), ("h71", *FLAT[1][:4], -pi / 2 + .1, FLAT[1][4], "low"), ("h72", *FLAT[2][:4], pi, FLAT[2][4], "low"), ("h73", *FLAT[3][:4], -.05, FLAT[3][4], "low")]
def village():
    for i, (id, x, z, w, d, yaw, y, st) in enumerate(HOUSES):
        build.STYLE[id] = st; p = dict(id=id, x=x, z=z, w=w, d=d, yaw=yaw, y=y, lane="cap")
        with Frame("h_" + id, x, y, z, yaw): house(p, i)
    kit.WEAR.update(plaster=-1., y0=-99.)
    # terrace wall under the lane, a knee-high wall along its edge; the court's own wall and gate
    with Frame("h_capwall"):
        for (a, b), (c, d), y, h, bs in (((-449.4, -300.4), (-449.4, -316.0), 43.4, .55, -3.4), ((-449.4, -321.0), (-449.4, -346), 43.4, .5, -3.4), ((-452.2, -276.5), (-452.2, -300.2), 43.4, .5, -3.4), ((-452.2, -300.3), (-449.4, -300.3), 43.4, .5, -3.4)): drystone((a, b), (c, d), h, .55, bs, "basalt", .2, y)
        for (a, b), (c, d), h in (((-446.4, -319.2), (-444.5, -319.2), 1.25), ((-442.5, -319.2), (-433.2, -319.2), 1.3), ((-433.2, -319.2), (-433.2, -325.0), 1.5), ((-446.5, -328.0), (-446.5, -319.2), .85)): drystone((a, b), (c, d), h, .45, -1.2, "basalt", .16, 43.5)
        for x in (-444.45, -442.55): rbox("basalt", (x, 44.3, -319.2), (.36, 2.0, .56), r=.1, n=6, amp=.02, tint=1.25); solid(x, -319.2, .36, .56, 43, 45.3)
    with Frame("h_caplane", 0, 43.42, 0):
        for x, z, h, q in ((-448.8, -301.3, .62, .2), (-448.7, -302.0, .45, .15), (-448.6, -314.9, .7, .22)): jar(x, 0, z, h, q, .9, n=18); solidr(x, z, q, 0, h)
        for x, z, s in ((-448.6, -308.4, .24), (-448.2, -308.9, .19), (-448.7, -309.3, .2)): basket(x, 0, z, s, s)
        for k in range(4): beam((-448.9 + .05 * k, .05 + .04 * k, -304.0 - .1 * k), (-448.95 + .04 * k, .30 + .05 * k, -307.4 + .06 * k), .024, 6, tint=1.0); rbox("planks", (-448.93 + .04 * k, .33 + .05 * k, -307.7 + .06 * k), (.03, .16, .7), r=.2, amp=.004, grain=2, tint=.95)      # oars against the wall
        coil(-448.3, 0, -310.3, .24); woodpile(-448.75, -312.6, 0, 1.4, R, pi / 2); bench(-441.75, -311.4, 1.3, pi / 2)
        for i in range(90): t, u = R.random(), abs(R.normal(0, .12)); tuft(-449.05 + u, -.02, -316 + t * 15.5, R.uniform(.05, .12), 11, R, [(.50, .62, .32), (.66, .64, .38), (.44, .54, .28)][i % 3])
    # steps down to the water between the lower houses
    with Frame("h_capsteps"):
        for k in range(13): x = -445.4 - k * .354; y = 43.38 - k * .231; [rbox("basalt", (x - .177, y - .16, -318.5 + (q - 1) * .98 + .05 * math.sin(k * 3 + q)), (.42, .36, .96), yaw=.03 * math.sin(k * 5 + q * 2), r=.10, n=4, amp=.02, tint=1.0 + .15 * math.sin(k * 2.3 + q * 4)) for q in range(3)]
        floor(-447.7, -318.5, 4.1, 4.62, 40.42, -pi / 2, 3.0)
        for z in (-316.1, -320.9):
            drystone((-445.2, z), (-449.7, z), .34, .55, -3.4, "basalt", .16, 43.4)
    with Frame("h_capcourt", 0, 43.5, 0):
        for q in ((-439.25, -327.6, 1.9), (-443.5, -319.4, 1.6), (-434.6, -327.9, 1.2, .8)): spot(*q)
        oven(-434.9, 0, -321.2); woodpile(-436.7, -319.9, 0, 1.3, R); quern(-444.9, 0, -323.2, .4); mat_(-444.6, .0, -324.3, .9, .7, .1, .025, (.9, .82, .7)); bench(-445.75, -326.2, 1.5, pi / 2)
        for x, z, h, r in ((-434.1, -324.0, .8, .25), (-434.0, -324.7, .6, .19), (-446.0, -321.2, .5, .17), (-436.4, -320.7, .55, .18)): jar(x, 0, z, h, r, .9, n=20); solidr(x, z, r, 0, h)
        basket(-435.5, 0, -324.1, .26, .28); basket(-445.9, 0, -321.9, .22, .2)
        for a, b in (((-445.9, -327.7), (-445.9, -324.9)),):      # a net hung to dry on the court wall
            beam((a[0], -.1, a[1]), (a[0], 1.75, a[1]), .035, 7); beam((b[0], -.1, b[1]), (b[0], 1.72, b[1]), .035, 7); tube("straw", [(a[0], 1.7, a[1]), (a[0], 1.6, (a[1] + b[1]) / 2), (b[0], 1.68, b[1])], .010, 5, tint=.6); cloth((a[0], 1.66, a[1] + .1), (b[0], 1.64, b[1] - .1), .75, (.62, .56, .42), .05, 4)
        for i in range(130):
            t = R.random(); u = abs(R.normal(0, .12)); x, z = [(-446.2 + u, -327.8 + t * 8), (-433.5 - u, -328 + t * 8.5), (-442 + t * 8.6, -319.5 - u), (-441.8 + t * 1.2, -328.1 + u)][i % 4]; tuft(x, -.02, z, R.uniform(.04, .10), 11, R, [(.50, .62, .32), (.66, .64, .38), (.44, .54, .28)][i % 3])
    with Frame("h_capshore", 0, 0, 0):
        for x, z, h in ((-460.6, -304.6, 2.0), (-460.9, -300.9, 1.9), (-460.4, -297.3, 2.05)): beam((x, float(ground(x, z)) - .2, z), (x, float(ground(x, z)) + h, z), .045, 8, tint=.8); solidr(x, z, .07, 38, 42)
        g = lambda x, z: float(ground(x, z)); cloth((-460.6, g(-460.6, -304.6) + 1.95, -304.5), (-460.9, g(-460.9, -300.9) + 1.85, -301.0), 1.15, (.60, .55, .42), .10, 2); cloth((-460.9, g(-460.9, -300.9) + 1.85, -300.8), (-460.4, g(-460.4, -297.3) + 2.0, -297.4), 1.05, (.66, .58, .44), .12, 5)
        for x, z, s in ((-462.6, -306.4, .22), (-462.3, -306.9, .17), (-459.8, -316.1, .2)): basket(x, g(x, z), z, s, s * 1.05)
        for k in range(14): x, z = -466.5 + R.uniform(0, 4), R.uniform(-338, -284); s = R.uniform(.16, .42); rbox("basalt", (x, g(x, z) + s * .15, z), (s * 1.4, s, s * 1.1), yaw=k, r=.35, n=5, amp=.06, tint=1.05)
    boat("h_boat1", -463.5, 38.62, -309.0, .16, mast=False); solid(-463.5, -309.0, 2.0, 7.0, 37, 39.6, .16)
    for i, (x, z, yaw, L) in enumerate(((-478.5, -318.0, .5, 7.4), (-483.0, -297.0, 2.2, 7.8), (-585, -262, 1.1, 8), (-668, -352, 2.6, 8), (-760, -296, .4, 8.4))): boat(f"h_boat{i + 2}", x, WATER, z, yaw, L)
    y = lambda x, z: float(ground(x, z))
    place("cap_lane", -443.1, y(-443.1, -284.5), -284.5, 0); place("cap_lane_mid", -443.1, y(-443.1, -303), -303, 0); place("cap_gate", -443.5, 43.4, -318.0, 0); place("cap_steps", -446, 43.3, -318.5, pi / 2); place("cap_shore", -463.4, y(-463.4, -291), -291, face(-463.4, -291, -457, -289)); place("cap_beach", -461.6, y(-461.6, -318), -318, pi / 2); place("cap_goat", -441.95, 43.4, -303.6, .4)
if __name__ == "__main__":
    build.CELL = .26; earth_sheet(); hero(); plugs(); village(); pebbles(5200); parapet_solids()
    finish_ground()
    for (c, m) in list(kit.BAG):      # here every dressed stone is black
        if m in ("rubble", "limestone"): kit.BAG.setdefault((c, "basalt"), []).extend(kit.BAG.pop((c, m)))
    for (c, m), ps in kit.BAG.items():
        if m == "basalt" and c != "r_cap": kit.BAG[(c, m)] = [(P, N, U, T * np.array([.66, .675, .71]), F, w) for P, N, U, T, F, w in ps]
    x, z = np.meshgrid(np.arange(-480, -417.9, 1.), np.arange(-358, -271.9, 1.)); h, b = ground(x, z), HILL(x, z); kit.GROUNDMAP = dict(x=-480, z=-358, c=1, n=int(x.shape[1]), m=int(x.shape[0]), y=35, h=[int(v) for v in np.where(h > b + .02, np.round((h - 35) * 100), -1).ravel()])
    print("built", round(time.time() - T0, 1), "s"); import export; export.run(FAST, "capernaum")
