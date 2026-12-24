"""Mesh primitives in plain numpy. No bpy here.
Every vertex is a unique (position, normal, uv, tint, chart) so the same arrays feed the Cycles bake and the GLB."""
import numpy as np

rng = np.random.default_rng(7)

# ---------- smooth value noise ----------
_G = np.random.default_rng(99).random((64, 64, 64)).astype(np.float32)
def noise3(p):
    p = np.asarray(p, np.float64); i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f)
    r = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
                r = r + w * _G[(i[..., 0] + a) & 63, (i[..., 1] + b) & 63, (i[..., 2] + c) & 63]
    return r * 2 - 1
def fbm(p, o=3):
    p = np.asarray(p, np.float64); r = 0; a = 0.5
    for k in range(o):
        r = r + a * noise3(p * 2 ** k + 17.3 * k); a *= 0.5
    return r

def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def rot(ax=0, ay=0, az=0):
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))
def frame(x, z=(0, 0, 1)):
    """rotation whose columns are x, z cross x, z' : local x along `x`, local z near `z`"""
    x = norm(np.asarray(x, float)); z = np.asarray(z, float)
    if abs(x @ z) > .999: z = np.array([0, 1., 0])
    y = norm(np.cross(z, x)); return np.stack([x, y, np.cross(x, y)], 1)

class Part:
    __slots__ = ("P", "N", "UV", "T", "F", "C", "dens", "atlas")
    def __init__(s, P, N, UV, F, tint=1.0, C=None, dens=1.0):
        s.P = np.asarray(P, np.float64).reshape(-1, 3); n = len(s.P)
        s.N = np.asarray(N, np.float64).reshape(-1, 3); s.UV = np.asarray(UV, np.float64).reshape(-1, 2)
        s.F = np.asarray(F, np.int64).reshape(-1, 3)
        t = np.asarray(tint, np.float64)
        if t.ndim == 0: t = np.full(3, float(t))
        s.T = np.broadcast_to(t.reshape(-1, 3) if t.ndim > 1 else t, (n, 3)).copy()
        s.C = None if C is None else np.asarray(C, np.float64).reshape(-1, 2); s.dens = dens
    def xf(s, R=None, t=None, scale=None):
        if scale is not None: s.P = s.P * scale
        if R is not None: s.P = s.P @ R.T; s.N = s.N @ R.T
        if t is not None: s.P = s.P + np.asarray(t, float)
        return s

class Bag:
    """parts grouped by (chunk, material, light mode)"""
    def __init__(s): s.g = {}
    def add(s, chunk, mat, mode, *parts):
        for p in parts:
            if isinstance(p, (list, tuple)): s.add(chunk, mat, mode, *p); continue
            assert mode == "vx" or p.C is not None, (chunk, mat)
            s.g.setdefault((chunk, mat, mode), []).append(p)

def wrap01(uv, m=8.0):
    """shift an island by whole tiles so it starts in [0,1)"""
    return uv - np.floor(uv.min(0))

def grid_faces(nu, nv, flip=False):
    i = np.arange((nu - 1) * (nv - 1)); a = (i // (nv - 1)) * nv + i % (nv - 1); b = a + nv
    f = np.concatenate([np.stack([a, b, b + 1], 1), np.stack([a, b + 1, a + 1], 1)])
    return f[:, ::-1] if flip else f

def surf(P, UV, tint=1.0, C=None, dens=1.0, flip=False, closed_v=False):
    """P (nu,nv,3) grid -> Part with smooth normals. du x dv is outward (flip reverses)."""
    nu, nv = P.shape[:2]
    if closed_v:
        Q = np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1); dv = (Q[:, 2:] - Q[:, :-2])
    else: dv = np.gradient(P, axis=1)
    N = np.cross(np.gradient(P, axis=0), dv)
    bad = np.linalg.norm(N, axis=-1) < 1e-12
    if bad.any():
        N = norm(N); m = np.nanmean(np.where(bad[..., None], np.nan, N), axis=1, keepdims=True)
        N = np.where(bad[..., None], np.nan_to_num(np.broadcast_to(m, N.shape)), N)
    N = norm(N)
    if flip: N = -N
    return Part(P, N, UV, grid_faces(nu, nv, flip), tint, C, dens)

