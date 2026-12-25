"""Hair as strips of strands: each strip starts on the head, follows it, then falls free over the clothes. The shader (src/world/people/hair.ts) cuts every strip into strands of uneven length.
u: whole part = which strip, fraction = across it; v: 0 at the root, 1 at the tip."""
import numpy as np, trimesh
from scipy.spatial import cKDTree
from PIL import Image
import head
sm = head.sm
unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9)


def cards(HV, HF, hairy, L, cloth, style='part', n=150, length=(.30, .40), width=(.022, .040), colour=(.34, .225, .145), tips=1.35, wave=.010, lift=(.002, .010), top=None, gather=None, seed=3, nr=11, keep=None, back=False, seam=0, over=.011, line=None):
    """hairy: 0..1 for every point of the head, where hair grows. cloth: (points, normals) the hair lies on. gather: a point the hair is drawn back to. line: the hairline; in front, no strip hangs or lies across it, for the side of a strip is a ruled edge."""
    g = np.random.default_rng(seed); HN = head.normals(HV, HF); tree = cKDTree(HV); ey = L['eyey']; cz = float(np.median(HV[:, 2])); crown = HV[:, 1].max()
    P, fi = trimesh.sample.sample_surface(trimesh.Trimesh(HV, HF, process=False), 40000, seed=seed); h = hairy[HF[fi]].mean(1); y = P[:, 1] - ey; ok = h > .5
    if style == 'part' and back: ok &= ((y > .045) & (np.abs(P[:, 0]) < .062)) | ((P[:, 2] < cz - .02) & (y > -.035))
    elif style == 'part': ok &= (y > .045) & (np.abs(P[:, 0]) < .062) if top is None else (np.abs(y - top) < .016)
    elif gather is not None: ok &= P[:, 1] > gather[1] - .03
    if keep is not None: ok &= keep(P)
    P = P[ok]; pick = [int(np.argmax(P[:, 2]))]; d = np.linalg.norm(P - P[pick[0]], axis=1)          # spread evenly
    for _ in range(min(n, len(P)) - 1): i = int(np.argmax(d * g.uniform(.7, 1, len(P)))); pick.append(i); d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
    if seam:                                                       # a close row along the parting, or the scalp shows there as a pale stripe
        q = P[(np.abs(P[:, 0]) < .007) & (P[:, 1] > ey + .05)]; row = [int(np.argmax(q[:, 2]))]; d = np.linalg.norm(q - q[row[0]], axis=1)
        for _ in range(seam - 1): i = int(np.argmax(d * g.uniform(.7, 1, len(q)))); row.append(i); d = np.minimum(d, np.linalg.norm(q - q[i], axis=1))
        P = np.vstack([P[pick], q[row]]); pick = np.arange(len(P))
    p = P[pick].copy(); m = len(p); s = np.where(np.abs(p[:, 0]) < .004, g.choice([-1., 1.], m), np.sign(p[:, 0])); n_ = m - seam if seam else m; s[n_:] = np.where(np.arange(m - n_) % 2, 1., -1.); p[n_:, 0] -= s[n_:] * over; ln = g.uniform(*length, m); wd = g.uniform(*width, m); up = g.uniform(*lift, m); ph = g.uniform(0, 6.28, m); fr = g.uniform(.7, 1.3, m); jit = g.normal(0, .16, (m, 3)); C, N = [], []; step = ln / (nr - 1); T = np.zeros((m, 3)); free = np.zeros(m)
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
            if back: k_ = sm(-.02, -.06, p[:, 2] - cz)[:, None] * (1 - free)[:, None]; v = v * (1 - k_) + (np.c_[p[:, 0] * 3., -1.2 + p[:, 0] * 0, -.25 * sm(ey, ey + .09, p[:, 1])] + jit * .8) * k_
        elif gather is not None: v = unit(np.asarray(gather) - p) + np.c_[p[:, 0] * 0, .25 * sm(.03, .10, p[:, 2] - cz), -.6 * sm(-.02, .06, p[:, 2] - cz)] + jit * .5
        else: a = sm(-.02, -.09, p[:, 2] - cz); v = np.c_[p[:, 0] * 2., -.25 - 1.1 * a - .8 * sm(.055, .08, np.abs(p[:, 0])), -1.1 + 1.0 * a] + jit * (np.full(m, 1.6) if line is None else 1.6 - 1.1 * sm(cz + .035, cz + .065, p[:, 2]))[:, None]
        v = v - N_ * (v * N_).sum(1, keepdims=True) * (1 - .9 * free)[:, None]; v = unit(v); T = unit(T * .45 + v) if k else v; S = np.cross(T, N_); p = p + (T + S * (np.cos(k * 1.25 * fr + ph) * wave / .030 * (.3 + t))[:, None]) * step[:, None]
    C, N = np.stack(C, 1), np.stack(N, 1)
    for _ in range(2): C[:, 1:-1] = C[:, 1:-1] * .5 + (C[:, :-2] + C[:, 2:]) * .25; C[:, -1] = C[:, -1] * .3 + (2 * C[:, -2] - C[:, -3]) * .7; N[:, 1:-1] = unit(N[:, 1:-1] * .5 + (N[:, :-2] + N[:, 2:]) * .25); N[:, -1] = N[:, -2]
    T = unit(np.gradient(C, axis=1)); S = unit(np.cross(T, N)); N = unit(np.cross(S, T)); N = N * np.sign((N * np.stack([unit(c - [0, 0, cz]) for c in C])).sum(-1, keepdims=True) + 1e-9) if False else N; t = np.linspace(0, 1, nr); w = wd[:, None] * np.interp(t, [0, .12, .6, 1], [.75, 1, 1, .55])
    V = np.stack([C - S * w[..., None] / 2 - N * (w * .16)[..., None], C, C + S * w[..., None] / 2 - N * (w * .16)[..., None]], 2); Nv = np.stack([unit(N - S * .55), N, unit(N + S * .55)], 2); u = np.broadcast_to(np.arange(m)[:, None, None] % 64 + np.array([.01, .5, .99]), (m, nr, 3)); vv = np.broadcast_to(t[None, :, None], (m, nr, 3))
    tone = np.array(colour)[None, None, None] * (g.uniform(.72, 1.25, m)[:, None, None] * np.interp(t, [0, .2, 1], [.70, 1., tips])[None, :, None] * np.interp(up, lift, [.72, 1.1])[:, None, None])[..., None] * np.ones((1, 1, 3, 1)); i = (np.arange(m)[:, None, None] * nr + np.arange(nr - 1)[None, :, None]) * 3 + np.arange(2)[None, None]; i = i.ravel(); F = np.vstack([np.c_[i, i + 3, i + 1], np.c_[i + 1, i + 3, i + 4]])
    if line is not None: q = V.reshape(-1, 3); low = ((q[:, 1] < line(q) + .0015) & (q[:, 2] > cz + .045)).reshape(m, -1).any(1); F = F[~low[F[:, 0] // (nr * 3)]]; print('   crossing the hairline', int(low.sum()), 'of', m)
    return dict(V=V.reshape(-1, 3), F=F, N=Nv.reshape(-1, 3), UV=np.stack([u, vv], -1).reshape(-1, 2), C=np.clip(tone.reshape(-1, 3), 0, 1) ** 2.2)


def roots(f, M, B, line, colour, down=0.):
    """Where hair begins, painted hair by hair over face and skull alike, so that the edge of the face is not the edge of the hair. down: how far the sideburn comes down before the ear."""
    from bust import raster, vnoise
    n, off = f['skin'], f['bust']; V, UV, tri = f['V'], f['UV'], f['F'][(f['F'] < n).all(1) | (f['F'] >= off).all(1)]; im = np.asarray(f['tex'], np.float32) / 255; H, W = im.shape[:2]; pos, _, have = raster(V, V * 0 + [0, 0, 1.], tri, UV, W, H); ys, xs = np.nonzero(have); q = pos[ys, xs].astype(float); u = B['u']; ez = B['ear'][0][2]
    k = (q[:, 1] > M[13, 1]) & (q[:, 2] > ez - .004); ys, xs, q = ys[k], xs[k], q[k]; ln = line(q) - down * np.exp(-((q[:, 2] - (B['tz'] + .021 + ez + .003) / 2) / max(.0085, (B['tz'] + .018 - ez) / 2)) ** 4); d = q[:, 1] - ln; side = sm(.045, .062, np.abs(q[:, 0])); way = np.where(side[:, None] > .5, q * [1, .9, .35], np.c_[q[:, 0], q[:, 1] * .22, q[:, 2] * .3]); st = vnoise(way, .0010, 23) * .6 + vnoise(way, .0026, 24) * .4; a = np.clip(sm(.0, .75, sm(-.0085, .0100, d) * 1.75 - st * 1.0), 0, 1)[:, None] * .94
    im = im.copy(); im[ys, xs] = im[ys, xs] * (1 - a) + np.clip(np.asarray(colour) * (.55 + .95 * st)[:, None], 0, 1) * a; f['tex'] = Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8))


