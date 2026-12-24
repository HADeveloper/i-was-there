"""Mesh kit for the town, plain numpy. y up, metres. Every part lands in BAG as world-space arrays, one list per (chunk, material)."""
import math, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; WORK = HERE / "work"; WORK.mkdir(exist_ok=True)
TILE = dict(rubble=4.8, plaster=2.5, ground=4.0, strawfloor=2.0, straw=1.0, mudroof=2.6, dark=1.0, glow=1.0, planks=1.1, basalt=2.5, floor=2.2, weave=.6, fresco=3.2, marble=1.2, mosaic=1.2, terracotta=.6, ashlar=3.0, bronze=.6, limestone=1.1)
_G = np.random.default_rng(99).random((64, 64, 64)).astype(np.float32)
def noise3(p):
    p = np.asarray(p, float); i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); r = 0.
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r = r + (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2]) * _G[(i[..., 0] + a) & 63, (i[..., 1] + b) & 63, (i[..., 2] + c) & 63]
    return r * 2 - 1
def fbm(p, o=3):
    p = np.asarray(p, float); r = 0; a = .5
    for k in range(o): r = r + a * noise3(p * 2 ** k + 17.3 * k); a *= .5
    return r
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
_H = {}
def height(mat, u, v):
    """the texture's own height (0..1, mean .5) at u,v in tiles, so relief and picture agree"""
    if mat not in _H:
        f = WORK / f"h_{mat}.npy"; _H[mat] = np.load(f).astype(np.float32) if f.exists() else None
    h = _H[mat]
    if h is None: return .5 + .5 * noise3(np.stack([u * 9, v * 9, u * 0], -1)) * .6
    n = h.shape[0]; x = (u % 1) * n - .5; y = (1 - (v % 1)) * n - .5; i = np.floor(x).astype(int); j = np.floor(y).astype(int); fx = x - i; fy = y - j
    g = lambda a, b: h[b % n, a % n]
    return (g(i, j) * (1 - fx) + g(i + 1, j) * fx) * (1 - fy) + (g(i, j + 1) * (1 - fx) + g(i + 1, j + 1) * fx) * fy

WEAR = dict(plaster=-1., y0=0., top=99., soot=None); BAG = {}; SOLIDS = []; FLOORS = []; PLACES = {}; DOORS = {}; LAMPS = {}; WINDOWS = []; ROOMS = {}
GROUND = []; SKIRTS = []; SPOTS = []; _L = {}
def land(x, z):
    """height of the hillside itself, as the game reads it"""
    if not _L:
        import gzip, json; d = HERE.parents[2] / "public/world/land"; m = json.loads((d / "land.json").read_text()); n = m["n"]; b = np.frombuffer(gzip.decompress((d / "height.bin.gz").read_bytes()), np.uint8).astype(np.int64); D = (b[:n * n] | b[n * n:2 * n * n] << 8).reshape(n, n); D[1:, 0] = np.cumsum(np.r_[D[0, 0], D[1:, 0]])[1:]; _L.update(n=n, c=m["cell"], h=(np.cumsum(D, 1) & 65535) * m["k"] + m["lo"])
    n, h = _L["n"], _L["h"]; u, v = np.clip((np.asarray(x, float) + 480) / _L["c"], 0, n - 1.001), np.clip((np.asarray(z, float) + 480) / _L["c"], 0, n - 1.001); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; q, r, s, t = h[j, i], h[j, i + 1], h[j + 1, i + 1], h[j + 1, i]
    return np.where(a > b, q + (r - q) * a + (s - r) * b, q + (t - q) * b + (s - t) * a)
def ground_at(x, z, near):
    """what lies under a point out of doors: hillside, lane or yard, whichever is higher; near = about how high that should be"""
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)); best = land(x, z)
    for f in FLOORS:
        if f["w"] < 1.4 or abs(f["y"] - near) > 1.6: continue
        c, s = math.cos(f["yaw"]), math.sin(f["yaw"]); dx, dz = x - f["x"], z - f["z"]; u, v = dx * c - dz * s, dx * s + dz * c; y = f["y"] + f.get("slope", 0) * (.5 - v / f["d"]); m = (abs(u) < f["w"] / 2 - .35) & (abs(v) < f["d"] / 2) & (abs(y - near) < .5); best = np.where(m, np.maximum(best, y), best)
    return best
