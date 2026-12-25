"""One real head: skull, jaw, ears, throat, neck muscles and collarbones as a single skin, fitted to the landmarks of the portrait and sewn to the speaking face (head.py) along its rim.
The portrait gives the front, with its light taken out; the same skin goes on over the sides and the neck. Turban and veil are cloths of their own, with thickness and a rolled edge."""
import numpy as np, cv2, trimesh, xatlas, fast_simplification, scipy.sparse as sp
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from matplotlib.path import Path as MP
import head, mannequin as MQ
sm = head.sm
unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9)
NECK = dict(man=.0560, woman=.0480, heavy=.0640, old=.0500, giant=.0690)
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


def place(P, L, h0, size=1., drop=0., back=0.):
    """Landmarks of the portrait -> places on the body: the head is 1/7.5 of the height, the ear over the shoulder, the face upright."""
    fh = .1 * h0 * size; s = fh / (P[152, 1] - P[10, 1]); eye = (P[33] + P[263]) / 2; xc = (P[234, 0] + P[454, 0] + P[33, 0] + P[263, 0]) / 4; M = np.c_[(P[:, 0] - xc) * s, -(P[:, 1] - eye[1]) * s, -P[:, 2] * s]
    c = M[[234, 454]].mean(0); an = np.arctan2((M[10, 2] - M[152, 2]) - .018 * fh / .17, M[10, 1] - M[152, 1]); an = float(np.clip(an, -.22, .22)); d = M - c; y, z = d[:, 1].copy(), d[:, 2].copy(); M[:, 1] = c[1] + y * np.cos(an) + z * np.sin(an); M[:, 2] = c[2] - y * np.sin(an) + z * np.cos(an)
    e = (M[33] + M[263]) / 2; ey = h0 * (1 - .5 / 7.5) - (1 - size) * .05 * h0 - drop; ty, tz_ = ey - e[1], .012 - back - M[[234, 454], 2].mean(); M[:, 1] += ty; M[:, 2] += tz_; return M, s, ey, dict(an=an, xc=xc, eyepx=eye[1], eyeun=ty, pivot=c + [0, ty, tz_])


def solid(M, L, kind, u, look):
    """The shape under the skin. u: size of this head against a face of 17.5 cm."""
    K = MQ.KIND[kind]; h = K['h']; f = MQ.Field([-.20, .765 * h, -.165], [.20, h + .02, .135], .0021); e = (M[33] + M[263]) / 2; g = lambda *i: M[list(i)].mean(0); glab = M[9, 2]; tz = M[[234, 454], 2].mean(); fw = np.abs(M[[234, 454], 0]).mean(); jy = M[[172, 397], 1].mean(); chin = M[152]; heavy = kind == 'heavy'
    # skull
    r = np.array([max(.0755 * u, fw + .005), .0905 * u, .0965 * u]); c = np.array([0, e[1] + .0260 * u, glab - .0965 * u - .0015])
    def ell(c, r):
        def q(G): a = (G - c) / r; k0 = np.linalg.norm(a, axis=-1); k1 = np.linalg.norm(a / r, axis=-1); return k0 * (k0 - 1) / (k1 + 1e-9)
        return q
    f.put(ell(c, r), c - r - .03, c + r + .03, .02); o = c + [0, -.018 * u, -.030 * u]; ro = np.array([.066, .068, .066]) * u; f.put(ell(o, ro), o - ro - .03, o + ro + .03, .03)
    # what fills the face from behind, cheekbones, jaw muscles, the edge and the floor of the jaw
    f.cap([0, e[1] - .005, c[2] + .040 * u], [0, M[13, 1], M[13, 2] - .052 * u], .046 * u, .040 * u, .02)
    for k in (1, -1):
        A = M[454 if k > 0 else 234]; Go = M[397 if k > 0 else 172]; Ch = M[356 if k > 0 else 127]
        f.cap(Ch + [-.016 * k * u, .006, -.004], A + [-.016 * k * u, -.004, -.004], .0155 * u, .0155 * u, .016); f.cap(A + [-.018 * k * u, -.006, -.006], Go + [-.0165 * k * u, .010 * u, -.006], .017 * u, .016 * u, .02)
    lad = [(397, 172), (365, 136), (379, 150), (378, 149), (400, 176), (377, 148)]
    for a, b in lad: rr = .0135 * u; f.cap(M[a] + [-.013 * u, rr * .82, -.011 * u], M[b] + [.013 * u, rr * .82, -.011 * u], rr, rr, .014)
    f.cap(M[152] + [0, .012 * u, -.018 * u], [0, jy + .006, .0], .0125 * u, .016 * u, .016)
    # neck: leaning a little forward, the two muscles from behind the ears to the hollow, the windpipe, the hood of the shoulders
    n = NECK[kind] * look.get('neck', 1.); ny = .818 * h; zt, zb = tz - .043, -.048; nz = zb + n * .95 + .001; f.cap([0, .815 * h, zb], [0, jy + .004, zt], n * 1.03, n * .985, .022, (1, 1, .94)); f.cap([0, jy + .03, zt - .012], [0, jy - .04, zt - .016], n * .80, n * .84, .024)
    cc = np.array([0, .735 * h, -.018]); cr = np.array([K['chest'] * 1.24, .150, K['chest'] * .80]); f.put(ell(cc, cr), cc - cr - .03, cc + cr + .03, .02)
    for k in (1, -1): f.cap([.05 * k, .812 * h, -.034], [K['sh'] * k * .97, .823 * h, -.014], .040, .047, .035)
    ear = [np.array([k * (fw + .001 * u), M[454 if k > 0 else 234, 1] - .002 * u, tz - .017 * u]) for k in (1, -1)]
    for k, E in zip((1, -1), ear):
        top = E + [-.010 * k, -.030 * u, -.018 * u]; mid = [k * n * .64, (top[1] + ny) / 2 - .004, (top[2] + nz) / 2 + .008]; bot = [k * .013, ny + .004, nz + .003]; m_ = 1.15 if kind in ('man', 'old') else .85
        f.cap(top, mid, .0100 * m_, .0088 * m_, .026); f.cap(mid, bot, .0088 * m_, .0056 * m_, .020)
        f.cap([k * .017, ny - .008, nz + .002], [k * .085, ny + .003, nz - .012], .0082, .0070, .018); f.cap([k * .085, ny + .004, nz - .010], [k * .150, .832 * h, -.026], .0072, .0075, .014)
        f.cap([k * .024, jy - .040, zt - .026], [k * .060, .842 * h, -.054], .024, .024, .04); f.cap([k * .060, .842 * h, -.054], [k * .150, .832 * h, -.036], .024, .026, .04); f.cap(E + [-.016 * k, -.018 * u, -.014 * u], E + [-.016 * k, .010 * u, -.020 * u], .0155 * u, .0155 * u, .016)
    if kind in ('man', 'old'): f.cap([0, jy - .034 * u, nz - .007 + .004], [0, jy - .052 * u, nz - .009], .0085, .0085, .012)
    if heavy: f.cap([-.018, chin[1] - .002, chin[2] - .034], [.018, chin[1] - .002, chin[2] - .034], .026, .026, .024)
    for k, E in zip((1, -1), ear if not (look.get('veil') or look.get('helm')) else ()): _ear(f, E, k, u * look.get('ears', 1.))
    V, F = f.mesh(); keep = V[:, 1] > .785 * h; F = F[keep[F].all(1)]; V, F = _pack(V, F); V, F = _biggest(V, F); return V, F, dict(kind=kind, ear=ear, ny=ny, nz=nz, c=c, r=r, jy=jy, fw=fw, tz=tz, e=e, glab=glab, neck=n, u=u, h=h, zb=zb, zt=zt)