def wisps(HV, HF, line, z0, colour, n=170, length=(.013, .026), width=(.007, .012), seed=21, cz=None, low=.0035):
    """The short fine hairs that grow along the hairline, so that it is never an edge. line: height of the hairline above a point of the skull; z0: only in front of this depth."""
    g = np.random.default_rng(seed); HN = head.normals(HV, HF); tree = cKDTree(HV); cz = float(np.median(HV[:, 2])) if cz is None else cz; P, fi = trimesh.sample.sample_surface(trimesh.Trimesh(HV, HF, process=False), 60000, seed=seed); y = P[:, 1] - line(P); P = P[(y > -low * g.uniform(.15, 1, len(P)) ** 2) & (y < .0035) & (P[:, 2] > z0)]
    if len(P) < 20: return None
    pick = [0]; d = np.linalg.norm(P - P[0], axis=1)
    for _ in range(min(n, len(P)) - 1): i = int(np.argmax(d * g.uniform(.6, 1, len(P)))); pick.append(i); d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
    p = P[pick].copy(); m = len(p); nr = 4; ln = g.uniform(*length, m); wd = g.uniform(*width, m); s = np.sign(p[:, 0] + 1e-6); jit = g.normal(0, .42, m); C, N = [], []; T = None
    for k in range(nr):
        dd, ii = tree.query(p, 6); w = 1 / (dd + 1e-4); w /= w.sum(1, keepdims=True); nn = unit(np.einsum('ij,ijk->ik', w, HN[ii])); q = np.einsum('ij,ijk->ik', w, HV[ii]); p = q + nn * (.0006 + .0022 * (k / (nr - 1)) * g.uniform(.5, 1.5, m))[:, None]; C.append(p.copy()); N.append(nn); x = np.abs(p[:, 0])
        side = sm(.040, .066, x); v = np.c_[s * (.35 - .2 * side), 1. - .8 * side, -.9 - .5 * side]; v = unit(v - nn * (v * nn).sum(1, keepdims=True)); b = np.cross(nn, v); v = v * np.cos(jit)[:, None] + b * np.sin(jit * (1 + .3 * k))[:, None]; T = v if T is None else unit(T * .5 + v); p = p + T * (ln / (nr - 1))[:, None]
    C, N = np.stack(C, 1), np.stack(N, 1); T = unit(np.gradient(C, axis=1)); S = unit(np.cross(T, N)); N = unit(np.cross(S, T)); t = np.linspace(0, 1, nr); w = wd[:, None] * np.interp(t, [0, .3, 1], [.8, 1, .7]); V = np.stack([C - S * w[..., None] / 2, C, C + S * w[..., None] / 2], 2); Nv = np.stack([unit(N - S * .4), N, unit(N + S * .4)], 2)
    u = np.broadcast_to(np.arange(m)[:, None, None] % 60 + 192 + np.array([.01, .5, .99]), (m, nr, 3)); vv = np.broadcast_to(t[None, :, None], (m, nr, 3)); tone = np.array(colour)[None, None, None] * (g.uniform(.8, 1.2, m)[:, None] * np.interp(t, [0, 1], [.95, 1.05])[None])[:, :, None, None] * np.ones((1, 1, 3, 1)); i = (np.arange(m)[:, None, None] * nr + np.arange(nr - 1)[None, :, None]) * 3 + np.arange(2)[None, None]; i = i.ravel(); F = np.vstack([np.c_[i, i + 3, i + 1], np.c_[i + 1, i + 3, i + 4]])
    return dict(V=V.reshape(-1, 3), F=F, N=Nv.reshape(-1, 3), UV=np.stack([u, vv], -1).reshape(-1, 2), C=np.clip(tone.reshape(-1, 3), 0, 1) ** 2.2)


