"""What people wear on the head, and the edges of what they wear: a wound turban, a veil, necklines, and a rolled hem along every edge near the face."""
import numpy as np, trimesh
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import head, mannequin as MQ
from bust import unit, vnoise, _pack, _biggest
sm = head.sm


def _grid(nu, nv, wrap=True):
    i, j = np.meshgrid(np.arange(nu if wrap else nu - 1), np.arange(nv - 1), indexing='ij'); a = i * nv + j; b = ((i + 1) % nu) * nv + j; return np.vstack([np.c_[a.ravel(), b.ravel(), (a + 1).ravel()], np.c_[(a + 1).ravel(), b.ravel(), (b + 1).ravel()]])


def _outward(V, F, c):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return F if (n * (V[F].mean(1) - c)).sum() > 0 else F[:, ::-1]


def turban(M, B, colour, seed=1, low=0.):
    """A long cloth wound round the head: five turns that cross over the forehead, each lying on the last, and a soft crown."""
    g = np.random.default_rng(seed); u = B['u']; c = B['c']; r = B['r'] + .002; yF = M[10, 1] - .006 * u + low; yB = B['ear'][0][1] + .004 * u; na, nv = 150, 22; a = np.linspace(0, 2 * np.pi, na, endpoint=False); Vs, Fs, Cs, n = [], [], [], 0; colour = np.array(colour)
    turns = [(.020, .020, .012, .0245, .0050, .0125), (.030, .034, -.017, .0250, .0085, .0130), (.047, .050, .020, .0240, .0105, .0125), (.060, .070, -.016, .0230, .0110, .0115), (.071, .086, .010, .0200, .0090, .0100)]
    for j, (f, b, tilt, hw, off, bulge) in enumerate(turns):
        ph = g.uniform(-.5, .5); w = lambda k, s: np.interp(a, np.linspace(0, 2 * np.pi, k + 1), np.r_[(q := g.random(k)), q[:1]]) * s; y = (yF + yB) / 2 + (f + b) / 2 * u + ((yF + f * u) - (yB + b * u)) / 2 * np.cos(a) + tilt * u * np.sin(a + ph) + w(9, .005) - .0025
        q = np.clip((y - c[1]) / r[1], 0, .93); rho = np.sqrt(1 - q * q); P = np.c_[np.sin(a) * rho * r[0], y, c[2] + np.cos(a) * rho * r[2]]; N = unit(np.c_[P[:, 0] / r[0] ** 2, np.maximum(0, y - c[1]) / r[1] ** 2, (P[:, 2] - c[2]) / r[2] ** 2]); T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); S = unit(np.cross(N, T)); S = S * np.sign(S[:, 1:2]); h = (hw * u * (.88 + w(7, .26)))[:, None]
        p = np.r_[-.90, np.linspace(-1, 1, nv - 2), .90][None]; pl = p * 4.6 + ph * 4 + 1.6 * np.sin(a * 2 + ph)[:, None] * p + 1.1 * vnoise(np.stack([np.repeat(a[:, None] * .3, nv, 1), np.repeat(p, na, 0) * .3, np.full((na, nv), j * 1.)], -1).reshape(-1, 3), .25, seed).reshape(na, nv); depth = .0020 * (1 - 2 * np.abs(np.sin(pl))) * (1 - np.abs(p) ** 4) * (.6 + w(11, .8))[:, None]
        o = off * u + bulge * u * (1 - np.abs(p) ** 3.2) ** .55 + depth; o[:, 0] = o[:, -1] = off * u - .006; V = P[:, None] + S[:, None] * (p[..., None] * h[..., None]) + N[:, None] * o[..., None]; V = V.reshape(-1, 3); F = _outward(V, _grid(na, nv), c); Vs.append(V); Fs.append(F + n); n += len(V); Cs.append(np.clip(1 - .30 * sm(.15, 1., np.abs(np.sin(pl))) , 0, 1).ravel() * (1 + .05 * (g.random() - .5)))
    k = np.linspace(0, 1, 26); A, K = np.meshgrid(a, k, indexing='ij'); y0 = yF + (.046 + .016 * np.cos(A)) * u; q0 = np.clip((y0 - c[1]) / r[1], 0, .9); th = np.arcsin(q0) + (np.pi / 2 - np.arcsin(q0)) * K; sw = np.abs(np.sin(A * 4.5 + K * 3.2 + .8 * np.sin(A * 2))); o = (.007 + .013 * sm(.0, .4, K)) * u + .0028 * (1 - 2 * sw) * np.sin(np.pi * np.minimum(K * 1.3, 1)); V = np.stack([np.sin(A) * np.cos(th) * (r[0] + o), c[1] + np.sin(th) * (r[1] + o), c[2] + np.cos(A) * np.cos(th) * (r[2] + o)], -1).reshape(-1, 3); Vs.append(V); Fs.append(_outward(V, _grid(na, 26), c) + n); Cs.append(1 - .28 * sw.ravel())
    V, F, C = np.vstack(Vs), np.vstack(Fs), np.concatenate(Cs); return V, F, colour * (C * (1 + .10 * (vnoise(V, .03, 4) - .5) + .12 * (vnoise(V, .004, 5) - .5)))[:, None]


