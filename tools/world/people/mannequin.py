"""A well-proportioned body in the shared A-pose, from distance fields: what the clothes are draped on. Hands and sandalled feet are made finer, on their own."""
import numpy as np
from skimage.measure import marching_cubes
import fast_simplification, skel
from arms import arm
from head import normals
KIND = {'man': dict(h=1.72, sh=.192, chest=.150, waist=.132, hip=.158, belly=.0, limb=1.), 'woman': dict(h=1.6, sh=.168, chest=.128, waist=.112, hip=.160, belly=.0, limb=.87), 'heavy': dict(h=1.71, sh=.197, chest=.168, waist=.178, hip=.180, belly=.05, limb=1.12), 'giant': dict(h=1.72, sh=.222, chest=.176, waist=.158, hip=.170, belly=.0, limb=1.22), 'old': dict(h=1.66, sh=.176, chest=.130, waist=.122, hip=.148, belly=.0, limb=.86)}


def marks(k):
    K = KIND[k]; h = K['h']; s = h / 1.72; S = np.array([K['sh'], .826 * h, -.012]); d = np.array([np.sin(.50), -np.cos(.50), 0.]); E = S + d * .285 * s + [0, 0, -.012]; d2 = np.array([np.sin(.44), -np.cos(.44), .10]); d2 /= np.linalg.norm(d2); W = E + d2 * .245 * s
    L = dict(hip=[.092 * s, .528 * h, 0], knee=[.098 * s, .285 * h, .012], ankle=[.102 * s, .048 * h, -.022], neck=[0, .853 * h, -.022], head=[0, .905 * h, -.004], jaw=[0, .925 * h, .012], chin=[0, .877 * h, .085], top=[0, h, 0], shoulder=S.tolist(), elbow=E.tolist(), wrist=W.tolist(), knuckle=(W + d2 * .088 * s).tolist(), tip=(W + d2 * .175 * s).tolist(), hem=.07 * h, rad=[.2, .3], beard=0.)
    n = np.array([-d[1], d[0]]); off = .075 * s; pt = lambda p, o: [float(p[0] - n[0] * o), float(p[1] - n[1] * o)]
    L['gap'] = [[S[0] * .80, S[1] + .12 * s], pt(S + d * .10 * s, off), pt(E, off), pt(W, off * 1.0), [float(W[0] - .02), -.1]]; return L


class Field:
    def __init__(s, lo, hi, h): s.lo, s.h = np.array(lo, float), h; s.n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1; s.D = np.full(s.n, .5, 'f4')
    def put(s, f, lo, hi, k=.02, cut=False):
        a = np.clip(((np.array(lo) - s.lo) / s.h).astype(int), 0, s.n - 1); b = np.clip(np.ceil((np.array(hi) - s.lo) / s.h).astype(int) + 1, 1, s.n); sl = tuple(slice(x, y) for x, y in zip(a, b)); G = np.stack(np.meshgrid(*[s.lo[i] + s.h * np.arange(a[i], b[i]) for i in range(3)], indexing='ij'), -1); d = f(G); D = s.D[sl]
        if cut: s.D[sl] = np.maximum(D, -d); return
        u = np.clip(.5 + .5 * (D - d) / k, 0, 1); s.D[sl] = D + (d - D) * u - k * u * (1 - u)
    def cap(s, a, b, ra, rb, k=.02, sq=(1, 1, 1)):
        a, b, sq = np.array(a, float), np.array(b, float), np.array(sq, float); m = max(ra, rb) * sq.max() + k * 1.5
        def f(G): q = (G - a) / sq; v = (b - a) / sq; t = np.clip((q @ v) / (v @ v + 1e-12), 0, 1); return (np.linalg.norm(q - t[..., None] * v, axis=-1) - (ra + (rb - ra) * t)) * sq.min()
        s.put(f, np.minimum(a, b) - m, np.maximum(a, b) + m, k)
    def mesh(s, tris=None):
        V, F, _, _ = marching_cubes(s.D, 0, spacing=(s.h,) * 3); V = V + s.lo
        if tris and len(F) > tris: V, F = fast_simplification.simplify(V.astype('f4'), F.astype('i4'), target_count=tris)
        V, F = np.asarray(V, float), np.asarray(F, int); N = normals(V, F); g = lambda p: s.D[tuple(np.clip(((p - s.lo) / s.h).round().astype(int), 0, s.n - 1).T)]
        return (V, F[:, ::-1]) if np.mean(g(V + N * s.h * 2) - g(V - N * s.h * 2)) < 0 else (V, F)


