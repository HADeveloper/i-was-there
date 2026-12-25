"""The head of a Persian column: two kneeling bulls joined at the back, a saddle between them for the beam. Shaped as a distance field, one metre from the middle to each breast.
  python bulls.py   ->  public/world/things/shushan.glb  (bulls: near, bulls_l: far)"""
import os, sys, numpy as np, trimesh, fast_simplification as fs
from skimage.measure import marching_cubes
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
h = .0125; X, Y, Z = np.meshgrid(np.arange(-.02, 1.42, h), np.arange(-.10, 1.22, h), np.arange(-.42, .42 + h, h), indexing='ij'); A = np.abs(Z); P = np.stack([X, Y, A], -1)   # one half, mirrored in z by |z| and later in x
def cap(a, b, ra, rb, s=(1, 1, 1)):
    s = np.array(s); a, b = np.array(a) / s, np.array(b) / s; p = P / s; d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return (np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)) * s.min()
def ell(c, r): q = (P - np.array(c)) / np.array(r); k = np.linalg.norm(q, axis=-1); return (k - 1) * min(r)
def su(a, b, k): m = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - m * m * k * .25
def cut(a, b, k): return -su(-a, b, k)
def box(c, r, e): q = np.abs(P - np.array(c)) - np.array(r) + e; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - e
f = cap((-.1, .36, 0), (.60, .40, 0), .33, .34, (1, 1.06, .88))                         # trunk
f = su(f, ell((.72, .46, 0), (.30, .36, .27)), .10)                                     # breast
f = su(f, cap((.66, .62, 0), (.88, .93, 0), .28, .19, (1, 1, .80)), .14)               # neck, arched
f = su(f, cap((.92, .97, 0), (1.01, .93, 0), .150, .14, (1, 1, .90)), .06)              # skull
f = su(f, cap((1.03, .90, 0), (1.14, .67, 0), .122, .088, (1, 1, .92)), .05)            # muzzle, drawn down to the breast
f = su(f, ell((1.150, .650, 0), (.082, .066, .090)), .03)                               # nose
f = su(f, cap((.99, .95, .075), (1.07, .93, .085), .040, .030), .02)                    # brow
f = np.minimum(f, su(ell((1.055, .905, .092), (.030, .026, .022)), f + .004, .008))     # eye
f = cut(f, ell((1.205, .665, .046), (.016, .013, .013)), .012)                          # nostril
f = cut(f, cap((1.10, .612, 0), (1.20, .604, .07), .006, .006), .010)                   # mouth
f = su(f, cap((.92, .965, .115), (.90, .94, .250), .036, .018, (1, 1.2, 1)), .02)       # ear
a = [(.955, 1.035, .085), (.945, 1.085, .165), (.975, 1.135, .205), (1.055, 1.165, .195)]
for i in range(3): f = su(f, cap(a[i], a[i + 1], [.040, .034, .024][i], [.034, .024, .008][i]), .012)      # horn
f = su(f, cap((.80, .30, .165), (1.06, .20, .175), .115, .080), .05)                    # upper leg, forward
f = su(f, cap((1.07, .20, .175), (.86, .045, .175), .066, .046), .025)                  # shin, folded back under
f = su(f, cap((.86, .045, .175), (.80, .040, .175), .052, .056), .02)                   # hoof
w = np.sin((Y - .25 * X) * 70) * np.cos(A * 62 + X * 31); g = np.clip(1 - np.abs(X - .82) / .28, 0, 1) * np.clip(1 - np.abs(Y - .50) / .34, 0, 1); f = f - .0075 * np.sqrt(g) * np.maximum(w, -.3)     # curls on the breast
w2 = np.maximum(np.sin(X * 80 + Y * 40), -.2) * np.clip(1 - np.hypot((X - .97) / .10, (Y - 1.035) / .06), 0, 1); f = f - .008 * w2             # forelock
f = np.minimum(f, box((0, .80, 0), (.30, .10, .33), .02)); f = cut(f, Y + .02, .01)     # the seat of the beam between their necks
f = np.minimum(f, box((0, .04, 0), (.80, .10, .27), .03)); 
V, F, _, _ = marching_cubes(f, 0, spacing=(h, h, h)); V += [-.02, -.10, -.42]
k = V[F][:, :, 0].min(1) > h * .5; F = F[k]; half = trimesh.Trimesh(V, F, process=True); half.update_faces(half.nondegenerate_faces()); half.remove_unreferenced_vertices()
from scipy.interpolate import RegularGridInterpolator as I; G = I((np.arange(-.02, 1.42, h), np.arange(-.10, 1.22, h), np.arange(-.42, .42 + h, h)), f, bounds_error=False, fill_value=.5)
S = trimesh.Scene()
for name, want in (('bulls', 3400), ('bulls_l', 900)):
    v, q = fs.simplify(*(src if want < 2000 else (half.vertices.astype(np.float32), half.faces.astype(np.int32))), target_count=want // 2, agg=4 if want > 2000 else 7); src = (v.copy(), q.copy()); print(name, len(q) * 2)
    e = .02; N = np.stack([G(v + d) - G(v - d) for d in np.eye(3) * e], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; mid = v[:, 0] < h * 1.6; v[mid, 0] = 0; N[mid, 0] = 0; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    if (np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]]) * N[q].mean(1)).sum(1).mean() < 0: q = q[:, ::-1]
    n = len(v); o = trimesh.Trimesh(np.vstack([v, v * [-1, 1, 1]]), np.vstack([q, q[:, ::-1] + n]), vertex_normals=np.vstack([N, N * [-1, 1, 1]]), process=False)
    # hollows are darker: how much of the sky each point sees, baked as a colour
    nrm = o.vertex_normals; rng = np.random.default_rng(1); D = rng.normal(size=(48, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; D[:, 1] = np.abs(D[:, 1]) * .6 + D[:, 1] * .4; D /= np.linalg.norm(D, axis=1)[:, None]; ao = np.zeros(len(o.vertices)); W = np.zeros_like(ao)
    for d in D:
        c = nrm @ d; go = c > .05; s = np.zeros(len(c)); hit = np.zeros(len(c), bool)
        for t in (.03, .06, .11, .18, .28): p = o.vertices + nrm * .012 + d * t; p[:, 0] = np.abs(p[:, 0]); hit |= G(p) < 0
        ao += np.where(go, c * ~hit, 0); W += np.where(go, c, 0)
    ao = np.clip(ao / np.maximum(W, 1e-6), 0, 1) ** .8 * .72 + .28; o.visual.vertex_colors = np.stack([ao * 255] * 3 + [ao * 0 + 255], -1).astype(np.uint8); S.add_geometry(o, node_name=name, geom_name=name)
open(f'{R}/public/world/things/shushan.glb', 'wb').write(S.export(file_type='glb', include_normals=True))