def cap(M, B, colour, seed=1, tall=1., tip=0., brim=.011):
    """A felt cap: a rounded crown, a little dented, and a rolled brim. tip: how far it runs up to a soft point that leans back."""
    u = B['u']; c = B['c']; r = B['r'] + .006; na, nk = 96, 34; a = np.linspace(0, 2 * np.pi, na, endpoint=False); yF, yB = M[10, 1] + .004 * u, B['ear'][0][1] + .024 * u; A, K = np.meshgrid(a, np.linspace(0, 1, nk), indexing='ij'); y0 = (yF + yB) / 2 + (yF - yB) / 2 * np.cos(A); q0 = np.clip((y0 - c[1]) / r[1], 0, .9); th = np.arcsin(q0) + (np.pi / 2 - np.arcsin(q0)) * K; n1 = vnoise(np.stack([np.sin(A), K, np.cos(A)], -1).reshape(-1, 3), .5, seed).reshape(A.shape) - .5; o = .004 * u + .006 * np.sin(np.pi * np.minimum(1, K * 1.6)) + .010 * n1 * np.sin(np.pi * np.clip(K, 0, 1) ** .7)
    V = np.stack([np.sin(A) * np.cos(th) * (r[0] + o), c[1] + np.sin(th) * (r[1] + o), c[2] + np.cos(A) * np.cos(th) * (r[2] + o)], -1); up = sm(.25, 1., K); V[..., 1] += up * (.028 * (tall - 1) + tip * up ** 2) ; V[..., 2] -= tip * .45 * up ** 3; V = V.reshape(-1, 3); F = _outward(V, _grid(na, nk), c); Vs, Fs, Cs = [V], [F], [np.ones(len(V)) * (1 - .10 * (n1.ravel() < -.12))]; n = len(V)
    if brim:
        P = V.reshape(na, nk, 3)[:, 0] + [0, .006, 0]; T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); O = unit((P - c) * [1, .15, 1]); S = np.cross(T, O); t = np.linspace(0, 2 * np.pi, 12, endpoint=False); rr = brim * u * (1 + .25 * (vnoise(P, .05, seed) - .5)); R = P[:, None] + O[:, None] * (np.cos(t)[None, :, None] * (rr * .62)[:, None, None] + .003) + S[:, None] * (np.sin(t)[None, :, None] * (rr * 1.15)[:, None, None]); Q = R.reshape(-1, 3); i, j = np.meshgrid(np.arange(na), np.arange(12), indexing='ij'); a_, b_, c_, d_ = i * 12 + j, i * 12 + (j + 1) % 12, ((i + 1) % na) * 12 + j, ((i + 1) % na) * 12 + (j + 1) % 12; f = np.vstack([np.c_[a_.ravel(), b_.ravel(), c_.ravel()], np.c_[b_.ravel(), d_.ravel(), c_.ravel()]]); fn = np.cross(Q[f[:, 1]] - Q[f[:, 0]], Q[f[:, 2]] - Q[f[:, 0]]); f = f if (fn * (Q[f].mean(1) - np.repeat(P, 12, 0)[f[:, 0]])).sum() > 0 else f[:, ::-1]; Vs.append(Q); Fs.append(f + n); Cs.append(np.full(len(Q), .93))
    V, F, C = np.vstack(Vs), np.vstack(Fs), np.concatenate(Cs); return V, F, np.array(colour) * (C * (1 + .14 * (vnoise(V, .03, 4) - .5) + .16 * (vnoise(V, .004, 5) - .5)))[:, None]