def torso(f, L, K, ease=0., k=.05):
    """Chest, waist, hips as stacked ellipses, joined smoothly. ease: extra room for cloth."""
    h = K['h']; hy = L['hip'][1]; e = ease
    f.cap([-.055, .775 * h, -.012], [.055, .775 * h, -.012], K['chest'] + e, K['chest'] + e, k, (1, 1.15, .74)); f.cap([0, .66 * h, -.004], [0, .60 * h, -.002], K['waist'] + e, K['waist'] + .01 + e, k, (1.08, 1, .80))
    f.cap([-.03, hy + .015, -.008], [.03, hy + .015, -.008], K['hip'] - .015 + e, K['hip'] - .015 + e, k, (1.02, 1, .80))
    if K['belly']: f.cap([0, .60 * h, .05], [0, .64 * h, .045], .12 + e + K['belly'], .11 + e + K['belly'], k, (1.05, 1, .8))
    for s in (1, -1): f.cap([.03 * s, .845 * h, -.022], [K['sh'] * s, .826 * h, -.012], .05 + e * .4, .052 + e * .4, .04)


def solid_wrap(L, K, hem, flare, arms=(1,), arm_to=.95):
    """The room inside a long woollen wrap: all round the body, over the chosen arms (+1 left, -1 right) as far as arm_to of the way to the elbow."""
    h = K['h']; f = Field([-.75, min(-.05, hem - .55), -.46], [.75, h + .1, .46], .012); torso(f, L, K, .046, .06); hy = L['hip'][1]; r = K['hip'] + .046; f.cap([0, hy, 0], [0, hem - .10, 0], r, r + flare, .05, (1.04, 1, .88)); m = np.array([-1, 1, 1])
    for s in arms: S, E = [np.array(L[n]) * (m if s < 0 else 1) for n in ('shoulder', 'elbow')]; f.cap(S, S + (E - S) * (arm_to + .25), .090, .112, .07)
    f.cap([0, .845 * h, -.02], [0, .875 * h, -.012], .085, .078, .05); return f.mesh()


def body(kind):
    L = marks(kind); K = KIND[kind]; h = K['h']; f = Field([-.75, -.02, -.3], [.75, h + .05, .3], .006); torso(f, L, K); l = K['limb']; f.cap([0, .83 * h, -.022], [0, .90 * h, -.002], .056 * l ** .5, .052 * l ** .5, .03); f.cap([0, .925 * h, .012], [0, .952 * h, -.012], .068, .085, .03, (.92, 1.05, 1.08)); m = np.array([-1, 1, 1])
    for s in (1, -1):
        g = lambda n: np.array(L[n]) * (m if s < 0 else 1); S, E, W, H, Kn, A = map(g, ('shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle')); f.cap(S, E, .050 * l, .038 * l, .03); f.cap(E, W, .038 * l, .025 * l, .02); f.cap(H - [.0, .02, 0], Kn, .080 * l, .050 * l, .03); f.cap(Kn, A, .048 * l, .034 * l, .02); f.cap(Kn + (A - Kn) * .28 - [0, 0, .018], Kn + (A - Kn) * .5 - [0, 0, .012], .036 * l, .026 * l, .02)
    return L, *f.mesh(24000)


