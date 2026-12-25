"""The young child on his mother's lap in the house of the star (not yet two): a head laid on his portrait, soft curls, a wool tunic that Blender lets fall over his knees, bare feet.
  <python with scipy, scikit-image, mediapipe: i-was-there-tools/people/.venv> tools/world/things/child.py [--keep]   -> public/world/things/child.glb       --keep: the cloth of the last run
Face, hands and small helpers are the people's own tools (tools/world/people). Metres, x his left, y up, z the way he faces; 0 is the place on her lap (director.ts puts it there).
Nodes: child (tunic, neck, hands, legs; `_K` 0 skin 1 cloth 2 hair, as people/cloth.ts wants it) > child_head (turns at the top of the neck) > child_skull, child_face (blinks, looks), child_hair."""
import os, sys, json, math, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); TMP = f"{R}/art/tmp/things"
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)); A = lambda *p: np.array(p, float); nrm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)

def fall():                                                                # run by Blender: the tunic starts as a shell that hangs clear of him, is wider than that, and falls
    import bpy, bmesh
    a = sys.argv[sys.argv.index("--") + 1:]; Z = np.load(a[0]); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; Q = lambda v: np.c_[v[:, 0], -v[:, 2], v[:, 1]]; Qi = lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]]
    def mk(n, V, F): m = bpy.data.meshes.new(n); m.from_pydata(Q(V).tolist(), [], F.tolist()); m.update(); o = bpy.data.objects.new(n, m); sc.collection.objects.link(o); return o
    for n in ("B", "L"): o = mk(n, Z[n + "V"], Z[n + "F"]); o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = .0025; o.collision.thickness_inner = .012; o.collision.cloth_friction = 22; o.collision.damping = .7
    G = mk("tunic", Z["GV"], Z["GF"]); bm = bmesh.new(); bm.from_mesh(G.data)
    for _ in range(12):
        new = {v: v.co * .4 + sum(n, v.co * 0) / len(n) * .6 for v in bm.verts if v.is_boundary for n in [[e.other_vert(v).co for e in v.link_edges if e.is_boundary]] if n}
        for v, c in new.items(): v.co = c
    bm.to_mesh(G.data); bm.free(); G.shape_key_add(name="Basis"); sk = G.shape_key_add(name="rest"); sk.data.foreach_set("co", Q(Z["GR"]).astype("f4").ravel()); sk.value = 0
    pin = G.vertex_groups.new(name="pin"); [pin.add([int(i)], float(Z["pin"][i]), "REPLACE") for i in np.flatnonzero(Z["pin"] > 0)]
    c = G.modifiers.new("cl", "CLOTH"); S = c.settings; S.quality = 7; S.mass = .22; S.tension_stiffness = S.compression_stiffness = 10; S.shear_stiffness = 3; S.bending_stiffness = 3.5; S.tension_damping = S.compression_damping = 8; S.shear_damping = 5; S.air_damping = 1.5; S.rest_shape_key = sk; S.vertex_group_mass = "pin"; S.pin_stiffness = 1; k = c.collision_settings; k.distance_min = .0025; k.collision_quality = 3; k.use_self_collision = False; k.self_distance_min = .003; k.self_friction = 8
    n = 60; sc.frame_start, sc.frame_end = 1, n; c.point_cache.frame_start, c.point_cache.frame_end = 1, n
    for i in range(1, n + 1): sc.frame_set(i)
    s = G.modifiers.new("s", "SMOOTH"); s.iterations = 2; s.factor = .4; e = G.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v = np.empty(len(e.vertices) * 3, "f4"); e.vertices.foreach_get("co", v); np.save(a[1], Qi(v.reshape(-1, 3))); print("FELL", len(e.vertices))
try: import bpy; fall(); sys.exit()
except ImportError: pass

