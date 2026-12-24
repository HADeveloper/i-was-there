"""The newborn in his bands: a sleeping face from one picture seen from above, wrapped in strips of linen. He lies on his back, head to -z, face up.
  babe.py [picture]   -> public/world/people/babe.glb"""
import sys, os, numpy as np, cv2, scipy.sparse as sp
from PIL import Image
from scipy.sparse.linalg import spsolve
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates, zoom
import body as B, head, dress as D
sm = head.sm; TEX = 1024
def noise(shape, cell, seed): r = np.random.default_rng(seed); g = r.random((int(shape[0] / cell) + 4, int(shape[1] / cell) + 4)); y, x = np.mgrid[0:shape[0], 0:shape[1]] / cell; return map_coordinates(g, [y + 1, x + 1], order=3) - .5
def grid(nu, nv, wrap): return np.array([t for i in range(nv - 1) for j in range(nu if wrap else nu - 1) for t in ([i * (nu + 1) + j, (i + 1) * (nu + 1) + j, i * (nu + 1) + j + 1], [i * (nu + 1) + j + 1, (i + 1) * (nu + 1) + j, (i + 1) * (nu + 1) + j + 1])]) if wrap else None


def the_head(path, face_h=.093):
    im = D.shot(path); a = np.array(im); H, W = a.shape[:2]; P = head.landmarks(im); assert P is not None, 'no face'; fh = P[152, 1] - P[10, 1]; s = face_h / fh; f = a.astype(np.float32) / 255
    C = cv2.resize(D.segment(a), (W, H)); fg = gaussian_filter((1 - C[..., 0]).astype(float), fh / 80) > .5; n, lab, st, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8)); fg = lab == lab[int(P[4, 1]), int(P[4, 0])]; yy, xx = np.mgrid[0:H, 0:W]; cx = P[4, 0]; top = P[10, 1]
    # hair above the band goes under more linen; the bare neck under the chin band too
    band = f.mean(-1) > .62; arch = top - fh * .16 + fh * .50 * ((xx - cx) / (.62 * fh)) ** 2; dark = gaussian_filter(((yy < arch) & fg & ~band).astype(float), fh * .012); low = gaussian_filter(((yy > P[152, 1] + fh * .02) & (f[..., 0] - f[..., 2] > .13)).astype(float), fh * .012); lin = np.median(f[band & fg & (yy < top + fh * .1)], 0) * (.93 + .10 * noise((H, W), fh / 14, 8) + .05 * noise((H, W), 3, 9))[..., None]; k_ = np.clip(np.maximum(dark, low) * 1.8, 0, 1)[..., None]; f = f * (1 - k_) + lin * k_; a = (np.clip(f, 0, 1) * 255).astype(np.uint8); im = Image.fromarray(a)
    # head and wrapping: an egg round the face, cut by the outline when that is nearer
    ex = np.hypot((xx - cx) / (.70 * fh), (yy - (top + fh * .38)) / (.92 * fh)); m = fg & (ex < 1); step = max(1, int(round(.0014 / s))); gy, gx = np.arange(step // 2, H, step), np.arange(step // 2, W, step); M8 = m[np.ix_(gy, gx)]; GX, GY = np.meshgrid(gx, gy); d = s * step
    F0, ov = head.topology(); zf = LinearNDInterpolator(P[:468, :2], -P[:468, 2] * s)(np.c_[GX.ravel(), GY.ravel()]).reshape(GX.shape); edge = np.median(-P[[234, 454, 10, 152], 2]) * s; zf = (zf - edge); zf = np.where(zf > .012, .012 + (zf - .012) * .52, zf) * .95; inface = np.isfinite(zf) & M8; inface = cv2.erode(inface.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); zf = np.where(inface, zf, 0)
    base = .030; idx = -np.ones(M8.shape, int); free = M8 & ~inface; idx[free] = np.arange(free.sum()); r, c = np.nonzero(free); k = idx[r, c]; b = np.full(len(r), 5.5 * d * d); rows, cols = [], []; h2 = np.where(inface, np.maximum(zf + base, .004) ** 2, 0)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): rr, cc = np.clip(r + dy, 0, M8.shape[0] - 1), np.clip(c + dx, 0, M8.shape[1] - 1); q = free[rr, cc]; rows.append(k[q]); cols.append(idx[rr[q], cc[q]]); fx = inface[rr, cc]; b[k[fx]] += h2[rr[fx], cc[fx]]
    A = sp.csr_matrix((np.full(sum(map(len, rows)), -1.), (np.concatenate(rows), np.concatenate(cols))), (len(r), len(r))) + sp.diags(np.full(len(r), 4.)); h2[free] = spsolve(A.tocsc(), b); z = np.sqrt(np.maximum(h2, 0)) - base
    l = f.mean(-1); lg = gaussian_filter(l, .0009 / s) - gaussian_filter(l, .006 / s); z = z + np.where(M8, np.clip(lg[np.ix_(gy, gx)], -.14, .14) * np.where(inface, .006, .022), 0); zz = gaussian_filter(np.where(M8, z, 0), .8) / (gaussian_filter(M8.astype(float), .8) + 1e-6); z = np.where(M8, zz, 0)
    I = -np.ones(M8.shape, int); I[M8] = np.arange(M8.sum()); q00, q01, q10, q11 = I[:-1, :-1], I[:-1, 1:], I[1:, :-1], I[1:, 1:]; ok = (q00 >= 0) & (q01 >= 0) & (q10 >= 0) & (q11 >= 0); F = np.vstack([np.c_[q00[ok], q10[ok], q01[ok]], np.c_[q01[ok], q10[ok], q11[ok]]])
    X = (GX[M8] - cx) * s; Y = (GY[M8] - P[152, 1]) * s; V = np.c_[X, z[M8], Y]; e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); se = np.sort(e, 1); un, inv, cnt = np.unique(se, axis=0, return_inverse=True, return_counts=True); bd = e[cnt[inv.ravel()] == 1]; rim = np.unique(bd)
    # the sides and back of the head: from the outline a rounded wall of plain linen goes down and under
    nx = {int(a_): int(b_) for a_, b_ in bd}; loops = []
    while nx:
        a_ = next(iter(nx)); l_ = [a_]; b_ = nx.pop(a_)
        while b_ != a_ and b_ in nx: l_.append(b_); b_ = nx.pop(b_)
        loops.append(l_)
    loop = np.array(max(loops, key=len)); R0 = V[loop]; R0 = np.stack([gaussian_filter(R0[:, k_], 2.5, mode='wrap') for k_ in range(3)], 1); V[loop] = R0; R0 = np.vstack([R0, R0[:1]]); ctr = R0.mean(0); nr = 12; q_ = np.linspace(0, 1, nr); an = np.linspace(0, 1, len(R0)); SV = []
    for t_ in q_: r_ = R0.copy(); r_[:, 1] = R0[:, 1] * (1 - t_) + -.052 * t_; f_ = 1 + .10 * np.sin(np.pi * min(1, t_ * 1.3)) - .55 * max(0, t_ - .45) ** 1.5; r_[:, [0, 2]] = ctr[[0, 2]] + (R0[:, [0, 2]] - ctr[[0, 2]]) * f_; r_[:, 1] += .0012 * np.sin(t_ * 30 + an * 9); SV.append(r_)
    SV = np.vstack(SV); m_ = len(R0); SF = np.array([x_ for i_ in range(nr - 1) for k_ in range(m_ - 1) for x_ in ([i_ * m_ + k_, i_ * m_ + k_ + 1, (i_ + 1) * m_ + k_], [i_ * m_ + k_ + 1, (i_ + 1) * m_ + k_ + 1, (i_ + 1) * m_ + k_])]); SU = np.c_[np.tile(an, nr), np.repeat(.30 + q_ * .10, m_)]
    crop = (int(max(0, cx - fh * .8)), int(max(0, top - fh * .62)), int(min(W, cx + fh * .8)), int(min(H, P[152, 1] + fh * .4))); u = GX[M8]; v = GY[M8]; uv = np.c_[(u - crop[0]) / (crop[2] - crop[0]), (v - crop[1]) / (crop[3] - crop[1])]; from matplotlib.path import Path as MP
    oval = []; nx = dict(ov); a_ = ov[0][0]
    for _ in ov: oval.append(a_); a_ = nx[a_]
    skin = MP(P[oval, :2]).contains_points(np.c_[u, v]); cloth = (C.argmax(-1) >= 4) & fg & (ex < 1.1); col = np.median(f[cloth], 0) if cloth.sum() > 500 else np.array([.62, .55, .45]); col = col * [.92, .89, .83]; return V, F, uv, np.where(skin, 0., 1.), im.crop(crop).resize((TEX, TEX), Image.LANCZOS), col, (SV, SF, SU)