def rand_uv(s, t, scale, turn=True):
    """planar metres -> tile uv with random offset / quarter turns"""
    u, v = s * scale, t * scale
    if turn and rng.random() < .5: u, v = v, -u
    if rng.random() < .5: u, v = -u, -v
    uv = np.stack([u, v], -1) + rng.random(2)
    return uv - np.floor(uv.reshape(-1, 2).min(0))

# ---------- stone: every block is its own soft-edged, uneven patch ----------
def block(mapf, s0, s1, t0, t1, corners=(), scale=1.05, joint=.006, bev=.014, deep=.013, bump=.004, step=.19, tint=None, chart0=(0, 0), tilt=0.0, turn=True):
    """mapf(s,t,d)->xyz, d outward. corners: s values where the path bends."""
    def knots(a, b, extra=()):
        bv = min(bev * rng.uniform(.7, 1.6), (b - a) * .2)
        k = [a, a + joint, a + joint + bv * .45, a + joint + bv, b - joint - bv, b - joint - bv * .45, b - joint, b]
        n = max(1, int(round((b - a - 2 * bv) / step)))
        k += list(np.linspace(a + joint + bv, b - joint - bv, n + 1)[1:-1])
        for c in extra:
            if a + .03 < c < b - .03: k += [c - .022, c - .012, c, c + .012, c + .022]
        return np.unique(np.round(k, 5))
    S, T = knots(s0, s1, corners), knots(t0, t1)
    ss, tt = np.meshgrid(S, T, indexing="ij")
    e = np.minimum(np.minimum(ss - s0, s1 - ss), np.minimum(tt - t0, t1 - tt)) - joint
    x = np.clip(e / bev, 0, 1); prof = np.sqrt(np.clip(1 - (1 - x) ** 2, 0, 1))
    seed = rng.uniform(0, 60, 3)
    nz = fbm(np.stack([ss * 3.1, tt * 3.1, np.zeros_like(ss)], -1) + seed) * bump * 2 + rng.uniform(-.6, .8) * bump
    if tilt:
        a, b = rng.normal(0, tilt, 2); nz = nz + a * (ss - (s0 + s1) / 2) + b * (tt - (t0 + t1) / 2)
    # chipped arrises
    chip = np.clip(fbm(np.stack([ss * 14, tt * 14, np.zeros_like(ss)], -1) + seed, 2) - .12, 0, 1) * (x < .99) * .02
    d = np.where(e < -1e-6, -deep, -deep * .8 * (1 - prof) + nz * prof - chip)
    P = mapf(ss, tt, d)
    t = np.ones(3) if tint is None else np.asarray(tint, float)
    tv = t[None, None] * (1 - .28 * (1 - prof))[..., None]
    C = np.stack([ss - chart0[0], tt - chart0[1]], -1)
    return surf(P, rand_uv(ss, tt, scale, turn), tv, C)