def _ear(f, E, k, u):
    """An ear: the rolled outer edge, the inner fold, the hollow, the little flap in front and the lobe. It leans back and stands off the head."""
    t = np.radians(12); fl = np.radians(26); ax = np.array([0, np.cos(t), -np.sin(t)]); bk = np.array([k * np.sin(fl), -np.sin(t) * np.cos(fl), -np.cos(t) * np.cos(fl)]); bk /= np.linalg.norm(bk); out = np.cross(ax, bk) * 1.; out = out if out[0] * k > 0 else -out; at = lambda b, a, o=0.: E + (bk * b + ax * a + out * o) * u
    def chain(pts, r, kk=.0035):
        for (p, a), (q, b) in zip(zip(pts[:-1], r[:-1]), zip(pts[1:], r[1:])): f.cap(p, q, a * u, b * u, kk)
    a = np.radians(np.linspace(-38, 215, 14)); rim = [at(.0135 - .0165 * np.cos(q - np.radians(90) + np.pi / 2) if False else .0125 + .0165 * np.sin(q), .006 + .0245 * -np.cos(q) * -1 if False else .006 + .0245 * np.cos(q), .004) for q in a]
    # the plate between
    n = unit(out); B, A_ = unit(bk), unit(ax)
    def plate(G): d = G - at(.0115, .002, .0005); b, a_, o = d @ B, d @ A_, d @ n; e = np.sqrt((b / (.0165 * u)) ** 2 + (a_ / (.0290 * u)) ** 2); return np.maximum((e - 1) * .0165 * u, np.abs(o) - .0021 * u)
    lo, hi = E - .05 * u, E + .05 * u; f.put(plate, lo, hi, .004); chain(rim, np.linspace(.0036, .0031, len(rim)))
    b = np.radians(np.linspace(-10, 185, 9)); chain([at(.0115 + .0092 * np.sin(q), .004 + .0150 * np.cos(q), .0028) for q in b], [.0029] * 9); f.cap(at(.0055, -.0275, .0015), at(.0100, -.0225, .0015), .0050 * u, .0062 * u, .005)
    f.put(lambda G: np.linalg.norm(((G - at(.0085, -.004, .0060)) @ np.stack([B, A_, n], 1)) / [1, 1.45, .9], axis=-1) - .0068 * u, lo, hi, .001, cut=True); f.cap(at(-.0005, -.0060, .0035), at(.0012, -.0015, .0035), .0040 * u, .0034 * u, .004); f.cap(at(.006, .004, -.006), at(.008, -.010, -.006), .009 * u, .009 * u, .008)


def _pack(V, F, *more):
    u = np.unique(F); re = -np.ones(len(V), int); re[u] = np.arange(len(u)); return (V[u], re[F], *[m[u] for m in more])


def _biggest(V, F, near=None):
    m = trimesh.Trimesh(V, F, process=False); cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(F))); return _pack(V, F[max(cc, key=len)])