def the_body(col, z0=-.040, ln=.365, nu=96, nv=150):
    """Shoulders to feet, wound round in one long strip, each turn lying over the last."""
    t = np.linspace(0, 1, nv); th = np.linspace(np.pi, 3 * np.pi, nu + 1); T, A = np.meshgrid(t, th, indexing='ij'); w = np.interp(t, [0, .04, .12, .3, .55, .78, .92, .98, 1], [.036, .052, .064, .066, .058, .047, .042, .031, .008]); h = np.interp(t, [0, .04, .12, .3, .55, .78, .92, .98, 1], [.050, .056, .058, .056, .046, .040, .043, .031, .008]); cap = np.sqrt(np.clip(1 - ((t - .93) / .07).clip(0, 1) ** 2, 0, 1)); w, h = [np.where(t > .93, np.interp(.93, t, gaussian_filter(q_, 3)) * cap, gaussian_filter(q_, 3)) for q_ in (w, h)]
    wob = lambda T, A: .62 * np.sin(A) * np.sin(T * 9 + .5) + .16 * np.sin(A * 2 + T * 14) + .35 * np.sin(T * 21); turn = 8; ph = T * turn + A / (2 * np.pi) + wob(T, A); fr = ph % 1; over = np.where(fr < .06, fr / .06, 1 - .55 * (fr - .06)); n = noise(T.shape, 9, 3) * .5 + noise(T.shape, 3.5, 4) * .3; n[:, -1] = n[:, 0]; wr = (1 - 2 * np.abs(np.sin(ph * 5.5 + n * 9 + np.sin(A + 1) * 1.3))) * (.5 + n)
    rr = 1 + n * .03; lift = .0026 * over + .0016 * wr; X = np.sin(A) * (w[:, None] * rr + lift); Yc = np.cos(A); Y = np.sign(Yc) * np.abs(Yc) ** .92 * (h[:, None] * rr + lift); Y = np.maximum(Y, -.042); V = np.stack([X, Y, z0 + T * ln], -1).reshape(-1, 3); V[:, 1] += -.012 + .010 * np.exp(-((V[:, 2] - z0 - .33) / .04) ** 2)
    F = grid(nu, nv, True); uv = np.c_[(A / (2 * np.pi) - .5).ravel(), T.ravel()]; y, x = np.mgrid[0:TEX, 0:TEX] / TEX; a, tt = (x + .5) * 2 * np.pi, y; p = tt * turn + a / (2 * np.pi) + wob(tt, a); q = p % 1; band = np.floor(p); rng = np.random.default_rng(5); tone = .92 + .16 * rng.random(64)[band.astype(int) % 64]; edge = 1 - .42 * np.exp(-((q - .0) / .025) ** 2) - .22 * np.exp(-((q - 1.) / .12) ** 2) + .05 * np.exp(-((q - .07) / .04) ** 2)
    N = noise((TEX, TEX), 90, 6) * .07 + noise((TEX, TEX), 22, 7) * .10 + noise((TEX, TEX), 5, 8) * .10; weave = .035 * (np.sin(x * TEX * 1.9) * np.sin(y * TEX * 1.9)); im = np.array(col)[None, None] * (tone * edge * (1 + N + weave))[..., None]; return V, F, uv, Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else f'{B.R}/art/raw/figures/babe_face.png'; Vh, Fh, uh, Kh, ih, col, (SV, SF, SU) = the_head(path); Vb, Fb, ub, ib = the_body(col); Vh = Vh + [0, .030, -.012]; SV = SV + [0, .030, -.012]; V = np.vstack([Vh, Vb, SV]); V[:, 1] += .055; V[:, 2] -= .115
    nrm = lambda V, F: (lambda n: n if n[:, 1].mean() > 0 else -n)(head.normals(V, F)); Nh = head.normals(Vh, Fh)
    if Nh[:len(Nh) // 2, 1].mean() < 0: Fh = Fh[:, ::-1]; Nh = -Nh
    Nb = head.normals(Vb, Fb); 
    if np.sum(Nb * (Vb - [0, 0, 0])) < 0: Fb = Fb[:, ::-1]; Nb = -Nb
    seam = np.arange(0, len(Vb), 97); avg = Nb[seam] + Nb[seam + 96]; avg /= np.linalg.norm(avg, axis=1, keepdims=True) + 1e-9; Nb[seam] = avg; Nb[seam + 96] = avg
    Ns = head.normals(SV, SF); cs = SV.mean(0)
    if np.sum(Ns * (SV - cs)) < 0: SF = SF[:, ::-1]; Ns = -Ns
    sheet = Image.new('RGB', (TEX * 2, TEX)); sheet.paste(ih, (0, 0)); sheet.paste(ib, (TEX, 0)); uv = np.vstack([np.c_[uh[:, 0] * .5, uh[:, 1]], np.c_[.5 + np.clip(ub[:, 0], .001, .999) * .5, ub[:, 1]], np.c_[.5 + np.clip(SU[:, 0], .001, .999) * .5, SU[:, 1]]])
    g = B.Glb(); m = g.material('babe', tex=g.image(sheet, 88), roughness=.9); p = g.prim(V, np.vstack([Fh, Fb + len(Vh), SF + len(Vh) + len(Vb)]), m, N=np.vstack([Nh, Nb, Ns]), UV=uv, extra={'_K': np.r_[Kh, np.ones(len(Vb) + len(SV))]}); g.j['meshes'].append({'name': 'babe', 'primitives': [p]}); n = g.node(name='babe', mesh=0); g.j['scenes'][0]['nodes'] = [n]; out = f'{B.OUT}/babe.glb'; g.save(out); print('babe', len(V), 'points', len(Fh) + len(Fb), 'triangles', os.path.getsize(out) // 1024, 'kB', V.min(0).round(3), V.max(0).round(3), 'cloth', np.round(col, 2))