def helm(M, B, colour, seed=1):
    """A plain bronze cap that comes down over the ears and the nape, with a low ridge along the top and a rolled rim."""
    u = B['u']; c = B['c']; r = B['r'] + .010; na, nk = 120, 30; a = np.linspace(-np.pi, np.pi, na, endpoint=False); ey = B['ear'][0][1]; y0 = np.interp(np.abs(a), np.radians([0, 40, 62, 74, 105, 125, 180]), [M[10, 1] + .002, M[10, 1] - .006, M[10, 1] - .030, ey - .030, ey - .036, ey - .046, ey - .048]); y0 = gaussian_filter1d(y0, 2., mode='wrap'); A, K = np.meshgrid(a, np.linspace(0, 1, nk), indexing='ij'); q0 = np.clip((y0[:, None] - c[1]) / r[1], -.9, .9); th = np.arcsin(q0) + (np.pi / 2 - np.arcsin(q0)) * K; cs = np.where(th < 0, 1 - (1 - np.cos(th)) * .25, np.cos(th)); fl = .010 * sm(-.15, -.75, np.sin(th)) * sm(1.3, 2.4, np.abs(A)); ridge = .012 * np.exp(-(np.sin(A) * cs * r[0] / .0060) ** 2) * sm(.02, .3, K); o = .004 + fl + ridge
    V = np.stack([np.sin(A) * cs * (r[0] + o), c[1] + np.sin(th) * (r[1] + o), c[2] + np.cos(A) * cs * (r[2] + o)], -1); P = V[:, 0].copy(); V = V.reshape(-1, 3); F = _outward(V, _grid(na, nk), c); T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); O = unit((P - c) * [1, .1, 1]); S = np.cross(T, O); t = np.linspace(0, 2 * np.pi, 8, endpoint=False); Q = (P[:, None] + O[:, None] * np.cos(t)[None, :, None] * .0032 + S[:, None] * np.sin(t)[None, :, None] * .0032).reshape(-1, 3); i, j = np.meshgrid(np.arange(na), np.arange(8), indexing='ij'); a_, b_, c_, d_ = i * 8 + j, i * 8 + (j + 1) % 8, ((i + 1) % na) * 8 + j, ((i + 1) % na) * 8 + (j + 1) % 8; f = np.vstack([np.c_[a_.ravel(), b_.ravel(), c_.ravel()], np.c_[b_.ravel(), d_.ravel(), c_.ravel()]]); fn = np.cross(Q[f[:, 1]] - Q[f[:, 0]], Q[f[:, 2]] - Q[f[:, 0]]); f = f if (fn * (Q[f].mean(1) - np.repeat(P, 8, 0)[f[:, 0]])).sum() > 0 else f[:, ::-1]
    n = len(V); V = np.vstack([V, Q]); F = np.vstack([F, f + n]); return V, F, np.array(colour) * (.78 + .34 * vnoise(V, .022, seed) + .16 * (vnoise(V, .005, seed + 1) - .5))[:, None]


def clip(V, F, g, *more):
    """Cuts a cloth exactly along g = 0 and keeps g > 0: every triangle on the line is split, so the edge is as clean as scissors."""
    V = np.asarray(V, float); g = np.where(np.abs(g) < 1e-6, 1e-6, g); s = g[F] > 0; n = s.sum(1); A = [np.asarray(m, float) for m in more]; new, idx, count = {}, [], [len(V)]; keep = [F[n == 3]]
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in new: new[k] = count[0]; idx.append((a, b, g[a] / (g[a] - g[b]))); count[0] += 1
        return new[k]
    out = []
    for t, q, c in zip(F[(n > 0) & (n < 3)], s[(n > 0) & (n < 3)], n[(n > 0) & (n < 3)]):
        k = int(np.flatnonzero(q)[0]) if c == 1 else int(np.flatnonzero(~q)[0]); a, b, d = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; p, r = mid(a, b), mid(a, d)
        if c == 1: out.append([a, p, r])
        else: out += [[p, b, d], [p, d, r]]
    if out: keep.append(np.array(out))
    F = np.vstack(keep)
    if idx: i = np.array([(a, b) for a, b, _ in idx]); w = np.array([w for *_, w in idx]); mix = lambda X: np.concatenate([X, X[i[:, 0]] * (1 - w.reshape(-1, *[1] * (X.ndim - 1))) + X[i[:, 1]] * w.reshape(-1, *[1] * (X.ndim - 1))]); V = mix(V); A = [mix(a) for a in A]
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); return _pack(V, F[a > 1e-9], *A)


