"""the limestone outcrop with the shepherds' cave: a solid described by formulas, turned into a mesh with surface nets -> public/world/land/cave.bin (u16 verts...). .venv/bin/python tools/world/land/rocks.py"""
import pathlib, struct
import numpy as np
from scipy.ndimage import map_coordinates as mc
OUT = pathlib.Path(__file__).resolve().parents[3] / "public/world/land"; ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
def noise3(P, wl, seed): r = np.random.default_rng(seed); g = r.standard_normal((40, 40, 40)); return mc(g, [(P[i] / wl * 2 + 11.3 * (i + 1)) % 40 for i in range(3)], order=1, mode="grid-wrap") * 1.6
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def sdf(U, Y, V):
    """u towards the fire, y up, v to the side; the mouth is at u = 0"""
    P = (U, Y, V); w = noise3(P, 6, 1); e = lambda c, r: (np.sqrt(((U - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((V - c[2]) / r[2]) ** 2) - 1) * min(r)
    d = smin(e((-6.2, .4, -.5), (6.6, 3.7, 6.2)), e((-7.5, .2, 5.6), (5.2, 2.5, 4.6)), 1.4); d = smin(d, e((-5.5, -.2, -6.6), (3.8, 2.1, 3.0)), .9); d = smin(d, e((-1.6, -.4, 4.4), (1.8, 1.5, 1.5)), .4); d += .42 * w + .20 * noise3(P, 2.4, 2) + .07 * noise3(P, 1.1, 12)
    y = Y + .28 * noise3((U, Y * .3, V), 5, 3) + V * .04; b = y / .62; f = b - np.floor(b); lay = np.floor(b); r = np.random.default_rng(5).random(64); d += .25 * (r[(lay.astype(int) + 20) % 64] - .5) + .07 * ss(.80, .95, f) - .08 * ss(.0, .5, f) * (1 - ss(.5, .85, f))      # beds of stone, each set in or out
    c = np.abs(noise3(P, 3.2, 7)); d += .07 * np.exp(-(c / .10) ** 2)                                                                          # cracks
    h = np.maximum(np.abs(V + .15) / 2.75, 0) ** 2.4 + (np.maximum(Y, 0) / (2.25 - .16 * np.clip(-U, 0, 5))) ** 2.4; hol = (h ** (1 / 2.4) - 1) * 1.7; hol = np.maximum(hol, -(U + 4.7 + .5 * np.cos(V)) ) + .16 * noise3(P, 1.7, 9) + .10 * ss(.78, .95, f)
    return -smin(-d, hol, .22)
def net(s):
    u = np.arange(-15, 3, s); y = np.arange(-1.1, 5.4, s); v = np.arange(-11, 11.5, s); U, Y, V = np.meshgrid(u, y, v, indexing="ij"); D = sdf(U, Y, V)
    sg = D < 0; n = np.array(D.shape) - 1; cnt = np.zeros(n); pos = np.zeros((*n, 3)); C = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]; sl = lambda c: tuple(slice(c[a], c[a] + n[a]) for a in range(3))
    for a in range(3):
        for c in C:
            if c[a]: continue
            e = list(c); e[a] = 1; A, B = D[sl(c)], D[sl(e)]; m = (A < 0) != (B < 0); t = np.where(m, A / np.where(m, A - B, 1), 0); q = np.stack([np.full(n, c[i], float) + (t if i == a else 0) for i in range(3)], -1); pos += q * m[..., None]; cnt += m
    act = cnt > 0; idx = np.full(n, -1); idx[act] = np.arange(act.sum()); G = np.stack(np.nonzero(act), -1); P = (pos[act] / cnt[act][:, None] + G) * s + [u[0], y[0], v[0]]; F = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; q = np.stack(np.nonzero(np.take(sg, range(n[a]), a) != np.take(sg, range(1, n[a] + 1), a)), -1); q = q[(q[:, b] > 0) & (q[:, c] > 0) & (q[:, b] < n[b]) & (q[:, c] < n[c])]; inside = sg[tuple(q.T)]
        def id_(db, dc): z = q.copy(); z[:, b] -= db; z[:, c] -= dc; return idx[tuple(z.T)]
        a0, a1, a2, a3 = id_(1, 1), id_(0, 1), id_(0, 0), id_(1, 0); Q = np.stack([a0, a1, a2, a0, a2, a3], -1).reshape(-1, 2, 3); Q[~inside] = Q[~inside][..., ::-1]; F.append(Q.reshape(-1, 3))
    F = np.concatenate(F); tri = P[F]; keep = tri[..., 1].max(1) > -.6; F = F[keep]
    e = .08; g = lambda q: sdf(q[:, 0], q[:, 1], q[:, 2]); N = np.stack([g(P + np.eye(3)[i] * e) - g(P - np.eye(3)[i] * e) for i in range(3)], -1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    ao = np.ones(len(P))                                                                                                                   # how open the sky is, felt outwards along the normal and up
    for k, d in enumerate((.25, .6, 1.2, 2.2)): ao -= np.clip(d - g(P + (N * .8 + [0, .45, 0]) * d), 0, 2 * d) / d * (.20, .20, .19, .16)[k]
    ao = np.clip(ao, .10, 1); used = np.unique(F); re = np.full(len(P), -1); re[used] = np.arange(len(used)); P, N, ao, F = P[used], N[used], ao[used], re[F]
    return P, N, ao, F
A_, B_ = net(.27), net(.62); nf = len(A_[3]); P, N, ao = (np.concatenate([A_[i], B_[i]]) for i in range(3)); F = np.concatenate([A_[3], B_[3] + len(A_[0])])
lo, hi = P.min(0), P.max(0); q = np.round((P - lo) / (hi - lo) * 65535).astype("<u2"); q = np.c_[q, np.zeros(len(q), "<u2")].astype("<u2"); nn = np.c_[np.round(N * 127), np.round(ao * 127)].astype("i1")
(OUT / "cave.bin").write_bytes(struct.pack("<4I6f", len(P), len(F), nf, 0, *lo, *hi) + q.tobytes() + nn.tobytes() + F.astype("<u4").tobytes()); print("cave", len(P), "verts", nf, "+", len(F) - nf, "tris", (OUT / "cave.bin").stat().st_size // 1024, "KB")
