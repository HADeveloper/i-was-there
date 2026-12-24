"""A plain robed figure from distance fields, for staging before the real people arrive. Run: standin.py -> public/world/people/standin.glb"""
import json, os, numpy as np
from skimage.measure import marching_cubes
import fast_simplification
from glb import Glb
import skel
R = os.path.join(os.path.dirname(__file__), '../../..')
L = dict(hip=[.095, .92, 0], knee=[.1, .49, .015], ankle=[.1, .085, -.02], neck=[0, 1.47, -.02], head=[0, 1.565, .0], jaw=[0, 1.60, .01], chin=[0, 1.535, .09], top=[0, 1.78, 0],
    shoulder=[.185, 1.42, -.01], elbow=[.33, 1.165, -.01], wrist=[.445, .955, .02], knuckle=[.49, .872, .03], tip=[.53, .79, .035], hem=.1, rad=[.19, .29], gap=[[.15, 1.55], [.20, 1.27], [.36, .7]])
J = skel.joints(L)
h = .012; xs = np.arange(-.62, .62, h); ys = np.arange(-.02, 1.84, h); zs = np.arange(-.36, .4, h)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij'); P = np.stack([X, Y, Z], -1)
def cap(a, b, ra, rb, sx=1, sz=1):
    a, b = np.array(a, float), np.array(b, float); s = np.array([sx, 1, sz]); q = (P - a) / s; d = (b - a) / s; t = np.clip((q @ d) / (d @ d), 0, 1)
    return np.linalg.norm(q - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def smin(a, b, k): t = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * t - k * t * (1 - t)
wr = .008 * np.sin(np.arctan2(X, Z) * 14 + Y * 3) * np.clip((1.05 - Y) * 1.4, 0, 1)
robe = np.maximum(cap([0, 1.36, -.01], [0, -.3, 0], .15, .33, 1.12, .86) + wr, .1 - Y); robe = smin(robe, cap([-.13, 1.42, -.015], [.13, 1.42, -.015], .075, .075), .07)
skin = smin(cap([0, 1.42, -.02], [0, 1.6, 0], .055, .055), cap([0, 1.6, .012], [0, 1.69, -.005], .072, .093, .92, 1.08), .03); skin = smin(skin, cap([0, 1.655, .098], [0, 1.625, .122], .012, .017), .02)
beard = cap([0, 1.585, .062], [0, 1.50, .085], .058, .03); hood = np.maximum(cap([0, 1.675, -.018], [0, 1.4, -.05], .108, .13), -cap([0, 1.55, .13], [0, 1.67, .13], .085, .085))
for s in 'LR':
    robe = smin(robe, cap(J['arm' + s], J['fore' + s], .07, .068), .05); robe = smin(robe, cap(J['fore' + s], J['hand' + s] * .85 + J['fore' + s] * .15, .066, .085), .02)
    skin = np.minimum(skin, smin(cap(J['fore' + s], J['fing' + s], .035, .03, 1, 1), cap(J['fing' + s], J['tip' + s], .034, .02, 1, .7), .02))
    f = J['foot' + s]; skin = np.minimum(skin, smin(cap(f + [0, .3, 0], f, .045, .04), cap(f + [0, -.045, 0], f + [0, -.05, .16], .042, .034), .02))
D = np.stack([robe, skin, beard, hood]); V, F, _, _ = marching_cubes(D.min(0), 0, spacing=(h, h, h)); V += [xs[0], ys[0], zs[0]]; V, F = V.astype('f4'), F.astype(int)[:, ::-1]
V, F = fast_simplification.simplify(V, F, target_count=11000); V = np.asarray(V, float)
i = np.clip(((V - [xs[0], ys[0], zs[0]]) / h).round().astype(int), 0, np.array(X.shape) - 1); which = D[:, i[:, 0], i[:, 1], i[:, 2]].argmin(0)
C = np.array([[.36, .27, .19], [.42, .25, .16], [.16, .13, .11], [.5, .44, .35]])[which]; C = C ** 2.2 * (.9 + .1 * np.random.default_rng(1).random((len(V), 1)))
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
if (fn * (V[F].mean(1) - [0, .9, 0])).sum() < 0: F = F[:, ::-1]; fn = -fn
N = np.zeros_like(V); [np.add.at(N, F[:, k], fn) for k in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
L['beard'] = .05; W = skel.weights(V, F, L); jm = np.clip((1.605 - V[:, 1]) / .03, 0, 1) * (V[:, 2] > .03) * W[:, 4]; W[:, 5] += jm; W[:, 4] -= jm
O, Q = skel.pack(W); g = Glb(); m = g.material('body', roughness=.95); p = g.prim(V, F, m, N=N, C=np.c_[C, np.ones(len(C))], JNT=O, W=Q)
root, sk = skel.add_skeleton(g, J); g.j['meshes'].append({'name': 'body', 'primitives': [p]}); g.j['scenes'][0]['nodes'] = [root, g.node(name='body', mesh=0, skin=sk)]
g.j['nodes'][root]['extras'] = {k: v for k, v in dict(hem=L['hem'], top=L['top'][1], eye=[.032, 1.655, .085], mouth=[0, 1.60, .1]).items()}
g.save(f'{R}/public/world/people/standin.glb'); print(len(V), len(F), os.path.getsize(f'{R}/public/world/people/standin.glb'))