def foot(L, side, s=1.):
    """A bare foot with toes on a leather sole, straps over it. Returns V, F, leather mask."""
    A = np.array(L['ankle']) * ([-1, 1, 1] if side < 0 else 1); x0, z0 = A[0], A[2]; f = Field([x0 - .09, -.005, z0 - .09], [x0 + .09, .34, z0 + .24], .0032); P = lambda x, y, z: [x0 + x * side * s, y * s, z0 + z * s]
    f.cap(P(0, .32, .012), P(0, .085, 0), .046 * s, .033 * s, .01); f.cap(P(0, .045, -.022), P(.004, .06, .03), .031 * s, .033 * s, .025); f.cap(P(-.004, .058, .03), P(-.012, .034, .125), .033 * s, .021 * s, .025, (1.05, 1, 1)); f.cap(P(.012, .040, .03), P(.026, .028, .105), .026 * s, .019 * s, .025)
    for x, z, r, ln in ((-.026, .148, .0130, .038), (-.004, .152, .0098, .032), (.013, .146, .0092, .028), (.028, .136, .0088, .025), (.041, .122, .0084, .021)): f.cap(P(x * .92, .026, z - .035), P(x, .0205, z - .006), r * 1.05 * s, r * s, .008); f.cap(P(x, .0205, z - .006), P(x, .0165, z + ln * .35), r * s, r * .92 * s, .003)
    skin = f.D.copy(); g = Field([x0 - .09, -.005, z0 - .09], [x0 + .09, .34, z0 + .24], .0032)
    def sole(G): u = (G[..., 2] - (z0 - .055 * s)) / (.225 * s); hw = np.interp(u, [0, .12, .4, .72, .9, 1], np.array([.012, .031, .032, .046, .040, .015]) * s); cx = x0 + side * s * np.interp(u, [0, .4, .75, 1], [0, .006, .008, -.012]); return np.maximum(np.maximum(np.abs(G[..., 0] - cx) - hw, np.abs(G[..., 1] - .0055) - .0055), np.abs(u - .5) * .225 * s - .1125 * s)
    g.put(sole, [x0 - .09, -.005, z0 - .09], [x0 + .09, .03, z0 + .24], .002)
    grid = np.stack(np.meshgrid(*[f.lo[i] + f.h * np.arange(f.n[i]) for i in range(3)], indexing='ij'), -1); band = lambda n, c, w: np.abs((grid - np.array(P(*c))) @ (np.array(n, float) * [side, 1, 1] / np.linalg.norm(n))) - w
    for n, c, w, top in (([0, .35, 1], (0, .03, .10), .0085, .1), ([0, -.75, 1], (0, .075, .03), .0075, .13), ([0, 1, .12], (0, .098, 0), .007, .2)): g.D = np.minimum(g.D, np.maximum(np.maximum(skin - .0036, band(n, c, w)), grid[..., 1] - top * s))
    f.D = np.minimum(skin, g.D); V, F = f.mesh(3600); i = tuple(np.clip(((V - f.lo) / f.h).round().astype(int), 0, f.n - 1).T); return V, F, g.D[i] < skin[i]


def hands(L, limb, s, slim=1., marks=None):
    from hand import grown
    out = []
    for side in (1, -1):
        m = np.array([side, 1, 1]); W, E = np.array(L['wrist']) * m, np.array(L['elbow']) * m; fd = W - E; fd = fd / np.linalg.norm(fd); V, F, info = grown(W, E, np.array([-.88, -.40, -.12]) * m, fd + np.array([0, 0, .06]), -side, [.40, .46, .52, .62] if side > 0 else [.46, .50, .60, .70], .30, scale=s, slim=slim)
        if marks is not None: marks['L' if side > 0 else 'R'] = info
        out.append((V, F, np.tile([.5, .5, .5], (len(V), 1))))
    return out


def solid_tunic(L, K, hem, flare, sleeve_r=.075, arm_to=1., ease=.022):
    """The room inside a tunic: where the cloth starts before it falls."""
    h = K['h']; f = Field([-.8, min(-.05, hem - .55), -.45], [.8, h, .45], .012); torso(f, L, K, ease, .06); hy = L['hip'][1]; r = K['hip'] + ease; f.cap([0, hy, 0], [0, hem - .06, .0], r, r + flare, .05, (1.04, 1, .84)); m = np.array([-1, 1, 1])
    for s in (1, -1): S, E, W = [np.array(L[n]) * (m if s < 0 else 1) for n in ('shoulder', 'elbow', 'wrist')]; T = E + (W - E) * arm_to; f.cap(S, E, .044 + ease, sleeve_r, .05); f.cap(E, T + (T - E) * .12, sleeve_r, sleeve_r * 1.12, .03)
    return f.mesh()


def solid_shawl(L, K, low):
    h = K['h']; f = Field([-.75, .2, -.42], [.75, h + .1, .42], .012); torso(f, L, K, .040, .06); m = np.array([-1, 1, 1])
    for s in (1, -1): S, E = [np.array(L[n]) * (m if s < 0 else 1) for n in ('shoulder', 'elbow')]; f.cap(S, S + (E - S) * .95, .092, .115, .07)
    f.cap([0, .845 * h, -.02], [0, .875 * h, -.012], .085, .078, .05); return f.mesh()