sys.path.insert(0, f"{R}/tools/world/people")
import cv2, trimesh, fast_simplification
from PIL import Image, ImageDraw
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags
import dress, head as H
from arms import arm
from glb import Glb
rng = np.random.default_rng(11); lin = lambda c: np.asarray(c, float) ** 2.2; OLD = np.random.default_rng(4).random((40, 40, 40)); FIELD = gaussian_filter(OLD, 1.0, mode="wrap"); FIELD = (FIELD - FIELD.mean()) / FIELD.std()
def noise(P, size): return map_coordinates(FIELD, (np.asarray(P) / size).T % 40, order=1, mode="wrap")
# --- how he sits: across her lap with his back against her right arm and breast, thighs level under her left hand, his lower legs over the far side of her knee; only his head comes round to you
UP = A(0, 1, 0); way = lambda deg: (A(math.sin(math.radians(deg)), 0, math.cos(math.radians(deg))), A(math.cos(math.radians(deg)), 0, -math.sin(math.radians(deg))))      # the way he faces and his left hand's side, turned from hers
FW, LW = way(62); FS, LS = way(44); PEL = A(-.004, .070, -.102)
HIP = [PEL + LW * .036, PEL - LW * .036]; KNEE = [HIP[0] + FW * .162 + LW * .006 - UP * .018, HIP[1] + FW * .166 - LW * .008 - UP * .016]; ANKLE = [KNEE[0] + A(.030, -.131, .004), KNEE[1] + A(.050, -.124, .024)]; TOE = [A(.78, -.50, .38), A(.62, -.58, .54)]
SPINE = [(PEL + UP * .002, .058), (PEL + UP * .058 - FW * .006, .060), (PEL + UP * .118 - FW * .022, .054), (PEL + UP * .152 - FW * .032, .044)]; CH = SPINE[3][0]
SHO = [CH + LS * .077 + UP * .016, CH - LS * .077 + UP * .016]; ELB = [A(.052, .176, -.146), A(-.060, .164, -.008)]; WRI = [A(.080, .228, -.084), A(.012, .142, .036)]; NK = CH + A(-.004, .066, -.002); NECK = [NK + A(.004, -.044, -.008), NK + A(0, .024, .002)]
LO, HI = (-.19, -.20, -.27), (.29, .31, .20)
class Sum:                                                                 # smooth sums of capsules on a grid
    def __init__(s, lo, hi, h): s.lo, s.h = np.array(lo, float), h; s.G = np.stack(np.meshgrid(*[np.arange(a, b, h) for a, b in zip(lo, hi)], indexing="ij"), -1).astype("f4"); s.D = np.full(s.G.shape[:3], 9., "f4")
    def cap(s, a, b, ra, rb): v = (b - a).astype("f4"); q = s.G - a.astype("f4"); t = np.clip((q @ v) / (v @ v + 1e-12), 0, 1); return np.linalg.norm(q - t[..., None] * v, axis=-1) - (ra + (rb - ra) * t)
    @staticmethod
    def smin(a, b, k): u = np.clip(.5 + .5 * (a - b) / k, 0, 1); return a + (b - a) * u - k * u * (1 - u)
    def add(s, a, b, ra, rb=None, k=.01): s.D = s.smin(s.D, s.cap(a, b, ra, ra if rb is None else rb), k); return s
    def at(s, P, D=None): return map_coordinates(s.D if D is None else D, ((P - s.lo) / s.h).T, order=1, mode="nearest")
    def skin(s):
        V, F, _, _ = marching_cubes(s.D, 0, spacing=(s.h,) * 3); V = V + s.lo; N = np.stack([s.at(V + e * s.h) - s.at(V - e * s.h) for e in np.eye(3)], 1); f = V[F]
        if np.einsum("ij,ij->i", np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]), N[F[:, 0]]).sum() < 0: F = F[:, ::-1]
        return V, F, nrm(N)
def keep(V, F, k, *rest): f = F[k[F].all(1)]; u = np.unique(f); re = -np.ones(len(V), int); re[u] = np.arange(len(u)); return (V[u], re[f], *[r[u] for r in rest])
def light(V, F, n, *rest):                                                 # fewer triangles; what belongs to a point is taken from the nearest old one
    if len(F) <= n: return (V, F, *rest)
    v, f = fast_simplification.simplify(V.astype("f4"), F.astype("i4"), target_count=n); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; i = cKDTree(V).query(v)[1]; return (v.astype(float), f.astype(int), *[r[i] for r in rest])

