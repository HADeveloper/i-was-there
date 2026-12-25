"""One person, from a raw picture-to-3D mesh to a file the game can move:
  body.py id [--height 1.7]    art/mesh/figures/<id>.glb + a portrait -> public/world/people/<id>.glb, and art/tmp/people/<id>.jpg to look at
Finds the joints from a front view, gives robe-friendly weights, makes a light mesh and a far one with fresh pictures, and puts the talking face on.
Hand corrections live in fix.json: {"mary": {"hem": .08, "knee": [..], "portrait": "...", ...}}."""
import sys, os, json, argparse, numpy as np, cv2
from PIL import Image, ImageDraw
import trimesh, xatlas, fast_simplification
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, distance_transform_edt
import skel, head
from glb import Glb
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.normpath(f'{HERE}/../../..'); OUT = f'{R}/public/world/people'; TMP = f'{R}/art/tmp/people'; os.makedirs(TMP, exist_ok=True)
HEIGHT = {'mary': 1.6, 'joseph': 1.72, 'mattan': 1.68, 'shimon': 1.78, 'angel': 1.9, 'elizabeth': 1.57, 'zechariah': 1.7, 'tirzah': 1.56, 'ardavan': 1.72, 'mihran': 1.69, 'priest': 1.74, 'herod': 1.74, 'man_a': 1.72, 'woman_a': 1.6, 'man_b': 1.74, 'woman_b': 1.5, 'traveller_a': 1.72, 'traveller_b': 1.74, 'guard': 1.79}
sm = head.sm


class Raw:
    def __init__(self, path, height):
        g = trimesh.load(path, force='mesh', process=False); self.V = np.array(g.vertices, float); self.F = np.array(g.faces); self.UV = np.array(g.visual.uv); m = g.visual.material; im = getattr(m, 'baseColorTexture', None) or m.image; self.tex = np.asarray(im.convert('RGB'), np.float32) / 255
        lo, hi = self.V.min(0), self.V.max(0); k = height / (hi[1] - lo[1]); f = self.V[self.V[:, 1] < lo[1] + .5 * (hi[1] - lo[1])]; c = np.median(self.V, 0); self.V = (self.V - [c[0], lo[1], c[2]]) * k; self.h = height
        self.mesh = trimesh.Trimesh(self.V, self.F, process=False); self.ray = trimesh.ray.ray_pyembree.RayMeshIntersector(self.mesh); self.N = head.normals(self.V, self.F)
        # weld by place so that smooth normals and sampling do not see picture seams
        q = np.round(self.V / 1e-5).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max() + 1; W = np.zeros((n, 3)); W[inv] = self.V; self.WV, self.WF = W, inv[self.F]; self.WF = self.WF[(self.WF[:, 0] != self.WF[:, 1]) & (self.WF[:, 1] != self.WF[:, 2]) & (self.WF[:, 0] != self.WF[:, 2])]; self.N = head.normals(self.WV, self.WF)[inv]
        P, fi = trimesh.sample.sample_surface(self.mesh, 1600000, seed=1); b = trimesh.triangles.points_to_barycentric(self.V[self.F[fi]], P); self.SP = P; self.SC = self.colour(fi, b); self.SN = np.einsum('ij,ijk->ik', b, self.N[self.F[fi]]); self.tree = cKDTree(P)

    def colour(self, fi, b):
        uv = np.einsum('ij,ijk->ik', b, self.UV[self.F[fi]]); h, w = self.tex.shape[:2]; x = np.clip(uv[:, 0] % 1 * w - .5, 0, w - 1).astype(np.float32); y = np.clip((1 - uv[:, 1] % 1) * h - .5, 0, h - 1).astype(np.float32)
        out = np.zeros((len(uv), 3), np.float32)
        for i in range(0, len(uv), 30000): s = slice(i, i + 30000); out[s] = cv2.remap(self.tex, x[s][None], y[s][None], cv2.INTER_LINEAR)[0]
        return out

    def view(self, x0, x1, y0, y1, W, back=False):
        """Straight-on picture by casting rays. Returns rgb, depth (nan where empty)."""
        H = int(round(W * (y1 - y0) / (x1 - x0))); xs = x0 + (np.arange(W) + .5) * (x1 - x0) / W; ys = y1 - (np.arange(H) + .5) * (y1 - y0) / H; X, Y = np.meshgrid(xs, ys); o = np.c_[X.ravel(), Y.ravel(), np.full(X.size, -5. if back else 5.)]; d = np.tile([0, 0, 1. if back else -1.], (len(o), 1))
        p, ri, fi = self.ray.intersects_location(o, d, multiple_hits=False); rgb = np.full((H * W, 3), .5, np.float32); z = np.full(H * W, np.nan); b = trimesh.triangles.points_to_barycentric(self.V[self.F[fi]], p); rgb[ri] = self.colour(fi, b); z[ri] = p[:, 2]; return rgb.reshape(H, W, 3), z.reshape(H, W)

    def near(self, P, k=1): return self.tree.query(P, k)[1]


def pose(img):
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    d = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(f'{head.TOOLS}/pose_landmarker_heavy.task'), min_pose_detection_confidence=.2)); r = d.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=img)); return np.array([[p.x, p.y] for p in r.pose_landmarks[0]]) if r.pose_landmarks else None


def runs(row):
    e = np.flatnonzero(np.diff(np.r_[0, row.astype(int), 0])); return e.reshape(-1, 2)