def course_walls(mapf, s0, s1, z0, z1, hrange=(.24, .38), wrange=(.38, .85), corners=(), holes=(), tintf=None, dens=1.0, **kw):
    """coursed rubble-ish ashlar over an unrolled path; holes = (s0,s1,z0,z1). All blocks share one chart."""
    out = []; z = z0; hs = []
    while z < z1 - 1e-6:
        h = rng.uniform(*hrange)
        if z1 - (z + h) < hrange[0] * .7: h = z1 - z
        hs.append((z, z + h)); z += h
    cuts = sorted({c for h in holes for c in h[2:4] if z0 < c < z1})
    for c in cuts:  # snap courses to the openings
        i = int(np.argmin([abs(a - c) for a, _ in hs])); 
        if i > 0: hs[i - 1] = (hs[i - 1][0], c); hs[i] = (c, hs[i][1])
    for a, b in hs:
        if b - a < .02: continue
        spans = [(s0, s1)]
        for hx0, hx1, hz0, hz1 in holes:
            if a < hz1 - 1e-6 and b > hz0 + 1e-6:
                n = []
                for p, q in spans:
                    if q <= hx0 or p >= hx1: n.append((p, q)); continue
                    if p < hx0: n.append((p, hx0))
                    if q > hx1: n.append((hx1, q))
                spans = n
        for p, q in spans:
            s = p
            while s < q - 1e-6:
                w = rng.uniform(*wrange) * (1.15 if b - a > .3 else 1)
                if q - (s + w) < wrange[0] * .6: w = q - s
                e = s + w
                for c in corners:   # never put a joint on a corner
                    if abs(e - c) < .11 and e < q - 1e-6: e = c + .17 * rng.choice([-1, 1]) if s < c - .3 else c + .17
                e = min(e, q)
                if q - e < .1: e = q
                g = rng.normal(1, .075); warm = rng.normal(0, .02)
                tint = np.array([g * (1 + warm), g, g * (1 - warm)])
                if tintf: tint = tint * tintf((s + e) / 2, (a + b) / 2)
                out.append(block(mapf, s, e, a, b, corners, tint=tint, chart0=(s0, z0), **kw)); s = e
    return one_chart(out, dens)

_chart = [0]
def one_chart(parts, dens=1.0):
    """mark parts as sharing a chart (their C coordinates are already in one frame)"""
    _chart[0] += 1
    for p in parts: p.dens = dens; p.atlas = _chart[0]
    return parts
def own_chart(p, dens=1.0): return one_chart([p], dens)[0]

# ---------- timber: a rounded plank, grain along local x ----------
def plank(L, W, H, bev=.006, sub=.15, scale=1.5, tint=None, wob=.0015, caps=True, sag=0.0, jitter=.07, uvkeep=False, lm=None):
    """centred at the origin, L along x (grain), W along y, H along z."""
    b = min(bev, W * .3, H * .3); hw, hh = W / 2, H / 2
    def side(a0, a1): n = max(1, int(round(abs(a1 - a0) / sub))); return np.linspace(a0, a1, n + 1)
    Y = side(-hw + b, hw - b); Z = side(-hh + b, hh - b)
    pts, nrm = [], []
    for y in Y: pts.append((y, hh)); nrm.append((0, 1))
    for z in Z[::-1]: pts.append((hw, z)); nrm.append((1, 0))
    for y in Y[::-1]: pts.append((y, -hh)); nrm.append((0, -1))
    for z in Z: pts.append((-hw, z)); nrm.append((-1, 0))
    pts.append(pts[0]); nrm.append(nrm[0])
    pts, nrm = np.array(pts), np.array(nrm, float)
    per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    n = max(1, int(round((L - 2 * b) / sub)))
    X = np.concatenate([[-L / 2 + b], np.linspace(-L / 2 + b, L / 2 - b, n + 1)[1:]])
    P = np.zeros((len(X), len(pts), 3)); P[..., 0] = X[:, None]; P[..., 1:] = pts
    N = np.zeros_like(P); N[..., 1:] = nrm
    seed = rng.uniform(0, 60, 3)
    if wob: P[..., 1:] += N[..., 1:] * (fbm(P * np.array([2.2, 9, 9]) + seed, 2) * wob * 2)[..., None]
    if sag: P[..., 2] -= sag * (1 - (2 * P[..., 0] / L) ** 2)
    off = rng.random(2); g = rng.normal(1, jitter)
    tint = np.full(3, g) if tint is None else np.asarray(tint, float) * g
    # v is the grain direction in the wood scans
    UV = np.stack([np.broadcast_to(per, P.shape[:2]) * scale, np.broadcast_to(X[:, None], P.shape[:2]) * scale], -1) + off
    C = np.stack([np.broadcast_to(X[:, None], P.shape[:2]) + L / 2, np.broadcast_to(per, P.shape[:2])], -1)
    parts = [Part(P, N, wrap01(UV.reshape(-1, 2)), grid_faces(len(X), len(pts)), tint, C)]
    if caps:
        for sg in (-1, 1):
            m = len(pts) - 1; ring = P[0 if sg < 0 else -1, :m]; inn = ring.copy()
            inn[:, 0] = sg * L / 2; c = ring.mean(0); inn[:, 1:] = c[1:] + (ring[:, 1:] - c[1:]) * np.array([1 - b / hw, 1 - b / hh])
            cc = inn.mean(0, keepdims=True)
            Q = np.concatenate([ring, inn, cc]); nn = np.concatenate([np.concatenate([np.zeros((m, 1)), nrm[:m]], 1), np.tile([sg, 0, 0], (m + 1, 1))])
            i = np.arange(m); j = (i + 1) % m
            F = np.concatenate([np.stack([i, j, j + m], 1), np.stack([i, j + m, i + m], 1), np.stack([i + m, j + m, np.full(m, 2 * m)], 1)])
            if sg > 0: F = F[:, ::-1]
            uv = np.stack([Q[:, 1], Q[:, 2] * .3], -1) * scale + rng.random(2)
            parts.append(Part(Q, nn, wrap01(uv), F, tint * .8, np.stack([Q[:, 1] + hw + (L + .02 if sg < 0 else L + .04 + W), Q[:, 2] + hh], -1)))
    # fix winding from normals
    for p in parts: orient(p)
    if lm: one_chart(parts, lm)
    return parts

