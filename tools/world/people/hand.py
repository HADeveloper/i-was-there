"""A grown person's hand and forearm: knuckles, finger joints, tendons, pads and thumb, and the marks painted on them (nails, creases, lines of the palm).
Built in the hand's own frame: x to the thumb side times `thumb`, y the way the fingers point, z out of the palm. Metres, at the size of a man of 1.72."""
import numpy as np, fast_simplification
from skimage.measure import marching_cubes
from arms import frame, nrm
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
#     knuckle x, y, radius at the root, length of the finger beyond the knuckle, how far the knuckle sits back
FING = [(.0285, .0860, .0091, .0750), (.0095, .0890, .0094, .0840), (-.0095, .0855, .0089, .0785), (-.0270, .0775, .0077, .0625)]


def grown(wrist, elbow, palm, fdir, thumb, curl, spread, scale=1., tris=11000, slim=1.):
    """-> V, F, marks. slim < 1 draws the fingers and the joints finer."""
    B = frame(palm, fdir); W = np.array(wrist, float); E = (np.array(elbow, float) - W) @ B / scale; T = float(thumb); caps = []; ph = []; sl = slim
    def add(a, b, ra, rb, k=.006): caps.append((np.array(a, float) * [T, 1, 1], np.array(b, float) * [T, 1, 1], ra * sl, rb * sl, k))
    # wrist, the two bones of it, and the hand's own bones as one broad slab
    add([.0080, -.050, -.001], [.0115, .012, -.001], .0172, .0158, .014); add([-.0080, -.050, -.001], [-.0120, .012, -.001], .0170, .0150, .014); add([-.0195, -.016, -.0085], [-.0190, -.010, -.0085], .0078, .0074, .006)
    for i, (x, y, r, l) in enumerate(FING):
        dz = (-.0015, -.0035, -.0025, .0005)[i]; add([x * .48, .012, -.001], [x, y - .004, dz], .0140, .0112 - .0008 * (i == 3), .013)
        add([x, y - .004, dz - .0040], [x, y + .001, dz - .0036], .0088, .0084, .004)                                       # the knuckle itself
        add([x * .42, .016, -.0112], [x * .96, y - .010, dz - .0108], .0018, .0021, .0055)                                   # the cord that lifts the finger
        a, p = 0., np.array([x, y, dz])
        for j, s in enumerate((.46, .295, .245)):
            a += curl[i] * (.55, .75, .5)[j]; d = nrm(np.array([np.sin(spread * x * 9) * np.cos(a), np.cos(a), np.sin(a)])); up = nrm(np.array([0, 0, -1.]) - d * -d[2]); q = p + d * l * s; ra, rb = r * (1.03, .95, .87)[j], r * (.93, .85, .74)[j]
            add(p, q, ra, rb, .0028); mid = (p + q) / 2; add(mid - up * .0016 - d * l * s * .18, mid - up * .0016 + d * l * s * .18, ra * .90, rb * .92, .004)      # the soft side of each joint
            if j < 2: add(q + up * .0006, q + up * .0006 + d * .0004, rb * .985, rb * .985, .0030)                       # the joint
            else: add(q - up * .0014 - d * .003, q - up * .0010, rb * .98, rb * .90, .0030)                                 # the pad of the tip
            ph.append((i, j, p * [T, 1, 1], q * [T, 1, 1], ra * sl, rb * sl, up * [T, 1, 1])); p = q
        if i < 3: x2, y2 = FING[i + 1][:2]; add([x, y + .006, dz + .002], [x2, y2 + .006, dz + .003], .0066, .0062, .007)      # the web between two fingers
    t = [np.array(v) for v in ([.0150, .0180, .0060], [.0365, .0480, .0150], [.0455, .0745, .0235], [.0465, .0975, .0320])]
    add(t[0], t[1], .0150, .0118, .010); add([.012, .022, .0085], [.027, .048, .0125], .0145, .0110, .010); add([-.0215, .020, .0060], [-.0265, .062, .0050], .0125, .0095, .010); add([.018, .070, .0040], [-.022, .066, .0045], .0085, .0080, .008)
    for j, (ra, rb) in enumerate(((.0104, .0094), (.0100, .0080))):
        p, q = t[j + 1], t[j + 2]; d = nrm(q - p); up = nrm(np.array([.62, 0, -.78]) - d * (np.array([.62, 0, -.78]) @ d)); add(p, q, ra, rb, .0035); add(p + up * .0006, p + up * .0006 + d * .0004, ra * .99, ra * .99, .0035)
        if j: add(q - up * .0016 - d * .004, q - up * .0012, rb * 1.0, rb * .92, .0035)
        ph.append((4, j + 1, p * [T, 1, 1], q * [T, 1, 1], ra * sl, rb * sl, up * [T, 1, 1]))
    add([.014, .020, -.0095], [.036, .046, -.0010], .0032, .0032, .006)                                                       # the cord of the thumb
    d = nrm(E); caps.append((np.array([.0070, -.045, -.001]), E + np.array([.006, 0, 0]), .0176 * sl, .0290 * sl, .016)); caps.append((np.array([-.0070, -.045, -.001]), E - np.array([.006, 0, 0]), .0172 * sl, .0285 * sl, .016))
    h = .0019; pts = np.array([c for k in caps for c in k[:2]]); lo, hi = pts.min(0) - .034, pts.max(0) + .034; n = np.ceil((hi - lo) / h).astype(int); D = np.full(n, .05, 'f4'); ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]
    for a, b, ra, rb, k in caps:
        m = max(ra, rb) + k + 3 * h; s = tuple(slice(max(0, int((min(a[i], b[i]) - m - lo[i]) / h)), min(n[i], int((max(a[i], b[i]) + m - lo[i]) / h) + 2)) for i in range(3)); X, Y, Z = np.meshgrid(*[ax[i][s[i]] for i in range(3)], indexing='ij', sparse=True); v = b - a; X, Y, Z = X - a[0], Y - a[1], Z - a[2]; u = np.clip((X * v[0] + Y * v[1] + Z * v[2]) / (v @ v), 0, 1); g = np.sqrt((X - u * v[0]) ** 2 + (Y - u * v[1]) ** 2 + (Z - u * v[2]) ** 2) - (ra + (rb - ra) * u); o = D[s]; w = np.clip(.5 + .5 * (o - g) / k, 0, 1); D[s] = o + (g - o) * w - k * w * (1 - w)
    V, F, _, _ = marching_cubes(D, 0, spacing=(h, h, h)); V = V + lo; V, F = fast_simplification.simplify(V.astype('f4'), F.astype('i4'), target_count=tris, agg=3); V = np.asarray(V, float); F = np.asarray(F, int); c = V[F]; vol = np.einsum('ij,ij->i', c[:, 0], np.cross(c[:, 1], c[:, 2])).sum()
    if vol < 0: F = F[:, ::-1]
    if np.linalg.det(B) < 0: F = F[:, ::-1]
    return W + (V * scale) @ B.T, F, dict(W=W, B=B, s=scale, T=T, ph=ph)