def find(raw, fix, id_):
    h = raw.h; hw = .62 * h; W = 700; rgb, zf = raw.view(-hw, hw, -.04 * h, 1.05 * h, W); _, zb = raw.view(-hw, hw, -.04 * h, 1.05 * h, W, back=True); H = rgb.shape[0]; mask = ~np.isnan(zf)
    px = lambda p: np.array([-hw + p[0] * 2 * hw, 1.05 * h - p[1] * 1.09 * h]); ix = lambda x, y: (int(np.clip((1.05 * h - y) / (1.09 * h) * H, 0, H - 1)), int(np.clip((x + hw) / (2 * hw) * W, 0, W - 1)))
    def mid(x, y, rr=3):
        i, j = ix(x, y); a = np.nanmedian(zf[max(0, i - rr):i + rr + 1, max(0, j - rr):j + rr + 1]); b = np.nanmedian(zb[max(0, i - rr):i + rr + 1, max(0, j - rr):j + rr + 1]); return float((a + b) / 2) if np.isfinite(a + b) else 0.
    P = pose((rgb * 255).astype(np.uint8)); assert P is not None, 'no body found'; q = lambda i: px(P[i]); L = {}
    # the picture's left is the person's right (+x is the person's left, and the camera looks at the face)
    for s, k, sh, el, wr, i1, i2 in (('L', 1, 11, 13, 15, 19, 17), ('R', -1, 12, 14, 16, 20, 18)):
        S, E, Wr, I = q(sh), q(el), q(wr), (q(i1) + q(i2)) / 2; L['shoulder' + s], L['elbow' + s], L['wrist' + s] = [[*p, mid(*p)] for p in (S, E, Wr)]
        d = (Wr - E) / np.linalg.norm(Wr - E); kn = Wr + d * .052 * h; L['knuckle' + s] = [*kn, mid(*kn)]; tp = Wr + d * .1 * h; L['tip' + s] = [*tp, mid(*tp)]
    hipx = .053 * h; zc = mid(0, .5 * h); L['hip'] = [hipx, .525 * h, zc]; an = (np.abs(q(27)[0]) + np.abs(q(28)[0])) / 2; an = np.clip(an, .045 * h, .09 * h); L['ankle'] = [an, .05 * h, mid(an, .045 * h) - .015 * h if np.isfinite(mid(an, .045 * h)) else zc]; L['knee'] = [(hipx + an) / 2, .285 * h, zc + .008 * h]
    shy = (L['shoulderL'][1] + L['shoulderR'][1]) / 2
    # the face, looked at closely
    top = h; fw = .17 * h; frgb, fz = raw.view(-fw, fw, top - 2 * fw, top + .0, 1024); pic = Image.fromarray((frgb * 255).astype(np.uint8)); pic.save(f'{TMP}/{id_}.head.png'); FL = head.landmarks(pic)
    if FL is not None:
        s = 2 * fw / 1024; M = np.c_[-fw + FL[:, 0] * s, top - FL[:, 1] * s, -FL[:, 2] * s]; xi = np.clip(FL[:, :2].astype(int), 0, 1023); z = fz[xi[:, 1], xi[:, 0]]; ok = np.isfinite(z); r = z - M[:, 2]; r0 = np.nanmedian(r); ok &= np.abs(r - r0) < .05
        cx, cy = M[4, 0], (M[10, 1] + M[152, 1]) / 2; u, v = (M[:, 0] - cx) / .08, (M[:, 1] - cy) / .1; B = np.c_[np.ones(len(u)), u, v, u * u, v * v, u * v]; w = ok.astype(float)
        for _ in range(4): c = np.linalg.lstsq(B * w[:, None], np.where(ok, r, 0) * w, rcond=None)[0]; e = np.where(ok, r - B @ c, 9); w = ok / (1 + (e / .004) ** 2)
        M[:, 2] += B @ c
        # the outline of the face sits exactly on the head, and what is near it eases that way
        ov = sorted({i for e in head.topology()[1] for i in e}); k = raw.near(M[ov]); D = raw.SP[k] - M[ov]; D *= np.clip(.03 / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-9), 0, 1); d2 = ((M[:, None] - M[ov][None]) ** 2).sum(-1); wg = np.exp(-d2 / .012 ** 2); M += (wg @ D) / (wg.sum(1, keepdims=True) + 1e-9) * np.clip(np.exp(-d2.min(1) / .016 ** 2), 0, 1)[:, None]
        L['face'] = M; chin = M[152]; L['chin'] = chin.tolist(); L['jaw'] = [0, (M[234, 1] + M[454, 1]) / 2 - .01, float((M[234, 2] + M[454, 2]) / 2) - .01]; eyey = (M[468, 1] + M[473, 1]) / 2
    else: chin = np.array([0, .87 * h, .08]); L['chin'] = chin.tolist(); L['jaw'] = [0, .9 * h, .01]; eyey = .93 * h
    ny = min(chin[1] - .045 * h * .7, shy + .045 * h); L['neck'] = [0, ny, mid(0, ny) - .012]; L['head'] = [0, chin[1] + .018, L['jaw'][2] - .008]; L['top'] = [0, h, 0]; L['eye'] = [0, eyey, float(L['face'][4, 2]) if FL is not None else .1]
    # the gap between arm and body, from the silhouette
    for s, k in (('L', 1), ('R', -1)):
        S, Wr = np.array(L['shoulder' + s]), np.array(L['wrist' + s]); pts = []; ys = np.linspace(shy - .05 * h, Wr[1] - .05 * h, 60)
        for y in ys:
            i, _ = ix(0, y); t = np.clip((S[1] - y) / (S[1] - Wr[1]), 0, 1.2); ax = S[0] + (Wr[0] - S[0]) * t; ja = ix(ax, y)[1]; rr = runs(mask[i]); c = ix(0, y)[1]
            for a, b in rr:
                pass
            gaps = [(rr[n][1], rr[n + 1][0]) for n in range(len(rr) - 1)]; gaps = [(a, b) for a, b in gaps if (a > c if k > 0 else b < c) and b - a > 2]
            if gaps:
                a, b = min(gaps, key=lambda g: abs((g[0] + g[1]) / 2 - c)); x = ((a + b) / 2 / W) * 2 * hw - hw
                if abs(x) < abs(ax) + .02: pts.append([abs(x), y])
        if len(pts) > 6: ap = pts[0]; g = [[abs(S[0]) * .80, S[1] + .09 * h], [abs(S[0]) + .0 * h, (S[1] * .55 + ap[1] * .45)], ap, *pts[4::6], [pts[-1][0] + .01, -.1]]
        else:
            d = (Wr - S)[:2] / np.linalg.norm((Wr - S)[:2]); n = np.array([-abs(d[1]), 0]); off = .042 * h; g = [[abs(S[0]) * .8, S[1] + .09 * h]] + [[abs(S[0] + (Wr[0] - S[0]) * t) - off * min(1, t * 3), S[1] + (Wr[1] - S[1]) * t] for t in (.12, .35, .7, 1, 1.25)]
        g.sort(key=lambda p: -p[1]); L['gap' + s] = g; L['ngap' + s] = len(pts)
    # the hem: going up from the floor, where the outline of the middle jumps out from feet or shins to cloth
    wid = []; ys = np.arange(.01, .5, .006) * h
    for y in ys:
        i = ix(0, y)[0]; lim = min(abs(np.interp(-y, [-p[1] for p in L['gapL']], [p[0] for p in L['gapL']])), abs(np.interp(-y, [-p[1] for p in L['gapR']], [p[0] for p in L['gapR']]))) ; a, b = ix(-min(lim, .32 * h), y)[1], ix(min(lim, .32 * h), y)[1]; row = mask[i, a:b]; wid.append([row.sum() * 2 * hw / W, len(runs(row))])
    wid = np.array(wid); solid = wid[:, 0]; full = np.percentile(solid[:25], 90); two = wid[:, 1] >= 2; hem = 0.
    for n in range(len(ys)):
        if two[n] or solid[n] < .62 * full: hem = ys[n] + .004 * h
        elif n > 3 and ys[n] - hem > .03 * h: break
    L['hem'] = float(np.clip(hem, .02, .5 * h)); y1 = max(L['hem'] + .03, .1)
    def rad(y): i = ix(0, y)[0]; r = runs(mask[i]); c = ix(0, y)[1]; r = [x for x in r if x[0] <= c + 20 and x[1] >= c - 20]; return max((abs(x[1] - x[0]) for x in r), default=60) * hw / W
    L['rad'] = [float(np.clip(rad(.52 * h), .1, .24)), float(np.clip(rad(y1), .12, .36))]; L.update(shoulder=L['shoulderL'], elbow=L['elbowL'], wrist=L['wristL'], knuckle=L['knuckleL'], tip=L['tipL'], gap=L['gapL'])
    for k, v in fix.items():
        if k in L or k in ('beard',): L[k] = v
    # a picture of what was found
    im = Image.fromarray((rgb * 255).astype(np.uint8)); dr = ImageDraw.Draw(im); J = skel.joints(L); to = lambda p: ix(p[0], p[1])[::-1]
    for b, p in skel.BONES:
        if p and not b.startswith('sk'): dr.line([to(J[p]), to(J[b])], fill=(255, 60, 60), width=2)
    for i in (0, 2, 4, 6): dr.line([to(J[f'sk{i}a']), to(J[f'sk{i}b']), to(J[f'sk{i}e'])], fill=(60, 120, 255), width=2)
    for s, k in (('L', 1), ('R', -1)): dr.line([to([p[0] * k, p[1]]) for p in L['gap' + s]], fill=(40, 220, 90), width=2)
    dr.line([(0, ix(0, L['hem'])[0]), (W, ix(0, L['hem'])[0])], fill=(240, 220, 40)); im.save(f'{TMP}/{id_}.joints.png'); return L