def veil(M, B, colour, seed=1, back=0.):
    """A veil laid loosely over the hair: an arch behind the hairline, down past the temples in front of the ears, folds that open towards the shoulders, and in under the wrap. back: how much further back the edge sits."""
    u = B['u']; c, r = B['c'], B['r']; f = MQ.Field([-.20, B['ny'] - .07, -.22], [.20, c[1] + r[1] + .05, .15], .0030); R = r + [.0065, .0055, .0095]; ey = B['e'][1]
    def ell(G): a = (G - c) / R; k0 = np.linalg.norm(a, axis=-1); return k0 * (k0 - 1) / (np.linalg.norm(a / R, axis=-1) + 1e-9)
    f.put(ell, c - R - .03, c + R + .03, .02); f.cap([0, ey - .006, c[2] - .006], [0, B['jy'] - .010, c[2] - .012], .0800 * u, .0880 * u, .035, (1, 1, 1.10)); f.cap([0, B['jy'] - .010, c[2] - .012], [0, B['ny'] - .04, -.050], .0890 * u, .118 * u, .04, (1, 1, .80)); V, F = f.mesh(); a = np.arctan2(V[:, 0], V[:, 2] - c[2]); N = head.normals(V, F)
    yT = M[10, 1] + .030 * u; tz = B['tz']; xm = B['fw'] + .008 * u; x = np.abs(V[:, 0] - .0025); arch = yT - (yT - ey - .010 * u) * np.clip(x / xm, 0, 1.05) ** 2.7; ys = np.array([B['ny'] - .07, B['ny'] + .02, M[152, 1], B['jy'], ey - .02, ey + .03 * u, yT]); zs = np.array([.034, .016, tz - .002, tz + .003, tz + .009 * u, tz + .016 * u, tz + .018 * u]) - back; zf = PchipInterpolator(ys, zs)(np.clip(V[:, 1], ys[0], ys[-1])); gap = np.maximum(V[:, 1] - arch, zf - V[:, 2])                # gap: how far behind the edge
    dn = sm(ey + .055, B['jy'] - .03, V[:, 1]); n1, n2 = vnoise(V, .055, seed) - .5, vnoise(V, .11, seed + 2) - .5; wv = a * 5.2 + .9 * np.sin(a * 2.3 + seed) + n1 * 2.2 + V[:, 1] * 5 * np.sign(a); fold = 1 - 2 * np.abs(np.sin(wv)) ** 1.4; long_ = 1 - 2 * np.abs(np.sin(np.maximum(gap, 0) / .021 + n1 * 1.8 + V[:, 0] * 9)) ** 1.5; top = np.exp(-np.maximum(gap, 0) / .055) * (1 - dn * .8); V = V + N * (.0095 * dn * fold * sm(.5, 1.1, np.abs(a)) + .0024 * top * long_ + .010 * n2 * (1 - top) + .006 * n1 + .0010 * (vnoise(V, .013, seed + 1) - .5))[:, None]
    wob = .0035 * (vnoise(np.c_[V[:, 1], V[:, 0], V[:, 0] * 0], .024, seed + 3) - .5); V, F, fold, long_, dn, top = clip(V, F, np.minimum(gap + wob, V[:, 1] - B['ny'] + .016), fold, long_, dn, top); m = trimesh.Trimesh(V, F, process=False); cc = max(trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(F))), key=len); V, F, fold, long_, dn, top = _pack(V, F[cc], fold, long_, dn, top)
    V = smooth_edge(V, F); return V, F, np.array(colour) * (1 - .20 * dn * (1 - fold) / 2 - .12 * top * (1 - long_) / 2 + .12 * (vnoise(V, .03, 4) - .5) + .10 * (vnoise(V, .004, 5) - .5))[:, None]


def smooth_edge(V, F, n=40, reach=.012, where=None):
    """The edge runs in one long line; what is beside it follows."""
    from scipy.spatial import cKDTree
    V = V.copy(); D = np.zeros_like(V); ids = []
    for l in head.order_loop(F, None):
        if len(l) < 12: continue
        P = V[l]; Q = gaussian_filter1d(P, 5., axis=0, mode='wrap'); D[l] = (Q - P) * (1. if where is None else gaussian_filter1d(where(P).astype(float), 4., mode='wrap')[:, None]); ids += list(l)
    if not ids: return V
    d, i = cKDTree(V[ids]).query(V, 5); w = np.exp(-(d / reach) ** 2) + 1e-9; return V + np.einsum('ij,ijk->ik', w, D[np.array(ids)][i]) / w.sum(1, keepdims=True) * np.exp(-(d[:, :1] / reach) ** 2)


