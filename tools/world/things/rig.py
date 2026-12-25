"""Gives an animal its bones and weights and writes three levels of detail. blender -b --factory-startup -P rig.py -- <kind> [mesh.glb]
Without a mesh it models a plain stand-in from the same joints. Bones are plain points (no rest rotation): src/world/things/rig.ts moves them.
-> public/world/things/<kind>.glb : armature, <kind>_0, _1, _2. Joint fixes for a real mesh go in fit/<kind>.json: {"joint":[x,y,z],...}."""
import bpy, bmesh, sys, os, json, math, subprocess
import numpy as np
from mathutils import Vector, noise
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from animals import KINDS, TRUNK, HEAD, EAR, HORNS, LOD
R = os.path.dirname(os.path.dirname(os.path.dirname(H))); a = sys.argv[sys.argv.index("--") + 1:]; K = a[0]; src = a[1] if len(a) > 1 else None
J = dict(KINDS[K]); fit = f"{H}/fit/{K}.json"
if src and os.path.exists(fit):
    F = json.load(open(fit)); s = F.pop("scale", 1); J = {k: (p, x * s, y * s, z * s, r * s) for k, (p, x, y, z, r) in J.items()}
    for k, v in F.items(): J[k] = (J[k][0], *v, J[k][4])
SIDED = ("ear", "eartip", "f1", "f2", "f3", "f4", "ftoe", "h1", "h2", "h3", "h4", "htoe"); B = {}
for k, (p, x, y, z, r) in J.items():
    for s, t in ((1, "L"), (-1, "R")) if k in SIDED else ((1, ""),): B[k + t] = ((p + t if p in SIDED else p), Vector((s * x, -z, y)), r)   # three (x,y,z) -> Blender (x,-z,y)
bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; col = C.scene.collection
def act(o): bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o
if src:
    bpy.ops.import_scene.gltf(filepath=src); ob = [o for o in bpy.data.objects if o.type == "MESH"][0]; act(ob); bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply()