def gy(x, z): p = W(x, 0, z); return float(ground_at(p[0], p[2], p[1])[0]) - p[1]
def lift(x, z):
    """a frame whose y=0 is the ground at this spot"""
    return Frame(None, 0, float(np.clip(gy(x, z), -.6, .25)), 0)
def spot(x, z, r, k=1.): p = W(x, 0, z); SPOTS.append((p[0], p[2], r, k))
class Frame:
    """where things are being built: chunk name, position, yaw (three.js rotation.y)"""
    stack = [("none", 0., 0., 0., 0.)]; dyn = None
    def __init__(s, chunk, x=0, y=0, z=0, yaw=0): s.v = (chunk, x, y, z, yaw)
    def __enter__(s):
        _, px, py, pz, pw = Frame.stack[-1]; ch, x, y, z, yaw = s.v; c, q = math.cos(pw), math.sin(pw)
        Frame.stack.append((ch or Frame.stack[-1][0], px + x * c + z * q, py + y, pz - x * q + z * c, pw + yaw)); return s
    def __exit__(s, *a): Frame.stack.pop()
def W(x, y, z):
    _, px, py, pz, w = Frame.stack[-1]; c, q = math.cos(w), math.sin(w); return (px + x * c + z * q, py + y, pz - x * q + z * c)
def yawW(y=0): a = Frame.stack[-1][4] + y; return (a + math.pi) % (2 * math.pi) - math.pi
def toworld(P):
    _, px, py, pz, w = Frame.stack[-1]; c, q = math.cos(w), math.sin(w); P = np.asarray(P, float); return np.stack([px + P[..., 0] * c + P[..., 2] * q, py + P[..., 1], pz - P[..., 0] * q + P[..., 2] * c], -1)
def dirworld(N):
    w = Frame.stack[-1][4]; c, q = math.cos(w), math.sin(w); return np.stack([N[..., 0] * c + N[..., 2] * q, N[..., 1], -N[..., 0] * q + N[..., 2] * c], -1)
def solid(x, z, w, d, y0, y1, yaw=0): p = W(x, 0, z); SOLIDS.append(dict(x=p[0], z=p[2], w=w, d=d, yaw=yawW(yaw), y0=p[1] + y0, y1=p[1] + y1))
def solidr(x, z, r, y0, y1): p = W(x, 0, z); SOLIDS.append(dict(x=p[0], z=p[2], r=r, y0=p[1] + y0, y1=p[1] + y1))
def floor(x, z, w, d, y, yaw=0, slope=0):
    p = W(x, y, z); f = dict(x=p[0], z=p[2], w=w, d=d, yaw=yawW(yaw), y=p[1])
    if slope: f["slope"] = slope
    FLOORS.append(f)
def place(id, x, y, z, yaw): PLACES[id] = dict(pos=W(x, y, z), yaw=yawW(yaw))
def lamp(id, x, y, z, watts=10, range=7, fill=None):
    """fill: where the light thrown back by the walls seems to come from, for people and animals (the walls themselves have it baked)"""
    LAMPS[id] = dict(pos=W(x, y, z), watts=watts, range=range); fill and LAMPS[id].update(fill=[*W(*fill[:3]), fill[3]])