def sew(V, F, fV, fF, rim, tz):
    """Lays the skin on the rim of the face, cuts away what lies under it and sews the two edges together. Returns V, F of the outer skin; its first len(rim) points are the rim."""
    R = fV[rim]; n = len(rim); fN = head.normals(fV, fF); tree = cKDTree(V)
    for sg in (.030, .014):                                      # the skin comes to the rim
        N = head.normals(V, F); d, i = cKDTree(V).query(R, 6); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); S = np.einsum('ij,ijk->ik', w, V[i]); Ns = unit(np.einsum('ij,ijk->ik', w, N[i])); D = Ns * ((R - S) * Ns).sum(1, keepdims=True); D = np.clip(D, -.02, .02); D = (np.roll(D, 1, 0) + D * 2 + np.roll(D, -1, 0)) / 4
        d2 = ((V[:, None] - R[None]) ** 2).sum(-1); W = np.exp(-d2 / (2 * (sg * .5) ** 2)); V = V + (W @ D) / (W.sum(1, keepdims=True) + 1e-9) * np.exp(-np.sqrt(d2.min(1)) ** 2 / (2 * sg ** 2))[:, None]
    T = unit(np.roll(R, -1, 0) - np.roll(R, 1, 0)); O = np.cross(T, unit(fN[rim])); inn = fV.mean(0); O = O * np.sign((O * (R - inn)).sum(1).mean()); O = unit(O); d, i = cKDTree(R).query(V); side = ((V - R[i]) * O[i]).sum(1); poly = MP(R[:, :2]); cut = np.where(d < .022, side < .0032, poly.contains_points(V[:, :2]) & (V[:, 2] > tz - .02) & ~((head.normals(V, F)[:, 1] < -.35) & (V[:, 1] < R[:, 1].min() + .05))); F2 = F[~cut[F].any(1)]; V2, F2 = _biggest(V, F2)
    loops = head.order_loop(F2, None); lp = min((l for l in loops if len(l) > 20), key=lambda l: np.median(cKDTree(R).query(V2[l])[0])); A = V2[lp]; j0 = int(np.argmin(np.linalg.norm(A - R[0], axis=1))); A_ = np.roll(np.arange(len(lp)), -j0); fwd = np.linalg.norm(A[A_[len(lp) // 4]] - R[n // 4]) < np.linalg.norm(A[A_[-(len(lp) // 4)]] - R[n // 4]); A_ = A_ if fwd else np.r_[A_[0], A_[1:][::-1]]
    out = [np.array(rim) * 0 + np.arange(n)]; VV = np.vstack([R, V2]); a = [int(lp[k]) + n for k in A_]; a.append(a[0]); b = list(range(n)) + [0]; i = j = 0; Z = []
    while i < len(a) - 1 or j < n:
        da = np.linalg.norm(VV[a[i + 1]] - VV[b[j]]) if i < len(a) - 1 else 9; db = np.linalg.norm(VV[a[i]] - VV[b[j + 1]]) if j < n else 9
        if da < db: Z.append([a[i], a[i + 1], b[j]]); i += 1
        else: Z.append([a[i], b[j + 1], b[j]]); j += 1
    Z = np.array(Z); Zn = np.cross(VV[Z[:, 1]] - VV[Z[:, 0]], VV[Z[:, 2]] - VV[Z[:, 0]]); N2 = head.normals(V2, F2)
    if (Zn * N2[np.clip(Z[:, 0] - n, 0, None)]).sum() < 0: Z = Z[:, ::-1]
    FF = np.vstack([F2 + n, Z]); E = trimesh.Trimesh(VV, FF, process=False).edges_unique; dr = cKDTree(R).query(VV)[0]; w = sm(.024, .0, dr) * .5; w[:n] = 0; deg = np.bincount(E.ravel(), minlength=len(VV))
    for _ in range(10): acc = np.zeros_like(VV); np.add.at(acc, E[:, 0], VV[E[:, 1]]); np.add.at(acc, E[:, 1], VV[E[:, 0]]); VV = VV + w[:, None] * (acc / deg[:, None] - VV)
    low = VV[:, 1].min(); fill = []                                # no small hole may stay open
    for l in head.order_loop(FF, None):
        if set(l) & set(range(n)) and len(l) >= n - 4 or VV[l][:, 1].min() < low + .02 or len(l) < 3: continue
        c = len(VV); VV = np.vstack([VV, VV[l].mean(0)]); f_ = np.array([[l[k], l[(k + 1) % len(l)], c] for k in range(len(l))]); nn = np.cross(VV[f_[:, 1]] - VV[f_[:, 0]], VV[f_[:, 2]] - VV[f_[:, 0]]).sum(0); ref = N2[np.clip(np.array(l) - n, 0, len(N2) - 1)].sum(0); fill.append(f_ if nn @ ref > 0 else f_[:, ::-1]); print('   hole closed', len(l), VV[c].round(3))
    if fill: FF = np.vstack([FF, *fill])
    return VV, FF


def ratio(im, sg, w=None):
    """An image over its own slow changes: only pores, lines and stubble are left."""
    w = np.ones(im.shape[:2], np.float32) if w is None else w; bl = lambda a: gaussian_filter(a * w, sg) / (gaussian_filter(w, sg) + 1e-3); return np.dstack([im[..., k] / (bl(im[..., k]) + .01) for k in range(3)])


def unlit(img, P, C):
    """The studio's light goes out of the picture: the brightness of the skin is made even left and right, top and bottom, shine is pressed down, and the eye hollows and the sides of the nose no longer hold a painted shadow. C: classes."""
    a = np.asarray(img.convert('RGB'), np.float32) / 255; H, W = a.shape[:2]; fh = P[152, 1] - P[10, 1]; f = min(1., 260 / fh); sz = (int(W * f), int(H * f)); q = cv2.resize(a, sz, interpolation=cv2.INTER_AREA); c = cv2.resize(C.astype(np.uint8), sz, interpolation=cv2.INTER_NEAREST); b = fh * f; p2 = P[:, :2] * f; L = q.mean(-1) + .004
    face = np.zeros(c.shape, np.uint8); cv2.fillPoly(face, [p2[OVAL].astype(np.int32)], 1); core = face > 0; med = np.median(L[core & ((c == 3) | (c == 2))]); bg = gaussian_filter(L, b * .010); out = np.zeros(c.shape, np.uint8)
    for ids, gr in (((33, 160, 158, 133, 153, 144), 1.25), ((263, 387, 385, 362, 380, 373), 1.25), ((61, 40, 37, 0, 267, 270, 291, 321, 314, 17, 84, 91), 1.08), ((70, 63, 105, 66, 107, 55, 65, 52, 53, 46), 1.12), ((300, 293, 334, 296, 336, 285, 295, 282, 283, 276), 1.12)): o = p2[list(ids)]; m = o.mean(0); cv2.fillPoly(out, [cv2.convexHull(((o - m) * gr + m).astype(np.int32))], 1)
    sat = (q[..., 0] - q[..., 2]) / L; w = (core & (c != 1) & (c != 4) & (c != 0) & (out == 0) & (bg > med * .50) & (sat > .10)).astype(np.float32); lg = np.log(L); mid = np.median(lg[w > 0]); n = lambda sg: (gaussian_filter(lg * w, sg) + mid * 2e-2) / (gaussian_filter(w, sg) + 2e-2); wide = n(b * .16); near = n(b * .045); soft = gaussian_filter(w, b * .012); g = (mid - wide) * .95 + (wide - near) * .70 * soft; g = np.clip(g, -.55, .75); r = np.exp(g)
    hi = L * r / np.exp(mid); press = np.where(hi > 1.10, (1.10 + (hi - 1.10) * .35) / hi, 1.); press = 1 + (gaussian_filter(press, 1.) - 1) * soft; chroma = q / L[..., None]; mc = np.median(chroma[w > 0], 0); lc = np.dstack([(gaussian_filter(chroma[..., k] * w, b * .10) + mc[k] * 2e-2) / (gaussian_filter(w, b * .10) + 2e-2) for k in range(3)]); hue = 1 + (mc / lc - 1) * .7 * soft[..., None]
    r = cv2.resize(((r * press)[..., None] * hue).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); o = np.clip(a * r, 0, 1); print('   light taken out', round(float(np.std(wide[w > 0])), 3), 'of', round(float(np.exp(mid)), 2)); return o


def paint_face(tex, uv, fV, fF, rim, cls, size, bare=None):
    """At the rim of the face no cloth, wall or black gap may stay in the picture: such places take the nearest good skin or hair."""
    n = size; mask = np.zeros((n, n), np.uint8); cv2.fillPoly(mask, [np.round(uv[rim]).astype(np.int32)], 1); d = cv2.distanceTransform(mask, cv2.DIST_L2, 5); L = tex.mean(-1); bad = (mask > 0) & (d < 60) & np.isin(cls, (0, 4, 5)); bad |= mask == 0
    if bare is not None: yy = np.mgrid[0:n, 0:n][0]; low = yy > bare; bad |= (d < 95) & low & ((cls == 1) | (L < .72 * np.median(L[(mask > 0) & (cls == 3)])))        # a cheek without beard: no hair or shadow from beside it
    bad = cv2.dilate(bad.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0; ok = ~bad & (mask > 0); _, lb = cv2.distanceTransformWithLabels((~ok).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(ok); mp = np.zeros(lb.max() + 1, int); mp[lb[ys, xs]] = np.arange(len(ys)); k = mp[lb]; fill = tex[ys[k], xs[k]]; bl = np.dstack([gaussian_filter(fill[..., i], 16) for i in range(3)]); out = np.where(ok[..., None], tex, bl); return out


def raster(P, N, idx, uv, w, h):
    pos = np.zeros((h, w, 3), np.float32); nor = np.zeros((h, w, 3), np.float32); have = np.zeros((h, w), bool); t = uv * [w, h]
    for tri in idx:
        a, b, c = t[tri]; x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1, [w, h])
        if x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(D) < 1e-9: continue
        w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / D; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / D; w0 = 1 - w1 - w2; ins = (w0 > -.02) & (w1 > -.02) & (w2 > -.02)
        if ins.any(): q = np.stack([w0, w1, w2], -1)[ins]; yy, xx = (Y[ins] - .5).astype(int), (X[ins] - .5).astype(int); pos[yy, xx] = q @ P[tri]; nor[yy, xx] = q @ N[tri]; have[yy, xx] = True
    return pos, nor, have


def vnoise(P, sc, seed=0):
    g = np.random.default_rng(seed).random((64, 64, 64)).astype(np.float32); return map_coordinates(g, ((P / sc) % 64).T, order=1, mode='grid-wrap')


def pores(o, P, s):
    """A tile of this person's own skin, only its fine changes, taken from the cheeks and the forehead."""
    best = None; fh = P[152, 1] - P[10, 1]
    for i in (50, 280, 101, 330, 151): x, y = P[i, :2]; r = int(fh * .055); t = o[int(y) - r:int(y) + r, int(x) - r:int(x) + r]; sc = np.std(gaussian_filter(ratio(t, fh * .03).mean(-1), 1.5)); best = (sc, t) if best is None or sc < best[0] else best
    t = np.clip(ratio(best[1], fh * .009), .7, 1.35); t = 1 + (t - 1) * min(1., .050 / (float(np.std(t)) + 1e-4)); t = np.vstack([np.hstack([t, t[:, ::-1]]), np.hstack([t[::-1], t[::-1, ::-1]])]); return t


def gentle(path, out):
    """The same woman, a little softer: finer and higher brows, open eyes, fuller and warmer lips, a narrower jaw. The picture itself is bent, so shape and paint stay one."""
    im = Image.open(path).convert('RGB'); a = np.asarray(im, np.float32) / 255; P = head.landmarks(im)[:, :2]; H, W = a.shape[:2]; fh = np.linalg.norm(P[152] - P[10]); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = np.zeros((H, W)), np.zeros((H, W)); lx, ly = P[13]
    blob = lambda c, rx, ry, k=2: np.exp(-((np.abs(xx - c[0]) / (rx * fh)) ** (2 * k) + (np.abs(yy - c[1]) / (ry * fh)) ** (2 * k)))
    for up, lo, inner, eye, lid in (([70, 63, 105, 66, 107], [46, 53, 52, 65, 55], 55, (33, 133), (159, 145)), ([300, 293, 334, 296, 336], [276, 283, 282, 295, 285], 285, (263, 362), (386, 374))):
        mid = (P[up] + P[lo]) / 2; o = np.argsort(mid[:, 0]); cy = np.interp(xx[0], mid[o, 0], mid[o, 1]); c = mid.mean(0); b = np.exp(-(np.abs(xx - c[0]) / (.165 * fh)) ** 6) * np.exp(-((yy - cy) / (.060 * fh)) ** 4); lift = .014 * fh; q = yy - cy + lift; dy += b * (lift + q * .42 * np.exp(-(q / (.034 * fh)) ** 4))
        e = (P[eye[0]] + P[eye[1]]) / 2; e = np.array([e[0], (P[lid[0], 1] + P[lid[1], 1]) / 2]); b = blob(e, .13, .062); dy -= b * (yy - e[1]) * .17; dx -= b * (xx - e[0]) * .05
    top, bot = P[0, 1], P[17, 1]; b = blob((lx, ly), .17, .085); dy -= b * (yy - ly) * .20; dx -= b * (xx - lx) * -.03; b = blob((P[4, 0], P[4, 1]), .11, .10); dx += b * (xx - P[4, 0]) * .09; j = np.exp(-((yy - (P[152, 1] - .13 * fh)) / (.20 * fh)) ** 4); cx = P[152, 0]; dx += j * (xx - cx) * .055 * np.exp(-((xx - cx) / (.62 * fh)) ** 6)
    mp = lambda c: map_coordinates(c, [yy + dy, xx + dx], order=1, mode='nearest'); a = np.stack([mp(a[..., k]) for k in range(3)], -1); im2 = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); P = head.landmarks(im2)[:, :2]
    def area(ids, blur): m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(P[ids]).astype(np.int32)], 1); return gaussian_filter(m.astype(np.float32), blur * fh)
    lips = area([61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146], .008); a = a * (1 - lips[..., None] * np.array([.01, .15, .11]))
    for ids in ([33, 246, 161, 160, 159, 158, 157, 173, 133], [263, 466, 388, 387, 386, 385, 384, 398, 362]):
        m = np.zeros((H, W), np.uint8); cv2.polylines(m, [np.round(P[ids]).astype(np.int32)], False, 1, max(1, int(fh * .010)), cv2.LINE_AA); a = a * (1 - .34 * np.clip(gaussian_filter(m.astype(np.float32), .003 * fh) * 1.3, 0, 1))[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(out); return out


def hairline(B, M):
    """How high the hair begins, by how far forward a point of the skull lies."""
    E = B['ear'][0]; u = B['u']; z = np.array([-.12 * u, E[2] - .024 * u, E[2] - .010 * u, B['tz'] + .002, B['tz'] + .013 * u, M[21, 2], M[54, 2], M[103, 2], M[10, 2] + .002]); y = np.array([B['jy'] + .006 * u, B['jy'] + .014 * u, E[1] + .012 * u, E[1] + .020 * u, E[1] + .006, M[21, 1], M[54, 1] + .001, M[103, 1] + .004, M[10, 1] + .007 * u]); o = np.argsort(z); man = B['kind'] not in ('woman',); sd = int(abs(M[10, 1] * 1e5)) % 50
    def line(q):                                                  # never a drawn line: it wanders, and on a man it stands back over the temples
        x = np.abs(q[:, 0]) / u; fr = sm(B['tz'] + .012 * u, B['tz'] + .034 * u, q[:, 2]); p = np.c_[q[:, 0], q[:, 1] * 0, q[:, 2]]; w = (vnoise(p, .0085, sd) - .5) * .0075 + (vnoise(p, .0032, sd + 1) - .5) * .0050
        return np.interp(q[:, 2], z[o], y[o]) + fr * (w + (.0075 * np.exp(-((x - .041) / .013) ** 2) - .0025 * np.exp(-(x / .009) ** 2)) * u * (1. if man else .35))
    return line


_a = lambda az, el: [np.sin(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(el)), np.cos(np.radians(az)) * np.cos(np.radians(el))]
WAYS = np.array([_a(0, 85)] + [_a(k * 60, 48) for k in range(6)] + [_a(k, 10) for k in (0, 48, 100, 180, -100, -48)] + [_a(k, -35) for k in (0, 80, -80)])      # the same list stands in src/world/people/face.ts


def sight(V, N, F, mesh, n=26, spread=.30):
    """From every point, how much of the sky is open in each of 16 directions: the shader looks up the light's own direction in it, so hood, brow, nose and chin shade the skin."""
    g = np.random.default_rng(1); ray = trimesh.ray.ray_pyembree.RayMeshIntersector(mesh); out = np.zeros((len(V), 16)); facing = N @ WAYS.T; O = V + N * .0025
    for k, d in enumerate(WAYS):
        i = np.flatnonzero(facing[:, k] > -.10); D = unit(d + g.normal(0, spread, (n, 3)));
        for q in D: dd = np.tile(q, (len(i), 1)); dd = dd + N[i] * np.maximum(0, .12 - (dd * N[i]).sum(1))[:, None]; out[i, k] += ~ray.intersects_any(O[i] + unit(dd) * .001, unit(dd))
    out /= n; ok = facing > -.10; w = np.exp(5 * (WAYS @ WAYS.T - 1)); out = np.where(ok, out, (out * ok) @ w / (ok @ w + 1e-6)); E = trimesh.Trimesh(V, F, process=False).edges_unique; deg = np.bincount(E.ravel(), minlength=len(V))[:, None] + 1e-9
    for _ in range(2): acc = np.zeros_like(out); np.add.at(acc, E[:, 0], out[E[:, 1]]); np.add.at(acc, E[:, 1], out[E[:, 0]]); out = out * .5 + acc / deg * .5
    return out


def even(tone, woman):
    """One colour for all of this person's skin: the portrait's hue, no paler than people of that land and time under the sun."""
    lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); l = lin(np.asarray(tone, float)); y = l @ [.2126, .7152, .0722]; l = l * np.clip(y, .15, .235 if woman else .19) / y; return 1.055 * np.clip(l, 0, 1) ** (1 / 2.4) - .055


def skin(f, VV, FF, nr, M, B, por, cls, look, s, cam, ao_of, mesh=None):
    """Paints the outer skin and joins it to the face: one mesh, one picture. ao_of(V, N) -> how open each point is."""
    S0, ST = head.SIZE, head.STRIP; n = f['skin']; rim = f['rimi']; tris = f['F'][(f['F'] < n).all(1)]; sh = np.asarray(f['tex'], np.float32) / 255; tex = sh[:S0].copy(); uvp = f['UV'][:n] * [S0, S0 + ST]; P = head.landmarks(por); C = cv2.warpAffine(cls.astype(np.uint8), f['A2'], (S0, S0), flags=cv2.INTER_NEAREST); woman = B['kind'] in ('woman', 'heavy') and look.get('veil'); tex = paint_face(tex, uvp, f['V'][:n], tris, rim, C, S0, (P[[127, 356], :2] @ f['A2'][:, :2].T + f['A2'][:, 2])[:, 1].mean() + 8 if woman else None)
    # normals of the whole skin, so that no light shows the seam
    re = np.r_[np.array(rim), np.arange(len(VV) - nr) + n]; Va = np.vstack([f['V'][:n], VV[nr:]]); Fa = np.vstack([tris, re[FF]]); Na = head.normals(Va, Fa); f['Nskin'] = Na[:n]; Nb = Na[re]; ao = ao_of(Va, Na); aoF, aoB = ao[:n], ao[re]; see = sight(Va, Na, Fa, mesh)
    vm, idx, uv = _atlas(VV, FF); W, H = S0, S0 + ST; pos, nor, have = raster(VV[vm], Nb[vm], idx, uv, W, H); ys, xs = np.nonzero(have); q = pos[ys, xs].astype(float); no = unit(nor[ys, xs].astype(float)); aq = raster(np.repeat(aoB[vm][:, None], 3, 1), Nb[vm], idx, uv, W, H)[0][ys, xs, 0]
    o = np.asarray(por, np.float32) / 255; tone = np.median(np.vstack([tex[int(uvp_[1]) - 12:int(uvp_[1]) + 12, int(uvp_[0]) - 12:int(uvp_[0]) + 12].reshape(-1, 3) for uvp_ in ((P[[50, 280, 101, 330, 151]][:, :2] @ f['A2'][:, :2].T) + f['A2'][:, 2])]), 0); R = f['V'][rim]; T_ = even(tone, woman or B['kind'] in ('woman', 'heavy')); print('   skin tone', tone.round(3), '->', T_.round(3)); tex = np.clip(tex * (T_ / tone), 0, 1); tone = T_; r_ = tex[..., 0]; gr, br = T_[1] / T_[0], T_[2] / T_[0]; tex[..., 1] += .55 * np.clip(gr * r_ - tex[..., 1], 0, .2) * (tex[..., 2] < br * r_); tex[..., 2] += .65 * np.clip(br * r_ - tex[..., 2], 0, .3)
    # the rim's own colours run on into the skin beside it: stubble at the jaw, hair at the temple
    bl = np.dstack([gaussian_filter(tex[..., k], 5) for k in range(3)]); cen = uvp[rim].mean(0); inn = uvp[rim] + unit(cen - uvp[rim]) * 9; rc = np.stack([map_coordinates(bl[..., k], [inn[:, 1], inn[:, 0]], order=1) for k in range(3)], -1); d, i = cKDTree(R).query(q, 5); w = 1 / (d + .002) ** 2; w /= w.sum(1, keepdims=True); near = np.einsum('ij,ijk->ik', w, rc[i]); dr = d[:, 0]
    big = vnoise(q, .022, 1) - .5; mid = vnoise(q, .006, 2) - .5; warm = vnoise(q, .035, 3)[:, None] - .5; base = tone * (.99 + .10 * big + .05 * mid)[:, None] * (1 + warm * [.05, -.02, -.06]); earw = np.exp(-(np.minimum(*[np.linalg.norm((q - E - [0, 0, -.004]) / [1, 1.4, 1], axis=1) for E in B['ear']]) / .022) ** 4)[:, None]; base = base * (1 + earw * [.02, -.04, -.04])
    jaw = (R[:, 1] < M[13, 1]) & (rc.mean(1) < .82 * tone.mean()); bm = np.median(rc[jaw], 0) if jaw.sum() > 4 and not woman else None; near = near if bm is None else near * (1 + (np.clip(bm.mean() / (near.mean(1, keepdims=True) + .01), .7, 2.6) - 1) * (.75 * sm(.86, .60, near.mean(1) / tone.mean()) * sm(M[13, 1] + .01, M[13, 1] - .01, q[:, 1]))[:, None]); dark = near.mean(1) / tone.mean(); beard = (0 if woman else 1) * sm(.86, .60, dark) * sm(M[13, 1] + .004, M[13, 1] - .012, q[:, 1]); reach = .013 + .030 * beard; edge = dr + (mid * .010 + big * .012) * sm(.004, .012, dr); wn = sm(reach * 1.25, reach * .25, edge); strk = vnoise(q * [1, .32, 1], .0013, 9); wn = np.maximum(wn, sm(.010, .0, dr)); wn = wn * (1 - beard) + beard * np.maximum(sm(.0, .9, wn * 1.75 - strk * .95), sm(.005, .0, dr)); near = near * (1 + (beard * (strk - .5) * 1.1)[:, None]); col = base * (1 - wn[:, None]) + near * wn[:, None]
    # hair
    hl = hairline(B, M)(q) - look.get('scalp', 0.) + (vnoise(q * [1, .25, 1], .0016, 5) - .5) * (.004 + .020 * sm(-.02, -.06, q[:, 2] - B['c'][2])) + big * .010; rear = sm(-.02, -.06, q[:, 2] - B['c'][2]); up_ = q[:, 1] - hl - .012 * rear - .020 * rear * sm(.030, .062, np.abs(q[:, 0])); thin = vnoise(q * [1, .22, 1], .0009, 15) * .65 + vnoise(q * [1, .3, 1], .0028, 16) * .35; hz = (sm(-.0060, .0075, up_) * (1 - rear) + rear * sm(.05, .45, sm(-.020, .016, up_) * 1.45 - thin)) * (1 - earw[:, 0]); hc = np.array(look.get('hairc') or _hairc(o, cls, P)); fl = np.arctan2(q[:, 0], q[:, 2] - B['c'][2] - .02); part = np.abs(q[:, 0]); st = np.where(look.get('part', False), vnoise(np.c_[part * 0 + q[:, 2] * 1. + part * .25, part * .05, q[:, 1] * .05], .0011, 6), vnoise(np.c_[fl * .09, q[:, 1] * .06, q[:, 2] * .06], .0011, 6)); hcol = hc * .8 * (.55 + 1.05 * st * (.6 + .8 * vnoise(q, .012, 7)))[:, None]; ud = look.get('under'); hcol = hcol if ud is None else hc * [.8, .64, .52] * ud * (.45 + 1.1 * st)[:, None]      # under loose curls the scalp is dark and even, or it shows between them as pale specks
    # where the camera saw it: hair and forehead straight from the picture, the throat only its lines
    an = cam['an']; ca, sa = np.cos(an), np.sin(an); c0 = cam['pivot']; y_, z_ = q[:, 1] - c0[1], q[:, 2] - c0[2]; yy = c0[1] + y_ * ca - z_ * sa; px = q[:, 0] / s + cam['xc']; py = cam['eyepx'] - (yy - cam['eyeun']) / s; Hh, Wh = o.shape[:2]; ins = (px > 2) & (px < Wh - 3) & (py > 2) & (py < Hh - 3); mc = lambda im, od=1: map_coordinates(im, [np.clip(py, 0, Hh - 1), np.clip(px, 0, Wh - 1)], order=od)
    er = lambda m, k: cv2.erode(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(np.float32); hairw = gaussian_filter(er(cls == 1, 5), 2.); pic = np.stack([mc(o[..., k]) for k in range(3)], -1); pic = pic + (hc * .55) * (1 - np.clip(pic.mean(1, keepdims=True) / .22, 0, 1)); front = sm(.18, .50, no[:, 2]) * ins * (q[:, 1] > M[152, 1] + .02)
    col = col * (1 - hz[:, None]) + hcol * hz[:, None]; wp = front * mc(hairw) * sm(-.004, .004, q[:, 1] - hl + .012) * (0. if look.get('scalp') else 1.); col = col * (1 - wp[:, None]) + pic * wp[:, None]
    T = pores(o, P, s); th = T.shape[0]; r_ = np.hypot(q[:, 0], q[:, 2] - B['zt']); a_ = np.arctan2(q[:, 0], q[:, 2] - B['zt']); tx = (a_ * .062 / s) % th; ty = (q[:, 1] / s) % th; det = np.stack([map_coordinates(T[..., k], [ty, tx], order=1, mode='grid-wrap') for k in range(3)], -1); throat = sm(M[152, 1] + .004, M[152, 1] - .012, q[:, 1]) * sm(.35, .6, no[:, 2]) * ins * mc(gaussian_filter(er(cls == 2, 9), 3.)); lines = np.clip(np.stack([mc(k_) for k_ in np.moveaxis(np.clip(ratio(o, 7), .7, 1.3), -1, 0)], -1), .85, 1.15); det = 1 + (det - 1) * (.45 + .55 * sm(.1, .5, no[:, 2]) * ins)[:, None] + (lines - 1) * throat[:, None] * .7; sk = (1 - np.maximum(hz, wp))[:, None]; col = col * (1 + (det - 1) * sk)
    neck = sm(B['jy'] + .01, B['jy'] - .03, q[:, 1]); crease = sum(np.exp(-((q[:, 1] - (B['ny'] + t_ + .004 * np.sin(q[:, 0] * 45 + k_) - .10 * np.abs(q[:, 0]) + .006 * big)) / .0024) ** 2) for k_, t_ in enumerate((.026, .047))); crease = crease * sm(.075, .035, np.abs(q[:, 0])); col = col * (1 - .045 * crease * neck * sm(.0, .4, no[:, 2]))[:, None]
    hollow = lambda a: .80 + .20 * np.clip(a, 0, 1); col = col * hollow(aq)[:, None]; sheet = np.zeros((H, W, 3), np.float32); sheet[ys, xs] = col; ind = distance_transform_edt(~have, return_distances=False, return_indices=True); sheet = sheet[ind[0], ind[1]]
    af = raster(np.c_[aoF, aoF, aoF], Na[:n], tris, uvp / S0, S0, S0); a2 = af[0][..., 0]; ind = distance_transform_edt(~af[2], return_distances=False, return_indices=True); a2 = gaussian_filter(a2[ind[0], ind[1]], 2.); tex = tex * hollow(a2)[..., None]; left = np.vstack([tex, sh[S0:]]); f['tex'] = Image.fromarray((np.clip(np.hstack([left, sheet]), 0, 1) * 255 + .5).astype(np.uint8))
    f['UV'] = f['UV'] * [.5, 1]; off = len(f['V']); m = len(vm); f['V'] = np.vstack([f['V'], VV[vm]]); f['F'] = np.vstack([f['F'], idx + off]); f['UV'] = np.vstack([f['UV'], uv * [.5, 1] + [.5, 0]]); f['K'] = np.r_[f['K'], np.zeros(m)]; f['E'] = np.vstack([f['E'], np.zeros((m, 3))]); f['J'] = np.r_[f['J'], np.zeros(m)]; f['T'] = [np.vstack([t, np.zeros((m, 3))]) for t in f['T']]; f['bust'] = off; dark_ = np.ones((len(f['V']), 16)); dark_[:n] = see[:n]; dark_[off:] = see[re][vm]; rest = np.arange(n, off); dark_[rest] = see[:n][cKDTree(f['V'][:n]).query(f['V'][rest], 6)[1]].mean(1); f['A'] = dark_; f['Nbust'] = Nb[vm]; f['tone'] = tone; f['hairc'] = hc; f['far'] = (Va, Fa, np.vstack([np.stack([map_coordinates(tex[..., k], np.clip([uvp[:, 1], uvp[:, 0]], 0, S0 - 1), order=1) for k in range(3)], -1), _back(VV, vm, uv, sheet, W, H)[nr:]])); return f


def _back(VV, vm, uv, sheet, W, H):
    out = np.zeros((len(VV), 3)); p = np.clip((uv * [W, H]).astype(int), 0, [W - 1, H - 1]); out[vm] = sheet[p[:, 1], p[:, 0]]; return out


def _hairc(o, cls, P):
    m = cv2.erode((cls == 1).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; h = np.median(o[m], 0); h = np.clip(np.maximum(h, h * .4 + np.array([.125, .092, .072])), .05, .55); return h * .35 + h.mean() * np.array([1.30, .97, .73]) * .65 if m.sum() > 200 else np.array([.10, .08, .065])


def _atlas(V, F):
    S = V * 1.; a = xatlas.Atlas(); a.add_mesh(S.astype(np.float32), F.astype(np.uint32)); po = xatlas.PackOptions(); po.resolution = 880; po.padding = 4; po.bilinear = True; co = xatlas.ChartOptions(); co.max_iterations = 3; a.generate(co, po); vm, idx, uv = a[0]; return vm, idx.astype(int), np.clip(uv, 0, 1)


def peek(parts, path, views=((0, 0), (40, 0), (90, 0), (150, 0)), c=(0, 1.55, 0), size=.34, n=420):
    """A quick look without a browser: parts = [(V, F, colour or per-point colours)]."""
    ims = []; V = np.vstack([p[0] for p in parts]); o = np.cumsum([0] + [len(p[0]) for p in parts]); F = np.vstack([p[1] + a for p, a in zip(parts, o)]); C = np.vstack([np.broadcast_to(np.asarray(p[2], float), (len(p[0]), 3)) for p in parts]); m = trimesh.Trimesh(V, F, process=False); N = head.normals(V, F); ray = trimesh.ray.ray_pyembree.RayMeshIntersector(m); c = np.array(c)
    for yaw, pit in views:
        a, b = np.radians(yaw), np.radians(pit); D = np.array([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)]); X = np.array([np.cos(a), 0, -np.sin(a)]); Y = np.cross(D, X); g = (np.arange(n) + .5) / n * 2 - 1; u, v = np.meshgrid(g, -g); O = c + D * 2 + (X * u[..., None] + Y * v[..., None]) * size / 2; O = O.reshape(-1, 3); h = ray.intersects_first(O, np.tile(-D, (len(O), 1))); im = np.full((n * n, 3), .25); ok = h >= 0; t = F[h[ok]]; nn = m.face_normals[h[ok]]; tt = ((V[t[:, 0]] - O[ok]) * nn).sum(1) / (-(nn @ D) + 1e-9) * -1; P = O[ok] - D * np.abs(tt)[:, None]; bc = trimesh.triangles.points_to_barycentric(V[t], P); bc = np.nan_to_num(np.clip(bc, 0, 1), nan=.33); no = unit(np.einsum('ij,ijk->ik', bc, N[t])); col = np.einsum('ij,ijk->ik', bc, C[t]); li = unit(X * -.55 + Y * .55 + D * .65); im[ok] = col * (.25 + .95 * np.clip(no @ li, 0, 1))[:, None]; ims.append(im.reshape(n, n, 3))
    Image.fromarray((np.hstack(ims).clip(0, 1) * 255).astype(np.uint8)).save(path)


if __name__ == '__main__':
    import sys, json, dress as D
    out = sys.argv[1]; rows = []
    for id_ in sys.argv[2:]:
        look = D.LOOKS[id_]; Z = np.load(f"{D.TMP}/w_{look['set']}.npz"); L = json.loads(str(Z['L'])); kind = str(Z['kind']); h0 = MQ.KIND[kind]['h']; por = D.shot(f'{D.R}/art/raw/figures/{id_}_face.png'); P = head.landmarks(por); M, s, ey, an = place(P, L, h0); u = .1 * h0 / .175; V, F, B = solid(M, L, kind, u, look); print(id_, 'solid', len(F), 'tilt', round(np.degrees(an['an']), 1), 'chin', M[152].round(3), 'notch', round(B['ny'], 3))
        V, F = fast_simplification.simplify(V.astype('f4'), F.astype('i4'), target_count=7600, agg=3); V, F = np.asarray(V, float), np.asarray(F, int); f = head.build(por, M, None, iris=(.2, .115, .06)); n = f['skin']; fV, fF = f['V'][:n], f['F'][(f['F'] < n).all(1)]; rim = max(head.order_loop(fF, None), key=lambda l: np.linalg.norm(np.ptp(fV[l], 0))); VV, FF = sew(V, F, fV, fF, rim, B['tz']); print('sewn', len(FF)); peek([(f['V'], f['F'], (.75, .55, .42)), (VV, FF, (.70, .55, .45))], f'{out}/bust_{id_}.png', c=(0, M[152, 1] + .03, 0), size=.40); rows.append(np.array(Image.open(f'{out}/bust_{id_}.png')))
    Image.fromarray(np.vstack(rows)).save(f'{out}/bust.png')
