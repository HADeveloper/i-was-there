"""Hair as strips of strands: each strip starts on the head, follows it, then falls free over the clothes. The shader (src/world/people/hair.ts) cuts every strip into strands of uneven length.
u: whole part = which strip, fraction = across it; v: 0 at the root, 1 at the tip."""
import numpy as np, trimesh
from scipy.spatial import cKDTree
import head
sm = head.sm
unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9)


def cards(HV, HF, hairy, L, cloth, style='part', n=150, length=(.30, .40), width=(.022, .040), colour=(.34, .225, .145), tips=1.35, wave=.010, lift=(.002, .010), top=None, gather=None, seed=3, nr=11, keep=None):
    """hairy: 0..1 for every point of the head, where hair grows. cloth: (points, normals) the hair lies on. gather: a point the hair is drawn back to."""
    g = np.random.default_rng(seed); HN = head.normals(HV, HF); tree = cKDTree(HV); ey = L['eyey']; cz = float(np.median(HV[:, 2])); crown = HV[:, 1].max()
    P, fi = trimesh.sample.sample_surface(trimesh.Trimesh(HV, HF, process=False), 40000, seed=seed); h = hairy[HF[fi]].mean(1); y = P[:, 1] - ey; ok = h > .5
    if style == 'part': ok &= (y > .045) & (np.abs(P[:, 0]) < .062) if top is None else (np.abs(y - top) < .016)
    elif gather is not None: ok &= P[:, 1] > gather[1] - .03
    if keep is not None: ok &= keep(P)
    P = P[ok]; pick = [int(np.argmax(P[:, 2]))]; d = np.linalg.norm(P - P[pick[0]], axis=1)          # spread evenly
    for _ in range(min(n, len(P)) - 1): i = int(np.argmax(d * g.uniform(.7, 1, len(P)))); pick.append(i); d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
    p = P[pick].copy(); m = len(p); s = np.where(np.abs(p[:, 0]) < .004, g.choice([-1., 1.], m), np.sign(p[:, 0])); ln = g.uniform(*length, m); wd = g.uniform(*width, m); up = g.uniform(*lift, m); ph = g.uniform(0, 6.28, m); fr = g.uniform(.7, 1.3, m); jit = g.normal(0, .16, (m, 3)); C, N = [], []; step = ln / (nr - 1); T = np.zeros((m, 3)); free = np.zeros(m)
    chin = L['chin'][1] if 'chin' in L else ey - .115
    for k in range(nr):
        dd, ii = tree.query(p, 8); w = 1 / (dd + 1e-4); w /= w.sum(1, keepdims=True); q = np.einsum('ij,ijk->ik', w, HV[ii]); nn = unit(np.einsum('ij,ijk->ik', w, HN[ii])); hh = (w * hairy[ii]).sum(1); t = k / (nr - 1)
        out = unit(np.c_[p[:, 0], p[:, 0] * 0, p[:, 2] - cz]); fall = sm(ey - .005, ey - .055, p[:, 1]) if style == 'part' else np.zeros(m); free = np.maximum(free, fall); N_ = unit(nn * (1 - free)[:, None] + out * free[:, None])
        on = q + nn * ((up + .0035 * sm(0, .15, np.full(m, t)))[:, None]); p = on * (1 - free)[:, None] + p * free[:, None]
        if cloth is not None:                                    # it lies on the shoulders, never in them
            for _ in range(2): cd, ci = cloth[0].query(p, 5); sd = np.einsum('ijk,ijk->ij', p[:, None] - cloth[1][ci], cloth[2][ci]).min(1); push = np.where(cd[:, 0] < .05, np.clip(.006 + up - sd, 0, .03), 0); p = p + cloth[2][ci[:, 0]] * push[:, None]; N_ = np.where(push[:, None] > .001, unit(N_ + cloth[2][ci[:, 0]]), N_)
        C.append(p.copy()); N.append(N_)
        if style == 'part':
            side = sm(.0, .075, np.abs(p[:, 0])); v = np.c_[s * (1.1 - side), -.15 - 1.5 * side, -.55 + .35 * side] + jit * .8; v = v + np.c_[p[:, 0] * 0, p[:, 0] * 0, -(1 - hh) * 1.4 * (p[:, 1] > chin) * (1 - free)]; v = v * (1 - free)[:, None] + (np.array([0, -1., 0]) + jit * .35 + out * (.10 * sm(L['shoulder'][1] + .10, L['shoulder'][1], p[:, 1]))[:, None]) * free[:, None]
        elif gather is not None: v = unit(np.asarray(gather) - p) + np.c_[p[:, 0] * 0, .25 * sm(.03, .10, p[:, 2] - cz), -.6 * sm(-.02, .06, p[:, 2] - cz)] + jit * .5
        else: a = sm(-.02, -.09, p[:, 2] - cz); v = np.c_[p[:, 0] * 2., -.25 - 1.1 * a - .8 * sm(.055, .08, np.abs(p[:, 0])), -1.1 + 1.0 * a] + jit * 1.6
        v = v - N_ * (v * N_).sum(1, keepdims=True) * (1 - .9 * free)[:, None]; v = unit(v); T = unit(T * .45 + v) if k else v; S = np.cross(T, N_); p = p + (T + S * (np.cos(k * 1.25 * fr + ph) * wave / .030 * (.3 + t))[:, None]) * step[:, None]
    C, N = np.stack(C, 1), np.stack(N, 1); T = unit(np.gradient(C, axis=1)); S = unit(np.cross(T, N)); N = unit(np.cross(S, T)); N = N * np.sign((N * np.stack([unit(c - [0, 0, cz]) for c in C])).sum(-1, keepdims=True) + 1e-9) if False else N; t = np.linspace(0, 1, nr); w = wd[:, None] * np.interp(t, [0, .12, .6, 1], [.75, 1, 1, .55])
    V = np.stack([C - S * w[..., None] / 2 - N * (w * .16)[..., None], C, C + S * w[..., None] / 2 - N * (w * .16)[..., None]], 2); Nv = np.stack([unit(N - S * .55), N, unit(N + S * .55)], 2); u = np.broadcast_to(np.arange(m)[:, None, None] % 64 + np.array([.01, .5, .99]), (m, nr, 3)); vv = np.broadcast_to(t[None, :, None], (m, nr, 3))
    tone = np.array(colour)[None, None, None] * (g.uniform(.72, 1.25, m)[:, None, None] * np.interp(t, [0, .2, 1], [.70, 1., tips])[None, :, None] * np.interp(up, lift, [.72, 1.1])[:, None, None])[..., None] * np.ones((1, 1, 3, 1)); i = (np.arange(m)[:, None, None] * nr + np.arange(nr - 1)[None, :, None]) * 3 + np.arange(2)[None, None]; i = i.ravel(); F = np.vstack([np.c_[i, i + 3, i + 1], np.c_[i + 1, i + 3, i + 4]])
    return dict(V=V.reshape(-1, 3), F=F, N=Nv.reshape(-1, 3), UV=np.stack([u, vv], -1).reshape(-1, 2), C=np.clip(tone.reshape(-1, 3), 0, 1) ** 2.2)