def rolled(V, F, C, r=.0042, where=None, seed=1, step=.0095):
    """A thick rolled hem along the edges of a cloth. Returns V, F, colours, or None."""
    N = head.normals(V, F); Vs, Fs, Cs, n = [], [], [], 0
    for l in head.order_loop(F, None):
        P = V[l]; ln = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum()
        if ln < .20: continue
        ok = np.ones(len(l), bool) if where is None else where(P)
        if ok.mean() < .05: continue
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]; m = max(12, int(ln / step)); q = np.linspace(0, ln, m, endpoint=False); at = lambda A: np.stack([np.interp(q, t, np.r_[A[:, k], A[0, k]]) for k in range(A.shape[1])], 1); K = at(ok[:, None].astype(float))[:, 0] > .5; Pq = gaussian_filter1d(at(P), 1.2, axis=0, mode='wrap'); Nq = unit(gaussian_filter1d(at(N[l]), 2., axis=0, mode='wrap')); Cq = at(C[l]); T = unit(np.roll(Pq, -1, 0) - np.roll(Pq, 1, 0)); Nq = unit(Nq - T * (Nq * T).sum(1, keepdims=True)); S = np.cross(T, Nq); rr = r * (.82 + .36 * vnoise(Pq, .02, seed)); s = 6; th = np.linspace(0, 2 * np.pi, s, endpoint=False); cen = Pq - Nq * (rr * .55)[:, None]; R = cen[:, None] + (Nq[:, None] * np.cos(th)[None, :, None] + S[:, None] * np.sin(th)[None, :, None]) * rr[:, None, None]; Vq = R.reshape(-1, 3); i, j = np.meshgrid(np.arange(m), np.arange(s), indexing='ij'); a, b, c, d = i * s + j, i * s + (j + 1) % s, ((i + 1) % m) * s + j, ((i + 1) % m) * s + (j + 1) % s; good = (K & np.roll(K, -1))[i.ravel()]; f = np.vstack([np.c_[a.ravel(), b.ravel(), c.ravel()][good], np.c_[b.ravel(), d.ravel(), c.ravel()][good]])
        if not len(f): continue
        fn = np.cross(Vq[f[:, 1]] - Vq[f[:, 0]], Vq[f[:, 2]] - Vq[f[:, 0]]); f = f if (fn * (Vq[f].mean(1) - cen[f[:, 0] // s])).sum() > 0 else f[:, ::-1]; Vs.append(Vq); Fs.append(f + n); n += len(Vq); Cs.append(np.repeat(Cq, s, 0) * (.92 + .16 * vnoise(Vq, .006, 3))[:, None])
    if not Vs: return None
    return _pack(np.vstack(Vs), np.vstack(Fs), np.vstack(Cs))


def settle(V, h):
    """The cloth was draped on a body with too high a chest: near the neck it comes down onto the real one."""
    y0 = .755 * h; c = .60 + .16 * sm(.07, .17, np.abs(V[:, 0])); V = V.copy(); up = V[:, 1] > y0; V[up, 1] = y0 + (V[up, 1] - y0) * c[up]; return V


def beneath(P, V, F, gap=.0065, rounds=6):
    """Strands stay under the cloth that covers them."""
    from scipy.spatial import cKDTree
    N = head.normals(V, F); t = cKDTree(V)
    for _ in range(rounds): d, i = t.query(P, 5); sd = np.einsum('ijk,ijk->ij', P[:, None] - V[i], N[i]).max(1); P = P - N[i[:, 0]] * np.where(d[:, 0] < .03, np.clip(sd + gap, 0, .02), 0)[:, None]
    return P


def collar(V, F, nr, cloth, B):
    """The neck goes down inside the opening of the clothes: nothing of the shoulders' skin may rise over the edge or stand outside it. Returns V and which faces go."""
    lv, lf = cloth[1], cloth[2]; loops = [l for l in head.order_loop(lf, None) if len(l) > 40]; l = min(loops, key=lambda l: abs(np.hypot(lv[l][:, 0], lv[l][:, 2] + .045).mean() - .085) + abs(lv[l][:, 1].mean() - B['ny'] - .02)); P = lv[l]; n = 72; pa = np.arctan2(P[:, 0], P[:, 2] + .045); pr = np.hypot(P[:, 0], P[:, 2] + .045); g = (np.arange(n) + .5) / n * 2 * np.pi - np.pi; W = np.exp(-(np.angle(np.exp(1j * (g[:, None] - pa[None]))) / .10) ** 2) + 1e-12; re = (W @ pr) / W.sum(1); ye = (W @ P[:, 1]) / W.sum(1)
    at = lambda T, a: np.interp(a, g, T, period=2 * np.pi); a = np.arctan2(V[:, 0], V[:, 2] + .045); r = np.hypot(V[:, 0], V[:, 2] + .045); R = at(re, a); low = V[:, 1] < B['ny'] + .11; ring = low & (np.abs(r - R) < .010); top = np.array([np.max(np.where(ring & (np.abs(np.angle(np.exp(1j * (a - q)))) < .16), V[:, 1], -9)) for q in g]); top = np.where(top < 0, ye - .006, top); need = np.maximum(0, top - ye + .007); need = gaussian_filter1d(need, 1.5, mode='wrap'); w = sm(.050, 1., r / np.maximum(R, .06) * 1.) if False else np.clip((r - .046) / np.maximum(R - .046, .012), 0, 1.6); w = w * w * (3 - 2 * np.minimum(w, 1)); d = at(need, a) * w * np.where(np.abs(a) < .9, sm(B['ny'] + .055, B['ny'] + .020, V[:, 1]) * sm(R + .030, R + .008, r), sm(B['ny'] + .115, B['ny'] + .06, V[:, 1])); d[:nr] = 0; V = V.copy(); V[:, 1] -= d
    out = low & (r > R + .010) & (V[:, 1] < B['ny'] + np.where(np.abs(a) < .9, .030, .085)); print('   collar', re.min().round(3), re.max().round(3), 'skin lowered up to', need.max().round(3)); return V, out[F].any(1)


def one_sleeve(V, F, arm, low):
    """Only the sleeve itself goes with the arm: no stray fold of the robe that happens to lie near it."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    arm = arm * sm(low - .02, low + .04, V[:, 1]); e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); out = np.where(np.abs(arm) < .25, arm, 0.)
    for s in (1, -1):
        m = arm * s >= .25; k = e[m[e].all(1)]
        if not len(k): continue
        _, lab = connected_components(sp.coo_matrix((np.ones(len(k)), (k[:, 0], k[:, 1])), (len(V), len(V))), False); c = np.bincount(lab[m]); out = np.where(m & (lab == c.argmax()), arm, out)
    return out


def calm(V, F, far=.022, rounds=6):
    """A point that some push has thrown far from its neighbours goes back among them."""
    E = trimesh.Trimesh(V, F, process=False).edges_unique; deg = np.bincount(E.ravel(), minlength=len(V))[:, None] + 1e-9; V = V.copy()
    for _ in range(rounds):
        acc = np.zeros_like(V); np.add.at(acc, E[:, 0], V[E[:, 1]]); np.add.at(acc, E[:, 1], V[E[:, 0]]); m = acc / deg; d = np.linalg.norm(V - m, axis=1); lim = np.minimum(far, 6 * np.median(d) + .004); bad = d > lim
        if not bad.any(): break
        V[bad] = m[bad]
    return V


def lie_down(V, F, SV, SF, B, gap):
    """Round the neck a garment lies on the shoulders: folds that stand higher than gap sink most of the way."""
    from scipy.spatial import cKDTree
    k = (SV[:, 1] < B['ny'] + .05) & (np.hypot(SV[:, 0], SV[:, 2] + .045) > .045); N = head.normals(SV, SF)[k]; P = SV[k]; d, i = cKDTree(P).query(V, 4); h = np.einsum('ijk,ijk->ij', V[:, None] - P[i], N[i]).mean(1); r = np.hypot(V[:, 0], V[:, 2] + .045); w = sm(B['ny'] - .15, B['ny'] - .08, V[:, 1]) * sm(.27, .20, r) * (d[:, 0] < .12); n = unit(N[i].mean(1)); E = trimesh.Trimesh(V, F, process=False).edges_unique; dn = np.maximum(0, h - gap) * .85 * w; deg = np.bincount(E.ravel(), minlength=len(V)) + 1e-9
    for _ in range(4): a = np.zeros(len(V)); np.add.at(a, E[:, 0], dn[E[:, 1]]); np.add.at(a, E[:, 1], dn[E[:, 0]]); dn = np.maximum(dn * .5 + a / deg * .5, 0)
    V = V - n * dn[:, None]; w = w[:, None] * .75; deg = deg[:, None]
    for _ in range(14): a = np.zeros_like(V); np.add.at(a, E[:, 0], V[E[:, 1]]); np.add.at(a, E[:, 1], V[E[:, 0]]); V = V + w * (a / deg - V)
    return V


def patch(V, F, arm, longest=.40):
    """Small holes in a cloth are darned: each is closed from its middle, and the place is made smooth."""
    N = head.normals(V, F); V = list(V); arm = list(arm); add = []
    for l in head.order_loop(F, None):
        P = np.array([V[i] for i in l]); ln = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum()
        if len(l) < 3 or ln > longest: continue
        c = P.mean(0); ring = list(l); a_ = float(np.mean([arm[i] for i in l])); n = len(l)
        for t in (.62, .28) if ln > .05 else (): k = len(V); V += list(c + (P - c) * t); arm += [a_] * n; add += [[ring[i], ring[(i + 1) % n], k + i] for i in range(n)] + [[ring[(i + 1) % n], k + (i + 1) % n, k + i] for i in range(n)]; ring = list(range(k, k + n))
        k = len(V); V.append(c); arm.append(a_); add += [[ring[i], ring[(i + 1) % n], k] for i in range(n)]; q = np.array(add[-n:]); W = np.array(V); nn = np.cross(W[q[:, 1]] - W[q[:, 0]], W[q[:, 2]] - W[q[:, 0]]).sum(0)
        if nn @ N[l].sum(0) < 0: m = n * (5 if ln > .05 else 1); add[-m:] = [x[::-1] for x in add[-m:]]
    return np.array(V), np.vstack([F, np.array(add)]) if add else F, np.array(arm)


def armhole(V, F, arm, L):
    """Where the wrap is torn open under an arm it gets a clean oval opening."""
    y0, zs = L['shoulder'][1] - .245, L['shoulder'][2]
    for s in (1, -1):
        ed = [i for l in head.order_loop(F, None) for i in l]; P = V[ed]; near = (P[:, 0] * s > .09) & (np.abs(P[:, 1] - y0) < .11) & (np.abs(P[:, 2] - zs) < .10)
        if near.sum() < 12: continue
        g = np.hypot((V[:, 1] - y0) / .150, (V[:, 2] - zs - .012) / .084) - 1; g = np.where((V[:, 0] * s > .07) & (arm * s < .45), g * .06, .06); V, F, arm = clip(V, F, g, arm); m = trimesh.Trimesh(V, F, process=False); cc = [c for c in trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(F))) if len(c) > 600]; V, F, arm = _pack(V, F[np.concatenate(cc)], arm); print('   armhole', s, near.sum())
    return V, F, arm


def lie(V, arm, y0, y1):
    """No fold pinched by the hanging arm may stand off the waist once the arm is raised."""
    x = np.abs(V[:, 0]); body = (np.abs(arm) < .3) & (x > .09); ys = np.arange(y0 - .06, y1 + .06, .02); X = np.array([np.percentile(x[body & (np.abs(V[:, 1] - y) < .025)], 50) if (body & (np.abs(V[:, 1] - y) < .025)).sum() > 20 else np.nan for y in ys]); X = np.interp(ys, ys[np.isfinite(X)], X[np.isfinite(X)]); X = gaussian_filter1d(np.minimum(X, np.median(X) * 1.12), 2.) + .012
    lim = np.interp(V[:, 1], ys, X); w = sm(y0 - .06, y0, V[:, 1]) * sm(y1 + .06, y1, V[:, 1]) * sm(.35, .15, np.abs(arm)); nx = np.where(x > lim, lim + (x - lim) * .16, x); V = V.copy(); V[:, 0] = np.sign(V[:, 0]) * (x + (nx - x) * w); return V


def clear(V, SV, B):
    """The opening of a garment is never narrower than the neck that comes out of it."""
    q = SV[(SV[:, 1] > B['ny'] + .055) & (SV[:, 1] < B['ny'] + .085)]; c = np.array([0, -.045]); f = lambda P: (np.arctan2(P[:, 0], P[:, 2] - c[1]), np.hypot(P[:, 0], P[:, 2] - c[1])); a, r = f(q); n = 48; g = (np.arange(n) + .5) / n * 2 * np.pi - np.pi; R = np.array([np.median(r[np.abs(np.angle(np.exp(1j * (a - k)))) < .15]) for k in g]); R = gaussian_filter1d(R, 1., mode='wrap'); va, vr = f(V); lim = np.interp(va, g, R, period=2 * np.pi) + .009; w = sm(B['ny'] - .035, B['ny'] - .005, V[:, 1]) * (V[:, 1] < B['jy'] + .02); nr = np.where(vr < lim + .02, np.maximum(vr, lim + (vr - lim + .035) * (.02 / .055) if False else lim + .02 * np.clip((vr - lim + .035) / .055, 0, 1)), vr); k = 1 + (nr / np.maximum(vr, 1e-4) - 1) * w; V = V.copy(); V[:, 0] *= k; V[:, 2] = c[1] + (V[:, 2] - c[1]) * k; return V


def slimmer(V, L, w, k=.20):
    """The top of a sleeve lies on the arm, it does not stand off it like a ball."""
    s = np.sign(V[:, :1]); A, E = np.array(L['shoulder']), np.array(L['elbow']); d = unit(E - A); q = V * np.c_[s, s * 0 + 1, s * 0 + 1] - A; t = q @ d; r = q - t[:, None] * d; f = 1 - k * np.clip(w, 0, 1) * sm(.30, .12, t) * sm(-.10, -.02, t) * sm(.055, .085, np.linalg.norm(r, axis=1)); r = r * f[:, None]; return (A + t[:, None] * d + r) * np.c_[s, s * 0 + 1, s * 0 + 1]


def neckline(V, F, B, front, side, back, wide=.112, arm=None):
    """Opens the neck of a garment: everything above a line that is low in front and higher at the nape goes."""
    a = np.abs(np.arctan2(V[:, 0], V[:, 2] + .045)); r = np.hypot(V[:, 0], V[:, 2] + .045); y = PchipInterpolator([0, .55, 1.35, 2.2, np.pi], [front, front + (side - front) * .30, side, side + (back - side) * .6, back])(a); arm = np.zeros(len(V)) if arm is None else arm
    V, F, arm = clip(V, F, np.where(r < wide + .06, y + 1.9 * np.maximum(0, r - .098) - V[:, 1], 1.), arm); m = trimesh.Trimesh(V, F, process=False); cc = [c for c in trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(F))) if len(c) > 400]; V, F, arm = _pack(V, F[np.concatenate(cc)], arm); return smooth_edge(V, F), F, arm


def scales(V, arm, L, m):
    """Where a point lies among rows of scales that hang one over the next: which row and column, how far below the row above, and whether the coat covers it."""
    s = m.get('size', .034); A, E = np.array(L['shoulder']), np.array(L['elbow']); d = unit(E - A); e1 = unit(np.cross(d, [0, 0, 1.])); e2 = np.cross(d, e1); k = np.where(V[:, :1] < 0, -1., 1.) * [1, 0, 0] + [0, 1, 1]; q = V * k - A; on = np.abs(arm) > .45
    u = np.where(on, np.arctan2(q @ e1, q @ e2) * .080, np.arctan2(V[:, 0], V[:, 2] + .03) * .19) / s; v = np.where(on, -(q @ d), V[:, 1]) / (s * .80); own = np.full(len(V), -999.); col = np.zeros(len(V)); up = np.zeros(len(V)); mid = np.zeros(len(V)); low = np.zeros(len(V))
    for r in (np.floor(v) - 1, np.floor(v)):
        c = u + .5 * (r % 2); x = (c - np.floor(c)) * 2 - 1; edge = r + .62 * np.abs(x) ** 2.4; x1 = (u + .5 * ((r + 1) % 2)); x1 = (x1 - np.floor(x1)) * 2 - 1; hit = v >= edge
        own = np.where(hit, r, own); col = np.where(hit, np.floor(c), col); up = np.where(hit, r + 1 + .62 * np.abs(x1) ** 2.4 - v, up); low = np.where(hit, v - edge, low); mid = np.where(hit, x, mid)
    return own, col, up, low, mid, on | (own * s * .80 > m['low'])
def bronze(V, arm, L, m):
    """The colour of the coat at each point: a dark line under each row, a worn bright lip, no two scales quite alike."""
    own, col, up, low, mid, keep = scales(V, arm, L, m); g = np.sin(own * 12.9898 + col * 78.233) * 43758.5453; g = g - np.floor(g)
    tone = (.80 + .30 * g) * (1 - .62 * sm(.24, .02, up)) * (1 - .30 * sm(.86, 1., np.abs(mid)) * sm(.5, .9, low)) * (1 + .24 * sm(.20, .04, low)) * (.90 + .20 * vnoise(V, .05, 7)); return np.array(m['colour']) * tone[:, None], keep
def mail(V, F, C, arm, L, m):
    """A coat of bronze scales (1 Samuel 17:5) over the tunic. m: colour, size of a scale, low: where the coat ends. Returns V, colours, kinds."""
    N = head.normals(V, F); c, keep = bronze(V, arm, L, m); low = scales(V, arm, L, m)[3]
    return V + N * ((.0085 + .0050 * (1 - np.clip(low, 0, 1))) * keep)[:, None], np.where(keep[:, None], c, C), np.where(keep, 3., 1.)