def orient(p):
    a, b, c = p.P[p.F[:, 0]], p.P[p.F[:, 1]], p.P[p.F[:, 2]]
    bad = (np.cross(b - a, c - a) * p.N[p.F].sum(1)).sum(1) < 0
    p.F[bad] = p.F[bad][:, ::-1]; return p

def xf(parts, R=None, t=None):
    for p in parts: p.xf(R, t)
    return parts

# ---------- turned and swept things ----------
def lathe(prof, seg=28, uv=(1.0, 1.0), tint=1.0, wob=0.0, caps=False):
    """prof: (r,z) from bottom outside to top (and down the inside if hollow)."""
    pr = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, seg + 1)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))])
    P = np.zeros((seg + 1, len(pr), 3)); r = pr[:, 0][None]
    if wob:
        s = rng.uniform(0, 60, 3); r = r * (1 + wob * fbm(np.stack([np.cos(a)[:, None] * np.ones(len(pr)), np.sin(a)[:, None] * np.ones(len(pr)), pr[:, 1][None] * 8 * np.ones((seg + 1, 1))], -1) + s, 2))
        r[-1] = r[0]
    P[..., 0] = np.cos(a)[:, None] * r; P[..., 1] = np.sin(a)[:, None] * r; P[..., 2] = pr[:, 1]
    rm = max(pr[:, 0].max(), 1e-3)
    UV = np.stack([np.broadcast_to((a / (2 * np.pi))[:, None] * np.ceil(2 * np.pi * rm * uv[0]), P.shape[:2]), np.broadcast_to(L * uv[1], P.shape[:2])], -1)
    p = surf(P.transpose(1, 0, 2)[:, :], UV.transpose(1, 0, 2), closed_v=True, flip=True); 
    t = np.asarray(tint, float); p.T[:] = t if t.ndim < 2 else np.repeat(t, seg + 1, 0)
    return p

def smooth_path(pts, n):
    pts = np.asarray(pts, float); m = len(pts); t = np.linspace(0, m - 1, n); i = np.clip(t.astype(int), 0, m - 2); f = (t - i)[:, None]
    g = lambda k: pts[np.clip(k, 0, m - 1)]
    p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2)
    return .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)

def path_frames(P):
    T = norm(np.gradient(P, axis=0)); up = np.array([0, 0, 1.]) if abs(T[0, 2]) < .9 else np.array([1., 0, 0])
    N = np.zeros_like(P); n = norm(up - T[0] * (up @ T[0])); 
    for i in range(len(P)):
        n = norm(n - T[i] * (n @ T[i])); N[i] = n
    return T, N, np.cross(T, N)