# --- the face from the portrait, with a smaller child's proportions
img = dress.shot(f"{R}/art/raw/figures/child_face.png"); P = H.landmarks(img); a = np.array(img).astype(np.float32) / 255
def poly(ids, grow=1.): o = P[list(ids), :2]; m = o.mean(0); q = np.zeros(a.shape[:2], np.uint8); cv2.fillPoly(q, [cv2.convexHull(((o - m) * grow + m).astype(np.int32))], 1); return q > 0
own = poly((33, 160, 158, 133, 153, 144), 1.25) | poly((263, 387, 385, 362, 380, 373), 1.25) | poly((61, 40, 37, 0, 267, 270, 291, 321, 314, 17, 84, 91), 1.15); lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB); oval = poly([o for o, _ in H.topology()[1]]); ok = oval & ~own & (lab[..., 0] > 38); med = np.median(lab[ok], 0)
w = gaussian_filter((oval & ~own).astype(np.float32), 5)[..., None] * sm(30, 48, gaussian_filter(lab[..., 0], 4))[..., None]; lab[..., 1:] = lab[..., 1:] * (1 - .78 * w) + med[1:] * .78 * w      # the lilac under his eyes and the green beside the nose were the studio's
L0 = gaussian_filter(lab[..., 0] * ok, 14) / (gaussian_filter(ok.astype(np.float32), 14) + 1e-3); lab[..., 0] += (w[..., 0] * np.clip(med[0] - L0, -9, 12) * .6).astype(np.float32); a = np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1); mole = P[50, :2] + [10, 57]; q = np.zeros(a.shape[:2], np.uint8); cv2.circle(q, tuple(int(v) for v in mole), 13, 1, -1); a8 = cv2.inpaint((a * 255).astype(np.uint8), q, 5, cv2.INPAINT_TELEA); a = a8.astype(np.float32) / 255
brow_ = poly((70, 63, 105, 66, 107, 55, 65, 52, 53, 46), 1.04) | poly((300, 293, 334, 296, 336, 285, 295, 282, 283, 276), 1.04); g_ = np.zeros(a.shape[:2], np.float32); cv2.fillPoly(g_, [np.array([[352, 205], [560, 205], [545, 300], [505, 345], [405, 345], [368, 300]], np.int32)], 1.); g_ = gaussian_filter(g_ * ~brow_, 7)[..., None] * .85; wb = (oval & ~brow_ & ~own).astype(np.float32); calm = np.dstack([gaussian_filter(a[..., k] * wb, 20) for k in range(3)]) / (gaussian_filter(wb, 20)[..., None] + 1e-3); fine = a - np.dstack([gaussian_filter(a[..., k], 3) for k in range(3)]); a = a * (1 - g_) + (calm + fine) * g_      # no frown: a small child who looks and wonders
MARY = np.median(np.array(dress.shot(f"{R}/art/raw/figures/mary_face.png"))[H.landmarks(dress.shot(f"{R}/art/raw/figures/mary_face.png"))[[50, 280, 205, 425, 101, 330], 1].astype(int), H.landmarks(dress.shot(f"{R}/art/raw/figures/mary_face.png"))[[50, 280, 205, 425, 101, 330], 0].astype(int)] / 255., 0); me = np.median(a[ok], 0); print("skin of his mother", MARY.round(3), "his", me.round(3)); lift_ = (MARY / me) ** .7; a = np.clip(1 - (1 - np.clip(a, 0, 1)) ** 1., 0, 1) * (1 + (lift_ - 1) * sm(.12, .42, a.mean(-1))[..., None]); a8 = (np.clip(a, 0, 1) * 255).astype(np.uint8); portrait = Image.fromarray(a8)
S = .172 / 704; EY = P[[33, 133, 263, 362], 1].mean(); CX = P[168, 0]; YE = NK[1] + .072; ZE = NK[2] + .005                    # metres a pixel; the height of his eyes; where his ears are
M = np.c_[(P[:, 0] - CX) * S + NK[0], YE - (P[:, 1] - EY) * S, -P[:, 2] * S * 1.16]; M[:, 2] += ZE + .004 - M[[234, 454], 2].mean(); x, y, z = M[:, 0] - NK[0], M[:, 1].copy(), M[:, 2]; ym = M[13, 1]; wide = np.abs(M[454, 0] - M[234, 0]) / 2
M[:, 0] += x * (.135 * np.exp(-((y - ym - .006) / .023) ** 2) * sm(.35, .8, np.abs(x) / wide) - .10 * np.exp(-(x / .016) ** 2 - ((y - M[4, 1]) / .012) ** 2)); M[:, 2] += .0065 * np.exp(-((np.abs(x) - .030) / .015) ** 2 - ((y - ym - .008) / .016) ** 2) - .0040 * np.exp(-(x / .012) ** 2 - ((y - M[4, 1]) / .012) ** 2); low = y < ym; M[low, 1] = ym + (y[low] - ym) * .86; M[:, 0] += x * .10 * np.exp(-((y - ym + .020) / .013) ** 2) * sm(.12, .4, np.abs(x) / wide)
for ids, ir in (((33, 133, 159, 145), 468), ((263, 362, 386, 374), 473)): c = M[list(ids)].mean(0); g = np.exp(-(np.linalg.norm((M - c)[:, :2] * [1, 1.5], axis=1) / .021) ** 4)[:, None]; M[:, :2] = M[:, :2] + (M - c)[:, :2] * .12 * g
SKIN = np.median(a8[ok] / 255., 0); print("skin", SKIN.round(3)); f = H.build(portrait, M, lambda p: np.tile(SKIN, (len(p), 1)) * (1 + .03 * noise(p, .006))[:, None], iris=(.20, .115, .06), match=.25, seed=3); T = dict(zip(H.TARGETS, f["T"])); FV, FF = f["V"] + T["smile"] * .50 + T["brow"] * .10 + T["squint"] * .12, f["F"]; print("face", len(FV), len(FF), "eyes", f["eyes"])

# --- the skull behind it: one distance from its middle for every direction, meeting the rim of the face
C0 = A(NK[0], YE + .020, ZE + .006); nt, na = 96, 160; th, ph = np.meshgrid(np.linspace(.001, math.pi - .001, nt), np.linspace(0, 2 * math.pi, na, endpoint=False), indexing="ij"); D = np.stack([np.sin(th) * np.sin(ph), np.cos(th), np.sin(th) * np.cos(ph)], -1).reshape(-1, 3)
def ell(d, c, r): c, r = np.array(c), np.array(r); aa = ((d / r) ** 2).sum(1); b = (d * c / r ** 2).sum(1); return (b + np.sqrt(np.maximum(b * b - aa * (((c / r) ** 2).sum() - 1), 1e-9))) / aa
def base(d): k = 120; return np.log(np.exp(k * ell(d, (0, .004, -.012), (.0672, .0685, .0790))) + np.exp(k * ell(d, (0, -.030, .002), (.0560, .0480, .0560)))) / k - .0045
nf = f["skin"]; fd = FV[:nf] - C0; fr = np.linalg.norm(fd, axis=1); fd /= fr[:, None]; rim = f["rim"] + 0; rd = rim - C0; rr = np.linalg.norm(rd, axis=1); rd /= rr[:, None]; dr = rr - base(rd); ftree, rtree = cKDTree(fd), cKDTree(rd)
from matplotlib.path import Path
RP = Path(np.r_[rim[:, :2], rim[:1, :2]])
def under(p): return RP.contains_points(p[:, :2]) & (p[:, 2] > ZE + .012)
def radius(d, raw=False):
    b = base(d); dd, i = rtree.query(d, 8); wt = np.exp(-(dd / .10) ** 2) + 1e-9; near = (dr[i] * wt).sum(1) / wt.sum(1); r = b + near * np.exp(-(dd[:, 0] / .42) ** 2); q, j = ftree.query(d, 3); wj = 1 / (q + 1e-4); over = (fr[j] * wj).sum(1) / wj.sum(1); ins = under(C0 + d * r[:, None]) & (q[:, 0] < .10)
    return np.where(ins, over if raw else over - .0045 * sm(0, .09, dd[:, 0]) - .0004, r)