def add(mat, P, F, UV, N=None, tint=1., keepN=.0):
    P = np.asarray(P, float).reshape(-1, 3); F = np.asarray(F, int).reshape(-1, 3); UV = np.asarray(UV, float).reshape(-1, 2)
    if N is None:
        a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; fn = np.cross(b - a, c - a); N = np.zeros_like(P)
        for k in range(3): np.add.at(N, F[:, k], fn)
        N = unit(N)
    T = np.broadcast_to(np.asarray(tint, float).reshape(-1, 1) if np.ndim(tint) == 1 and len(tint) != 3 else np.asarray(tint, float), (len(P), 3))
    WP = toworld(P); T = T if mat == "ground" else T * (1 + .16 * fbm(WP * .37)[:, None])   # large soft stains so no two walls match
    if mat == "fresco": T = T * (1 + .16 * fbm(WP * .9 + 3, 3)[:, None])      # smoke and fading, different on every panel
    ly = P[:, 1] - WEAR["y0"]; n1 = fbm(WP * .8 + 40, 3); n2 = fbm(WP * 2.3 + 9, 2); w = np.zeros((len(P), 4))
    if mat == "rubble": w[:, 0] = np.clip(WEAR["plaster"] + 1.1 * n1 + .35 * n2 + .35 * np.clip((ly - 1.2) / 2, -.5, .6), 0, 1)          # plaster survives high up, falls off low down
    if mat in ("rubble", "limestone", "plaster", "basalt", "planks"): w[:, 1] = np.clip(np.exp(-np.maximum(ly, 0) / .34) * (.85 + .9 * n2) , 0, 1)       # splashed and damp at the foot
    if mat in ("rubble", "plaster"): w[:, 2] = np.clip(.55 * np.exp(-np.maximum(WEAR["top"] - ly, 0) / .7) * np.clip(.4 + 1.6 * fbm(WP * [2.2, .25, 2.2], 2), 0, 1), 0, 1)   # rain streaks under the parapet
    k = (Frame.stack[-1][0], mat); BAG.setdefault(k, []).append((WP, dirworld(np.asarray(N, float).reshape(-1, 3)), UV, np.clip(T, 0, 1.6), F, w))
def quads(r, c, flip=False):
    i = np.arange((r - 1) * (c - 1)).reshape(r - 1, c - 1); i = i + np.arange(r - 1)[:, None]; a, b, d, e = i, i + 1, i + c, i + c + 1
    F = np.stack([a, b, e, a, e, d], -1).reshape(-1, 3); return F[:, ::-1] if flip else F
def grid(mat, P, UV, flip=False, **k): r, c = P.shape[:2]; add(mat, P, quads(r, c, flip), UV, **k)
def earth(P, flip=False, tint=1., stones=1., relief=1.):
    """a sheet of trodden earth (P in the local frame); flat stones show through it near doors and wells, see finish_ground"""
    WP = toworld(P); GROUND.append((Frame.stack[-1][0], WP, flip, np.broadcast_to(np.asarray(tint, float), WP.shape[:2] + (3,)) if np.ndim(tint) != 2 else np.asarray(tint)[..., None] * np.ones(3), stones, relief))
def skirt(a, b, n, cuts=()):
    """dirt banked against the foot of a wall from a to b (x,z), n pointing away from it; cuts: stretches (metres from a) left clear"""
    SKIRTS.append((Frame.stack[-1], np.asarray(a, float), np.asarray(b, float), np.asarray(n, float), cuts))
def stoniness(x, z):
    p = np.stack([x, x * 0, z], -1); q = .17 + .20 * fbm(p * .45, 3); wx = .45 * fbm(p * .9 + 5, 3)
    for sx, sz, r, k in SPOTS: d = np.hypot(x - sx, z - sz) / r + wx; q = np.maximum(q, k * (1 - np.clip((d - .55) / .6, 0, 1) ** 1.3))
    return np.clip(q, 0, 1)