def sweep(path, r, seg=8, uv=(4.0, 4.0), tint=1.0, flat=1.0, cap=True):
    P = np.asarray(path, float); T, N, B = path_frames(P); r = np.broadcast_to(np.asarray(r, float), len(P)).copy()
    if cap:
        P = np.concatenate([P[:1], P, P[-1:]]); N = np.concatenate([N[:1], N, N[-1:]]); B = np.concatenate([B[:1], B, B[-1:]]); r = np.concatenate([[1e-5], r, [1e-5]])
    a = np.linspace(0, 2 * np.pi, seg + 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    Q = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] * flat + np.sin(a)[None, :, None] * B[:, None])
    UV = np.stack([np.broadcast_to(a / (2 * np.pi) * max(1, round(2 * np.pi * r.max() * uv[0])), Q.shape[:2]), np.broadcast_to(L[:, None] * uv[1], Q.shape[:2])], -1)
    p = surf(Q, UV, tint, closed_v=True, flip=False)
    c = np.repeat(P, seg + 1, 0); 
    if ((p.P - c) * p.N).sum() < 0: p.N *= -1; p.F = p.F[:, ::-1]
    return p

def rope(path, R, turns_per_m=14, strands=3, seg=6, uv=(30., 10.), tint=1.0, per=.004):
    """real laid rope: strands twisted round the path"""
    P = np.asarray(path, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = int(max(8, L[-1] / per)); s = np.linspace(0, L[-1], n); Q = np.stack([np.interp(s, L, P[:, k]) for k in range(3)], 1)
    T, N, B = path_frames(Q); out = []
    for k in range(strands):
        a = 2 * np.pi * (k / strands + s * turns_per_m)
        out.append(sweep(Q + R * .5 * (np.cos(a)[:, None] * N + np.sin(a)[:, None] * B), R * .56, seg, uv, tint))
    return out

def blob(rx, ry, rz, seg=20, rings=12, amp=.08, freq=1.6, uv=(4., 4.), tint=1.0, flatbottom=0.0):
    a = np.linspace(0, 2 * np.pi, seg + 1); b = np.linspace(-np.pi / 2 + .02, np.pi / 2 - .02, rings)
    aa, bb = np.meshgrid(a, b, indexing="ij"); d = np.stack([np.cos(bb) * np.cos(aa), np.cos(bb) * np.sin(aa), np.sin(bb)], -1)
    k = 1 + amp * fbm(d * freq + rng.uniform(0, 60, 3), 3) * 2; k[-1] = k[0]
    P = d * k[..., None] * np.array([rx, ry, rz])
    if flatbottom: P[..., 2] = np.maximum(P[..., 2], -rz * flatbottom)
    top = np.stack([P[..., 0] * uv[0], P[..., 1] * uv[1]], -1)
    p = surf(P.transpose(1, 0, 2), top.transpose(1, 0, 2) + rng.random(2), tint, closed_v=True, flip=True)
    p.UV = wrap01(p.UV); return p if ((p.P) * p.N).sum() > 0 else _flip(p)
def _flip(p): p.N *= -1; p.F = p.F[:, ::-1]; return p

def quad(P4, uv4, n, tint=1.0, sub=(1, 1), C=None):
    """bilinear patch; corners p00,p10,p11,p01"""
    P4 = np.asarray(P4, float); uv4 = np.asarray(uv4, float); u, v = np.meshgrid(np.linspace(0, 1, sub[0] + 1), np.linspace(0, 1, sub[1] + 1), indexing="ij")
    w = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], -1)
    P = w @ P4; UV = w @ uv4
    return orient(Part(P, np.broadcast_to(np.asarray(n, float), P.shape), UV, grid_faces(sub[0] + 1, sub[1] + 1), tint, None if C is None else w @ np.asarray(C, float)))