HL = lambda X, sd=0: YE + .0455 + .0042 * noise(X, .010) + .0025 * noise(X + 3, .004) - 22 * np.maximum(0, np.abs(X[:, 0] - NK[0]) - .030) ** 2                       # an uneven hairline
def hairy(X):
    u = np.abs(X[:, 0] - NK[0]); front = sm(-.0015, .0035, X[:, 1] - HL(X)); side = sm(.004, -.006, X[:, 2] - (ZE + .022 + .15 * (X[:, 1] - YE))) * sm(YE - .040, YE - .028, X[:, 1] - .10 * np.minimum(0, X[:, 2] - ZE)); ear = np.exp(-((X[:, 1] - YE + .010) / .021) ** 4 - ((X[:, 2] - ZE + .004) / .014) ** 4) * (u > .045); return np.clip(np.maximum(front, side), 0, 1) * (1 - ear)
r = radius(D); SV = C0 + D * r[:, None]; hy = hairy(SV); r = r + hy * (.0062 + .0016 * noise(SV, .0045)); SV = C0 + D * r[:, None]; i, j = np.meshgrid(np.arange(nt - 1), np.arange(na), indexing="ij"); i, j = i.ravel(), j.ravel(); q = lambda i, j: i * na + j % na; SF = np.vstack([np.c_[q(i, j), q(i + 1, j), q(i + 1, j + 1)], np.c_[q(i, j), q(i + 1, j + 1), q(i, j + 1)]])
n0 = H.normals(SV, SF); SF = SF[:, ::-1] if (n0 * D).sum() < 0 else SF; SN = SN0 = H.normals(SV, SF); hair_lin = A(.040, .021, .012); SC = lin(SKIN)[None] * (1 + .05 * noise(SV, .006))[:, None]; SC = SC * (1 - hy[:, None]) + hair_lin * hy[:, None] * (1 + .25 * noise(SV, .004))[:, None]; SK = np.where(hy > .5, 2., 0.); hid = under(SV) & (rtree.query(D)[0] > .16); vis = ~hid; SV, SF, SN, SC, SK, hy, DV = keep(SV, SF, vis, SN, SC, SK, hy, D); SV, SF, SN, SC, SK = light(SV, SF, 5200, SN, SC, SK)
# the rim of the face takes the skull's light, so that no edge shows
FN = H.normals(FV, FF); dd = rtree.query(fd)[0]; k = (1 - sm(.0, .16, dd))[:, None]; FN[:nf] = nrm(FN[:nf] * (1 - k) + SN0[cKDTree(D).query(fd)[1]] * k)
def ear(s):                                                                # a rolled rim, the bowl, a lobe
    e = Sum((-.009, -.026, -.020), (.016, .026, .020), .0008); p = lambda u, v, n: A(n, v, u); rimc = [p(.0085, -.004, .002), p(.0095, .006, .003), p(.0068, .0140, .0045), p(-.0005, .0172, .0062), p(-.0080, .0135, .0075), p(-.0108, .0050, .0080), p(-.0100, -.0035, .0072), p(-.0060, -.0110, .0055)]
    for u, v in zip(rimc, rimc[1:]): e.add(u, v, .0021, .0021, .0012)
    e.add(p(-.0045, -.0125, .0045), p(.0015, -.0150, .0028), .0042, .0036, .003); e.add(p(.0075, -.003, .002), p(.0060, -.0085, .0028), .0026, .0024, .002); anti = [p(-.0040, .0095, .0040), p(-.0062, .0020, .0048), p(-.0042, -.0065, .0045)]; [e.add(u, v, .0020, .0020, .0022) for u, v in zip(anti, anti[1:])]
    G = e.G; plate = np.abs(G[..., 0] - .0012 - .22 * np.maximum(0, -G[..., 2] + .002)) - .0013; plate = np.maximum(plate, np.hypot(G[..., 2] / .0098, (G[..., 1] - .001) / .0165) * .0098 - .0098); e.D = e.smin(e.D, plate, .0025); V, F, N = e.skin(); bowl = np.exp(-((V[:, 2] - .001) / .0050) ** 2 - ((V[:, 1] + .001) / .0075) ** 2) * (V[:, 0] < .0045); V, F, N, bowl = light(V, F, 900, N, bowl); V = V * 1.08; ca, sa = math.cos(-.26), math.sin(-.26); V = V @ np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]); N = N @ np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]); V[:, 0] *= s; N[:, 0] *= s; F = F if s > 0 else F[:, ::-1]
    d = nrm(A(s * .97, (YE - .012 - C0[1]) / .066, (ZE + .001 - C0[2]) / .066)[None]); at = C0 + d[0] * radius(d)[0] - A(s * .0012, 0, 0); return V + at, F, N, lin(SKIN)[None] * (1 - .50 * bowl)[:, None] * A(1.10, .95, .92)
ears = [ear(s) for s in (1, -1)]