def finish_ground():
    for fr, a, b, n, cuts in SKIRTS:
        L = np.linalg.norm(b - a); d = (b - a) / L; e = 0.; segs = []
        for c0, c1 in sorted(cuts): segs.append((e, c0)); e = c1
        segs.append((e, L)); Frame.stack.append(fr)
        for s0, s1 in segs:
            if s1 - s0 < .25: continue
            U = lines(s0, s1, .30); o = np.array([-.10, .03, .11, .24, .42]); r = np.array([.20, .13, .075, .022, -.05]); UU, OO = np.meshgrid(U, o); q = np.stack([a[0] + d[0] * UU + n[0] * OO, 0 * UU, a[1] + d[1] * UU + n[1] * OO], -1); w = toworld(q); g = ground_at(w[..., 0].ravel(), w[..., 2].ravel(), fr[2]).reshape(UU.shape)
            if abs(np.median(g) - fr[2]) > .9: continue
            k = np.clip(.75 + 1.5 * fbm(np.stack([w[0, :, 0], w[0, :, 0] * 0, w[0, :, 2]], -1) * .9 + 21, 3), .15, 1.7) * np.clip(np.minimum(U - s0, s1 - U) / .25 + .25, 0, 1) if cuts else np.clip(.75 + 1.5 * fbm(np.stack([w[0, :, 0], w[0, :, 0] * 0, w[0, :, 2]], -1) * .9 + 21, 3), .15, 1.7)
            q[..., 1] = g - fr[2] + np.where(r > 0, r, 0)[:, None] * k[None] + np.minimum(r, 0)[:, None]; up = np.cross(q[0, 1] - q[0, 0], q[1, 0] - q[0, 0])[1] > 0; earth(q, flip=not up, stones=0., relief=0.)
        Frame.stack.pop()
    Frame.stack.append(("none", 0., 0., 0., 0.))
    for ch, P, flip, tint, stones, relief in GROUND:
        P = P.copy(); k = stoniness(P[..., 0], P[..., 2]) * stones; u, v = P[..., 0] / TILE["ground"], -P[..., 2] / TILE["ground"]; h = np.clip((height("ground", u, v) - (1 - k)) / .25, 0, 1); P[..., 1] += relief * (.030 * h * np.clip(k * 2, 0, 1) + .012 * fbm(np.stack([P[..., 0], P[..., 0] * 0, P[..., 2]], -1) * 2.2, 2))
        r, c = P.shape[:2]; Frame.stack[-1] = (ch, 0., 0., 0., 0.); add("ground", P, quads(r, c, flip), np.stack([u, v], -1), tint=tint.reshape(-1, 3)); BAG[(ch, "ground")][-1][5][:, 0] = k.ravel()
    Frame.stack.pop()
def lines(a, b, step, cuts=()):
    e = sorted({round(a, 4), round(b, 4), *[round(c, 4) for c in cuts if a < c < b]}); o = []
    for p, q in zip(e, e[1:]): n = max(1, int(round((q - p) / step))); o += list(np.linspace(p, q, n, endpoint=False))
    return np.array(o + [e[-1]])

