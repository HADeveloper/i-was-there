"""Your own two arms: a child's hands, palms up as if carrying something, in rough wool sleeves. In camera space (x right, y up, -z ahead). -> public/world/people/arms.glb"""
import os, numpy as np
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter
import fast_simplification
from glb import Glb
from head import normals
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'); rng = np.random.default_rng(3); nrm = lambda v: v / np.linalg.norm(v)
def frame(palm, fdir): # x across the palm to the thumb side, y the way the fingers point, z out of the palm
    y = nrm(np.array(fdir, float)); z = np.array(palm, float); z = nrm(z - y * (z @ y)); return np.stack([np.cross(y, z), y, z], 1)
def arm(wrist, elbow, palm, fdir, thumb, curl, spread, scale=1., sleeve=True, tris=6500):
    """thumb: +1 when the thumb is on local +x. Built at a child's size, then scaled about the wrist."""
    elbow = np.array(wrist, float) + (np.array(elbow, float) - wrist) / scale
    B = frame(palm, fdir); W = np.array(wrist, float); E = np.array(elbow, float); caps = []; P = lambda p: W + B @ np.array(p, float)
    add = lambda a, b, ra, rb, k=.006: caps.append((a, b, ra, rb, k)); add(P([0, -.03, -.004]), P([0, .012, -.002]), .0185, .0195, .012)
    fw = [(.0255, .075, .0078, .058), (.0085, .080, .0082, .064), (-.0085, .076, .0078, .060), (-.0245, .068, .0068, .048)]
    for i, (x, y, r, l) in enumerate(fw):
        x *= thumb; k = P([x, y, -.002]); add(P([x * .55, .012, -.002]), k, .0135, .0105, .012); a, p, d = 0., np.array([x, y, -.002]), None
        for j, s in enumerate((.45, .30, .25)):
            a += curl[i] * (.55, .75, .5)[j]; d = np.array([np.sin(spread * x * 12) * np.cos(a), np.cos(a), np.sin(a)]); q = p + nrm(d) * l * s; add(P(p), P(q), r * (1.04 - .07 * j), r * (.97 - .07 * j), .0035); p = q
    t0 = np.array([.014 * thumb, .016, .004]); t1 = np.array([.036 * thumb, .042, .014]); t2 = np.array([.043 * thumb, .064, .024]); t3 = np.array([.041 * thumb, .080, .034]); add(P(t0), P(t1), .0145, .0115, .010); add(P(t1), P(t2), .0098, .0088, .004); add(P(t2), P(t3), .0088, .0070, .003); add(P([.012 * thumb, .02, .006]), P([.02 * thumb, .05, .003]), .012, .009, .01)
    d = nrm(E - W); pts = np.array([c for k in caps for c in k[:2]]); lo, hi = np.minimum(pts.min(0), np.minimum(W, E)) - .07, np.maximum(pts.max(0), np.maximum(W, E)) + .07; h = .0026; ax = [np.arange(l, u, h) for l, u in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype('f4')
    def cap(a, b, ra, rb): q = G - a; v = np.array(b) - a; t = np.clip((q @ v) / (v @ v), 0, 1); return np.linalg.norm(q - t[..., None] * v, axis=-1) - (ra + (rb - ra) * t), t
    skin = np.full(G.shape[:3], 9., 'f4')
    for a, b, ra, rb, k in caps: D, _ = cap(a, b, ra, rb); u = np.clip(.5 + .5 * (skin - D) / k, 0, 1); skin = skin + (D - skin) * u - k * u * (1 - u)
    D, _ = cap(W - d * .005, E, .0185, .027); u = np.clip(.5 + .5 * (skin - D) / .014, 0, 1); skin = skin + (D - skin) * u - .014 * u * (1 - u)
    # the sleeve: a loose tube that sags, with folds that run round it, open at the wrist
    c0, c1 = W + d * .045, E + d * .06; q = G - c0; ln = np.linalg.norm(c1 - c0); s = q @ d; t = np.clip(s / ln, 0, 1); rad = q - s[..., None] * d + np.array([0, .010, 0]) * np.sin(np.pi * np.clip(t, 0, 1))[..., None]; r = np.linalg.norm(rad, axis=-1); up = nrm(np.cross(d, [1, 0, .3])); sd = np.cross(d, up); th = np.arctan2(rad @ sd, rad @ up)
    n = gaussian_filter(rng.random(G.shape[:3]), 7).astype('f4'); n = (n - n.mean()) / n.std(); rr = .041 + .016 * t + .0030 * np.sin(s * 118 + 2.1 * np.sin(th + 1) + n * .7) * np.clip(1.3 - np.cos(th - .6), .3, 1.6) + .0015 * np.sin(th * 5 + s * 30) + n * .0012; tube = np.maximum(np.abs(r - rr) - .0021 - .0012 * np.exp(-(s / .006) ** 2), np.maximum(-s + .0025 * np.sin(th * 3 + 1), s - ln)); tube = tube if sleeve else tube * 0 + 9; D = np.minimum(skin, tube)
    V, F, _, _ = marching_cubes(D, 0, spacing=(h, h, h)); V = V + lo; V, F = fast_simplification.simplify(V.astype('f4'), F.astype('i4'), target_count=tris); V = np.asarray(V, float); F = np.asarray(F, int); i = tuple(np.clip(((V - lo) / h).round().astype(int), 0, np.array(D.shape) - 1).T); cloth = tube[i] < skin[i]
    N = normals(V, F)
    e = .003; gi = lambda p: D[tuple(np.clip(((p - lo) / h).round().astype(int), 0, np.array(D.shape) - 1).T)]
    if np.mean(gi(V + N * e * 2) - gi(V - N * e * 2)) < 0: F = F[:, ::-1]; N = -N
    q = V - c0; s = q @ d; rad = q - s[:, None] * d; th = np.arctan2(rad @ sd, rad @ up); rv = np.linalg.norm(rad, axis=1); C = np.where(cloth[:, None], np.array([.335, .262, .195]), np.array([.52, .335, .235])) ** 2.2
    loc = (V - W) @ B; side = np.clip(loc[:, 2] / .012, -1, 1); C[~cloth] *= (1 + .16 * side[~cloth])[:, None]; C[~cloth] *= 1 + .05 * n[i][~cloth][:, None]; C[cloth] *= (1 + .10 * n[i][cloth])[:, None]; inner = cloth & (rv < .041 + .016 * np.clip(s / ln, 0, 1) - .001) & ((N * rad).sum(1) < 0); C[inner] *= .35; near = (~cloth) & (s > .03); C[near] *= .4
    UV = np.c_[th / (2 * np.pi) * 5, s / .06]; UV[~cloth] = [.5, .5]; UV[~cloth] += loc[~cloth][:, :2] * 14
    if not sleeve: C[~cloth] = (np.array([.52, .335, .235]) ** 2.2 * (1 + .16 * side[~cloth] + .05 * n[i][~cloth])[:, None])
    return W + (V - W) * scale, F, N, C, UV, cloth
if __name__ == '__main__':
    g = Glb(); nodes = []
    for name, a in (('armR', dict(wrist=[.135, -.315, -.52], elbow=[.255, -.43, -.20], palm=[-.42, .86, .12], fdir=[-.42, .08, -.9], thumb=-1, curl=[.42, .5, .56, .66], spread=.5)), ('armL', dict(wrist=[-.135, -.32, -.515], elbow=[-.25, -.43, -.20], palm=[.42, .86, .12], fdir=[.45, .06, -.88], thumb=1, curl=[.5, .56, .6, .7], spread=.4))):
        V, F, N, C, UV, cl = arm(**a); fc = cl[F].sum(1) >= 2
        for nm, sel, ro in ((name + '_wool', fc, .97), (name + '_skin', ~fc, .62)):
            f = F[sel]; u = np.unique(f); re = -np.ones(len(V), int); re[u] = np.arange(len(u)); m = g.material(nm.split('_')[1], roughness=ro); g.j['meshes'].append({'name': nm, 'primitives': [g.prim(V[u], re[f], m, N=N[u], UV=UV[u], C=np.c_[C[u], np.ones(len(u))])]}); nodes.append(g.node(name=nm, mesh=len(g.j['meshes']) - 1))
    g.j['scenes'][0]['nodes'] = nodes; g.save(f'{R}/public/world/people/arms.glb'); print(os.path.getsize(f'{R}/public/world/people/arms.glb'))