_line = lambda X, Y, P, w: np.exp(-(np.min([np.hypot(X - (a[0] + np.clip(((X - a[0]) * (b[0] - a[0]) + (Y - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2), 0, 1) * (b[0] - a[0])), Y - (a[1] + np.clip(((X - a[0]) * (b[0] - a[0]) + (Y - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2), 0, 1) * (b[1] - a[1]))) for a, b in zip(P[:-1], P[1:])], 0) / w) ** 2)


def marks(q, n, c, m, noise, work=1.):
    """Paints one hand. q, n: points and their normals in the body's metres; c: the skin there. work: how much this person's hands have worked."""
    p = (q - m['W']) @ m['B'] / m['s']; no = n @ m['B']; x, y, z = p[:, 0] * m['T'], p[:, 1], p[:, 2]; c = c.copy(); in_ = sm(-.02, .015, y); palm = sm(-.05, .55, no[:, 2]) * in_; a, b = noise(p, .011, 31) - .5, noise(p, .0035, 32) - .5
    c *= 1 + palm[:, None] * np.array([.13, .10, .12]) + ((1 - palm) * in_)[:, None] * np.array([-.05, -.07, -.09]) + (a * .16 + b * .09)[:, None]
    # which bone of which finger
    A, Q = np.array([k[2] for k in m['ph']]), np.array([k[3] for k in m['ph']]); U = np.array([k[6] for k in m['ph']]); L = np.linalg.norm(Q - A, axis=1); D = (Q - A) / L[:, None]; S = np.cross(D, U); r = np.array([(k[4], k[5]) for k in m['ph']]); J = np.array([k[1] for k in m['ph']]); fi = np.array([k[0] for k in m['ph']])
    d = p[:, None] - A[None]; al = np.einsum('ijk,jk->ij', d, D); t = np.clip(al / L, 0, 1); near = np.linalg.norm(d - (t * L)[..., None] * D[None], axis=2) - (r[:, 0] + (r[:, 1] - r[:, 0]) * t); k = near.argmin(1); I = np.arange(len(p)); on = near[I, k] < .004; al = al[I, k]; dk = d[I, k]; sx, up = (dk * S[k]).sum(1), (dk * U[k]).sum(1); lk, rk, jk = L[k], r[k, 1], J[k]; back = sm(-.2, .5, up / (rk + 1e-4)) * on; soft = (1 - back) * on; root = (jk == 0) & (fi[k] < 4)
    red = sm(.35, .95, al / lk) * (jk == 2) * on; c *= 1 + red[:, None] * np.array([.05, -.045, -.03])
    # skin gathers over a straight joint and folds under a bent one
    for e, use in ((al, ~root & (jk > 0)), (lk - al, jk < 2)):
        w = use & on & (np.abs(e) < .009); g = np.abs(e[w]); wob = (noise(p[w], .004, 33) - .5) * .0016; f = sum(np.exp(-((e[w] + wob - o) / .00055) ** 2) * v for o, v in ((-.0030, .55), (-.0010, .9), (.0012, .8), (.0034, .5))); c[w] *= 1 - (.24 * work * back[w] * f + .30 * soft[w] * (np.exp(-((e[w] + wob * .5) / .00065) ** 2) + .5 * np.exp(-((e[w] - .0024 + wob) / .0005) ** 2)))[:, None]; c[w] *= 1 + (back[w] * sm(.008, .002, g))[:, None] * np.array([.02, -.055, -.06])
    w = root & on & (al < .012) & (up > 0); c[w] *= 1 + (sm(.012, .003, np.abs(al[w] - .001)) * back[w])[:, None] * np.array([.03, -.05, -.055])
    c *= 1 - (.26 * soft * root * np.exp(-((al - .016) / .0008) ** 2))[:, None]                                                # where the finger meets the palm
    # the lines of the palm
    fl = palm * (y < .092); wv = (noise(p, .006, 34) - .5) * .003
    for P, wd, v in ((((-.036, .066), (-.018, .067), (.002, .073), (.012, .084)), .00085, .30), (((.036, .062), (.016, .058), (-.006, .050), (-.028, .040)), .00085, .28), (((.036, .060), (.018, .052), (.006, .036), (.002, .014)), .00095, .34), (((-.018, -.002), (.0, .001), (.018, -.001)), .0008, .24), (((-.017, -.009), (.0, -.006), (.017, -.008)), .0007, .16)): c *= 1 - (v * np.maximum(fl, palm * (y < .01)) * _line(x + wv, y + wv, P, wd))[:, None]
    hol = np.exp(-(((x + .002) / .018) ** 2 + ((y - .045) / .022) ** 2)) * palm; c *= 1 - .07 * hol[:, None]
    # two or three veins on the back
    bk = (1 - palm) * sm(.005, .02, y) * sm(.078, .066, y); vn = sum(_line(x + wv * 1.6, y, P, .0016) for P in (((-.016, .008), (-.017, .035), (-.0185, .066)), ((.004, .012), (.001, .040), (.0005, .068)), ((.001, .040), (.015, .062)))); c *= 1 + (bk * np.clip(vn, 0, 1))[:, None] * np.array([-.085, -.035, -.01]) * work
    # nails
    hw, hl = rk * .86, rk * np.where(fi[k] == 4, 1.02, 1.0); cy = lk + rk * .10 - hl * .42; u_, v_ = sx / hw, (al - cy) / hl; e = np.where(v_ > 0, np.abs(u_) ** 3.4 + np.abs(v_) ** 3.4, np.abs(u_) ** 2.6 + np.abs(v_) ** 2.3); tip = (jk == 2) & on & (up > rk * .05); inn = sm(1.10, .90, e) * tip; rim = np.exp(-((np.sqrt(e) - 1.03) / .10) ** 2) * tip * (v_ < .75); edge = sm(.66, .80, v_) * inn; moon = np.exp(-((v_ + .92) / .22) ** 2) * inn
    nail = np.clip(c * np.array([1.18, 1.13, 1.16]) + .05, 0, 1); c = c * (1 - inn[:, None]) + nail * inn[:, None]; c += (moon * .035)[:, None]; c = c * (1 - edge[:, None] * .55) + np.array([.74, .65, .54]) * edge[:, None] * .55; c *= 1 - (.36 * rim)[:, None] * np.array([.75, 1., 1.])
    return np.clip(c, 0, 1)