def bake(raw, V, F, size, VL=None):
    """Unwraps a light mesh and paints it from the raw one: colour, and the lost folds as a normal map."""
    vm, idx, uv = xatlas.parametrize(V.astype(np.float32), F.astype(np.uint32)) if False else _unwrap(raw.stretch(V) if getattr(raw, 'stretch', None) else V, F, size); P = V[vm]; Nl = head.normals(V, F)[vm]; pos = np.zeros((size, size, 3), np.float32); nor = np.zeros((size, size, 3), np.float32); tan = np.zeros((size, size, 3), np.float32); have = np.zeros((size, size), bool); lay = np.zeros((size, size), np.int16); t = uv * size; TL = VL[vm][idx[:, 0]] if VL is not None else None
    e1, e2 = P[idx[:, 1]] - P[idx[:, 0]], P[idx[:, 2]] - P[idx[:, 0]]; d1, d2 = uv[idx[:, 1]] - uv[idx[:, 0]], uv[idx[:, 2]] - uv[idx[:, 0]]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; det = np.where(np.abs(det) < 1e-12, 1e-12, det); T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]
    for f, tri in enumerate(idx):
        a, b, c = t[tri]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1; x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, size), min(y1, size)
        if x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(D) < 1e-9: continue
        w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / D; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / D; w0 = 1 - w1 - w2; ins = (w0 > -.02) & (w1 > -.02) & (w2 > -.02)
        if not ins.any(): continue
        w = np.stack([w0, w1, w2], -1)[ins]; yy, xx = (Y[ins] - .5).astype(int), (X[ins] - .5).astype(int); pos[yy, xx] = w @ P[tri]; nor[yy, xx] = w @ Nl[tri]; tan[yy, xx] = T[f]; have[yy, xx] = True
        if TL is not None: lay[yy, xx] = TL[f]
    ys, xs = np.nonzero(have); q = pos[ys, xs]; n = nor[ys, xs]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; col = np.zeros_like(q); hn = np.zeros_like(q)
    for li, (tree, SC, SN) in enumerate(raw.lay if TL is not None else [(raw.tree, raw.SC, raw.SN)]):
        g = lay[ys, xs] == li
        if not g.any(): continue
        dd, k = tree.query(q[g], 6, workers=-1); fit = np.einsum('ijk,ik->ij', SN[k], n[g]); wt = np.where(fit > .1, 1, .02) / (dd + .0006); wt /= wt.sum(1, keepdims=True); col[g] = np.einsum('ij,ijk->ik', wt, SC[k]); hn[g] = np.einsum('ij,ijk->ik', wt, SN[k])
        if getattr(raw, 'paint', None) is not None: col[g] = raw.paint(q[g], n[g], li, col[g])
    hn /= np.linalg.norm(hn, axis=1, keepdims=True) + 1e-9
    C = np.zeros((size, size, 3), np.float32); C[ys, xs] = col; Nm = np.zeros((size, size, 3), np.float32); Nm[..., 2] = 1; tg = tan[ys, xs]; tg = tg - n * np.sum(tg * n, 1, keepdims=True); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9; bt = np.cross(n, tg); hx, hy, hz = np.sum(hn * tg, 1), np.sum(hn * bt, 1), np.sum(hn * n, 1); bad = hz < .2; hx[bad] = hy[bad] = 0; hz[bad] = 1; Nm[ys, xs] = np.c_[hx, hy, hz]
    ind = distance_transform_edt(~have, return_distances=False, return_indices=True); C = C[ind[0], ind[1]]; Nm = Nm[ind[0], ind[1]]; Nm = np.dstack([gaussian_filter(Nm[..., i], .6) for i in range(3)])
    return vm, idx, uv, Image.fromarray((C * 255 + .5).clip(0, 255).astype(np.uint8)), Image.fromarray(((Nm * .5 + .5) * 255 + .5).clip(0, 255).astype(np.uint8))