def ring(mat, pts, y0, y1, holes=(), cell=.16, depth=.05, wob=.035, batter=.012, top=None, inward=False, sides=None, uoff=0., tint=1., skip=(), thick=.45, revealmat=None, topwob=.05, vcell=None, soft=.55, low=(), coarse=None):
    """Displaced walls round a closed polygon (x,z), listed clockwise seen from above with +z towards you... front-left, front-right, back-right, back-left.
    holes: (side, u0, u1, v0, v1) in metres from the side's left end as seen from the visible face. Returns top edges for caps."""
    pts = np.asarray(pts, float); n = len(pts); T = TILE[mat]; L = [np.linalg.norm(pts[(i + 1) % n] - pts[i]) for i in range(n)]; per = sum(L); ks = max(1, round(per / T)) * T / per; u = uoff; tops = []
    nor = []
    for i in range(n): d = (pts[(i + 1) % n] - pts[i]) / L[i]; nor.append(np.array([-d[1], d[0]]) if not inward else np.array([d[1], -d[0]]))
    # outward of front side (going +x at max z) is +z: d=(1,0) -> (0,1)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]; d = (b - a) / L[i]; nn = nor[i]; hs = [h for h in holes if h[0] == i]
        U = lines(0, L[i], cell * (coarse or {}).get(i, 1), [x for h in hs for x in h[1:3]] + [x + e for g in low if g[0] == i for x in g[1:3] for e in (-.03, .03)]); cv = vcell or cell; V = lines(max(y0, -.25), y1, cv, [x for h in hs for x in h[3:5]]); V = np.concatenate([[y0], V]) if y0 < -.3 else V; r, c = len(V), len(U)
        UU, VV = np.meshgrid(U, V); ut = (u + UU) * ks; h = height(mat, ut / T, VV / T) - .5
        bx = a[0] + d[0] * UU; bz = a[1] + d[1] * UU; pw = toworld(np.stack([bx, VV, bz], -1)); o = wob * fbm(pw * .55, 2) * 2 + depth * h - batter * (VV - y0 * 0) * (0 if inward else 1)
        N1 = np.zeros((r, c, 2)) + nn; N1[:, 0] = nor[i] + nor[i - 1] * (1 - abs(nor[i] @ nor[i - 1])); N1[:, -1] = nor[i] + nor[(i + 1) % n] * (1 - abs(nor[i] @ nor[(i + 1) % n]))
        P = np.stack([bx + N1[..., 0] * o, VV, bz + N1[..., 1] * o], -1)
        if topwob: P[-1, :, 1] += topwob * fbm(np.stack([pw[-1, :, 0], pw[-1, :, 2], pw[-1, :, 0] * 0], -1) * 1.3, 2) * 2
        for g in low:
            if g[0] == i: m = (U > g[1]) & (U < g[2]); P[:, m, 1] = np.minimum(P[:, m, 1], g[3])
        uv = np.stack([ut / T, VV / T], -1); F = quads(r, c, inward)
        if hs or i in skip:
            mu = (U[:-1] + U[1:]) / 2; mv = (V[:-1] + V[1:]) / 2; keep = np.ones((r - 1, c - 1), bool)
            for _, u0, u1, v0, v1 in hs: keep &= ~((mu[None] > u0) & (mu[None] < u1) & (mv[:, None] > v0) & (mv[:, None] < v1))
            F = F.reshape(-1, 2, 3)[keep.ravel()].reshape(-1, 3)
        if i not in skip:
            fa, fb, fc = (P.reshape(-1, 3)[F[:, k]] for k in range(3)); fn = np.cross(fb - fa, fc - fa); N = np.zeros((r * c, 3))
            for k in range(3): np.add.at(N, F[:, k], fn)
            flatn = np.array([nn[0], 0, nn[1]]); N = unit(unit(N) * (1 - soft) + flatn * soft)
            add(mat, P, F, uv, N, tint)
        for _, u0, u1, v0, v1 in hs:      # the depth of the wall round an opening
            iu = np.where((U > u0 - 2e-4) & (U < u1 + 2e-4))[0]; iv = np.where((V > v0 - 2e-4) & (V < v1 + 2e-4))[0]
            if thick:
                for idx, fl in ((P[iv][:, iu[0]], True), (P[iv][:, iu[-1]], False), (P[iv[-1]][iu], True), (P[iv[0]][iu], False)):
                    e = np.asarray(idx); m = 5; S = np.linspace(0, 1, m); Q = e[None] + S[:, None, None] * np.array([-nn[0], 0, -nn[1]]) * thick; Q = Q
                    al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]); uvq = np.stack(np.broadcast_arrays(S[:, None] * thick / T, (al / T)[None]), -1) + [u * .37, .2]
                    grid(revealmat or mat, Q, uvq, flip=(fl != inward), tint=np.asarray(tint) * .94)
        tops.append((P[-1], N1[-1], d, U + u)); u += L[i]
    return tops
def caps(mat, tops, w=.3, yi=None, tint=1., wob=.03):
    """rounded top of a parapet and, down to yi, its inner face"""
    T = TILE[mat]
    for e, n1, d, U in tops:
        S = [0, .25, .75, 1]; rise = [0, .05, .045, -.01]; rows = [np.stack([e[:, 0] - n1[:, 0] * w * s, e[:, 1] + r, e[:, 2] - n1[:, 1] * w * s], -1) for s, r in zip(S, rise)]
        if yi is not None: rows += [np.stack([e[:, 0] - n1[:, 0] * w, np.minimum(e[:, 1] - .01, y), e[:, 2] - n1[:, 1] * w], -1) for y in (yi + .25, yi - .02)]
        P = np.stack(rows); al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); uv = np.stack(np.broadcast_arrays(U[None] / T, al[:, None] / T + .3), -1); P[1:-1] += (noise3(toworld(P[1:-1]) * 3)[..., None]) * wob * .6
        grid(mat, P, uv, tint=tint)