# --- curls: soft ribbons that turn once or so on the head, root under the next one, thin hairs at their ends
def strands(n=256):
    im = np.zeros((n, n, 4), np.float32); yy = np.arange(n) / n
    for c in range(4):
        w = n // 4; acc, al = np.zeros((n, w, 3)), np.zeros((n, w)); r_ = np.random.default_rng(20 + c); xx = np.arange(w)
        for s in range(46):
            x0 = r_.normal(.5, .20); end = .5 + (x0 - .5) * r_.uniform(.2, .8) + r_.normal(0, .05); L = r_.uniform(.62, 1.) if s > 10 else r_.uniform(.9, 1.); wob = r_.uniform(.0, .035) * np.sin(yy * r_.uniform(5, 14) + r_.uniform(0, 6)); cx = (x0 + (end - x0) * yy ** 1.6 + wob) * w; th_ = r_.uniform(.55, 1.25) * (1 - .6 * sm(L - .35, L, yy)); m = np.clip(1.15 - np.abs(xx[None] - cx[:, None]) / th_[:, None], 0, 1) * (yy < L)[:, None]; tone = r_.uniform(.55, 1.55) * (1 + .22 * np.sin(yy * 9 + s))[:, None, None]; col = A(.105, .056, .031) * tone * A(1, r_.uniform(.92, 1.05), r_.uniform(.85, 1.05)); acc = acc * (1 - m[..., None]) + col * m[..., None]; al = np.maximum(al, m)
        acc = acc + A(.055, .029, .016) * (1 - np.minimum(1, al))[..., None]; im[:, c * w:(c + 1) * w, :3] = acc * (.62 + .5 * yy[:, None, None]); im[:, c * w:(c + 1) * w, 3] = al
    return Image.fromarray((np.clip(np.dstack([im[..., :3] ** (1 / 2.2), im[..., 3]]), 0, 1) * 255 + .5).astype(np.uint8), "RGBA")
cand = D[rng.permutation(len(D))]; cand = cand[rng.random(len(cand)) < np.maximum(.05, np.sqrt(1 - cand[:, 1] ** 2))]; X = C0 + cand * radius(cand, True)[:, None]; cand = cand[hairy(X) > .55]; X = C0 + cand * radius(cand, True)[:, None]; pick = [0]; far = np.linalg.norm(X - X[0], axis=1); NL = 560
while len(pick) < NL: i = int(np.argmax(far)); pick.append(i); far = np.minimum(far, np.linalg.norm(X - X[i], axis=1))
crown = nrm(A(.012, .062, -.030)); HV, HF, HN, HU = [], [], [], []; count = 0
for m_, i in enumerate(pick):
    d = cand[i]; p = X[i]; fl = d * (d @ crown) - crown; fl += A(0, -.35, 0) + rng.normal(0, .38, 3); fl -= d * (fl @ d); fl /= np.linalg.norm(fl) + 1e-9; b = np.cross(d, fl) * (1 if rng.random() < .5 + .28 * np.sign(p[0] - .004) else -1); fringe = p[1] > YE + .040 and p[2] > ZE + .045; rho = rng.uniform(.0095, .0150) * (.85 if fringe else 1); turn = rng.uniform(2.6, 5.4) * (.78 if fringe else 1); W = rng.uniform(.0030, .0050); lift = rng.uniform(.005, .0135) * (.7 if fringe else 1); wild = rng.random() < .10; sg = 8; c = rng.integers(4); tilt = rng.uniform(-.8, .8); pts = []
    for t in np.linspace(0, 1, sg): f_ = turn * t; ro = rho * (1 - .50 * t); q = p + fl * (math.sin(f_) * ro + .009 * t) + b * (1 - math.cos(f_)) * ro; e = nrm(q - C0); h = .0045 * hairy((C0 + e * radius(e[None], True)[0])[None])[0] + .0012 + lift * math.sin(math.pi * min(1, t * .85 + .10)) + (.007 * t * t if wild else 0) + .0010 * (m_ % 3); pts.append(C0 + e * (radius(e[None], True)[0] + h))
    pts = np.array(pts); tan = nrm(np.gradient(pts, axis=0)); up = nrm(pts - C0); side = nrm(np.cross(tan, up))
    for k_ in range(sg): t = k_ / (sg - 1); ang = tilt + .55 * math.sin(t * 4 + m_); sd = side[k_] * math.cos(ang) + up[k_] * math.sin(ang); wd = W * (.80 + .45 * math.sin(math.pi * min(1, t * 1.1 + .12))) * (1 - .30 * t); fn = nrm(np.cross(sd, tan[k_])); fn = fn if fn @ up[k_] > 0 else -fn; HV += [pts[k_] - sd * wd, pts[k_] + sd * wd]; HN += [nrm(up[k_] * .55 + fn * .6 - sd * .55), nrm(up[k_] * .55 + fn * .6 + sd * .55)]; HU += [[(c + .03) / 4, .01 + .98 * t], [(c + .97) / 4, .01 + .98 * t]]
    for k_ in range(sg - 1): o = count + k_ * 2; HF += [[o, o + 2, o + 3], [o, o + 3, o + 1]]
    count += sg * 2
HV, HF, HN, HU = map(np.array, (HV, HF, HN, HU))