def _unwrap(V, F, size):
    a = xatlas.Atlas(); a.add_mesh(V.astype(np.float32), F.astype(np.uint32)); po = xatlas.PackOptions(); po.resolution = size; po.padding = 3 if size > 600 else 2; po.bilinear = True; co = xatlas.ChartOptions(); co.max_iterations = 2; a.generate(co, po); vm, idx, uv = a[0]; return vm, idx.astype(int), np.clip(uv, 0, 1)


def light(raw, n, keep_head=1.):
    V, F = fast_simplification.simplify(raw.WV.astype(np.float32), raw.WF.astype(np.int32), target_count=n, agg=5); V = np.asarray(V, float); F = np.asarray(F, int); m = trimesh.Trimesh(V, F, process=True); m.merge_vertices(); m.update_faces(m.nondegenerate_faces()); cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(m.faces)), min_len=30)
    if len(cc): m.update_faces(np.concatenate(cc)); m.remove_unreferenced_vertices()
    return np.array(m.vertices), np.array(m.faces)


def finish(id_, L, raw, layers, f, k, por):
    """Layers of clothes and skin -> the same file `make` writes. k scales the whole person at the very end."""
    def lighter(sc):
        Vs, Fs, VL, n = [], [], [], 0
        for i, (nm, V, F, C, tris, kd, *_) in enumerate(layers):
            if nm == 'locks' and sc == 1 or nm == 'head' and sc == 1 and getattr(raw, 'bust', None) or nm in ('edge', 'veiledge') and sc < 1: continue
            if nm == 'head' and sc < 1 and getattr(raw, 'bust', None): V, F = _shell(V, F, int(tris * .30)); tris = 0
            if tris and len(F) > tris * sc: V, F = fast_simplification.simplify(V.astype('f4'), F.astype('i4'), target_count=int(tris * sc), agg=4); V, F = np.asarray(V, float), np.asarray(F, int)
            if nm in ('knot', 'locks') and sc < 1 and len(F) > 1500: F = F[(np.arange(len(F)) // 80) % 2 == 0]; u = np.unique(F); V, F = V[u], np.searchsorted(u, F)      # every other lock is enough from afar
            Vs.append(V); Fs.append(F + n); VL.append(np.full(len(V), i)); n += len(V)
        return np.vstack(Vs), np.vstack(Fs), np.concatenate(VL)
    V, F, VL = lighter(1.); g = Glb(); Jn = skel.joints(L); hi = len(layers) - 1; ishead = VL == hi
    # under the face the head steps back
    from matplotlib.path import Path as MP
    rim = f['rim']; c = rim[:, :2].mean(0); inside = lambda P, s: MP((rim[:, :2] - c) * s + c).contains_points(P[:, :2]); T = V[F].mean(1); fz = _face_depth(f, T); cut = ishead[F[:, 0]] & inside(T, .84) & (T[:, 2] > fz - .035); F = F[~cut]; tuck = ishead & inside(V, .97) & (V[:, 2] > _face_depth(f, V) - .02); V[tuck, 2] = np.minimum(V[tuck, 2], _face_depth(f, V[tuck]) - .0024); used = np.unique(F); re = -np.ones(len(V), int); re[used] = np.arange(len(used)); V, F, VL = V[used], re[F], VL[used]
    def weigh(V, F, VL, sm_=3):
        af = np.zeros(len(V))
        for i, l in enumerate(layers): v = VL == i; af[v] = l[6][cKDTree(l[1]).query(V[v])[1]] if len(l) > 6 else 1. * np.sign(V[v, 0]) if l[0] in ('hand', 'arms') else 0
        W = skel.weights(V, F, L, sm_, arm={'L': np.clip(af, 0, 1), 'R': np.clip(-af, 0, 1)}); H, NK, CH = skel.IDX['head'], skel.IDX['neck'], skel.IDX['chest']; hm = VL == hi; W[hm] = 0; y = V[:, 1]; low = L['chin'][1]; t = sm(low - max(.05, L['beard']) * 1.0, low - .005, y) if L['beard'] > .02 else np.ones(len(V)); t = np.where(V[:, 2] < L['neck'][2] + .02, np.minimum(1, t + .4), t); W[hm, H] = (.35 + .65 * t)[hm]; W[hm, NK] = (.65 * (1 - t))[hm] * .6; W[hm, CH] = (.65 * (1 - t))[hm] * .4
        nk = np.array([layers[i][0] == 'neck' for i in range(len(layers))])[VL]; a = sm(L['neck'][1] - .035, L['chin'][1] + .0, y); W[nk] = 0; W[nk, H] = (a ** 2)[nk]; W[nk, NK] = (2 * a * (1 - a))[nk]; W[nk, CH] = ((1 - a) ** 2)[nk]
        for i, l in enumerate(layers):
            if l[0] in ('knot', 'locks'): v = VL == i; W[v] = 0; W[v, H] = sm(L['eyey'] - .20, L['eyey'] - .08, V[v, 1]); W[v, NK] = 1 - W[v, H]
        if getattr(raw, 'bust', None):
            for i, l in enumerate(layers):
                v = VL == i
                if l[0] == 'turban': W[v] = 0; W[v, H] = 1
                if l[0] in ('veil', 'veiledge', 'head'): W[v] = throat(V[v], L, raw.bust, .02 if l[0] != 'head' else 0.)
        for i, l in enumerate(layers):               # bare feet and shins go with the leg inside the cloth
            if l[0] in ('foot', 'legs'):
                v = VL == i; W[v] = 0
                for s, k_ in (('L', 1), ('R', -1)):
                    q = v & (V[:, 0] * k_ > 0); c_ = skel.chain(-V[q, 1], [(-Jn['shin' + s][1], .06), (-(Jn['foot' + s][1] + .012), .02)]); toe = sm(Jn['foot' + s][2] + .02, Jn['foot' + s][2] + .05, V[q, 2]); c_ = c_ * (1 - toe)[:, None]; c_[:, 2] += toe
                    for b_, j in (('thigh', 0), ('shin', 1), ('foot', 2)): W[np.flatnonzero(q), skel.IDX[b_ + s]] = c_[:, j]
        jaw_weight(V, L, W); return W
    size = 1024; vm, idx, uv, col, nm = bake(raw, V, F, size, VL); W = weigh(V, F, VL); O, Q = skel.pack(W); J = {b: p * k for b, p in Jn.items()}; root, sk = skel.add_skeleton(g, J); nodes = [root]; kinds = np.zeros(len(V))
    for i, l in enumerate(layers): v = VL == i; kinds[v] = l[5] if np.isscalar(l[5]) else l[5][cKDTree(l[1]).query(V[v])[1]]
    kinds = kinds
    m = g.material('body', tex=g.image(col, 86), normal=g.image(nm, 82), roughness=.93); p = g.prim(V[vm] * k, idx, m, N=_layer_normals(V, F)[vm], UV=uv, JNT=O[vm], W=Q[vm], extra={'_K': kinds[vm]}); g.j['meshes'].append({'name': 'near', 'primitives': [p]}); nodes.append(g.node(name='near', mesh=0, skin=sk)); _face_prim(g, f, L, Jn, k, raw, nodes, sk); _hair_prim(g, L, k, getattr(raw, 'strips', None), nodes, sk)
    raw.small = True; raw.names = [l[0] for l in layers]; Vl, Fl, VLl = lighter(.24)
    if getattr(raw, 'bust', None): vm, idx, uv, col, Nf = _far_bake(raw, Vl, Fl, VLl, f, L, len(layers) - 1)
    else: vm, idx, uv, col, _ = bake(raw, Vl, Fl, 384, VLl); Nf = head.normals(Vl, Fl)[vm]
    O, Q = skel.pack(weigh(Vl, Fl, VLl, 2)); mm = g.material('far', tex=g.image(col, 78), roughness=.95); p = g.prim(Vl[vm] * k, idx, mm, N=Nf, UV=uv, JNT=O[vm], W=Q[vm]); g.j['meshes'].append({'name': 'far', 'primitives': [p]}); nodes.append(g.node(name='far', mesh=len(g.j['meshes']) - 1, skin=sk)); f['tex'].save(f'{TMP}/{id_}.face.png')
    T_ = next(l for l in layers if l[0] == 'tunic')[1]; hipr = np.percentile(np.abs(T_[np.abs(T_[:, 1] - L['hip'][1]) < .03][:, 0]), 90); hemr = np.percentile(np.hypot(*T_[T_[:, 1] < L['hem'] + .05][:, [0, 2]].T), 80); g.j['nodes'][root]['extras'] = {'hem': L['hem'] * k, 'rad': [float(hipr * k), float(hemr * k)], 'top': raw.h, 'eye': [v * k for v in L['eye']], 'jaw': .15}; g.j['scenes'][0]['nodes'] = nodes; out = f'{OUT}/{id_}.glb'; g.save(out); import subprocess; subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pack.mjs'), out], check=True)
    import fcntl; lk = open(f'{TMP}/index.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX); ids = json.load(open(f'{OUT}/index.json')); json.dump(sorted({*ids, id_}), open(f'{OUT}/index.json', 'w')); print(id_, 'dressed: near', len(F), 'face', len(f['F']), 'far', len(Fl), f"{os.path.getsize(out)/1e6:.2f} MB", os.path.basename(por), flush=True)


def _shell(V, F, n):
    """The head as seen from outside: nothing of the mouth and the backs of the eyes, no open seams, few triangles."""
    m = trimesh.Trimesh(V, F, process=False); ray = trimesh.ray.ray_pyembree.RayMeshIntersector(m); c, fn = m.triangles_center, m.face_normals; g = np.random.default_rng(2); seen = np.zeros(len(F), bool)
    for _ in range(18): i = np.flatnonzero(~seen); d = g.normal(size=(len(i), 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); d = d + fn[i] * 1.02; d /= np.linalg.norm(d, axis=1, keepdims=True); seen[i] = ~ray.intersects_any(c[i] + fn[i] * .0004, d)
    F = F[seen]; m = trimesh.Trimesh(V, F, process=False); cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(F)), min_len=1); _, inv = np.unique(np.round(V / 2e-5).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel(); W = np.zeros((inv.max() + 1, 3)); W[inv] = V; F = inv[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; u, G = np.unique(F, return_inverse=True); W, F = W[u], G.reshape(-1, 3)
    if len(F) > n: W, F = fast_simplification.simplify(W.astype('f4'), F.astype('i4'), target_count=n, agg=3); W, F = np.asarray(W, float), np.asarray(F, int)
    return W, F


def _far_bake(raw, V, F, VL, f, L, hi, size=384, pw=192):
    """The distant body: clothes on the left of the picture, and on the right the front of the head, looked at from all round and laid out flat, so that a face keeps its eyes at thirty steps."""
    from scipy.ndimage import map_coordinates
    M = L['face']; cz = float(raw.bust['zt']) if 'zt' in raw.bust else float(M[234, 2]); y1 = float(M[10, 1]) + .055; y0 = float(M[152, 1]) - .030; wide = np.radians(112); ax = .36
    where = lambda P: (np.arctan2(P[:, 0], P[:, 2] - cz) / wide, (y1 - P[:, 1]) / (y1 - y0)); squeeze = lambda t: .5 + .5 * ((1 + ax) * t - ax * np.sign(t) * np.abs(t) ** 3) if False else .5 + .5 * np.sign(t) * ((1 + ax) * np.abs(t) - ax * np.abs(t) ** 2)
    t, v = where(V); head_ = VL[F[:, 0]] == hi; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12; c = V[F].mean(1); out = np.c_[c[:, 0], 0 * c[:, 0], c[:, 2] - cz]; out /= np.linalg.norm(out, axis=1, keepdims=True); a = head_ & (np.abs(t)[F] < .985).all(1) & (v[F] > .008).all(1) & (v[F] < .992).all(1) & ((fn * out).sum(1) > -.35)
    rest = F[~a]; u = np.unique(rest); re = -np.ones(len(V), int); re[u] = np.arange(len(u)); vm, idx, uv, col, _ = bake(raw, V[u], re[rest], size, VL[u]); vm = u[vm]
    # the head's own picture, by looking in from outside along every direction
    Hv, Hf, Huv = f['V'], f['F'], f['UV']; ray = trimesh.ray.ray_pyembree.RayMeshIntersector(trimesh.Trimesh(Hv, Hf, process=False)); ss = 3; gx = (np.arange(pw * ss) + .5) / (pw * ss) * 2 - 1; tt = np.linspace(0, 1, 2001); g_ = np.interp(np.abs(gx), (1 + ax) * tt - ax * tt ** 2, tt) * np.sign(gx) * wide; gy = y1 - (np.arange(size * ss) + .5) / (size * ss) * (y1 - y0); A, Y = np.meshgrid(g_, gy); D = np.stack([np.sin(A), 0 * A, np.cos(A)], -1).reshape(-1, 3); O = np.array([0, 0, cz]) + D * .4; O[:, 1] = Y.ravel(); h = ray.intersects_first(O, -D); ok = h >= 0; T = Hv[Hf[h[ok]]]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); s = ((T[:, 0] - O[ok]) * n).sum(1) / ((-D[ok] * n).sum(1) + 1e-15); P = O[ok] - D[ok] * s[:, None]; bc = np.clip(np.nan_to_num(trimesh.triangles.points_to_barycentric(T, P), nan=.33), 0, 1); q = np.einsum('ij,ijk->ik', bc, Huv[Hf[h[ok]]]); tex = np.asarray(f['tex'].convert('RGB'), np.float32) / 255; im = np.zeros((size * ss * pw * ss, 3), np.float32); im[ok] = np.stack([map_coordinates(tex[..., i], [q[:, 1] * tex.shape[0] - .5, q[:, 0] * tex.shape[1] - .5], order=1, mode='nearest') for i in range(3)], -1); im = im.reshape(size * ss, pw * ss, 3); have = ok.reshape(size * ss, pw * ss); ind = distance_transform_edt(~have, return_distances=False, return_indices=True); im = im[ind[0], ind[1]].reshape(size, ss, pw, ss, 3).mean((1, 3)); im = np.clip(im + (im - np.dstack([gaussian_filter(im[..., i], 1.6) for i in range(3)])) * .55, 0, 1)
    pic = Image.fromarray(np.hstack([np.asarray(col), (im * 255 + .5).astype(np.uint8)])); W = size + pw; Fa = F[a]; ua = np.unique(Fa); ra = -np.ones(len(V), int); ra[ua] = np.arange(len(ua)); uvA = np.c_[(size + np.clip(squeeze(t[ua]), .006, .994) * pw) / W, v[ua]]; N = head.normals(V, F); hv = np.flatnonzero(VL == hi); Nh = _whole_normals(f); dd, ii = cKDTree(f['V'][:f['skin']]).query(V[hv], 4); w = 1 / (dd + 5e-4); w /= w.sum(1, keepdims=True); nn = np.einsum('ij,ijk->ik', w, Nh[ii]); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; nr = (dd[:, 0] < .006) & ((nn * N[hv]).sum(1) > .3); N[hv[nr]] = nn[nr]
    lk = np.isin(VL, [i for i, nm in enumerate(raw.names) if nm == 'locks']); o_ = V[lk] - [0, float(M[10, 1]) - .06, cz - .01]; o_ /= np.linalg.norm(o_, axis=1, keepdims=True) + 1e-9; m_ = N[lk] * .45 + o_; N[lk] = m_ / (np.linalg.norm(m_, axis=1, keepdims=True) + 1e-9)
    return np.r_[vm, ua], np.vstack([idx, ra[Fa] + len(vm)]), np.vstack([uv * [size / W, 1], uvA]), pic, N[np.r_[vm, ua]]


def _hair_prim(g, L, k, s, nodes, sk):
    if not s: return
    V = s['V']; y = V[:, 1]; H, NK, CH = skel.IDX['head'], skel.IDX['neck'], skel.IDX['chest']; h = sm(L['eyey'] - .20, L['eyey'] - .08, y); c = sm(L['shoulder'][1] + .06, L['shoulder'][1] - .04, y); W = np.zeros((len(V), len(skel.IDX))); W[:, H] = h; W[:, CH] = (1 - h) * c; W[:, NK] = (1 - h) * (1 - c); b = s.get('W'); b = np.full((len(V), 2), np.nan) if b is None else b; r = np.isfinite(b[:, 0]); W[r] = 0; W[r, skel.IDX['jaw']] = b[r, 1] * (1 - b[r, 0]); W[r, H] = (1 - b[r, 1]) * (1 - b[r, 0]); W[r, NK] = b[r, 0] * .5; W[r, CH] = b[r, 0] * .5; O, Q = skel.pack(W)
    p = g.prim(V * k, s['F'], g.material('hair', roughness=.5), N=s['N'], JNT=O, W=Q, C=s['C'], extra={'_S': s['UV']}); g.j['meshes'].append({'name': 'hair', 'primitives': [p]}); nodes.append(g.node(name='hair', mesh=len(g.j['meshes']) - 1, skin=sk)); print('   hair', len(s['F']))


def _layer_normals(V, F): return head.normals(V, F)


def throat(V, L, B, low=0.):
    """Skull, then neck, then chest: how the skin of the throat shares a turn of the head."""
    M = L['face']; H, NK, CH = skel.IDX['head'], skel.IDX['neck'], skel.IDX['chest']; z = V[:, 2]; up = np.interp(z, [-.09, B['tz'], M[152, 2]], [B['jy'] + .012, B['jy'] + .004, M[152, 1] - .004]) - low; dn = np.interp(z, [-.09, .0], [B['ny'] + .020, B['ny'] - .004]) - low; a = np.clip((V[:, 1] - dn) / np.maximum(up - dn, .02), 0, 1); W = np.zeros((len(V), len(skel.BONES))); h = sm(.35, 1., a); c = sm(.55, .0, a); W[:, H] = h; W[:, CH] = c * (1 - h); W[:, NK] = 1 - W[:, H] - W[:, CH]; return W


def _face_prim(g, f, L, J, k, raw, nodes, sk):
    Vf, Ff = f['V'], f['F']; Wf = np.zeros((len(Vf), len(skel.BONES))); Wf[:, skel.IDX['head']] = 1; jw = jaw_weight(Vf, L, Wf); s = f['skin']; ji = head.TARGETS.index('jaw'); an = .15        # the jaw bone turns this much when the jaw target is full on
    Wf[s:, skel.IDX['head']] = 1; Wf[s:, skel.IDX['jaw']] = 0; d = Vf - J['jaw']; rot = np.c_[d[:, 0], d[:, 1] * np.cos(an) - d[:, 2] * np.sin(an), d[:, 1] * np.sin(an) + d[:, 2] * np.cos(an)] - d
    if f.get('bust'): b = f['bust']; Wb = throat(Vf[b:], L, raw.bust); jb = jaw_weight(Vf[b:], L, Wb); Wf[b:] = Wb
    # near the rim the face goes where the bone takes the skin beside it; inside, the target decides
    dist = cKDTree(f['rim']).query(Vf[:s])[0]; q = sm(.0, .022, dist)[:, None]; t = f['T'][ji]; w = jw[:s, None]; t[:s] = t[:s] * q + rot[:s] * w * (1 - q) - rot[:s] * w
    for i, tt in enumerate(f['T']):
        if i != ji: tt[:s] *= q
    O, Q = skel.pack(Wf); mf = g.material('face', tex=g.image(f['tex'], 88), roughness=.6); pr = g.prim(Vf * k, Ff, mf, N=_whole_normals(f) if f.get('bust') else _blend_normals(f, raw), UV=f['UV'], JNT=O, W=Q, morphs=[t * k for t in f['T']], extra={'_K': f['K'], '_E': f['E'] * k, **({f'_A{i}': (np.clip(f['A'][:, i * 4:i * 4 + 4], 0, 1) * 255 + .5).astype('uint8') for i in range(4)} if 'A' in f else {})}); g.j['meshes'].append({'name': 'face', 'primitives': [pr], 'extras': {'targetNames': head.TARGETS}}); nodes.append(g.node(name='face', mesh=len(g.j['meshes']) - 1, skin=sk))


def jaw_weight(V, L, W):
    """How much of the head's weight the jaw takes, below and round the face: the beard and throat follow the chin."""
    if 'face' not in L: return
    M = L['face']; my = (M[13, 1] + M[14, 1]) / 2; hw = abs(M[454, 0] - M[234, 0]) / 2; chin = M[152, 1]; x, y, z = V.T; z0 = L['jaw'][2]
    w = sm(my + .004, (my + chin) / 2, y) * sm(z0 - .0, z0 + .05, z) * (1 - sm(.55 * hw, 1.02 * hw, np.abs(x - M[152, 0]))); w = np.where(y > my, 0, w); h = skel.IDX['head']; j = skel.IDX['jaw']; mv = W[:, h] * w; W[:, j] += mv; W[:, h] -= mv; return w


def make(id_, height=None):
    fx = json.load(open(f'{HERE}/fix.json')) if os.path.exists(f'{HERE}/fix.json') else {}; fix = fx.get(id_, {}); raw = Raw(f'{R}/art/mesh/figures/{id_}.glb', height or HEIGHT.get(id_, 1.7)); L = find(raw, fix, id_)
    por = next((p for p in (fix.get('portrait') and f"{R}/{fix['portrait']}", f'{R}/art/raw/figures/{id_}_face.png', f'{R}/art/cast/faces/{id_}.n.png') if p and os.path.exists(p)), None); g = Glb(); J = skel.joints(L); root, sk = skel.add_skeleton(g, J); nodes = [root]; body = ('face' in L)
    f = None
    if body:
        M = L['face']; portrait = Image.open(por).convert('RGB') if por else Image.open(f'{TMP}/{id_}.head.png')
        def base(p): k = raw.near(p + [0, 0, .0], 3); return raw.SC[k].mean(1)
        f = head.build(portrait, M, base, iris=fix.get('iris'), match=fix.get('match', .55)); rim = f['rim']
    V, F = light(raw, 8600 if f else 12000)
    if f:
        # take away the soft face under the new one, leaving a margin that tucks in behind it
        from matplotlib.path import Path as MP
        c = rim[:, :2].mean(0); inside = lambda P, s: MP((rim[:, :2] - c) * s + c).contains_points(P[:, :2]); zmin = rim[:, 2].min(); T = V[F].mean(1); fN = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fz = _face_depth(f, T); cut = inside(T, .86) & (T[:, 2] > fz - .03) & (T[:, 1] > rim[:, 1].min() - .01); F = F[~cut]; tuck = inside(V, .985) & (V[:, 2] > _face_depth(f, V) - .012); V[tuck, 2] = np.minimum(V[tuck, 2], _face_depth(f, V[tuck]) - .0022)
        used = np.unique(F); re = -np.ones(len(V), int); re[used] = np.arange(len(used)); V, F = V[used], re[F]
        # the rim of the face lies on the raw surface
    beard = max(0., float(fix.get('beard', 0))); L['beard'] = beard
    vm, idx, uv, col, nm = bake(raw, V, F, 1024); W = skel.weights(V, F, L); jaw_weight(V, L, W); O, Q = skel.pack(W); m = g.material('body', tex=g.image(col, 84), normal=g.image(nm, 80), roughness=.93)
    p = g.prim(V[vm], idx, m, N=head.normals(V, F)[vm], UV=uv, JNT=O[vm], W=Q[vm]); g.j['meshes'].append({'name': 'near', 'primitives': [p]}); nodes.append(g.node(name='near', mesh=len(g.j['meshes']) - 1, skin=sk))
    if f:
        _face_prim(g, f, L, J, 1., raw, nodes, sk); f['tex'].save(f'{TMP}/{id_}.face.png')
    Vl, Fl = light(raw, 2800); vm, idx, uv, col, _ = bake(raw, Vl, Fl, 384); O, Q = skel.pack(skel.weights(Vl, Fl, L, 2)); mm = g.material('far', tex=g.image(col, 78), roughness=.95); p = g.prim(Vl[vm], idx, mm, N=head.normals(Vl, Fl)[vm], UV=uv, JNT=O[vm], W=Q[vm]); g.j['meshes'].append({'name': 'far', 'primitives': [p]}); nodes.append(g.node(name='far', mesh=len(g.j['meshes']) - 1, skin=sk))
    g.j['nodes'][root]['extras'] = {'hem': L['hem'], 'rad': L['rad'], 'top': raw.h, 'eye': L['eye'], 'jaw': .15}; g.j['scenes'][0]['nodes'] = nodes; out = f'{OUT}/{id_}.glb'; g.save(out); import subprocess; subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pack.mjs'), out], check=True)
    import fcntl; lk = open(f'{TMP}/index.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX); ids = json.load(open(f'{OUT}/index.json')); ids = sorted({*ids, id_}); json.dump(ids, open(f'{OUT}/index.json', 'w')); print(id_, 'near', len(F), 'face', len(f['F']) if f else 0, 'far', len(Fl), f"{os.path.getsize(out)/1e6:.2f} MB", 'hem', round(L['hem'], 3), 'rad', np.round(L['rad'], 2), 'gaps', L['ngapL'], L['ngapR'], 'portrait', por and os.path.basename(por), flush=True)


def _face_depth(f, P):
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    if '_zi' not in f: s = f['skin']; f['_zi'] = (LinearNDInterpolator(f['V'][:s, :2], f['V'][:s, 2]), NearestNDInterpolator(f['V'][:s, :2], f['V'][:s, 2]))
    z = f['_zi'][0](P[:, :2]); return np.where(np.isfinite(z), z, f['_zi'][1](P[:, :2]))


def _whole_normals(f):
    N = head.normals(f['V'], f['F']); N[:f['skin']] = f['Nskin']; N[f['bust']:] = f['Nbust']; return N


def _blend_normals(f, raw):
    """Face normals, easing into the body's at the rim so firelight does not show the edge."""
    N = head.normals(f['V'], f['F']); s = f['skin']; d = cKDTree(f['rim']).query(f['V'][:s])[0]; k = sm(.001, .014, d)[:, None]; b = raw.SN[raw.near(f['V'][:s], 12)].mean(1); n = N[:s] * k + b * (1 - k); N[:s] = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9); return N


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('ids', nargs='+'); ap.add_argument('--height', type=float); a = ap.parse_args()
    for i in a.ids: make(i, a.height)