def slab(mat, x0, x1, z0, z1, y, cell=.3, amp=.03, depth=0., down=False, tint=1., uv0=(0, 0), fn=None):
    X = lines(x0, x1, cell); Z = lines(z1, z0, cell) if z0 > z1 else lines(z0, z1, cell)[::-1]; XX, ZZ = np.meshgrid(X, Z); T = TILE[mat]; pw = toworld(np.stack([XX, XX * 0, ZZ], -1)); u, v = XX / T + uv0[0], -ZZ / T + uv0[1]
    Y = y + amp * fbm(pw * .8, 2) + depth * (height(mat, u, v) - .5)
    if fn is not None: Y = Y + fn(XX, ZZ)
    grid(mat, np.stack([XX, Y, ZZ], -1), np.stack([u, v], -1), flip=down, tint=tint)
def rbox(mat, c, s, yaw=0, r=.12, n=3, amp=.02, tilt=(0, 0), tint=1., uvo=None, grain=None, seed=None, drop=(), chip=0.):
    """a rough block: subdivided box, rounded edges, noise. r is rounding as a share of the smallest side; drop: hidden faces (axis, sign) to leave out"""
    s = np.asarray(s, float) / 2; rr = r * s.min() * 2; T = TILE[mat]; o = np.asarray(uvo if uvo is not None else (abs(math.sin(c[0] * 12.9 + c[2] * 78.2 + c[1] * 3.3)) * 7, abs(math.sin(c[0] * 39.3 + c[2] * 11.1)) * 7)); cy, sy = math.cos(yaw), math.sin(yaw)
    for ax in range(3):
        for sg in (-1, 1):
            if (ax, sg) in drop: continue
            a, b = [(1, 2), (2, 0), (0, 1)][ax]; na, nb = ((4 if s[k] * 2 < .3 and n < 5 else min(12, 3 + (n - 3) + int(round(s[k] * 2 / max(s.min() * 2, .22))))) if n > 2 else 2 for k in (a, b))
            def ln(h, m): return np.array([-h, h]) if m == 2 else np.concatenate([[-h], np.linspace(-(h - rr), h - rr, m - 2), [h]])
            la, lb = ln(s[a], na), ln(s[b], nb)
            if chip:      # a long timber: more points near its ends, which are split and worn
                f = lambda v, h: np.unique(np.concatenate([v, [sg_ * (h - e) for sg_ in (-1, 1) for e in (.0, .02, .05, .09, .15)]])); la, lb = (f(la, s[a]) if a == 0 else np.linspace(-s[a], s[a], 7)), (f(lb, s[b]) if b == 0 else np.linspace(-s[b], s[b], 7))
            A, B = np.meshgrid(la, lb); Q = np.zeros(A.shape + (3,)); Q[..., a] = A; Q[..., b] = B; Q[..., ax] = sg * s[ax]
            core = np.clip(Q, -(s - rr), s - rr); d = Q - core; N = unit(d) if n > 2 else np.eye(3)[ax] * sg * np.ones(Q.shape); Q = core + N * rr if n > 2 else Q
            uv = np.stack([Q[..., 0 if ax != 0 else 2], Q[..., 1 if ax != 1 else 2]], -1)
            if grain is not None:      # wood: the grain (v) follows the long side
                g = grain; oth = a if b == g else b if a == g else a; uv = np.stack([Q[..., oth], Q[..., g if ax != g else b]], -1)
            uv = uv / T + o + ax * .31
            if amp: Q = Q + N * (amp * 2 * fbm((Q + np.asarray(c)) * (1.2 / max(s.max(), .1)) + 5, 2))[..., None]
            if chip: q = np.clip((np.abs(Q[..., 0]) - s[0] + .15) / .15, 0, 1); k = noise3(np.stack([np.sign(Q[..., 0]) * 3.1 + Q[..., 0] * 2, Q[..., 1] * 16, Q[..., 2] * 16], -1)) * .5 + .5; Q = np.stack([Q[..., 0] - np.sign(Q[..., 0]) * q * k * chip, Q[..., 1] * (1 - .30 * q * k) - .02 * np.exp(-(Q[..., 0] / .45) ** 2), Q[..., 2] * (1 - .22 * q * (1 - k))], -1)
            tx, tz = tilt; y = Q[..., 1] * math.cos(tx) - Q[..., 2] * math.sin(tx); z = Q[..., 1] * math.sin(tx) + Q[..., 2] * math.cos(tx); x = Q[..., 0] * math.cos(tz) - y * math.sin(tz); y = Q[..., 0] * math.sin(tz) + y * math.cos(tz)
            ny = N[..., 1] * math.cos(tx) - N[..., 2] * math.sin(tx); nz = N[..., 1] * math.sin(tx) + N[..., 2] * math.cos(tx); nx = N[..., 0] * math.cos(tz) - ny * math.sin(tz); ny = N[..., 0] * math.sin(tz) + ny * math.cos(tz)
            P = np.stack([c[0] + x * cy + z * sy, c[1] + y, c[2] - x * sy + z * cy], -1); NN = np.stack([nx * cy + nz * sy, ny, -nx * sy + nz * cy], -1)
            grid(mat, P, uv, flip=sg < 0, N=NN, tint=tint)