# --- legs and feet, neck, hands
def leg(i):
    k, an, t = KNEE[i], ANKLE[i], nrm(TOE[i]); s = 1 if i == 0 else -1; up = nrm((UP + FW * .25) - t * ((UP + FW * .25) @ t)); sd = np.cross(up, t) * s; Pp = lambda f_, o, u: an + t * f_ + sd * o + up * u; g = Sum(np.minimum(k, an) - .062, np.maximum(k, an) + A(.075, .05, .13), .0017); dn = nrm(an - k); back = nrm((-FW - UP * .2) - dn * ((-FW - UP * .2) @ dn))
    g.add(k - dn * .03, k + dn * .02, .0365, .0345, .01); g.add(k + dn * .03 + back * .006, k + dn * .075 + back * .009, .0325, .0320, .015); g.add(k + dn * .075 + back * .008, an - dn * .012, .0300, .0205, .018); g.add(an - dn * .012, an + dn * .004, .0205, .0205, .008)
    heel = Pp(-.020, 0, -.022); g.add(an, heel, .0190, .0170, .012); g.add(heel, Pp(.040, .002, -.026), .0165, .0150, .012); g.add(an + t * .004, Pp(.046, -.004, -.018), .0190, .0140, .014); g.add(heel, Pp(.040, .013, -.029), .0140, .0125, .010); g.add(Pp(.040, .012, -.027), Pp(.046, -.013, -.026), .0125, .0135, .010)
    for j, (o, f_, r_) in enumerate(((-.0140, .069, .0086), (-.0035, .069, .0064), (.0050, .066, .0060), (.0128, .062, .0056), (.0198, .056, .0053))): toe = Sum.smin(g.cap(Pp(.046, o * .92, -.026), Pp(f_ - .006, o, -.027), r_ * 1.05, r_ * .95), g.cap(Pp(f_ - .006, o, -.027), Pp(f_, o, -.0285), r_ * .98, r_), .002); g.D = g.smin(g.D, toe, .0028)
    V, F, N = g.skin(); q = V - an; tp = sm(.050, .070, q @ t); sole = sm(-.030, -.040, q @ up) * sm(-.03, 0., q @ t); ao = np.ones(len(V))
    for e, k_ in ((.004, .35), (.010, .35)): ao -= k_ * np.clip(1 - g.at(V + N * e) / e, 0, 1)
    cr = np.exp(-((q @ up - .010) / .0030) ** 2) * (q @ t > -.01) * .16 + np.exp(-(((V - k) @ dn - .060) / .0025) ** 2) * .0; c_ = lin(SKIN)[None] * (1 + .05 * noise(V, .007) - cr)[:, None]; c_ = c_ * (1 - .5 * np.maximum(tp * .8, sole * .7))[:, None] + lin(A(.80, .52, .41)) * (.5 * np.maximum(tp * .8, sole * .7))[:, None]; c_ *= (.45 + .55 * np.clip(ao, 0, 1))[:, None] ** A(.8, 1.1, 1.2)
    dust = sm(-.012, -.036, q @ up) * (.25 + .15 * noise(V, .008)); c_ = c_ * (1 - np.clip(dust, 0, .5)[:, None]) + A(.16, .10, .06) * np.clip(dust, 0, .5)[:, None]; on = (V - k) @ dn > .098; V, F, N, c_ = keep(V, F, on, N, c_); return light(V, F, 2600, N, c_)
def nape(): g = Sum(NK - A(.075, .085, .085), NK + A(.075, .060, .070), .0022); g.add(NECK[0], NECK[1], .0315, .0300); [g.add(NECK[0] + A(0, -.012, 0), s_ * .75 + NECK[0] * .25, .026, .020, .02) for s_ in SHO]; V, F, N = g.skin(); V, F, N = keep(V, F, V[:, 1] < NK[1] + .034, N); return light(V, F, 900, N, lin(SKIN)[None] * (1 + .04 * noise(V, .007) - .35 * sm(NK[1] - .012, NK[1] + .021, V[:, 1]))[:, None])
def fist(i, palm, fdir, curl, spread): V, F, N, _, _, _ = arm(wrist=WRI[i], elbow=ELB[i], palm=palm, fdir=fdir, thumb=-1 if i == 0 else 1, curl=curl, spread=spread, scale=.60, sleeve=False, tris=1900); d = nrm(ELB[i] - WRI[i]); t = nrm(A(*fdir)); q = V - WRI[i]; tp = sm(.055, .085, q @ t); c_ = lin(SKIN)[None] * (1 + .05 * noise(V, .006))[:, None]; c_ = c_ * (1 - .35 * tp)[:, None] + lin(A(.80, .53, .42)) * (.35 * tp)[:, None]; c_ = c_ * (A(.66, .70, .74) if i == 0 else 1); return keep(V, F, q @ d < .055, N, c_)      # his left hand lies in the shade of her arm
skin = [leg(0), leg(1), nape(), fist(0, (.10, -1, .15), (.80, -.34, .50), [.45, .50, .56, .65], .35), fist(1, (.0, -1, .1), (.86, -.34, .30), [.50, .55, .55, .60], .5)]; print("skin parts", [len(q[1]) for q in skin])