def mass(s, keep, wide, rows, seed=6):
    """The same strips for someone far away: fewer, wider, closed, in few triangles. -> V, F, C (colour as painted)"""
    if not s or not len(s['F']): return None
    g = np.random.default_rng(seed); V, N, C, UV = [s[q].reshape(-1, 3, s[q].shape[1]) for q in ('V', 'N', 'C', 'UV')]; card = np.floor(UV[:, 1, 0]); at = np.flatnonzero(UV[:, 1, 1] < 1e-6); end = np.r_[at[1:], len(V)]; used = np.zeros(len(s['V']), bool); used[s['F'].ravel()] = True; used = used.reshape(-1, 3).all(1); top = (card[at] < 64) | (card[at] >= 128) & (card[at] < 192); ln = np.array([np.linalg.norm(np.diff(V[a:b, 1], axis=0), axis=1).sum() for a, b in zip(at, end)]); ok = np.flatnonzero(top & used[at] & (end - at > 1) & ((card[at] < 64) | (ln > .055))); ok = ok if len(ok) <= keep else np.sort(g.permutation(ok)[:keep]); Vo, Fo, Co = [], [], []; n = 0
    if not len(ok): return None
    for j in ok:
        a, b = at[j], end[j]; r = np.unique(np.linspace(a, b - 1, rows).round().astype(int)); mid = V[r, 1]; e = (V[r, 2] - V[r, 0]) / 2 * (.62 if card[a] >= 128 else 1.); k = len(r); f = np.interp(np.linspace(0, 1, k), [0, .3, .75, 1], [.9, 1., .9, .30])[:, None]; L_, R_ = mid - e * wide * f - N[r, 1] * .0015, mid + e * wide * f - N[r, 1] * .0015
        P = np.stack([L_, R_], 1).reshape(-1, 3); w = 2; q = []
        for i in range(k - 1):
            for c in range(w - 1): o = i * w + c; q += [[o, o + w, o + 1], [o + 1, o + w, o + w + 1]]
        q = np.array(q); fn = np.cross(P[q[:, 1]] - P[q[:, 0]], P[q[:, 2]] - P[q[:, 0]]).sum(0); q = q if fn @ N[r, 1].sum(0) > 0 else q[:, ::-1]; Vo.append(P); Fo.append(q + n); Co.append(np.repeat(np.clip(C[r, 1], 0, 1) ** (1 / 2.2), w, 0) * g.uniform(.90, 1.08)); n += len(P)
    return np.vstack(Vo), np.vstack(Fo), np.vstack(Co)


