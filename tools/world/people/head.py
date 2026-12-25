"""A face that can speak: a mesh laid exactly on the head by 478 landmarks, with the sharp portrait on it, a real mouth behind the lips and real eyeballs behind the lids.
Everything moves by shape targets made here from the landmarks: jaw, round, wide, smile, brow, blink. No second picture is needed."""
import os, numpy as np, cv2
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, CloughTocher2DInterpolator
from scipy.ndimage import gaussian_filter
TOOLS = os.environ.get('IWT_PEOPLE', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../i-was-there-tools/people'))
SIZE, STRIP = 768, 256          # the face, and under it a strip for eye, teeth and mouth
TARGETS = ['jaw', 'round', 'wide', 'smile', 'brow', 'blink', 'squint']
UP_IN = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308]; LO_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308]
UP_OUT = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291]; LO_OUT = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291]
EYE = {'R': ([33, 246, 161, 160, 159, 158, 157, 173, 133], [33, 7, 163, 144, 145, 153, 154, 155, 133], 468), 'L': ([263, 466, 388, 387, 386, 385, 384, 398, 362], [263, 249, 390, 373, 374, 380, 381, 382, 362], 473)}
# rings above the upper lids, from the lid outwards
LID = {'R': [[247, 30, 29, 27, 28, 56, 190], [113, 225, 224, 223, 222, 221, 189]], 'L': [[467, 260, 259, 257, 258, 286, 414], [342, 445, 444, 443, 442, 441, 413]]}
BROW = [70, 63, 105, 66, 107, 46, 53, 52, 65, 55, 300, 293, 334, 296, 336, 276, 283, 282, 295, 285]
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_det = None