# --- the tunic
LAP = np.load(f"{TMP}/mary.npz") if os.path.exists(f"{TMP}/mary.npz") else None; TV_ = f"{TMP}/child_tunic.npz"
def lapfield():                                                            # her knees and skirt as one soft surface to lie on, a little below the real one
    xs, zs = np.linspace(-.24, .34, 59), np.linspace(-.24, .26, 51); m = trimesh.Trimesh(LAP["V"], LAP["F"], process=False); gx, gz = np.meshgrid(xs, zs, indexing="ij"); o = np.c_[gx.ravel(), np.full(gx.size, .05), gz.ravel()]; p, ir, _ = m.ray.intersects_location(o, np.tile([0, -1., 0], (len(o), 1)), multiple_hits=True); Y = np.full(gx.size, -.5); np.maximum.at(Y, ir, p[:, 1]); Y = Y.reshape(gx.shape); Y = gaussian_filter(np.minimum(Y, .035), 1.3) - .010; V = np.c_[gx.ravel(), Y.ravel(), gz.ravel()]; n = len(zs); i, j = np.meshgrid(np.arange(len(xs) - 1), np.arange(n - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); q = lambda i, j: i * n + j; return V, np.vstack([np.c_[q(i, j), q(i, j + 1), q(i + 1, j + 1)], np.c_[q(i, j), q(i + 1, j + 1), q(i + 1, j)]])
def tunic():
    g = Sum(LO, HI, .005)
    for (p, r_), (q, r2) in zip(SPINE, SPINE[1:]): g.add(p, q, r_, r2, .02)
    for i in (0, 1): g.add(HIP[i], KNEE[i], .043, .037, .02); g.add(KNEE[i], ANKLE[i], .035, .022, .012); g.add(SPINE[3][0], SHO[i], .036, .028, .02); g.add(SHO[i], ELB[i], .027, .022, .012); g.add(ELB[i], WRI[i], .021, .016, .010)
    g.add(*NECK, .031, .030, .01); BV, BF, _ = g.skin(); t = Sum(LO, HI, .0062)
    for (p, r_), (q, r2) in zip(SPINE, SPINE[1:]): t.add(p, q, r_ + .010, r2 + .011, .02)
    for i in (0, 1): t.add(SPINE[3][0], SHO[i], .044, .036, .02)
    sk = Sum(LO, HI, .0062)
    for i in (0, 1): sk.add(HIP[i], KNEE[i], .056, .053, .03); sk.add(KNEE[i], ANKLE[i] + FW * .004, .051, .046, .03)
    for u in (.3, .5, .7): sk.add(HIP[0] * (1 - u) + HIP[1] * u, KNEE[0] * (1 - u) + KNEE[1] * u, .055, .050, .03); sk.add(KNEE[0] * (1 - u) + KNEE[1] * u, ANKLE[0] * (1 - u) + ANKLE[1] * u, .049, .044, .03)
    t.D = t.smin(t.D, sk.D, .03); sl = Sum(LO, HI, .0062)
    for i in (0, 1): e = WRI[i] + nrm(WRI[i] - ELB[i]) * .03; sl.add(SHO[i], ELB[i], .036, .033, .012); sl.add(ELB[i], e, .033, .030, .010)
    tb = t.D; t.D = t.smin(t.D, sl.D, .008); GV, GF, _ = t.skin()
    def web(V, F): e = trimesh.Trimesh(V, F, process=False).edges_unique; m = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(V),) * 2).tocsr(); return diags(1 / np.maximum(1, np.asarray(m.sum(1)).ravel())) @ m
    m_ = web(GV, GF)
    for _ in range(12):                                                    # even triangles, still on the shell
        GV = m_ @ GV
        for _ in range(2): n_ = nrm(np.stack([t.at(GV + e * t.h) - t.at(GV - e * t.h) for e in np.eye(3)], 1)); GV = GV - n_ * np.clip(t.at(GV), -.004, .004)[:, None]
    dn = nrm(sum(ANKLE) - sum(KNEE)); hem = sum(ANKLE) / 2 + dn * .002; off = (np.hypot(GV[:, 0] - NECK[0][0], (GV[:, 2] - NECK[0][2] - .006) / 1.05) < .037) & (GV[:, 1] > NECK[0][1] - .008)
    off |= ((GV - hem) @ dn > .006 * np.sin(GV[:, 0] * 50 + 1)) & (GV[:, 1] < -.03)
    for i in (0, 1): d = nrm(WRI[i] - ELB[i]); q = GV - (WRI[i] - d * .004); al = q @ d; off |= (al > 0) & (np.linalg.norm(q - al[:, None] * d, axis=1) < .046) & (t.at(GV, sl.D) < t.at(GV, tb))
    GV, GF = keep(GV, GF, ~off); lab_ = trimesh.graph.connected_component_labels(trimesh.Trimesh(GV, GF, process=False).edges_unique, node_count=len(GV)); GV, GF = keep(GV, GF, lab_ == np.bincount(lab_).argmax())
    # the real cloth is wider than that round body, sleeves and skirt
    W = GV.copy(); y = GV[:, 1]; bd = sm(-.0, .05, y) * sm(NECK[0][1] + .005, NECK[0][1] - .05, y); ys = [p[1] for p, _ in SPINE]; c = np.c_[np.interp(y, ys, [p[0] for p, _ in SPINE]), y, np.interp(y, ys, [p[2] for p, _ in SPINE])]; arm_ = np.zeros(len(GV))
    for i in (0, 1):
        for p, q in ((SHO[i], ELB[i]), (ELB[i], WRI[i])): v = q - p; t_ = np.clip((GV - p) @ v / (v @ v), 0, 1.35); ax_ = p + t_[:, None] * v; near = np.linalg.norm(GV - ax_, axis=1) < .046; near &= t.at(GV, sl.D) < t.at(GV, tb) + .004; W[near] = ax_[near] + (GV - ax_)[near] * 1.22 + v * .06 * t_[near][:, None]; arm_[near] = 1
    m = (arm_ < .5)[:, None]; W = np.where(m, c + (W - c) * (1 + .13 * bd)[:, None], W); fw = sm(.0, .08, (GV - PEL) @ FW) * (arm_ < .5) * (y < PEL[1] + .062); wide_ = (GV - (KNEE[0] + KNEE[1]) / 2) @ LW; W = W + LW[None] * (wide_ * .30 * fw)[:, None]; W[:, 1] = np.where((arm_ < .5) & (y < .06), y - .10 * np.maximum(0, .02 - y), W[:, 1])
    dW, m_ = W - GV, web(GV, GF)
    for _ in range(25): dW = m_ @ dW
    W = GV + dW; cuff = np.zeros(len(GV))
    for i in (0, 1): d = nrm(WRI[i] - ELB[i]); q = GV - (WRI[i] - d * .004); al = q @ d; cuff = np.maximum(cuff, sm(-.016, -.004, al) * (np.linalg.norm(q - al[:, None] * d, axis=1) < .046) * (t.at(GV, sl.D) < t.at(GV, tb)))
    pin = np.clip((y - NECK[0][1] + .002) / .010, 0, 1) * (np.hypot(GV[:, 0] - NECK[0][0], GV[:, 2] - NECK[0][2]) < .052); pin = np.maximum(pin, cuff * .9); LV, LF = lapfield(); GV = GV + 0; print('tunic starts with', len(GV)); np.savez(f"{TMP}/child_in.npz", BV=BV, BF=BF, LV=LV, LF=LF, GV=GV, GF=GF, GR=W, pin=pin)
    subprocess.run(["blender", "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", f"{TMP}/child_in.npz", f"{TMP}/child_out.npy"], check=True, stdout=subprocess.DEVNULL); V = np.load(f"{TMP}/child_out.npy"); np.savez(TV_, V=V, F=GF, G=GV)