def join(a, b):
    """Two sets of strips as one."""
    if not a: return b
    n = len(a['V']); wa, wb = [s.get('W', np.full((len(s['V']), 2), np.nan)) for s in (a, b)]
    return dict({q: np.vstack([a[q], b[q]]) for q in ('V', 'N', 'UV', 'C')}, F=np.vstack([a['F'], b['F'] + n]), W=np.vstack([wa, wb]))


def grows(V, M, B):
    """Where a beard grows, 0..1: cheeks, jaw and throat up to the cheek line, never on the lips."""
    u = B['u']; mx = abs(M[291, 0] - M[61, 0]) / 2; my = (M[291, 1] + M[61, 1]) / 2; cx = M[13, 0]; ck = abs(M[425, 0] - M[205, 0]) / 2; ex = abs(M[454, 0] - M[234, 0]) / 2; nose = M[2, 1]; eye = B['e'][1]
    x = np.abs(V[:, 0] - cx); y, z = V[:, 1], V[:, 2]; line = np.interp(x, [0, mx * .55, mx, ck, ex * .80, ex * .93, ex], [nose - .003, nose - .005, my + .010 * u, my + .012 * u, my + .026 * u, eye - .030 * u, eye - .016 * u]); low = np.interp(z, [B['tz'] - .02, B['tz'], M[152, 2] - .01], [B['jy'] + .004, B['jy'] - .012, M[152, 1] - .014]); lc = (M[0, 1] + M[17, 1]) / 2; lh = (M[0, 1] - M[17, 1]) / 2 + .0015
    return sm(line + .002, line - .005, y) * sm(low - .006, low + .004, y) * sm(B['tz'] - .008, B['tz'] + .004, z - .008 * sm(my, my + .02, y)) * (np.hypot((V[:, 0] - cx) / (mx + .001), (y - lc) / lh) > 1.) * (np.hypot((V[:, 0] - cx) / (mx * .8), (y - M[17, 1]) / .004) > 1)