def tube(mat, path, r, n=8, amp=.0, tint=1., caps_=True, vs=None, captint=None):
    path = np.asarray(path, float); m = len(path); r = np.broadcast_to(np.asarray(r, float), (m,)); t = unit(np.gradient(path, axis=0)); ref = np.array([0, 1., 0]) if abs(t[0][1]) < .9 else np.array([1., 0, 0]); s = unit(np.cross(t, ref)); q = np.cross(s, t)
    a = np.linspace(0, 2 * np.pi, n + 1); al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); T = TILE[mat]
    dn = np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * q[:, None]; rr = r[:, None] * np.ones(n + 1)
    if amp: k = fbm(np.stack([np.cos(a)[None] * 1.5 + path[:, :1] * 3, np.sin(a)[None] * 1.5 + path[:, 2:3] * 3, al[:, None] * 2.5 + a[None] * 0], -1), 2); rr = rr * (1 + amp * 2 * k)
    P = path[:, None] + dn * rr[..., None]; uv = np.stack(np.broadcast_arrays(a[None] / (2 * np.pi) * max(.25, round(2 * np.pi * r.mean() / T * 4) / 4), al[:, None] / T), -1) + [path[0][0] * 1.7 % 1, path[0][2] * 1.3 % 1]
    grid(mat, P, uv, flip=True, N=dn, tint=tint)
    if caps_:
        for e, k, f in ((0, -1, True), (m - 1, 1, False)):
            c = np.vstack([path[e], P[e][:-1]]); F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]; add(mat, c, np.array(F)[:, ::-1] if not f else F, np.vstack([[.5, .5], .5 + .5 * np.stack([np.cos(a[:-1]), np.sin(a[:-1])], 1)]) * r[e] * 2 / T + .3, np.tile(t[e] * k, (n + 1, 1)), np.asarray(tint) * .8 if captint is None else captint)