if "--cloth" in sys.argv: tunic(); sys.exit()
if "--keep" not in sys.argv: tunic()
Z = np.load(TV_); V, F = Z["V"].astype(float), Z["F"]; N = H.normals(V, F); tm = trimesh.Trimesh(V, F, process=False); print("tunic", len(V), len(F), V.min(0).round(3), V.max(0).round(3))
# folds are darker in their depths: how much the cloth nearby rises above a point
ed = tm.edges_unique; adj = __import__("scipy.sparse", fromlist=["x"]).coo_matrix((np.ones(len(ed) * 2), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), (len(V),) * 2).tocsr(); deg = np.asarray(adj.sum(1)).ravel(); lap = V.copy()
for _ in range(14): lap = adj @ lap / deg[:, None]
cav = ((lap - V) * N).sum(1); cav = np.clip(cav / (np.std(cav) * 1.6), -1, 1.6); edge = np.zeros(len(V), bool); ec = np.unique(np.sort(tm.edges, 1), axis=0, return_counts=True); edge[ec[0][ec[1] == 1].ravel()] = True; he = cKDTree(V[edge]).query(V)[0]
wool = A(.50, .415, .30)[None] * (1 - .30 * np.maximum(cav, 0) + .10 * np.maximum(-cav, 0))[:, None] * (1 + .055 * noise(V, .016) + .035 * noise(V, .0035))[:, None]; seam = np.exp(-((he - .0065) / .0013) ** 2); wool *= (1 - .28 * seam)[:, None]; dirt = sm(-.03, -.13, V[:, 1]) * (.16 + .08 * noise(V, .012)); wool = wool * (1 - np.clip(dirt, 0, .4)[:, None]) + A(.20, .13, .08) * np.clip(dirt, 0, .4)[:, None]; V, F, N, wool = light(V, F, 15000, N, wool); N = H.normals(V, F)

# --- all of it into one file
g = Glb(); white = g.image(Image.new("RGB", (4, 4), (255, 255, 255))); mw = g.material("child_body", tex=white, roughness=.9); parts = [(V, F, N, wool, 1.)] + [(*q[:4], 0.) for q in skin]
def put(name, parts, at=np.zeros(3), kids=None):
    n = 0; vs, fs, ns, cs, ks = [], [], [], [], []
    for v, f_, nn, c_, k_ in parts: vs.append(v - at); fs.append(f_ + n); ns.append(nn); cs.append(np.sqrt(np.clip(c_, 0, 1))); ks.append(np.broadcast_to(np.asarray(k_, float), (len(v),))); n += len(v)
    v = np.vstack(vs); g.j["meshes"].append({"name": name, "primitives": [g.prim(v, np.vstack(fs), mw, N=np.vstack(ns), UV=np.full((n, 2), .5), C=np.c_[np.vstack(cs), np.ones(n)], extra={"_K": np.concatenate(ks)})]}); return len(g.j["meshes"]) - 1
sk_ = g.node(name="child_skull", mesh=put("child_skull", [(SV, SF, SN, SC, SK), *[(*e, 0.) for e in ears]], NK)); keepT = ("blink", "smile", "squint", "brow")
mf = g.material("child_face", tex=g.image(f["tex"].resize((576, 768), Image.LANCZOS), 88), roughness=.68); g.j["meshes"].append({"name": "child_face", "primitives": [g.prim(FV - NK, FF, mf, N=FN, UV=f["UV"], morphs=[T[k] for k in keepT], extra={"_K": f["K"], "_E": f["E"] - NK})], "extras": {"targetNames": list(keepT)}}); fc = g.node(name="child_face", mesh=len(g.j["meshes"]) - 1)
mh = g.material("child_hair", tex=g.image(strands(), 90), roughness=.7, alpha="MASK"); g.j["meshes"].append({"name": "child_hair", "primitives": [g.prim(HV - NK, HF, mh, N=HN, UV=HU)]}); hr = g.node(name="child_hair", mesh=len(g.j["meshes"]) - 1)
hd = g.node(name="child_head", translation=NK.tolist(), children=[sk_, fc, hr]); g.j["scenes"][0]["nodes"] = [g.node(name="child", mesh=put("child", parts), children=[hd])]; out = os.environ.get("OUT") or f"{R}/public/world/things/child.glb"; g.save(out)
print("CHILD triangles: tunic", len(F), "skin", sum(len(q[1]) for q in skin), "skull and ears", len(SF) + sum(len(e[1]) for e in ears), "face", len(FF), "curls", len(HF), "bytes", os.path.getsize(out))
subprocess.run(["node", f"{HERE}/pack.mjs", out, "--limit", "child_skull=2100,child_hair=5600,child=17000"], check=True)