else:
    # everything below is written in three's axes (x side, y up, z forward)
    n_ = lambda v: np.array(v, float) / np.linalg.norm(v); T3 = lambda q: Vector((q[0], -q[2], q[1])); jp = lambda k: np.array(J[k][1:4], float); balls = []; Big = K in ("donkey", "ox", "camel")
    def chain(pts, step=.28):                                                  # (x, y, z, radius, width/depth)
        pts = [np.array([*p, 1.0][:5] if len(p) == 4 else p, float) for p in pts]
        for p, q in zip(pts, pts[1:]): n = max(2, int(np.linalg.norm(q[:3] - p[:3]) / (min(p[3], q[3]) * step))); balls.extend([p + (q - p) * i / n for i in range(n + 1)])
    both = lambda pts: [chain([(sx * p[0], *p[1:]) for p in pts]) for sx in ((1, -1) if any(p[0] for p in pts) else (1,))]
    for ch in TRUNK[K]: both(ch)
    chain([(*jp(k), J[k][4]) for k in ("tail1", "tail2", "tailtip")])
    # legs: muscle high up, then knee, cannon, fetlock, pastern and hoof, each with its own thickness
    JT = 1.20 if K in ('ox', 'donkey') else 1.05
    for a1, n1 in (("f", 0), ("h", 1)):
        p1, p2, p3, p4, toe = [jp(a1 + k) for k in ("1", "2", "3", "4", "toe")]; r1, r2, r3, r4 = [J[a1 + k][4] for k in "1234"]; r1, r2 = (r1 * 1.12, r2 * 1.32) if K == 'sheep' else (r1, r2); at = lambda a, b, t: a + (b - a) * t; back = np.array([0, 0, -1.0])
        both([(*p1, r1, .8), (*at(p1, p2, .6), r1 * .3 + r2 * .72, .8), (*p2, r2, .8)]); both([(*p2, r2, .8), (*at(p2, p3, .35), r2 * .66 + r3 * .22, .84), (*at(p2, p3, .75), r3 * .92, .9), (*at(p2, p3, .93), r3 * 1.02, .98), (*p3, r3 * JT, .98), (*at(p3, p4, .14), r3 * .92, .95)])
        if n1: both([(*(p3 + back * r3 * .55 + np.array([0, r3 * .7, 0])), r3 * .55), (*(at(p3, p4, .12) + back * r3 * .45), r3 * .5)])                                                                             # point of the hock
        both([(*at(p3, p4, .14), r3 * .82, .9), (*at(p3, p4, .35), r4 * .92, .84), (*at(p3, p4, .75), r4 * .86, .86), (*at(p3, p4, .95), r4 * 1.14, .95), (*p4, r4 * 1.16 * JT / 1.05, .95), (*at(p4, toe, .4), r4 * .94, 1.0), (*at(p4, toe, .7), r4 * 1.08, 1.05)])
        w = J[a1 + "toe"][4]; both([(toe[0], w * 1.05, at(p4, toe, .62)[2], w * .86, 1.0), (toe[0], w * .5, toe[2], w * .98, 1.02)]) if K != "camel" else [both([(toe[0] + q * .8, .046, at(p4, toe, .2)[2] - .035, .052), (toe[0] + q, .036, toe[2] - .01, .054), (toe[0] + q * 1.15, .026, toe[2] + .045, .036)]) for q in (-.040, .040)]
    # head, in its own axes
    SK, NO = jp("head"), jp("nose"); HL = np.linalg.norm(NO - SK); f = n_(NO - SK); sd = np.array([1.0, 0, 0]); u = np.cross(f, sd); hp = lambda t, a, b: SK + (f * t + sd * a + u * b) * HL; HD = HEAD[K]
    n0 = len(balls)
    for ch in HD["balls"]:
        for sx in ((1, -1) if any(p[1] for p in ch) else (1,)): chain([(*hp(p[0], sx * p[1], p[2]), p[3] * HL) for p in ch])
    et, ea, eb, er = HD["eye"]; EYES = []
    HB = np.array([[*b[:3], b[3]] for b in balls[n0:]])
    def skin(q, o): w = HB[:, :3] - q; k = w @ o; h2 = HB[:, 3] ** 2 - (np.sum(w * w, 1) - k * k); return np.max(np.where(h2 > 0, k + np.sqrt(np.maximum(h2, 0)), 0))
    for sx in (1, -1):                                                          # the eye sits where a line out from the middle of the head leaves the skull
        o = n_(sd * sx * .88 + f * .36 + u * .22); q = hp(et, sx * .05, eb - .02); s_ = skin(q, o); e = q + o * (s_ - er * HL * (.52 if K in ('ox', 'donkey') else .30)); EYES.append((e, o, n_(f - o * np.dot(f, o)), er * HL)); print("EYE", K, np.round(e, 3))
    et, ea, eb = (EYES[0][0] - SK) @ f / HL, EYES[0][0][0] / HL, (EYES[0][0] - SK) @ u / HL
    L = max(v.y for _, v, _ in B.values()) - min(v.y for _, v, _ in B.values()); VX = L / (400 if K == "camel" else 330)
    bm = bmesh.new(); Mx = __import__("mathutils").Matrix
    for x, y, z, r, w in balls: bmesh.ops.create_icosphere(bm, subdivisions=3 if r > .05 else 2, radius=1, matrix=Mx.Translation(T3((x, y, z))) @ Mx.Diagonal((r * w, r, r, 1)))
    for c, o, a1, r in EYES:
        a2 = np.cross(o, a1)
        for a_ in np.linspace(0, 2 * math.pi, 32, endpoint=False): bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r * .27, matrix=Mx.Translation(T3(c + o * r * (.62 if K in ('ox', 'donkey') else .36) + a1 * math.cos(a_) * r * (.98 if K in ('ox', 'donkey') else 1.05) + a2 * math.sin(a_) * r * (.66 if K in ('ox', 'donkey') else .80))))
    ew, bow, look = EAR[K]; EL = np.linalg.norm(jp("eartip") - jp("ear")); EB = {}
    for sx in (1, -1):                                                          # ears: hollow leaves
        m1 = np.array([sx, 1, 1]); e0, e1 = jp("ear") * m1, jp("eartip") * m1; d = n_(e1 - e0); lk = np.array(look, float) * m1; hol = n_(lk - d * np.dot(lk, d)); ac = np.cross(d, hol); n, m = 30, 15; G = []; EB[sx] = (e0, e1, hol)
        for i in range(n):
            t = i / (n - 1); c = e0 + (e1 - e0) * t * 1.04 - hol * math.sin(math.pi * t) * bow * EL * -1; hw = ew * EL * .5 * (min(1, .42 + t * 2.1) * math.sqrt(max(0, 1 - t ** (3.2 if K == "donkey" else 2.4))) + .03); G.append([bm.verts.new(T3(c + ac * hw * math.sin(q) + hol * hw * .9 * (1 - math.cos(q)) * (1 - .45 * t))) for q in np.linspace(-1.35, 1.35, m)])
        F = [bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])) for i in range(n - 1) for j in range(m - 1)]; bm.normal_update(); bmesh.ops.solidify(bm, geom=F, thickness=max(EL * .045, VX * 1.5))
    if K in HORNS: n0 = len(balls); both(HORNS[K]); [bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Mx.Translation(T3((x, y, z)))) for x, y, z, r, w in balls[n0:]]
    me = bpy.data.meshes.new(K); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(K, me); col.objects.link(ob); act(ob)
    def ap(kind, **k): act(ob); m = ob.modifiers.new("m", kind); [setattr(m, a, b) for a, b in k.items()]; bpy.ops.object.modifier_apply(modifier="m")
    def co(): V = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); return np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)
    def put(V): ob.data.vertices.foreach_set("co", np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).astype(np.float32).ravel()); ob.data.update()
    def nor(): N = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertex_normals.foreach_get("vector", N); N = N.reshape(-1, 3); return np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1)
    def group(w): vg = ob.vertex_groups.get("g") or ob.vertex_groups.new(name="g"); [vg.add([i], float(x), "REPLACE") for i, x in enumerate(w)]
    ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    def seg(V, a, b): a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip((V - a) @ d / (d @ d), 0, 1); return np.linalg.norm(V - a - t[:, None] * d, axis=1)
    ap("REMESH", mode="VOXEL", voxel_size=VX); V = co(); V[:, 1] = np.maximum(V[:, 1], 0); put(V); ap("CORRECTIVE_SMOOTH", factor=.5, iterations=6, use_only_smooth=True)
    def headish(V): D = (V - SK) / HL; return D @ f, D[:, 0], D @ u, ss(np.minimum(seg(V, SK, NO), 9), HL * .50, HL * .36) * ss(D @ f, -.25, -.05)
    V = co(); t, a_, b_, hd = headish(V); knee = J["f2"][2]; group((1 - hd) * ss(V[:, 1], knee * .80, knee * 1.15)); ap("SMOOTH", factor=.5, iterations=int(26 * (330 / 190) ** 1.6), vertex_group="g"); V = co(); t, a_, b_, hd = headish(V); group(np.maximum(hd * .7, .5 * (V[:, 1] < knee))); ap("SMOOTH", factor=.5, iterations=5, vertex_group="g")
    # bones and muscles under the hide: (y, z) lines on the flank of a donkey, width and depth in metres; an ox is the same beast, longer and heavier
    GRV = None
    if K in ("donkey", "ox"):
        fy, fz, fd = (lambda y: y, lambda z: z, 1.) if K == "donkey" else (lambda y: y * 1.10 + .02, lambda z: z * 1.28, 1.35)
        FORM = [((1.00, .09), (.70, .22), .034, -.013), ((1.00, .30), (.72, .40), .030, -.011), ((.88, -.31), (.97, -.25), .060, -.020), ((.80, -.30), (.60, -.25), .030, -.013), ((.68, .24), (.56, .30), .024, -.010), ((1.015, -.36), (1.02, -.34), .040, .013), ((.93, -.40), (.70, -.47), .055, .008), ((.90, .24), (.76, .32), .050, .009), ((1.04, .16), (.95, .20), .040, .008), ((.97, .52), (1.10, .64), .024, -.008), ((.64, -.20), (.60, .10), .030, -.006)] + [((.96, z), (.67, z - .05), .0115, .0036) for z in np.linspace(-.20, .06, 7)]
        V = co(); N = nor(); t, a_, b_, hd = headish(V); side = ss(np.abs(N[:, 0]), .25, .7) * (1 - hd); d = np.zeros(len(V)); GRV = np.zeros(len(V)); Q = np.stack([V[:, 1], V[:, 2]], 1)
        for p0, p1, w, dep in FORM: g = np.exp(-(seg(Q, (fy(p0[0]), fz(p0[1])), (fy(p1[0]), fz(p1[1]))) / (w * fd)) ** 2) * side; d += g * dep * fd; GRV += np.where(dep < 0, g, -g * .4)
        if K == "ox": w = ss(V[:, 2], .50, .62) * (1 - hd) * ss(V[:, 1], 1.22, 1.05); q = np.sin(V[:, 2] * 88 + V[:, 1] * 46 + 4.5 * np.array([noise.noise(Vector(p) * 7) for p in V])); d += .0034 * w * q * np.clip(.6 + 1.2 * np.array([noise.noise(Vector(p) * 5 + Vector((3, 1, 7))) for p in V]), .1, 1); GRV += .7 * w * np.maximum(0, -q)
        jaw = np.exp(-((t - .24) / .13) ** 2 - ((b_ + .06) / .12) ** 2) * hd * ss(np.abs(N[:, 0]), .3, .7); crest = np.exp(-((t - .42) / .20) ** 2 - ((b_ - .035 + .10 * (t - .4)) / .022) ** 2) * hd * ss(np.abs(N[:, 0]), .3, .7); d += (jaw * .010 + crest * .006) * fd; GRV += np.exp(-((t - .46) / .22) ** 2 - ((b_ + .035 + .10 * (t - .4)) / .035) ** 2) * hd * .5; put(V + N * d[:, None])
    # nostrils, mouth line, eye corners
    def marks(V):
        t, a_, b_, hd = headish(V); Q = np.stack([t, np.abs(a_), b_], 1); fr = (t > .5) * hd; no = seg(Q, *HD["nostril"]); mo = np.min([seg(Q, p, q) for p, q in zip(HD["mouth"], HD["mouth"][1:])], 0); w = VX / HL
        return np.clip(1 - no / (.062 if K in ('ox', 'donkey') else .045), 0, 1) ** .6 * fr, np.clip(1 - mo / max(.016, w * 1.3), 0, 1) * fr, np.linalg.norm(Q - np.array([et, ea, eb]), axis=1) / er
    V = co(); no, mo, ey = marks(V); put(V - nor() * ((no * (.070 if K in ('ox', 'donkey') else .045) + mo * .018) * HL)[:, None])
    if K in ("sheep", "lamb"):
        k0 = 1 if K == "sheep" else .4; V = co(); w = np.clip((V[:, 1] - J["f3"][2]) / (.1 * k0), 0, 1) * np.clip((J["head"][3] - .03 * k0 - V[:, 2]) / (.08 * k0), 0, 1); q = np.array([.012 * noise.noise(Vector(p) * 21 / k0) + .016 * abs(noise.noise(Vector(p) * 11 / k0)) for p in V]) if K == 'lamb' else np.array([.016 * noise.noise(Vector(p) * 23) + .052 * max(0, noise.noise(Vector((p[0] * 12, p[1] * 9, p[2] * 12)) + Vector((3, 9, 1)))) for p in V]);        # locks that hang together break up the outline
        put(V + nor() * (w * q * k0)[:, None])
    me = ob.data; V = co(); NN = nor(); t, a_, b_, hd = headish(V); no, mo, ey = marks(V)
    P = {k: np.array([v.x, v.z, -v.y]) for k, (p, v, r) in B.items()}; near = lambda k, r: np.clip(1.4 - np.linalg.norm(V - P[k], axis=1) / r, 0, 1)[:, None]
    base = dict(sheep=(.50,.415,.295), lamb=(.66,.60,.50), goat=(.045,.04,.037), donkey=(.150,.120,.095), ox=(.092,.053,.032), camel=(.30,.195,.105))[K]; dark = dict(sheep=(.085,.045,.027), lamb=(.62,.55,.47), goat=(.03,.027,.025), donkey=(.40,.35,.28), ox=(.045,.024,.016), camel=(.36,.25,.15))[K]
    c = np.tile(np.array(base), (len(V), 1)) * np.array([1 + .16 * noise.noise(Vector(p) * 5) + .10 * noise.noise(Vector(p) * 31) for p in V])[:, None]; dark = np.array(dark)
    def mx(k, d): global c; k = np.clip(k, 0, 1)[:, None]; c = c * (1 - k) + np.array(d) * k
    top = ss(b_, .10, .24) * ss(t, .35, .1); isear = np.max([ss(seg(V, *EB[q][:2]), EL * ew * .75, EL * ew * .5) * ss((V - EB[q][0]) @ n_(EB[q][1] - EB[q][0]), EL * .06, EL * .2) for q in EB], 0); inner = np.max([isear * ss(NN @ EB[q][2], .1, .5) * (np.sign(V[:, 0]) == q) for q in EB], 0)
    low = ss(V[:, 1], P["f3L"][1] * 1.35, P["f3L"][1] * .8)
    if K in ("sheep", "lamb"): k = (hd * (1 - top) * ss(t, -.05, .12) + isear) * (1 if K == "sheep" else .5); mx(k, dark); mx(low * (1 if K == "sheep" else .4), dark)
    else: mx(low * dict(donkey=.45, ox=.75).get(K, .25), dark)
    if GRV is not None: c *= (1 - .42 * np.clip(GRV, -.35, 1))[:, None]
    hoof = np.clip((P["f4L"][1] * .55 - V[:, 1:2]) / (P["f4L"][1] * .15), 0, 1); c = c * (1 - hoof) + np.array((.05, .04, .035)) * hoof; c *= np.clip(.66 + V[:, 1:2] / P["body"][1] * .38, .5, 1.05)
    if K == "donkey":                                                          # the cross on its back, dark mane, pale belly, muzzle and eye rings
        back = ss(np.abs(V[:, 0]), .030, .014) * ss(NN[:, 1], .1, .5) * (V[:, 2] < .34); cross = ss(np.abs(V[:, 2] - .27 + .10 * (1.0 - V[:, 1])), .030, .013) * ss(V[:, 1], .72, .86) * (V[:, 1] < 1.08); mane = np.min([seg(V, p[:3], q[:3]) for p, q in zip(TRUNK[K][3], TRUNK[K][3][1:])], 0); mx(np.maximum(back, cross) * .82, (.035, .027, .021)); mx(ss(mane, .075, .045) * ss(np.abs(V[:, 0]), .034, .018), (.030, .023, .018))
        mx(ss(NN[:, 1], -.2, -.75) * ss(V[:, 1], .5, .6) * (1 - hd) * .85, dark); mx(ss(t, .52, .88) * hd * .92, (.040, .032, .027)); mx(ss(ey, 3.1, 1.2) * hd * .80, (.040, .030, .024)); mx(ss(np.maximum((V - EB[1][0]) @ n_(EB[1][1] - EB[1][0]), (V - EB[-1][0]) @ n_(EB[-1][1] - EB[-1][0])), EL * .72, EL * .95) * isear, (.04, .03, .025)); mx(inner * .85, (.030, .022, .018))
    if K == "ox":
        mx(ss(V[:, 1], .95, .6) * ss(NN[:, 1], .1, -.6) * (1 - hd) * .45, (.24, .15, .09)); mx(ss(V[:, 2], .25, .8) * .35 * (1 - hd), (.05, .025, .015)); mx(ss(t, .50, .86) * hd * .85, (.030, .021, .016)); mx(ss(ey, 3.0, 1.2) * hd * .75, (.026, .016, .011)); mx(inner * .85, (.022, .014, .010)); mx(ss(t + b_ * .55, .90, .97) * hd * ss(b_, -.17, -.10), (.022, .017, .016)); tuft = top * ss(np.abs(a_), .22, .1); mx(tuft * .5, (.05, .025, .014)); mx(ss(np.linalg.norm(V - P["tailtip"], axis=1), .11, .06), (.02, .013, .01))
    if K == "camel":
        shag = np.maximum(ss(V[:, 1], 1.50, 1.68) * (V[:, 2] < .5), np.maximum(top, ss(NN[:, 1], .1, -.6) * (V[:, 2] > .50) * (1 - hd))); mx(shag * .75, (.135, .078, .042)); mx(ss(t, .70, 1.0) * hd * .5, (.33, .235, .15)); mx(ss(ey, 2.2, 1.3) * hd * .5, (.14, .085, .05)); mx(inner * .6, (.26, .17, .11)); mx(ss(np.linalg.norm(V - P["tailtip"], axis=1), .10, .05), (.07, .04, .025)); mx(np.max([ss(np.linalg.norm(V - P[k], axis=1), .10, .06) for k in ("f3L", "f3R", "h3L", "h3R")], 0) * .75, (.11, .072, .048))
    mx(np.clip(1.25 - ey, 0, 1) * 3 * hd, (.03, .02, .016)); mx(ss(ey, 1.9, 1.25) * hd * .6, (.06, .038, .028)); mx(no * 1.3, (.012, .009, .008)); mx(mo * .75, (.03, .02, .017))
    if K in ("sheep", "lamb", "goat"): mx(ss(t, .98, 1.10) * hd * ss(b_, -.15, -.08) * .8, (.035, .025, .022) if K != "lamb" else (.27, .15, .13))
    if K in ("ox", "goat"): h = HORNS[K]; k = np.max([np.clip(2 - np.linalg.norm(np.abs(V) * np.array([1, 0, 0]) + V * np.array([0, 1, 1]) - np.array(b[:3]), axis=1) / (b[3] * 1.25), 0, 1) for b in [tuple(np.array(p) + (np.array(q) - np.array(p)) * t) for p, q in zip(h, h[1:]) for t in (0, .34, .67, 1)]], 0)[:, None] * (V[:, 1:2] > h[0][1] + (.0 if K == 'goat' else -.01)) * (np.abs(V[:, :1]) > .10 * (K == 'ox')); c = c * (1 - k) + np.array((.20, .16, .11) if K == "ox" else (.07, .06, .05)) * k
    if K == "camel":                                                           # a woven cloth over the back, with stripes and a frayed edge, and a darker crown and hump
        j = np.array([noise.noise(Vector(v) * 9) for v in V]) * .016; cloth = ss(V[:, 2] + j, -.50, -.485) * ss(-V[:, 2] + j, -.33, -.315) * ss(V[:, 1] + j, 1.13, 1.145) * ss(-V[:, 1] + j * 2, -1.735, -1.715); k = cloth[:, None]
        nr = np.empty(len(V) * 3, np.float32); me.vertex_normals.foreach_get("vector", nr); nr = nr.reshape(-1, 3); W = np.array([v.co for v in me.vertices]) + nr * k * .024; me.vertices.foreach_set("co", W.astype(np.float32).ravel())
    # alpha is how long the coat is there
    horn = np.min([seg(np.abs(V) * [1, 0, 0] + V * [0, 1, 1], p[:3], q[:3]) - max(p[3], q[3]) for p, q in zip(HORNS[K], HORNS[K][1:])], 0) if K in HORNS else np.ones(len(V))
    fur = (1 - hd * (1 - top) * ss(t, -.05, .15)) * (1 - .85 * isear) * (1 - ss(V[:, 1], P["f3L"][1] * 1.7, P["f3L"][1] * 1.1) * .9) * ss(horn, .004, .02)
    if K == "donkey": fur = np.maximum(fur * .45, np.maximum(ss(mane, .06, .03) * ss(np.abs(V[:, 0]), .034, .018), .25 * (1 - hoof[:, 0]) * (1 - hd)))
    if K == "ox": fur = np.maximum(fur * .35, tuft)
    if K == "camel": fur = np.maximum(fur * .35, shag * (1 - hd * (1 - top))) * (1 - cloth) * (1 - isear)
    if K in ("ox", "donkey", "goat"): fur = np.maximum(fur, .06 * (1 - hoof[:, 0]) * ss(horn, .004, .02) * ss(ey, 1.0, 1.5) * (1 - np.clip(no * 2, 0, 1)) * (1 - ss(t, 1.02, 1.10) * hd))        # short hair everywhere but hoof, horn, eye and nose
    if K == "sheep": c *= (1 - .55 * ss(NN[:, 1], .15, -.75) * ss(V[:, 1], .24, .34) * (1 - hd))[:, None]                                       # little light reaches the belly and the inside of the legs
    fur = np.where(fur < .03, 0, fur)
    if K == "camel": fur = np.where(cloth > .5, .01, fur); mx((cloth > .5) * 1.0, (.16, .035, .02))
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([c, fur[:, None]], 1).astype(np.float32).ravel())
    mt = bpy.data.materials.new(K); mt.use_nodes = True; bs = mt.node_tree.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = .95; at = mt.node_tree.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Color"; mt.node_tree.links.new(at.outputs[0], bs.inputs["Base Color"]); mt.node_tree.links.new(at.outputs[1], bs.inputs["Alpha"]); me.materials.append(mt)
    ob.vertex_groups.clear(); ob.vertex_groups.new(name="on_body"); ob.vertex_groups.new(name="on_head"); ob.vertex_groups.new(name="eye"); bm = bmesh.new(); bm.from_mesh(me); cl = bm.verts.layers.float_color["Color"]; dl = bm.verts.layers.deform.verify()
    for q, o, a1, r in EYES:
        for v in bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r * 1.02, matrix=Mx.Translation(T3(q - o * r * (.10 if K in ('ox', 'donkey') else .36))))["verts"]: v[cl] = (.006, .004, .003, 0); v[dl][2] = 1.0
        if K in ("ox", "donkey"):                                             # eyelids: a hood of skin over the ball with an almond opening, heavier above
            cc = q - o * r * .10; a2 = np.cross(o, a1); a2 = a2 if a2 @ u > 0 else -a2; m, k = 40, 9; G = []; sk = np.array((.050, .039, .032) if K == "donkey" else (.034, .022, .016))
            for i in range(k):
                w = i / (k - 1); row = []
                for a_ in np.linspace(0, 2 * math.pi, m, endpoint=False):
                    ca_, sa_ = math.cos(a_), math.sin(a_); x0, y0 = .84 * ca_, (.44 if sa_ > 0 else .36) * sa_ - .05 * ca_; x1, y1 = 1.06 * ca_, 1.06 * sa_; W = w ** 1.1; x, y = x0 + (x1 - x0) * W, y0 + (y1 - y0) * W; Rr = 1.045 + .10 * math.sin(math.pi * min(1, w * 1.25)) * (1 if sa_ > 0 else .55); z = math.sqrt(max(0, Rr * Rr - x * x - y * y)); v = bm.verts.new(T3(cc + (a1 * x + a2 * y + o * z) * r)); e_ = max(0, 1 - w * 4.5); fold = .45 * math.exp(-((w - .62) / .10) ** 2) * (sa_ > 0); col_ = sk * (1 - fold) * (1 - e_) + np.array((.016, .012, .010)) * e_; v[cl] = (*col_, 0); v[dl][2] = 1.0; row.append(v)
                G.append(row)
            for A_, B_ in zip(G, G[1:]):
                for i in range(m):
                    F_ = bm.faces.new((A_[i], A_[(i + 1) % m], B_[(i + 1) % m], B_[i])); F_.normal_update(); F_.smooth = True
                    if F_.normal.dot(T3(o)) < 0: F_.normal_flip()
    if K == "camel":
        start = len(bm.verts)
        def add(vs, fn, col):
            for v in vs: v.co = fn(v.co); k = .75 + .5 * noise.noise(v.co * 40); v[cl] = (col[0] * k, col[1] * k, col[2] * k, 0)
        def rope(pts, r, col, closed=True):
            n = len(pts); R = []
            for i, q in enumerate(pts):
                q = Vector(q); d = (Vector(pts[(i + 1) % n if closed else min(n - 1, i + 1)]) - Vector(pts[i - 1 if closed else max(0, i - 1)])).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); w = d.cross(u); R.append([bm.verts.new(q + (u * math.cos(t) + w * math.sin(t)) * r) for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)]); [v.__setitem__(cl, (*[x * (.8 + .4 * (i % 2)) for x in col], 0)) for v in R[-1]]
            for a, b in zip(R, R[1:] + (R[:1] if closed else [])):
                for i in range(6): bm.faces.new((a[i], a[(i + 1) % 6], b[(i + 1) % 6], b[i]))
        P3 = lambda q: (q[0], -q[2], q[1]); cord = (.20, .135, .075)
        def loop(t, tilt, m=26): return [P3(q + o * (skin(q, o) + .006)) for q, o in [(hp(t, 0, -.04), n_(sd * math.cos(a) + u * math.sin(a) + f * tilt * math.sin(a))) for a in np.linspace(0, 2 * math.pi, m, endpoint=False)]]
        rope(loop(.62, .0), .0075, cord); rope(loop(.03, -.35), .0075, cord)
        for sx in (1, -1): rope([P3(q + o * (skin(q, o) + .006)) for q, o in [(hp(t, 0, -.05), n_(sd * sx - u * .12)) for t in np.linspace(.03, .62, 9)]], .007, cord, False)
        way = [hp(.62, 0, -.22), hp(.50, .12, -.66), (.125, 1.40, 1.40), (.175, 1.20, 1.16), (.215, 1.27, .86), (.25, 1.42, .55), (.25, 1.52, .30)]; way = [np.array(q, float) for q in way]; way = [way[0] * 2 - way[1], *way, way[-1] * 2 - way[-2]]
        rope([P3(.5 * (2 * p1 + (p2 - p0) * w + (2 * p0 - 5 * p1 + 4 * p2 - p3) * w * w + (3 * p1 - p0 - 3 * p2 + p3) * w ** 3)) for p0, p1, p2, p3 in zip(way, way[1:], way[2:], way[3:]) for w in np.linspace(0, 1, 6, endpoint=False)], .007, cord, False)
        halter = len(bm.verts)
        for sx in (1, -1):
            vs = bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)["verts"]
            for v in vs:
                a, b_1, c_ = v.co; q = np.array([a, b_1, c_]); q = q / (np.sum(np.abs(q) ** 4.5) ** (1 / 4.5)); fold = noise.noise(Vector((q[1] * 2.2 + sx, q[2] * 1.6, a))) * .5 + .5 * math.sin(q[1] * 9 + 2 * noise.noise(Vector((q[1], q[2], sx * 3.0)))) * .35; low = (1 - q[2]) / 2
                v.co = Vector((sx * (.365 + .02 * low + q[0] * (.055 + .055 * low ** .7 + .012 * fold)), -(-.085 + q[1] * (.30 + .012 * fold)), 1.215 + q[2] * .215 - .03 * low * (1 - q[1] ** 2) + .012 * noise.noise(Vector((q[1] * 3, a, sx))))); v[cl] = (.15, .04, .025, .01)
            for z in (-.30, .13): rope([P3((sx * (.02 + .405 * math.sin(a)), 1.30 + (.45 if z < 0 else .40) * math.cos(a) , z)) for a in np.linspace(.25, 1.62, 16)], .009, cord, False)
            for z in np.linspace(-.355, .185, 19):                               # tassels along the foot of the bag
                y0 = 1.006 - .030 * (1 - ((z + .085) / .30) ** 2); x0 = sx * .385; dye = [(.20, .045, .025), (.33, .25, .15), (.035, .04, .06)][int(abs(z) * 100) % 3]; rope([P3((x0, y0, z)), P3((x0 + sx * .004, y0 - .03, z)), P3((x0, y0 - .075, z + .006 * math.sin(z * 90)))], .0075, dye, False)
        n = 40; rr = []                                                           # bedroll behind the hump
        for i in range(n):
            t = i / (n - 1); x = -.36 + .72 * t; pinch = 1 - .16 * sum(math.exp(-((x - q) / .022) ** 2) for q in (-.2, .2)); r = .092 * pinch * (1 if 0 < i < n - 1 else .55); drop = .10 * (x / .36) ** 2; rr.append([bm.verts.new(P3((x, 1.665 - drop + math.sin(a) * r * (1 + .05 * math.sin(a * 5 + x * 8)), -.575 + math.cos(a) * r * 1.05))) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)]); k = .8 + .4 * noise.noise(Vector((x * 9, 1, 1))); [v.__setitem__(cl, (.21 * k, .165 * k, .115 * k, 0)) for v in rr[-1]]
        for x, y in zip(rr, rr[1:]): [bm.faces.new((x[i], x[(i + 1) % 22], y[(i + 1) % 22], y[i])) for i in range(22)]
        bm.faces.new(rr[0]); bm.faces.new(rr[-1][::-1]); [rope([P3((q, 1.635 + math.sin(a) * .088, -.575 + math.cos(a) * .092)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], .008, cord) for q in (-.2, .2)]
        bm.verts.ensure_lookup_table()
        for i in range(start, len(bm.verts)): bm.verts[i][dl][1 if i < halter else 0] = 1.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
act(ob); m = ob.modifiers.new('t', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='t')
# --- bones
arm = bpy.data.objects.new("rig", bpy.data.armatures.new("rig")); col.objects.link(arm); act(arm); bpy.ops.object.mode_set(mode="EDIT"); E = arm.data.edit_bones; LEAF = ("nose", "chin", "eartipL", "eartipR", "tailtip", "ftoeL", "ftoeR", "htoeL", "htoeR")
kid = {"body": None, "hips": "tail1", "chest": "neck1", "neck1": "neck2", "neck2": "head", "head": "nose", "jaw": "chin", "tail1": "tail2", "tail2": "tailtip"}
for t in "LR": kid.update({"ear" + t: "eartip" + t, "f1" + t: "f2" + t, "f2" + t: "f3" + t, "f3" + t: "f4" + t, "f4" + t: "ftoe" + t, "h1" + t: "h2" + t, "h2" + t: "h3" + t, "h3" + t: "h4" + t, "h4" + t: "htoe" + t})
for k, (p, v, r) in B.items():
    if k in LEAF: continue
    e = E.new(k); e.head = v; e.tail = B[kid[k]][1] if kid.get(k) else v + Vector((0, -.05, 0)); e.parent = E.get(p) if p else None; e.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")
# --- weights: nearness to each bone's segment, thickness-aware, with left and right legs kept apart, then smoothed over the surface
bones = [k for k in B if k not in LEAF]
def weights(me):
    V = np.array([v.co for v in me.vertices]); D = np.empty((len(V), len(bones)))
    seg = {}
    for i, k in enumerate(bones):
        p0, r0 = B[k][1], B[k][2]; c = kid.get(k); p1, r1 = (B[c][1], B[c][2]) if c else (B["hips"][1].lerp(p0, .45), r0)
        if k == "body": p0 = B["chest"][1].lerp(p0, .45)
        if k == "chest": p0, r0 = B["chest"][1].lerp(B["body"][1], .25), r0
        if k == "hips": p0 = B["hips"][1].lerp(B["body"][1], .2)
        p0, p1 = np.array(p0), np.array(p1); d = p1 - p0; t = np.clip(((V - p0) @ d) / max(1e-9, d @ d), 0, 1); q = p0 + t[:, None] * d; D[:, i] = np.linalg.norm(V - q, axis=1) / (r0 + (r1 - r0) * t)
        if k[:2] in ("f1", "h1"): D[:, i] *= 1.25                                             # shoulder and thigh move less than the leg under them
        if k[-1] in "LR" and k[0] in "fh" and k != "head": s = 1 if k[-1] == "L" else -1; D[:, i] += np.clip(-s * V[:, 0] / (B[k][2] * .6), 0, 6)
        if k in ("jaw",): D[:, i] += np.clip((V[:, 2] - (B["jaw"][1].z + (V[:, 1] - B["jaw"][1].y) * ((B["chin"][1].z + B["nose"][1].z) / 2 - B["jaw"][1].z) / (B["chin"][1].y - B["jaw"][1].y))) / (r0 * .25), 0, 9)
    W = 1 / np.maximum(D, .05) ** 5; W[D > D.min(1, keepdims=True) * 2.6] = 0; W /= W.sum(1, keepdims=True)
    e = np.array([x.vertices for x in me.edges]); deg = np.bincount(e.ravel(), minlength=len(V))[:, None]
    for _ in range(max(2, int(len(V) ** .5 / 14))):
        S = np.zeros_like(W); np.add.at(S, e[:, 0], W[e[:, 1]]); np.add.at(S, e[:, 1], W[e[:, 0]]); W = .5 * W + .5 * S / np.maximum(deg, 1)
    o = np.argsort(-W, 1)[:, :4]; Z = np.zeros_like(W); np.put_along_axis(Z, o, np.take_along_axis(W, o, 1), 1); return Z / Z.sum(1, keepdims=True)
out = [arm]
for i, n in enumerate(LOD[K]):
    o = ob.copy(); o.data = ob.data.copy(); o.name = o.data.name = f"{K}_{i}"; col.objects.link(o); act(o); f = len(o.data.polygons)
    if f > n: m = o.modifiers.new("d", "DECIMATE"); m.ratio = n / f; m.use_symmetry = False; bpy.ops.object.modifier_apply(modifier="d")
    for p in o.data.polygons: p.use_smooth = True
    W = weights(o.data)
    for v in o.data.vertices:
        for g in v.groups:
            if g.weight > .4: W[v.index] = 0; W[v.index, bones.index("body" if g.group == 0 else "head")] = 1
    o.vertex_groups.clear(); G = [o.vertex_groups.new(name=k) for k in bones]
    for v, w in enumerate(W):
        for j in np.nonzero(w)[0]: G[j].add([v], float(w[j]), "REPLACE")
    o.parent = arm; m = o.modifiers.new("a", "ARMATURE"); m.object = arm; out.append(o); print(K, i, len(o.data.polygons))
bpy.data.objects.remove(ob); bpy.ops.object.select_all(action="DESELECT")
for o in out: o.select_set(True)
dst = f"{R}/public/world/things/{K}.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=86, export_animations=False, export_vertex_color="MATERIAL", export_all_influences=False)
subprocess.run(["node", f"{R}/tools/world/things/pack.mjs", dst], check=True); print("RIG", K, os.path.getsize(dst) // 1024, "kB")