def lathe(mat, c, prof, n=20, amp=.0, tint=1., tilt=(0, 0), yaw=0, sx=1., wall=True):
    """prof: (r, y) from the bottom outside up and, for vessels, back down inside"""
    p = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, n + 1); R, A = np.meshgrid(p[:, 0], a, indexing="ij"); Y = p[:, 1][:, None] + 0 * A; T = TILE[mat]
    al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); x, z = R * np.cos(A) * sx, R * np.sin(A)
    if amp: k = fbm(np.stack([x * 5 + c[0], Y * 5, z * 5 + c[2]], -1), 2) * amp; k[:, -1] = k[:, 0]; x = x * (1 + k); z = z * (1 + k)
    tx, tz = tilt; y = Y * math.cos(tx) - z * math.sin(tx); z = Y * math.sin(tx) + z * math.cos(tx); x2 = x * math.cos(tz) - y * math.sin(tz); y = x * math.sin(tz) + y * math.cos(tz); cy, sy = math.cos(yaw), math.sin(yaw)
    P = np.stack([c[0] + x2 * cy + z * sy, c[1] + y, c[2] - x2 * sy + z * cy], -1); F = quads(len(p), n + 1, True); Q = P.reshape(-1, 3); fn = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); N = np.zeros_like(Q)
    for k in range(3): np.add.at(N, F[:, k], fn)
    N = N.reshape(P.shape); N[:, 0] = N[:, -1] = N[:, 0] + N[:, -1]; um = max(1, round(2 * np.pi * p[:, 0].max() / T)); grid(mat, P, np.stack(np.broadcast_arrays(a[None] / (2 * np.pi) * um, al[:, None] / T), -1), flip=True, N=unit(N), tint=tint)
def strands(mat, n, area, y, rng, length=(.12, .3), w=.0035, lift=.35, tint=(1, 1, 1), fn=None, droop=0.):
    """loose straw: thin bent slivers. area: callable(n)->(x,z) or (x0,x1,z0,z1)"""
    x, z = area(n) if callable(area) else (rng.uniform(area[0], area[1], n), rng.uniform(area[2], area[3], n)); a = rng.uniform(0, 2 * np.pi, n); L = rng.uniform(*length, n); e = rng.normal(0, lift, n); Y = (np.full(n, y) if np.ndim(y) == 0 else y) + (fn(x, z) if fn else 0)
    d = np.stack([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)], 1); s = unit(np.cross(d, [0, 1., .01])) * (w * rng.uniform(.6, 1.5, n))[:, None]; c = np.stack([x, Y + np.abs(d[:, 1]) * L * .35 + .006, z], 1); b = np.stack([rng.normal(0, .02, n), rng.normal(.005, .015, n), rng.normal(0, .02, n)], 1)
    e1 = c + d * (L / 2)[:, None]; e1[:, 1] -= droop * L
    P = np.stack([c - d * (L / 2)[:, None] - s, c - d * (L / 2)[:, None] + s, c + b - s, c + b + s, e1], 1).reshape(-1, 3); F = (np.array([[0, 1, 3], [0, 3, 2], [2, 3, 4]])[None] + np.arange(n)[:, None, None] * 5).reshape(-1, 3)
    N = np.tile(np.array([0, 1., 0]), (len(P), 1)); N = unit(N + np.repeat(rng.normal(0, .35, (n, 3)), 5, 0)); br = np.repeat(rng.uniform(.6, 1.35, n), 5)[:, None] * np.array(tint); uv = np.repeat(rng.random((n, 2)), 5, 0) + np.tile(np.array([[0, 0], [.004, 0], [0, .1], [.004, .1], [.002, .2]]), (n, 1)); add(mat, P, F, uv, N, br)
def stairs(mat, x, z, yaw, n, rise, tread, w, base=-.6, solidity=True):
    """a solid flight; bottom edge centre at x,z, climbing along local -z of yaw"""
    with Frame(None, x, 0, z, yaw):
        for k in range(n):
            y = rise * (k + 1); zc = -(k + .5) * tread; rbox(mat, (0.012 * ((k * 7) % 3 - 1), (y + base) / 2, zc), (w, y - base, tread + .02), r=.05, n=3, amp=.008, tint=.96 + .05 * ((k * 5) % 3)); solid(0, zc, w, tread, base, y - .12) if solidity else None
        floor(0, -n * tread / 2, w, n * tread + .05, 0, 0, rise * n)