def landmarks(img):
    """478 points in pixels (z in the same unit) or None."""
    global _det
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    if _det is None: _det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(f'{TOOLS}/face_landmarker.task'), num_faces=1, min_face_detection_confidence=.2))
    a = np.array(img.convert('RGB')); r = _det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=a))
    if not r.face_landmarks:                                    # a whole figure: the face is small, so look at the top part, larger
        h, w = a.shape[:2]
        if h < w * 1.2: return None
        q = landmarks(img.crop((w // 5, 0, w * 4 // 5, w * 3 // 5)).resize((960, 960), Image.LANCZOS)); return None if q is None else q * (w * .6 / 960) + [w // 5, 0, 0]
    h, w = a.shape[:2]; return np.array([[p.x * w, p.y * h, p.z * w] for p in r.face_landmarks[0]])


def topology():
    from mediapipe.tasks.python import vision
    e = vision.FaceLandmarksConnections.FACE_LANDMARKS_TESSELATION; t = np.array([[c.start, c.end] for c in e]).reshape(-1, 3, 2)
    F = np.array([[x[0, 0], x[1, 0], x[2, 0]] for x in t]); assert all(len(set(f)) == 3 for f in F); ov = [(c.start, c.end) for c in vision.FaceLandmarksConnections.FACE_LANDMARKS_FACE_OVAL]
    return F, ov


def subdivide(F, arrays, n=1):
    """One surface, many positions: smooth (Loop) subdivision done the same way on every array."""
    from trimesh.remesh import subdivide_loop
    out = None
    for a in arrays:
        v, f = subdivide_loop(np.c_[a, np.zeros((len(a), 3 - a.shape[1]))] if a.shape[1] < 3 else a, F, n); out = (out or []) + [v[:, :a.shape[1]]]
    return out, f


def moves(M):
    """How each landmark moves for each target, in metres. M: 478x3, y up, z towards the viewer, the person's left is +x."""
    x, y, z = (M - (M[78] + M[308]) / 2).T[:, :468]; hw = np.linalg.norm(M[291] - M[61]) / 2; fh = M[10, 1] - M[152, 1]; s = fh / .175; T = {}
    chin = y[152]; low = np.zeros(468)
    nose = (M[2] - (M[78] + M[308]) / 2)[1]
    lip = {i: k / 10 for k, i in enumerate(LO_IN)}; ulip = {i: k / 10 for k, i in enumerate(UP_IN)}
    # jaw: everything under the line of the lips goes down and back with the chin, the corners go a third of the way, the cheeks follow softly
    lat = np.abs(x) / (hw * 1.0); d = np.zeros((468, 3)); under = sm(.004 * s, -.012 * s, y); far = 1 - sm(2.2, 3.4, lat); drop = np.where(lat < 1, 1 - .62 * lat ** 2.2, .38 + .32 * sm(1, 2, lat) * sm(0, chin, y))
    w = under * drop * far; w = np.maximum(w, .33 * np.exp(-((lat - 1) / .45) ** 2 - (y / (.012 * s)) ** 2))
    for i, k in lip.items():
        u = 1 - abs(2 * k - 1); w[i] = .33 + .67 * (1 - (1 - u) ** 2.4) if 0 < k < 1 else .33
    for i, k in {i: k / 10 for k, i in enumerate(LO_OUT)}.items(): u = 1 - abs(2 * k - 1); w[i] = .33 + .67 * (1 - (1 - u) ** 2.2)
    for i, k in {i: k / 10 for k, i in enumerate(UP_IN)}.items(): w[i] = .33 * (abs(2 * k - 1) ** 3) if 0 < k < 1 else .33
    for i, k in {i: k / 10 for k, i in enumerate(UP_OUT)}.items(): w[i] = .33 * (abs(2 * k - 1) ** 3)
    J = .021 * s; d[:, 1] = -J * w; d[:, 2] = -J * .32 * w; near = np.exp(-(x / (hw * 1.3)) ** 2 - ((y - .004 * s) / (.013 * s)) ** 2) * (y > 0); d[:, 1] += near * .0022 * s; d[:, 0] = -np.sign(x) * .0022 * s * np.exp(-((lat - 1) / .4) ** 2 - (y / (.02 * s)) ** 2); T['jaw'] = d
    g = np.exp(-(x / (hw * 1.35)) ** 4 - (y / (.021 * s)) ** 2)                 # the lips and a little round them
    d = np.zeros((468, 3)); d[:, 0] = -x * .34 * g; d[:, 2] = .0065 * s * g; d[:, 1] = -y * .06 * g; T['round'] = d
    d = np.zeros((468, 3)); c = np.exp(-((lat - 1.05) / .75) ** 2 - (y / (.024 * s)) ** 2); d[:, 0] = np.sign(x) * .0042 * s * c; d[:, 2] = -.0022 * s * c; d[:, 1] = -np.sign(y) * .0006 * s * g; T['wide'] = d
    d = np.zeros((468, 3)); d[:, 0] = np.sign(x) * .0062 * s * c; d[:, 1] = .0060 * s * c; d[:, 2] = -.0025 * s * c; ch = np.exp(-((lat - 1.75) / .7) ** 2 - ((y - .034 * s) / (.02 * s)) ** 2); d[:, 1] += .0042 * s * ch; d[:, 2] += .0026 * s * ch; T['smile'] = d
    by = np.mean([M[i, 1] for i in BROW]) - (M[78, 1] + M[308, 1]) / 2; d = np.zeros((468, 3)); b = np.exp(-((y - by) / (.016 * s)) ** 2); up = y > by; b = np.where(up, np.maximum(b, 1 - sm(by, y[10], y)), b); d[:, 1] = .0062 * s * b * (1 - .25 * sm(0, 1.4, lat)); T['brow'] = d
    d = np.zeros((468, 3)); q = np.zeros((468, 3))
    for e, (U, L, iris) in EYE.items():
        n = len(U); lo = np.array([M[i] for i in L]); hi = np.array([M[i] for i in U])
        for k in range(1, n - 1):
            v = lo[k] - hi[k]; d[U[k]] = v * .93; d[L[k]] = -v * .07 + 0; q[U[k]] = v * .22; q[L[k]] = -v * .2
        for r, f in zip(LID[e], (.62, .2)):
            for k, i in enumerate(r): v = lo[k + 1] - hi[k + 1]; d[i] = v * f; q[i] = v * f * .3
    T['blink'] = d; T['squint'] = q
    return [T[k] for k in TARGETS]


def strip(iris_rgb, seed=1):
    """The strip under the face: eyeball front (256 square), teeth (256 wide), tongue and mouth dark."""
    rng = np.random.default_rng(seed); W = SIZE; img = np.zeros((STRIP, W, 3), np.float32); n = STRIP; yy, xx = np.mgrid[0:n, 0:n]; u, v = (xx + .5) / n * 2 - 1, (yy + .5) / n * 2 - 1; r = np.hypot(u, v); a = np.arctan2(v, u)
    noise = gaussian_filter(rng.random((n, n)), 6); noise = (noise - noise.min()) / np.ptp(noise); scl = np.array([.80, .755, .70]) * .6 * (1 - .1 * noise[..., None]); scl = scl * (1 - np.array([.10, .30, .32]) * sm(.45, 1.0, r)[..., None])
    vein = gaussian_filter(rng.random((n, n)), 1.2); vein = np.abs(vein - .5) < .012; scl = scl * (1 - np.array([.04, .22, .2]) * (gaussian_filter(vein.astype(float), .8) * sm(.5, .9, r))[..., None])
    R = .47; q = r / R; fib = sum(np.cos(a * k + rng.random() * 6.3) * rng.random() for k in range(9, 70)) / 14; fib = .5 + .5 * np.tanh(fib * (.5 + q)); ir = np.array(iris_rgb, float); irc = ir * (.72 + .75 * fib[..., None] * sm(.25, .8, q)[..., None]); irc = irc + ir * .5 * np.exp(-((q - .5) / .14) ** 2)[..., None]
    irc = irc * (1 - .75 * sm(.80, 1.0, q)[..., None]); irc = irc * (sm(.36, .43, q)[..., None]) + .006; k = (1 - sm(.93, 1.04, q))[..., None]; img[:, :n] = scl * (1 - k) + irc * k
    # teeth: the upper row (top half) and the lower row, each unwrapped along the arch
    tw = 256; ty, tx = np.mgrid[0:n, 0:tw]
    for row, (y0, y1) in enumerate(((0, 128), (128, 256))):
        w = np.array([.9, .85, .8, .95, .8, 1.05, 1.05, .8, .95, .8, .85, .9]) if row == 0 else np.array([.9, .9, .85, .85, .72, .68, .68, .72, .85, .85, .9, .9]); c = np.r_[0, np.cumsum(w)] / w.sum() * tw; xs = tx[y0:y1]; i = np.clip(np.searchsorted(c, xs[0], 'right') - 1, 0, len(w) - 1); f = (xs[0] - c[i]) / (c[i + 1] - c[i]); edge = np.minimum(f, 1 - f)
        t = (ty[y0:y1] - y0) / 128.; t = t if row == 0 else 1 - t; jag = (rng.random(len(w)) * .07)[i]; tone = (.92 + .12 * rng.random(len(w)))[i]
        col = np.array([.60, .53, .41])[None, None] * tone[None, :, None] * (.72 + .28 * sm(.0, .16, edge))[None, :, None] * (1 - .35 * sm(.45, .1, t))[..., None]; gum = np.array([.30, .10, .09]); g = sm(.30, .22, t + .10 * (1 - 4 * (f - .5) ** 2)[None])[..., None]; col = col * (1 - g) + gum * g
        gone = (t > .93 - jag[None] - .10 * (np.abs(2 * f - 1) ** 6)[None])[..., None]; col = np.where(gone, .02, col); img[y0:y1, n:n + tw] = col
    m = img[:, n + tw:]; m[:] = np.array([.055, .016, .014]); m[128:] = np.array([.20, .065, .06]) * (.85 + .3 * noise[:128, :m.shape[1], None])
    return np.clip(img, 0, 1)


def eyeball(c, r, side):
    """The front of an eye as a dome facing +z. Returns V, F, UV in the strip."""
    nr, na = 7, 20; V, UV = [c + [0, 0, r]], [[.5, .5]]
    for i in range(1, nr + 1):
        th = (i / nr) ** .9 * 1.35
        for k in range(na):
            a = 2 * np.pi * k / na; b = r * (1 + .035 * np.exp(-(th / .42) ** 4)); V.append(c + np.array([np.sin(th) * np.cos(a), np.sin(th) * np.sin(a), np.cos(th)]) * b); q = th / 1.35; UV.append([.5 + .49 * q * np.cos(a), .5 - .49 * q * np.sin(a)])
    F = [[0, 1 + k, 1 + (k + 1) % na] for k in range(na)]
    for i in range(nr - 1):
        for k in range(na): a, b = 1 + i * na + k, 1 + i * na + (k + 1) % na; F += [[a, a + na, b + na], [a, b + na, b]]
    uv = np.array(UV); return np.array(V), np.array(F), np.c_[uv[:, 0] * STRIP / SIZE, (SIZE + uv[:, 1] * STRIP) / (SIZE + STRIP)]


def order_loop(F, start_near):
    """Boundary loops of a surface, as ordered vertex lists."""
    from collections import Counter
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); c = Counter(map(tuple, np.sort(e, 1))); nx = {a: b for a, b in e if c[tuple(sorted((a, b)))] == 1}; loops = []
    while nx:
        a = next(iter(nx)); l = [a]; b = nx.pop(a)
        while b != a and b in nx: l.append(b); b = nx.pop(b)
        loops.append(l)
    return loops


def build(portrait, M, base_colour=None, iris=None, seed=1, bake=True, match=.55):
    """portrait: PIL picture; M: 478 landmark places on the head (metres). base_colour(points) -> linear-ish rgb of the body there, for a seamless rim.
    Returns dict of arrays for the face mesh plus its picture."""
    P = landmarks(portrait); assert P is not None, 'no face found in the portrait'
    img = np.array(portrait.convert('RGB')).astype(np.float32) / 255; F0, ov = topology(); M = M.copy(); P = P.copy()
    for u, l in zip(UP_IN[1:-1], LO_IN[1:-1]):                 # lips together, the upper one resting on the lower
        m = (M[u] + M[l]) / 2; g = (M[10, 1] - M[152, 1]) / .175 * .0009; M[u] = m + [0, -g, .0004]; M[l] = m + [0, g * .3, -.0002]
    T0 = moves(M); A = M[:468].copy()
    (V, UVp, *T), F = subdivide(F0, [A, P[:468, :2], *T0], 1)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if fn[:, 2].sum() < 0: F = F[:, ::-1]
    T = [np.array(t) for t in T]; s = (M[10, 1] - M[152, 1]) / .175
    # the picture: a square round the face
    lo, hi = UVp.min(0), UVp.max(0); c = (lo + hi) / 2; half = (hi - lo).max() / 2 * 1.02; A2 = np.array([[SIZE / (2 * half), 0, -(c[0] - half) * SIZE / (2 * half)], [0, SIZE / (2 * half), -(c[1] - half) * SIZE / (2 * half)]]); tex = cv2.warpAffine(img, A2, (SIZE, SIZE), flags=cv2.INTER_AREA if half * 2 > SIZE else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 1)
    uv = (UVp - (c - half)) * SIZE / (2 * half); ovl = np.array([o for o, _ in ov]); loops = order_loop(F, None); rim = max(loops, key=lambda l: np.linalg.norm(np.ptp(V[l], 0))); mask = np.zeros((SIZE, SIZE), np.uint8); cv2.fillPoly(mask, [np.round(uv[rim]).astype(np.int32)], 255); dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    if iris is None:
        ic = []
        for e in 'RL':
            k = EYE[e][2]; q = (P[k, :2] - (c - half)) * SIZE / (2 * half); rr = np.linalg.norm(P[k + 1, :2] - P[k, :2]) * SIZE / (2 * half); yy, xx = np.mgrid[0:SIZE, 0:SIZE]; d = np.hypot(xx - q[0], yy - q[1]) / rr; ic.append(tex[(d > .5) & (d < .85) & (yy > q[1] - rr * .3)].mean(0))
        iris = np.mean(ic, 0); iris = np.clip(iris * 1.05, .10, .6)
    # hide the painted eyes and lip line behind the real ones: under each lid use the skin just outside it
    if base_colour is not None:
        gx, gy = np.meshgrid(np.arange(0, SIZE, 4) + 2, np.arange(0, SIZE, 4) + 2); q = np.c_[gx.ravel(), gy.ravel()]; pos = LinearNDInterpolator(uv, V)(q); ok = ~np.isnan(pos[:, 0]); col = np.zeros((len(q), 3), np.float32); col[ok] = base_colour(pos[ok]); wt = ok.astype(np.float32); n = gx.shape[0]; col = col.reshape(n, n, 3); wt = wt.reshape(n, n)
        bl = lambda a, w, sg: np.dstack([gaussian_filter(a[..., k] * w, sg) for k in range(3)]) / (gaussian_filter(w, sg)[..., None] + 1e-4)
        small = cv2.resize(tex, (n, n), interpolation=cv2.INTER_AREA); ratio = np.clip((bl(col, wt, 9) + .015) / (bl(small, wt, 9) + .015), .45, 2.2); rim_m = (1 - sm(6, 90, dist)); k = match + (1 - match) * rim_m; tex = np.clip(tex * np.exp(np.log(cv2.resize(ratio, (SIZE, SIZE), interpolation=cv2.INTER_CUBIC)) * k[..., None]), 0, 1)
        full = np.zeros_like(tex); yy, xx = np.nonzero(dist > 0); edge = dist[yy, xx] < 60; pts = LinearNDInterpolator(uv, V)(np.c_[xx[edge] + .5, yy[edge] + .5]); good = ~np.isnan(pts[:, 0]); bc = np.zeros((edge.sum(), 3), np.float32); bc[good] = base_colour(pts[good]); full[yy[edge][good], xx[edge][good]] = bc[good]; m = sm(4, 46, dist)[..., None]; has = (full.sum(-1, keepdims=True) > 0); tex = np.where(has, full * (1 - m) + tex * m, tex)
        out = dist <= 0; idx = cv2.distanceTransformWithLabels((out).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)[1]; ys, xs = np.nonzero(~out); lab = np.zeros(idx.max() + 1, int); lab[idx[ys, xs]] = np.arange(len(ys)); near = lab[idx[out]]; tex[out] = tex[ys[near], xs[near]]
    # eyes
    parts = dict(V=[V], F=[F], UV=[np.c_[uv[:, 0] / SIZE, uv[:, 1] / (SIZE + STRIP)]], K=[np.zeros(len(V))], E=[np.zeros((len(V), 3))], T=[T], J=[np.zeros(len(V))]); base = len(V); eyes = {}
    def add(v, f, u, kind, t=None, eye=None, jaw=0.):
        nonlocal base
        parts['V'].append(v); parts['F'].append(np.asarray(f) + base); parts['UV'].append(u); parts['K'].append(np.full(len(v), float(kind))); parts['E'].append(np.tile(eye, (len(v), 1)) if eye is not None else np.zeros((len(v), 3))); parts['T'].append(t if t is not None else [np.zeros_like(v) for _ in TARGETS]); parts['J'].append(np.full(len(v), jaw)); base += len(v)
    bl_i, sq_i = TARGETS.index('blink'), TARGETS.index('squint')
    for e, (U, L, ir) in EYE.items():
        ring = M[U + L[1:-1]]; cx = ring.mean(0); r = .0121 * s; w = np.linalg.norm(M[U[0]] - M[U[-1]]); r = max(r, w * .405)
        cxy = np.array([M[ir][0] * .5 + cx[0] * .5, M[ir][1] * .6 + cx[1] * .4]); dd = np.minimum(np.hypot(ring[:, 0] - cxy[0], ring[:, 1] - cxy[1]), r * .93); cz = np.percentile(ring[:, 2] - np.sqrt(r * r - dd ** 2), 40) - .0007; C = np.array([cxy[0], cxy[1], cz]); eyes[e] = C
        # lids lie on the ball, open and shut
        near = np.nonzero(np.linalg.norm(V[:, :2] - C[:2], axis=1) < r * 1.45)[0]
        def off(p, gap):
            d = p - C; l = np.linalg.norm(d, axis=1, keepdims=True); return np.where((l < r + gap) & (d[:, 2:] > 0), C + d / l * (r + gap), p)
        V0 = V[near].copy(); V[near] = off(V0, .0007)
        for ti in (bl_i, sq_i): T[ti][near] = off(V0 + T[ti][near], .0012) - V[near]
        ev, ef, eu = eyeball(C, r, e); add(ev, ef, eu, 1, eye=C)
        # the wet rim: a narrow band from the lid's edge back to the ball
        loop = min(loops, key=lambda l: np.linalg.norm(V[l].mean(0)[:2] - C[:2]) if l is not rim else 9); a = V[loop]; d = a - C; back = C + d / np.linalg.norm(d, axis=1, keepdims=True) * (r - .0012); nn = len(loop); uu = uv[loop] / [SIZE, SIZE + STRIP]
        ti = [t[loop] for t in T]; tb = [t.copy() for t in ti]; ff = [];
        for k in range(nn): q = (k + 1) % nn; ff += [[k, nn + k, nn + q], [k, nn + q, q]]
        add(np.vstack([a, back]), ff, np.vstack([uu, uu]), 2, t=[np.vstack([x, y]) for x, y in zip(ti, tb)])
    # mouth: lips turn inwards, then a dark hollow, two rows of teeth and a tongue
    lip = min((l for l in loops if l is not rim), key=lambda l: abs(V[l][:, 1].mean() - (M[13, 1] + M[14, 1]) / 2)); a = V[lip]; nn = len(lip); mc = (M[78] + M[308]) / 2; hw = np.linalg.norm(M[308] - M[78]) / 2; uu = uv[lip] / [SIZE, SIZE + STRIP]; dark = np.array([(SIZE - 60) / SIZE, (SIZE + 50) / (SIZE + STRIP)])
    rings, tr, us = [a], [[t[lip] for t in T]], [uu]
    for depth, sc, follow in ((.004, 1.0, 1), (.012, 1.12, .8), (.034, .8, .4)):
        v = a.copy(); v[:, 2] -= depth * s; v[:, 0] = mc[0] + (v[:, 0] - mc[0]) * sc; rings.append(v); tr.append([t[lip] * follow for t in T]); us.append(np.tile(dark, (nn, 1)) if depth > .005 else uu * .6 + dark * .4 if False else uu)
    v = np.vstack([*rings, (a.mean(0) - [0, 0, .04 * s])[None]]); ff = []
    for r_ in range(3):
        for k in range(nn): q = (k + 1) % nn; i, j = r_ * nn, (r_ + 1) * nn; ff += [[i + k, j + k, j + q], [i + k, j + q, i + q]]
    ff += [[3 * nn + k, 4 * nn, 3 * nn + (k + 1) % nn] for k in range(nn)]
    add(v, ff, np.vstack([*us, dark[None]]), 3, t=[np.vstack([*[r_[i] for r_ in tr], t[lip].mean(0, keepdims=True) * .3]) for i, t in enumerate(T)])
    ji = TARGETS.index('jaw'); jd = T0[ji][14]
    for row in (0, 1):
        n = 17; th = np.linspace(-1, 1, n); ax = hw * (1.02 if row == 0 else .92); y0 = mc[1] + (.0085 if row == 0 else -.0105) * s; y1 = mc[1] + (-.0018 if row == 0 else -.0005) * s; zf = min(M[13, 2], M[14, 2]) - (.0052 if row == 0 else .0075) * s; x = np.sin(th * 1.25) / np.sin(1.25) * ax; z = zf - (1 - np.cos(th * 1.25)) / (1 - np.cos(1.25)) * hw * .95
        top = np.c_[mc[0] + x, np.full(n, y0), z]; bot = np.c_[mc[0] + x, np.full(n, y1), z + .0006]; ux = (256 + (th * .5 + .5) * 254 + 1) / SIZE; a0, a1 = (SIZE + 2 + row * 128) / (SIZE + STRIP), (SIZE + 126 + row * 128) / (SIZE + STRIP); ff = []
        if row: top, bot = bot, top          # the lower row stands up from the jaw
        for k in range(n - 1): ff += [[k, n + k, k + 1], [k + 1, n + k, n + k + 1]]
        t = [np.zeros((2 * n, 3)) for _ in TARGETS]
        if row: t[ji][:] = jd * .96
        add(np.vstack([top, bot]), ff, np.vstack([np.c_[ux, np.full(n, a0)], np.c_[ux, np.full(n, a1)]]), 2, t=t)
    nu, nv = 9, 6; tv, tu = [], []
    for j in range(nv):
        for i in range(nu): p = i / (nu - 1) * 2 - 1; q = j / (nv - 1); tv.append([mc[0] + p * hw * .72 * np.sqrt(1 - .45 * (1 - q) ** 2), mc[1] - .0085 * s + .0045 * s * np.sqrt(max(0, 1 - p * p)) * np.sin(.4 + q * 1.5), M[14, 2] - .0125 * s - q * .028 * s]); tu.append([(540 + i * 20) / SIZE, (SIZE + 140 + j * 18) / (SIZE + STRIP)])
    ff = []
    for j in range(nv - 1):
        for i in range(nu - 1): p = j * nu + i; ff += [[p, p + 1, p + nu], [p + 1, p + nu + 1, p + nu]]
    t = [np.zeros((nu * nv, 3)) for _ in TARGETS]; t[ji][:] = jd * .8; add(np.array(tv), ff, np.array(tu), 2, t=t)
    lin = strip(np.power(iris, 2.2), seed); sheet = np.vstack([tex, np.power(lin, 1 / 2.2)]); out = {k: (np.vstack(parts[k]) if k != 'K' and k != 'J' else np.concatenate(parts[k])) for k in ('V', 'F', 'UV', 'K', 'E', 'J')}
    out['T'] = [np.vstack([p[i] for p in parts['T']]) for i in range(len(TARGETS))]; out['tex'] = Image.fromarray((sheet * 255 + .5).astype(np.uint8)); out['rim'] = V[rim]; out['rimuv'] = uv[rim]; out['rimi'] = np.array(rim); out['A2'] = A2; out['eyes'] = eyes; out['skin'] = len(V); out['jawdrop'] = float(-jd[1]); return out


def normals(V, F, skin=None):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def from_portrait(portrait, height=.178, z=.1, y=1.6):
    """Landmark places from the portrait alone (for trying the face before there is a head)."""
    P = landmarks(portrait); s = height / (P[152, 1] - P[10, 1]); c = (P[33] + P[263]) / 2; M = (P - c) * [s, -s, -s]; M[:, 1] += y; M[:, 2] += z; return M