def ground(f, M, B, tint, k=.80, much=.88):
    """Under a full beard the skin itself is painted in the beard's colour, running out in single hairs over the cheek."""
    from bust import raster, vnoise
    n, off = f['skin'], f['bust']; V, UV, tri = f['V'], f['UV'], f['F'][(f['F'] < n).all(1) | (f['F'] >= off).all(1)]; im = np.asarray(f['tex'], np.float32) / 255; H, W = im.shape[:2]; w = grows(V, M, B); pos, _, have = raster(V, np.c_[w, w, w], tri, UV, W, H); g = _[..., 0]; ys, xs = np.nonzero(have & (g > .003)); q = pos[ys, xs].astype(float)
    st = vnoise(q * [1, .3, 1], .0011, 21); a = np.clip(sm(.0, .8, g[ys, xs] * 1.7 - st * .7), 0, 1)[:, None] * much; im = im.copy(); im[ys, xs] = im[ys, xs] * (1 - a) + np.asarray(tint) * k * (.72 + .56 * st)[:, None] * a; f['tex'] = Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8))


def beard(V, F, C, M, B, length, cloth=None, n=200, width=(.010, .017), nr=5, seed=4, lip=.0075, tint=None, tone=None, lift=(.0004, .0026), light=1.15, core=False):
    """A beard of strips over cheeks, jaw and throat, in the colours of the portrait. length: metres at the sideburn, along the jaw, at the chin. The cheek line and the lips come from the landmarks.
    W: per point how much of it is still at the root (goes with the head) and the place of its root is kept in R."""
    g = np.random.default_rng(seed); u = B['u']; N = head.normals(V, F); mx = abs(M[291, 0] - M[61, 0]) / 2; my = (M[291, 1] + M[61, 1]) / 2; cx = M[13, 0]; ck = abs(M[425, 0] - M[205, 0]) / 2; ex = abs(M[454, 0] - M[234, 0]) / 2; nose = M[2, 1]; eye = B['e'][1]
    y = V[:, 1]; grow = grows(V, M, B)
    E = trimesh.Trimesh(V, F, process=False).edges_unique; Cs = C.copy(); deg = np.bincount(E.ravel(), minlength=len(V))[:, None] + 1e-9
    for _ in range(4): a = np.zeros_like(Cs); np.add.at(a, E[:, 0], Cs[E[:, 1]]); np.add.at(a, E[:, 1], Cs[E[:, 0]]); Cs = Cs * .4 + a / deg * .6
    P, fi = trimesh.sample.sample_surface(trimesh.Trimesh(V, F, process=False), 60000, seed=seed); ok = (grow[F[fi]].mean(1) > .55) & ((P[:, 1] < my - .002) if core and width[0] > .02 else True) & (~((P[:, 1] < my + .002) & (P[:, 1] > my - .017) & (np.abs(P[:, 0] - cx) < mx * .9)) if core else True); P, fi = P[ok], fi[ok]; pick = [int(g.integers(len(P)))]; d = np.linalg.norm(P - P[pick[0]], axis=1)
    for _ in range(min(n, len(P)) - 1): i = int(np.argmax(d * g.uniform(.7, 1, len(P)))); pick.append(i); d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
    p = P[pick].copy(); fi = fi[pick]; m = len(p); R0 = p.copy(); tree = cKDTree(V); ax = np.abs(p[:, 0] - cx); s = np.sign(p[:, 0] - cx + 1e-6); lipz = (p[:, 1] > my + .002) & (ax < mx * 1.05); chin = sm(mx * 1.25, mx * .5, ax) * sm(my, my - .012, p[:, 1]); side = sm(my - .004, my + .020, p[:, 1]); ln = length[1] * (1 - chin) + length[2] * chin; ln = ln * (1 - side) + length[0] * side; ln = np.where(lipz, lip, ln) * g.uniform(.55 if core else .72, 1.15, m); short = ln < .030; wd = np.minimum(g.uniform(*width, m), .0045 + ln * g.uniform(.25, .40, m) * np.where(short, 1, 2.2 if core else 1)) * np.where(lipz, .8, 1); up = g.uniform(*lift, m); jit = g.normal(0, .14, (m, 3)); long_ = sm(.03, .09, ln); step = ln / (nr - 1); Cc, Nn = [], []; T = np.zeros((m, 3)); ph = g.uniform(0, 6.28, m)
    for k in range(nr):
        t = k / (nr - 1); dd, ii = tree.query(p, 6); w = 1 / (dd + 1e-4); w /= w.sum(1, keepdims=True); nn = unit(np.einsum('ij,ijk->ik', w, N[ii])); sd = np.einsum('ijk,ijk->ij', p[:, None] - V[ii], N[ii]).mean(1); p = p + nn * np.where(dd[:, 0] < .03, np.clip(up * (.3 + .7 * min(1, t * 3)) - sd, 0, .02), 0)[:, None]
        if cloth is not None and k > 1:
            for _ in range(2): cd, ci = cloth[0].query(p, 5); q = np.einsum('ijk,ijk->ij', p[:, None] - cloth[1][ci], cloth[2][ci]).min(1); p = p + cloth[2][ci[:, 0]] * np.where(cd[:, 0] < .05, np.clip(.005 + up - q, 0, .03), 0)[:, None]
        fr = np.c_[p[:, 0] * .6, p[:, 0] * 0, np.full(m, .06)]; Cc.append(p.copy()); ws = np.exp(-(dd[:, :1] / .009) ** 2); Nn.append(unit(nn * ws + unit(fr) * (1.05 - ws)))
        v = np.c_[-s * .10 * np.ones(m), -np.ones(m), -.35 * side + .10] + jit; v = np.where(lipz[:, None], np.c_[s * (.9 + 1.5 * np.minimum(1, ax / mx)), -.55 + 0 * ax, -.2 * np.ones(m)] + jit * .5, v)
        free = np.clip(t * 1.6 * long_, 0, 1)[:, None]; pull = np.c_[-(p[:, 0] - cx) * 5. * long_, -np.ones(m), .22 * (1 - t) * long_]; v = v * (1 - free) + pull * free; v = v + nn * (np.where(lipz, .06, .08 + .26 * sm(.012, .035, ln)) * (1 - t))[:, None]; on = (1 - free[:, 0]) * sm(.02, .006, dd[:, 0]); v = v - nn * (np.minimum(0, (v * nn).sum(1)) * on)[:, None]; v = unit(v); T = unit(T * .55 + v) if k else v; S = np.cross(T, nn); p = p + (T + S * (np.cos(k * 1.1 + ph) * .16)[:, None]) * step[:, None]
    Cc, Nn = np.stack(Cc, 1), np.stack(Nn, 1)
    for _ in range(3 if nr > 5 else 1): Cc[:, 1:-1] = Cc[:, 1:-1] * .5 + (Cc[:, :-2] + Cc[:, 2:]) * .25; Cc[:, -1] = Cc[:, -1] * .5 + (2 * Cc[:, -2] - Cc[:, -3]) * .5; Nn[:, 1:-1] = unit(Nn[:, 1:-1] * .5 + (Nn[:, :-2] + Nn[:, 2:]) * .25)
    T = unit(np.gradient(Cc, axis=1)); S = unit(np.cross(T, Nn)); Nn = unit(np.cross(S, T)); t = np.linspace(0, 1, nr); w = wd[:, None] * np.interp(t, [0, .25, .7, 1], [.8, 1, .85, .30]) * (1 + .6 * long_)[:, None]
    X = np.stack([Cc - S * w[..., None] / 2 - Nn * (w * .14)[..., None], Cc, Cc + S * w[..., None] / 2 - Nn * (w * .14)[..., None]], 2); Nv = np.stack([unit(Nn - S * .5), Nn, unit(Nn + S * .5)], 2); uu = np.broadcast_to(np.arange(m)[:, None, None] % 60 + (np.where(short, 64, 128) if core else np.where(short, 64, 0))[:, None, None] + np.array([.01, .5, .99]), (m, nr, 3)); vv = np.broadcast_to(t[None, :, None], (m, nr, 3))
    c = Cs[F[fi]].mean(1); q = np.linalg.norm(c - (np.median(Cs[V[:, 1] > eye + .02], 0) if tone is None else tone), axis=1); med = np.median(c[q >= np.percentile(q, 55)], 0) if tint is None else np.array(tint); hw_ = np.clip(q / (np.percentile(q, 70) + 1e-3), 0, 1)[:, None] * (.6 - .35 * long_[:, None]); c = c * hw_ + med * (1 - hw_) if tint is None else c.mean(1, keepdims=True) / (c.mean() + .01) * med * .5 + med * .5; c = c * light; tone = c[:, None, None] * ((g.uniform(.88, 1.12, m) if core else g.uniform(.75, 1.25, m))[:, None] * np.interp(t, [0, .3, 1], [.80, 1., 1.08])[None])[:, :, None, None] * np.ones((1, 1, 3, 1)); i = (np.arange(m)[:, None, None] * nr + np.arange(nr - 1)[None, :, None]) * 3 + np.arange(2)[None, None]; i = i.ravel(); f_ = np.vstack([np.c_[i, i + 3, i + 1], np.c_[i + 1, i + 3, i + 4]])
    hang = np.broadcast_to((t[None] ** 1.4 * long_[:, None] * .6)[:, :, None], (m, nr, 3)).ravel(); jw = np.broadcast_to(np.arange(m)[:, None, None], (m, nr, 3)).ravel(); from body import jaw_weight as JW; import skel; W0 = np.zeros((m, len(skel.IDX))); W0[:, skel.IDX['head']] = 1; JW(R0, dict(face=M, jaw=[0, float(M[234, 1]) - .012, float(M[234, 2]) - .008]), W0); print('   beard', m, 'strips, colour', med.round(2))
    return dict(V=X.reshape(-1, 3), F=f_, N=Nv.reshape(-1, 3), UV=np.stack([uu, vv], -1).reshape(-1, 2), C=np.clip(tone.reshape(-1, 3), 0, 1) ** 2.2, W=np.c_[hang, W0[jw, skel.IDX['jaw']]])
