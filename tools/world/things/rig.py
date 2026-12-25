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
    n_ = lambda v: np.array(v, float) / np.linalg.norm(v); T3 = lambda q: Vector((q[0], -q[2], q[1])); jp = lambda k: np.array(J[k][1:4], float); balls = []; Big = K in ("donkey", "ox", "camel"); LUMP = []; LID = K in ("ox", "donkey", "camel")
    def chain(pts, step=.28):                                                  # (x, y, z, radius, width/depth)
        pts = [np.array([*p, 1.0][:5] if len(p) == 4 else p, float) for p in pts]
        for p, q in zip(pts, pts[1:]): n = max(2, int(np.linalg.norm(q[:3] - p[:3]) / (min(p[3], q[3]) * step))); balls.extend([p + (q - p) * i / n for i in range(n + 1)])
    both = lambda pts: [chain([(sx * p[0], *p[1:]) for p in pts]) for sx in ((1, -1) if any(p[0] for p in pts) else (1,))]
    for ch in TRUNK[K]: both(ch)
    chain([(*jp(k), J[k][4]) for k in ("tail1", "tail2", "tailtip")])
    if K in ("donkey", "ox"):                                                  # flat knees, dry cannon bones with the tendon behind, sloping pasterns, a point to the hock; one hoof, or two with the small claws above
        S = 1 if K == "donkey" else 1.30
        for a1, n1 in (("f", 0), ("h", 1)):
            p1, p2, p3, p4, toe = [jp(a1 + k) for k in ("1", "2", "3", "4", "toe")]; r1 = J[a1 + "1"][4]; at = lambda a, b, t: a + (b - a) * t; o_ = lambda y, z: np.array([0, y, z]) * S
            A_ = [(0, r1, .8), (.5, r1 * .55 + .035 * S, .78), (1, .070 * S, .8)] if not n1 else [(0, r1, .8), (.5, r1 * .5 + .048 * S, .76), (1, .090 * S, .72)]
            B_ = [(0, .070, .8), (.2, .062, .76), (.5, .047, .78), (.78, .034, .92), (.92, .035, 1.02), (1, .040, 1.05)] if not n1 else [(0, .090, .72), (.25, .070, .68), (.5, .048, .72), (.75, .033, .84), (.92, .033, .96), (1, .038, .98)]
            C_ = [(0, .040, 1.05), (.10, .036, 1.0), (.22, .028, .92), (.5, .0225, .86), (.78, .0235, .88), (.92, .029, .98), (1, .031, 1.0)] if not n1 else [(0, .038, .98), (.10, .036, .95), (.22, .030, .94), (.36, .025, .88), (.6, .0235, .86), (.8, .0245, .88), (.93, .030, 1.0), (1, .032, 1.0)]
            both([(*at(p1, p2, t), r, w) for t, r, w in A_])
            for a_, b_, l_ in ((p2, p3, B_), (p3, p4, C_)): both([(*at(a_, b_, t), r * S, w) for t, r, w in l_])
            both([(*p4, .031 * S, 1.0), (*at(p4, toe, .35), .0255 * S, 1.0), (*at(p4, toe, .62), .031 * S, 1.08)]); x, z = toe[0], toe[2]
            L_ = [(x, .014, z + .002, .042, .034, .050), (x, .045, z - .012, .035, .030, .039)] if K == "donkey" else [(x + q * .0275, .022, z + .004, .0265, .042, .058) for q in (-1, 1)] + [(x + q * .024, .055, z - .012, .026, .034, .040) for q in (-1, 1)] + [(x + q * .026, p4[1] - .014, p4[2] - .040, .014, .020, .015) for q in (-1, 1)]
            if not n1: L_ += [(p3[0], p3[1] + .028 * S, p3[2] - .038 * S, .012 * S, .021 * S, .014 * S), (p2[0], p2[1] + .035 * S, p2[2] - .050 * S, .026 * S, .040 * S, .028 * S)]; both([(*(p3 + o_(.01, -.028)), .013 * S), (*(at(p3, p4, .35) + o_(0, -.0205)), .0090 * S), (*(at(p3, p4, .72) + o_(0, -.0200)), .0090 * S), (*(p4 + o_(.012, -.020)), .0135 * S)])
            else: tip_ = p3 + o_(.040, -.044); both([(*(at(p2, p3, .22) + o_(-.01, -.046)), .024 * S, .8), (*(at(p2, p3, .58) + o_(0, -.042)), .0125 * S), (*tip_, .0165 * S), (*(p3 + o_(-.035, -.029)), .016 * S), (*(at(p3, p4, .38) + o_(0, -.0215)), .0095 * S), (*(at(p3, p4, .74) + o_(0, -.0195)), .0092 * S), (*(p4 + o_(.012, -.020)), .0135 * S)])
            LUMP += [(sx * q[0], *q[1:]) for q in L_ for sx in (1, -1)]
        if K == "donkey": LUMP += [(0, .475, -.672, .026, .085, .026), (0, .56, -.670, .018, .08, .018)]
    # legs: muscle high up, then knee, cannon, fetlock, pastern and hoof, each with its own thickness
    JT = 1.20 if K in ('ox', 'donkey') else 1.05
    for a1, n1 in (("f", 0), ("h", 1)) if not Big else ():
        p1, p2, p3, p4, toe = [jp(a1 + k) for k in ("1", "2", "3", "4", "toe")]; r1, r2, r3, r4 = [J[a1 + k][4] for k in "1234"]; r1, r2 = (r1 * 1.12, r2 * 1.32) if K == 'sheep' else (r1, r2); at = lambda a, b, t: a + (b - a) * t; back = np.array([0, 0, -1.0])
        both([(*p1, r1, .8), (*at(p1, p2, .6), r1 * .3 + r2 * .72, .8), (*p2, r2, .8)]); both([(*p2, r2, .8), (*at(p2, p3, .35), r2 * .66 + r3 * .22, .84), (*at(p2, p3, .75), r3 * .92, .9), (*at(p2, p3, .93), r3 * 1.02, .98), (*p3, r3 * JT, .98), (*at(p3, p4, .14), r3 * .92, .95)])
        if n1: both([(*(p3 + back * r3 * .55 + np.array([0, r3 * .7, 0])), r3 * .55), (*(at(p3, p4, .12) + back * r3 * .45), r3 * .5)])                                                                             # point of the hock
        both([(*at(p3, p4, .14), r3 * .82, .9), (*at(p3, p4, .35), r4 * .92, .84), (*at(p3, p4, .75), r4 * .86, .86), (*at(p3, p4, .95), r4 * 1.14, .95), (*p4, r4 * 1.16 * JT / 1.05, .95), (*at(p4, toe, .4), r4 * .94, 1.0), (*at(p4, toe, .7), r4 * 1.08, 1.05)])
        w = J[a1 + "toe"][4]; both([(toe[0], w * 1.05, at(p4, toe, .62)[2], w * .86, 1.0), (toe[0], w * .5, toe[2], w * .98, 1.02)]) if K != "camel" else [both([(toe[0] + q * .8, .046, at(p4, toe, .2)[2] - .035, .052), (toe[0] + q, .036, toe[2] - .01, .054), (toe[0] + q * 1.15, .026, toe[2] + .045, .036)]) for q in (-.040, .040)]
    if K == "camel":                                                           # long dry legs: muscle ends well above a broad flat knee, thin cannon bones with the tendon standing off behind, a point to the hock, and a wide soft foot with two nailed toes
        for a1, n1 in (("f", 0), ("h", 1)):
            p1, p2, p3, p4, toe = [jp(a1 + k) for k in ("1", "2", "3", "4", "toe")]; at = lambda a, b, t: a + (b - a) * t; g = .93 if n1 else 1
            A_ = [(0, .13, .8), (.5, .108, .78), (1, .088, .8)] if not n1 else [(0, .17, .8), (.5, .135, .72), (1, .102, .72)]
            B_ = [(0, .088, .8), (.2, .078, .76), (.5, .060, .78), (.78, .046, .92), (.91, .050, 1.08), (1, .061, 1.10)] if not n1 else [(0, .102, .72), (.25, .078, .68), (.5, .055, .72), (.75, .042, .82), (.91, .044, .98), (1, .054, 1.0)]
            C_ = [(0, .061, 1.10), (.07, .057, 1.06), (.15, .044, 1.02), (.26, .0345, .92), (.5, .031, .88), (.76, .033, .92), (.91, .042, 1.06), (1, .047, 1.12)] if not n1 else [(0, .054, 1.0), (.09, .051, .96), (.18, .041, .94), (.32, .0335, .90), (.55, .031, .88), (.78, .032, .92), (.92, .040, 1.05), (1, .044, 1.12)]
            for a_, b_, l_ in ((p1, p2, A_), (p2, p3, B_), (p3, p4, C_)): both([(*at(a_, b_, t), r, w) for t, r, w in l_])
            both([(*p4, .045 * g, 1.12), (*at(p4, toe, .4), .043 * g, 1.2), (toe[0], .062, toe[2] - .020, .050 * g, 1.25)])
            x, z = toe[0], toe[2]; L_ = [(x, .024, z + .002, .086 * g, .030, .096 * g), (x, .050, z - .004, .066 * g, .040, .072 * g)] + [(x + q * .043 * g, .031, z + .062 * g, .044 * g, .031, .058 * g) for q in (-1, 1)] + [(x + q * .047 * g, .037, z + .114 * g, .017, .015, .019) for q in (-1, 1)]
            if not n1: L_ += [(p3[0], p3[1] + .012, p3[2] + .036, .047, .058, .030), (p3[0], p3[1] + .045, p3[2] - .056, .019, .032, .022), (p2[0], p2[1] + .035, p2[2] - .075, .034, .050, .034)]; both([(*(p3 + [0, .02, -.044]), .021), (*(at(p3, p4, .30) + [0, 0, -.030]), .0135), (*(at(p3, p4, .72) + [0, 0, -.029]), .0135), (*(p4 + [0, .02, -.030]), .020)])
            else: L_ += [(p2[0], p2[1] + .01, p2[2] + .070, .042, .058, .034)]; tip_ = p3 + [0, .050, -.066]; both([(*(at(p2, p3, .22) + [0, -.01, -.062]), .030, .8), (*(at(p2, p3, .55) + [0, .0, -.062]), .0165), (*tip_, .024), (*(p3 + [0, -.045, -.044]), .024), (*(at(p3, p4, .34) + [0, 0, -.032]), .0135), (*(at(p3, p4, .74) + [0, 0, -.028]), .0135), (*(p4 + [0, .02, -.028]), .019)])
            LUMP += [(sx * q[0], *q[1:]) for q in L_ for sx in (1, -1)]
        LUMP += [(0, 1.005, .42, .085, .045, .105)]                                                                                # the pad it lies on, under the breast
    # head, in its own axes
    SK, NO = jp("head"), jp("nose"); HL = np.linalg.norm(NO - SK); f = n_(NO - SK); sd = np.array([1.0, 0, 0]); u = np.cross(f, sd); hp = lambda t, a, b: SK + (f * t + sd * a + u * b) * HL; HD = HEAD[K]
    n0 = len(balls)
    for ch in HD["balls"]:
        for sx in ((1, -1) if any(p[1] for p in ch) else (1,)): chain([(*hp(p[0], sx * p[1], p[2]), p[3] * HL) for p in ch])
    et, ea, eb, er = HD["eye"]; EYES = []
    HB = np.array([[*b[:3], b[3]] for b in balls[n0:]])
    def skin(q, o): w = HB[:, :3] - q; k = w @ o; h2 = HB[:, 3] ** 2 - (np.sum(w * w, 1) - k * k); return np.max(np.where(h2 > 0, k + np.sqrt(np.maximum(h2, 0)), 0))
    for sx in (1, -1):                                                          # the eye sits where a line out from the middle of the head leaves the skull
        o = n_(sd * sx * .88 + f * .36 + u * .22); q = hp(et, sx * .05, eb - .02); s_ = skin(q, o); e = q + o * (s_ - er * HL * (.52 if LID else .30)); EYES.append((e, o, n_(f - o * np.dot(f, o)), er * HL)); print("EYE", K, np.round(e, 3))
    et, ea, eb = (EYES[0][0] - SK) @ f / HL, EYES[0][0][0] / HL, (EYES[0][0] - SK) @ u / HL
    L = max(v.y for _, v, _ in B.values()) - min(v.y for _, v, _ in B.values()); VX = L / (400 if K == "camel" else 330)
    bm = bmesh.new(); Mx = __import__("mathutils").Matrix
    for x, y, z, r, w in balls: bmesh.ops.create_icosphere(bm, subdivisions=3 if r > .05 else 2, radius=1, matrix=Mx.Translation(T3((x, y, z))) @ Mx.Diagonal((r * w, r, r, 1)))
    for x, y, z, rx, ry, rz in LUMP: bmesh.ops.create_icosphere(bm, subdivisions=3 if max(rx, rz) > .04 else 2, radius=1, matrix=Mx.Translation(T3((x, y, z))) @ Mx.Diagonal((rx, rz, ry, 1)))
    for c, o, a1, r in EYES:
        a2 = np.cross(o, a1)
        for a_ in np.linspace(0, 2 * math.pi, 32, endpoint=False): bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r * .27, matrix=Mx.Translation(T3(c + o * r * (.62 if LID else .36) + a1 * math.cos(a_) * r * (.98 if LID else 1.05) + a2 * math.sin(a_) * r * (.66 if LID else .80))))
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
    if LID:
        fy, fz, fd = (lambda y: y, lambda z: z, 1.) if K == "donkey" else (lambda y: y * 1.10 + .02, lambda z: z * 1.28, 1.35)
        FORM = [((1.00, .09), (.70, .22), .034, -.013), ((1.00, .30), (.72, .40), .030, -.011), ((.88, -.31), (.97, -.25), .060, -.020), ((.80, -.30), (.60, -.25), .030, -.013), ((.68, .24), (.56, .30), .024, -.010), ((1.015, -.36), (1.02, -.34), .040, .013), ((.93, -.40), (.70, -.47), .055, .008), ((.90, .24), (.76, .32), .050, .009), ((1.04, .16), (.95, .20), .040, .008), ((.97, .52), (1.10, .64), .024, -.008), ((.64, -.20), (.60, .10), .030, -.006)] + [((.96, z), (.67, z - .05), .0115, .0036) for z in np.linspace(-.20, .06, 7)]
        if K == "donkey": FORM += [((1.065, -.45), (1.00, -.57), .050, -.020), ((.90, -.605), (.86, -.60), .032, .010), ((.80, -.58), (.64, -.52), .022, -.008), ((.35, .249), (.14, .242), .0065, -.0045), ((.38, -.516), (.14, -.490), .0065, -.0045)]
        if K == "ox": FORM = [f_ for f_ in FORM if f_[2] > .012] + [((.315, .262), (.12, .255), .0065, -.0045), ((.37, -.505), (.10, -.470), .0065, -.0045), ((.98, -.44), (.88, -.52), .040, -.014)]
        if K == "camel": fd = 1.; fy = fz = lambda q: q; FORM = [((.50, .420), (.22, .402), .009, -.0065), ((.61, -.722), (.22, -.664), .009, -.0065), ((.92, .385), (.66, .420), .015, -.008), ((.94, .435), (.76, .452), .028, .006), ((1.50, .28), (1.22, .50), .035, .009), ((1.48, .18), (1.10, .32), .035, -.013), ((1.36, -.30), (1.05, -.34), .045, -.018), ((1.32, -.66), (.92, -.585), .028, -.010), ((1.50, -.52), (1.30, -.40), .040, .010), ((1.24, .90), (1.42, 1.13), .020, -.008), ((1.42, 1.13), (1.78, 1.24), .018, -.008), ((.98, -.40), (.80, -.52), .026, .006)]
        V = co(); N = nor(); t, a_, b_, hd = headish(V); side = ss(np.abs(N[:, 0]), .25, .7) * (1 - hd); d = np.zeros(len(V)); GRV = np.zeros(len(V)); Q = np.stack([V[:, 1], V[:, 2]], 1)
        for p0, p1, w, dep in FORM: g = np.exp(-(seg(Q, (fy(p0[0]), fz(p0[1])), (fy(p1[0]), fz(p1[1]))) / (w * fd)) ** 2) * side; d += g * dep * fd; GRV += np.where(dep < 0, g, -g * .4)
        if K == "ox": w = ss(V[:, 2], .50, .62) * (1 - hd) * ss(V[:, 1], 1.22, 1.05); q = np.sin(V[:, 2] * 88 + V[:, 1] * 46 + 4.5 * np.array([noise.noise(Vector(p) * 7) for p in V])); d += .0034 * w * q * np.clip(.6 + 1.2 * np.array([noise.noise(Vector(p) * 5 + Vector((3, 1, 7))) for p in V]), .1, 1); GRV += .7 * w * np.maximum(0, -q)
        jaw = np.exp(-((t - .24) / .13) ** 2 - ((b_ + .06) / .12) ** 2) * hd * ss(np.abs(N[:, 0]), .3, .7); crest = np.exp(-((t - .42) / .20) ** 2 - ((b_ - .035 + .10 * (t - .4)) / .022) ** 2) * hd * ss(np.abs(N[:, 0]), .3, .7); d += (jaw * .010 + crest * .006) * fd; GRV += np.exp(-((t - .46) / .22) ** 2 - ((b_ + .035 + .10 * (t - .4)) / .035) ** 2) * hd * .5; put(V + N * d[:, None])
    # nostrils, mouth line, eye corners
    def marks(V):
        t, a_, b_, hd = headish(V); Q = np.stack([t, np.abs(a_), b_], 1); fr = (t > .5) * hd; no = seg(Q, *HD["nostril"]); mo = np.min([seg(Q, p, q) for p, q in zip(HD["mouth"], HD["mouth"][1:])], 0); w = VX / HL
        if K == "camel": mo = np.minimum(mo, seg(Q, (1.03, 0, .0), (1.17, 0, -.15)) * 1.15)
        return np.clip(1 - no / (.062 if K in ('ox', 'donkey') else .046), 0, 1) ** .6 * fr, np.clip(1 - mo / max(.016, w * 1.3), 0, 1) * fr, np.linalg.norm(Q - np.array([et, ea, eb]), axis=1) / er
    V = co(); no, mo, ey = marks(V); put(V - nor() * ((no * (.070 if LID else .045) + mo * .018) * HL)[:, None])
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
    if GRV is not None: c *= (1 - (.42 if K == 'camel' else .10) * np.clip(GRV, -.35, 1))[:, None]
    hoof = np.clip((P["f4L"][1] * .55 - V[:, 1:2]) / (P["f4L"][1] * .15), 0, 1)
    if K == "camel":
        nails = [(sx * (J[a + "toe"][1] + q * .047 * g), .040, J[a + "toe"][3] + .118 * g) for a, g in (("f", 1), ("h", .93)) for q in (-1, 1) for sx in (1, -1)]; nail = ss(np.min([np.linalg.norm((V - n) * [1, 1.1, .8], axis=1) for n in nails], 0), .036, .024); mx(ss(V[:, 1], .024, .012), (.085, .068, .052)); mx(nail, (.030, .024, .020)); hoof = hoof * 0
        ab = np.abs(V) * [1, 0, 0] + V * [0, 1, 1]; bare = np.max([ss(np.linalg.norm((ab - np.array(q[:3])) / np.array(q[3:]), axis=1), 1.25, .85) for q in [(.155, .572, .505, .052, .066, .040), (.170, .995, .300, .040, .055, .036), (.180, 1.03, -.325, .046, .062, .038), (0, .965, .42, .085, .035, .105), (.16, .735, -.785, .024, .030, .022)]], 0) * (.75 + .5 * np.array([noise.noise(Vector(p) * 60) for p in V])); mx(bare * .9, (.062, .046, .036))
    c = c * (1 - hoof) + np.array((.05, .04, .035)) * hoof; c *= np.clip(.66 + V[:, 1:2] / P["body"][1] * .38, .5, 1.05)
    if K == "donkey":                                                          # the cross on its back, dark mane, pale belly, muzzle and eye rings
        back = ss(np.abs(V[:, 0]), .030, .014) * ss(NN[:, 1], .1, .5) * (V[:, 2] < .34); cross = ss(np.abs(V[:, 2] - .27 + .10 * (1.0 - V[:, 1])), .030, .013) * ss(V[:, 1], .72, .86) * (V[:, 1] < 1.08); mane = np.min([seg(V, p[:3], q[:3]) for p, q in zip(TRUNK[K][3], TRUNK[K][3][1:])], 0); mx(np.maximum(back, cross) * .82, (.035, .027, .021)); mx(ss(mane, .075, .045) * ss(np.abs(V[:, 0]), .034, .018), (.030, .023, .018))
        out_ = ss(np.abs(NN[:, 0]), .2, .6) * (NN[:, 0] * V[:, 0] > 0); bars = out_ * ss(np.sin(V[:, 1] * 118 + 1.6 * np.array([noise.noise(Vector(p) * 14) for p in V])), .35, .85) * ss(V[:, 1], .27, .33) * ss(V[:, 1], .62, .50); mx(bars * .42, (.05, .038, .030))
        mx(ss(-NN[:, 0] * np.sign(V[:, 0]), .1, .6) * ss(V[:, 1], .84, .74) * (1 - hd) * .42, dark); mx(ss(NN[:, 2], -.35, -.8) * ss(np.abs(V[:, 0]), .13, .06) * ss(V[:, 1], .50, .60) * ss(V[:, 1], .92, .84) * (V[:, 2] < -.4) * .75, dark); tuft = ss(V[:, 1], .62, .50) * (V[:, 2] < -.60) * (np.abs(V[:, 0]) < .05); mx(tuft * .9, (.026, .020, .016)); mx(ss(np.abs(V[:, 0]), .016, .006) * (V[:, 2] < -.60) * (V[:, 1] > .55) * (NN[:, 2] < 0) * .8, (.035, .027, .021))
        mx(ss(NN[:, 1], -.2, -.75) * ss(V[:, 1], .5, .6) * (1 - hd) * .85, dark); mx(ss(t, .52, .88) * hd * .92, (.040, .032, .027)); mx(ss(ey, 3.1, 1.2) * hd * .80, (.040, .030, .024)); mx(ss(np.maximum((V - EB[1][0]) @ n_(EB[1][1] - EB[1][0]), (V - EB[-1][0]) @ n_(EB[-1][1] - EB[-1][0])), EL * .72, EL * .95) * isear, (.04, .03, .025)); mx(inner * .85, (.030, .022, .018))
    if K == "ox":
        mx(ss(V[:, 1], .95, .6) * ss(NN[:, 1], .1, -.6) * (1 - hd) * .45, (.24, .15, .09)); mx(ss(V[:, 2], .25, .8) * .35 * (1 - hd), (.05, .025, .015)); mx(ss(t, .50, .86) * hd * .85, (.030, .021, .016)); mx(ss(ey, 3.0, 1.2) * hd * .75, (.026, .016, .011)); mx(inner * .85, (.022, .014, .010)); mx(ss(t + b_ * .55, .90, .97) * hd * ss(b_, -.17, -.10), (.022, .017, .016)); tuft = top * ss(np.abs(a_), .22, .1); mx(tuft * .5, (.05, .025, .014)); mx(ss(np.linalg.norm(V - P["tailtip"], axis=1), .11, .06), (.02, .013, .01))
    if K == "camel":
        shag = np.max([ss(V[:, 1], 1.50, 1.68) * (V[:, 2] < .5), top, ss(NN[:, 1], .1, -.6) * (V[:, 2] > .50) * (1 - hd) * ss(V[:, 1], .85, 1.0), .8 * ss(NN[:, 2], .1, -.6) * ss(V[:, 2], .95, 1.05) * (1 - hd) * (V[:, 1] > 1.3), .7 * ss(seg(np.stack([V[:, 1], V[:, 2]], 1), (1.34, .44), (1.06, .40)), .13, .05) * (np.abs(V[:, 0]) > .10), ss(np.linalg.norm(V - P["tailtip"], axis=1), .22, .08)], 0); mx(shag * .75, (.135, .078, .042)); mx(ss(t, .70, 1.0) * hd * .5, (.33, .235, .15)); mx(ss(ey, 2.2, 1.2) * hd * .7, (.10, .062, .038)); mx(inner * .6, (.26, .17, .11)); mx(ss(np.linalg.norm(V - P["tailtip"], axis=1), .10, .05), (.07, .04, .025)); mx(ss(NN[:, 1], -.25, -.8) * ss(V[:, 1], .8, 1.0) * (V[:, 2] < .5) * .6 * (1 - hd), (.40, .30, .19)); mx(ss(V[:, 1], .95, .45) * .35, (.33, .245, .16))
    mx(np.clip(1.25 - ey, 0, 1) * 3 * hd, (.03, .02, .016)); mx(ss(ey, 1.9, 1.25) * hd * .6, (.06, .038, .028)); mx(no * 1.3, (.012, .009, .008)); mx(mo * .75, (.03, .02, .017))
    if K in ("sheep", "lamb", "goat"): mx(ss(t, .98, 1.10) * hd * ss(b_, -.15, -.08) * .8, (.035, .025, .022) if K != "lamb" else (.27, .15, .13))
    if K in ("ox", "goat"): h = HORNS[K]; k = np.max([np.clip(2 - np.linalg.norm(np.abs(V) * np.array([1, 0, 0]) + V * np.array([0, 1, 1]) - np.array(b[:3]), axis=1) / (b[3] * 1.25), 0, 1) for b in [tuple(np.array(p) + (np.array(q) - np.array(p)) * t) for p, q in zip(h, h[1:]) for t in (0, .34, .67, 1)]], 0)[:, None] * (V[:, 1:2] > h[0][1] + (.0 if K == 'goat' else -.01)) * (np.abs(V[:, :1]) > .10 * (K == 'ox')); c = c * (1 - k) + np.array((.20, .16, .11) if K == "ox" else (.07, .06, .05)) * k
    if K == "camel":                                                           # a woven cloth over the back, with stripes and a frayed edge, and a darker crown and hump
        j = np.array([noise.noise(Vector(v) * 9) for v in V]) * .016; cloth = ss(V[:, 2] + j, -.50, -.485) * ss(-V[:, 2] + j, -.33, -.315) * ss(V[:, 1] + j, 1.13, 1.145) * ss(-V[:, 1] + j * 2, -1.735, -1.715); k = cloth[:, None]
        nr = np.empty(len(V) * 3, np.float32); me.vertex_normals.foreach_get("vector", nr); nr = nr.reshape(-1, 3); W = np.array([v.co for v in me.vertices]) + nr * k * .024; me.vertices.foreach_set("co", W.astype(np.float32).ravel())
    # alpha is how long the coat is there
    horn = np.min([seg(np.abs(V) * [1, 0, 0] + V * [0, 1, 1], p[:3], q[:3]) - max(p[3], q[3]) for p, q in zip(HORNS[K], HORNS[K][1:])], 0) if K in HORNS else np.ones(len(V))
    fur = (1 - hd * (1 - top) * ss(t, -.05, .15)) * (1 - .85 * isear) * (1 - ss(V[:, 1], P["f3L"][1] * 1.7, P["f3L"][1] * 1.1) * .9) * ss(horn, .004, .02)
    if K == "donkey": fur = np.maximum(fur * .28, np.maximum(tuft, np.maximum(ss(mane, .06, .03) * ss(np.abs(V[:, 0]), .034, .018), .10 * (1 - hoof[:, 0]) * (1 - hd))))
    if K == "ox": fur = np.max([fur * .22, tuft, ss(np.linalg.norm(V - P["tailtip"], axis=1), .13, .06)], 0)
    if K == "camel": fur = np.maximum(fur * .11, np.maximum(shag * (1 - hd * (1 - top)), .06 * (1 - .5 * hd * ss(t, .1, .5)) * (1 - np.clip(nail + ss(V[:, 1], .135, .075) + ss(ey, 1.5, 1.0) + no * 2, 0, 1)))) * (1 - cloth) * (1 - isear * .9) * (1 - np.clip(bare * 1.6, 0, 1))
    if K in ("ox", "donkey", "goat"): fur = np.maximum(fur, .06 * (1 - hoof[:, 0]) * ss(horn, .004, .02) * ss(ey, 1.0, 1.5) * (1 - np.clip(no * 2, 0, 1)) * (1 - ss(t, 1.02, 1.10) * hd))        # short hair everywhere but hoof, horn, eye and nose
    if K == "sheep": c *= (1 - .55 * ss(NN[:, 1], .15, -.75) * ss(V[:, 1], .24, .34) * (1 - hd))[:, None]                                       # little light reaches the belly and the inside of the legs
    fur = np.where(fur < .03, 0, fur)
    if K == "camel": fur = np.where(cloth > .5, .01, fur); mx((cloth > .5) * 1.0, (.16, .035, .02))
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([c, fur[:, None]], 1).astype(np.float32).ravel())
    mt = bpy.data.materials.new(K); mt.use_nodes = True; bs = mt.node_tree.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = .95; at = mt.node_tree.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Color"; mt.node_tree.links.new(at.outputs[0], bs.inputs["Base Color"]); mt.node_tree.links.new(at.outputs[1], bs.inputs["Alpha"]); me.materials.append(mt)
    ob.vertex_groups.clear(); ob.vertex_groups.new(name="on_body"); ob.vertex_groups.new(name="on_head"); ob.vertex_groups.new(name="eye"); bm = bmesh.new(); bm.from_mesh(me); cl = bm.verts.layers.float_color["Color"]; dl = bm.verts.layers.deform.verify()
    for q, o, a1, r in EYES:
        for v in bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r * 1.02, matrix=Mx.Translation(T3(q - o * r * (.10 if LID else .36))))["verts"]: v[cl] = (.006, .004, .003, 0); v[dl][2] = 1.0
        if LID:                                             # eyelids: a hood of skin over the ball with an almond opening, heavier above
            cc = q - o * r * .10; a2 = np.cross(o, a1); a2 = a2 if a2 @ u > 0 else -a2; m, k = 40, 9; G = []; sk = np.array((.050, .039, .032) if K == "donkey" else (.075, .047, .030) if K == "camel" else (.034, .022, .016))
            for i in range(k):
                w = i / (k - 1); row = []
                for a_ in np.linspace(0, 2 * math.pi, m, endpoint=False):
                    ca_, sa_ = math.cos(a_), math.sin(a_); x0, y0 = .84 * ca_, ((.58 if sa_ > 0 else .50) if K == 'camel' else .44 if sa_ > 0 else .36) * sa_ - .05 * ca_; x1, y1 = 1.06 * ca_, 1.06 * sa_; W = w ** 1.1; x, y = x0 + (x1 - x0) * W, y0 + (y1 - y0) * W; Rr = 1.045 + .10 * math.sin(math.pi * min(1, w * 1.25)) * (1 if sa_ > 0 else .55); z = math.sqrt(max(0, Rr * Rr - x * x - y * y)); v = bm.verts.new(T3(cc + (a1 * x + a2 * y + o * z) * r)); e_ = max(0, 1 - w * 4.5); fold = .45 * math.exp(-((w - .62) / .10) ** 2) * (sa_ > 0); col_ = sk * (1 - fold) * (1 - e_) + np.array((.016, .012, .010)) * e_; v[cl] = (*col_, 0); v[dl][2] = 1.0; row.append(v)
                G.append(row)
            for A_, B_ in zip(G, G[1:]):
                for i in range(m):
                    F_ = bm.faces.new((A_[i], A_[(i + 1) % m], B_[(i + 1) % m], B_[i])); F_.normal_update(); F_.smooth = True
                    if F_.normal.dot(T3(o)) < 0: F_.normal_flip()
        if K == "camel":                                                        # long lashes, two rows' worth in one
            for k_ in range(22):
                a_ = math.pi * (.08 + .84 * k_ / 21); x, y = .86 * math.cos(a_), .60 * math.sin(a_); z = math.sqrt(max(0, 1.10 - x * x - y * y)); b0 = cc + (a1 * x + a2 * y + o * z) * r; d_ = a1 * x * .55 + a2 * (.18 - .25 * (k_ % 2)) + o * .8; L_ = r * (.62 + .22 * math.sin(k_ * 2.4)); q_ = [bm.verts.new(T3(p_)) for p_ in (b0 - a1 * r * .035, b0 + a1 * r * .035, b0 + d_ * L_ - a2 * r * .05)]
                for v in q_: v[cl] = (.016, .011, .008, 0); v[dl][2] = 1.0
                bm.faces.new(q_); bm.faces.new([bm.verts.new(v.co) for v in q_[::-1]]); bm.verts.ensure_lookup_table()
                for v in bm.verts[-3:]: v[cl] = (.016, .011, .008, 0); v[dl][2] = 1.0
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
        lead = len(bm.verts); rope([P3(.5 * (2 * p1 + (p2 - p0) * w + (2 * p0 - 5 * p1 + 4 * p2 - p3) * w * w + (3 * p1 - p0 - 3 * p2 + p3) * w ** 3)) for p0, p1, p2, p3 in zip(way, way[1:], way[2:], way[3:]) for w in np.linspace(0, 1, 6, endpoint=False)], .007, cord, False)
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
        for i in range(start, len(bm.verts)):
            if not lead + 6 * 8 <= i < halter: bm.verts[i][dl][1 if i < halter else 0] = 1.0             # the lead rope is tied to the halter, then goes with the neck and the shoulder it lies on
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
if K == "donkey" and not src:                                                 # a folded blanket of undyed wool for a rider to sit on: laid over the back, hanging straight from the widest part of the ribs, with a fringe. Drawn only when he is dressed.
    from mathutils.bvhtree import BVHTree
    bv = BVHTree.FromPolygons([v.co[:] for v in ob.data.vertices], [p.vertices[:] for p in ob.data.polygons]); nz, ns, LEN = 21, 33, .47; Z0, Z1 = -.285, .175; bm = bmesh.new(); uvc = bm.verts.layers.float_color.new("Color"); G = []
    prof = []
    for i in range(nz):
        z = Z0 + (Z1 - Z0) * i / (nz - 1); row = []
        for sx in (1, -1):
            pts, wide = [], 0
            for a_ in np.linspace(0, 1.95, 60):                                   # from the spine down the side; once past the widest place it hangs
                o = Vector((sx * math.sin(a_), 0, math.cos(a_))); h = bv.ray_cast(Vector((0, -z, .84)) + o * .6, -o)[0]; x, y = abs(h.x), h.z; wide = max(wide, x); pts.append((wide, y))
            row.append(np.array(pts))
        prof.append(row)
    prof = np.array(prof); prof[:, :, :, 0] = prof.max(0, keepdims=True)[:, :, :, 0] * .35 + prof[:, :, :, 0] * .65
    for _ in range(3): prof[1:-1] = .5 * prof[1:-1] + .25 * (prof[2:] + prof[:-2])                                                                                          # wool is stiff: it bridges the hollows
    for i in range(nz):
        z = Z0 + (Z1 - Z0) * i / (nz - 1); row = []
        for j in range(ns):
            q = (j / (ns - 1) * 2 - 1); sx = 1 if q >= 0 else -1; s_ = abs(q) * LEN * (1 + .02 * math.sin(z * 17 + sx)); P_ = prof[i][0 if sx > 0 else 1]; P_ = np.maximum.accumulate(P_[:, 0]), np.minimum.accumulate(P_[:, 1]); d_ = np.concatenate([[0], np.cumsum(np.hypot(np.diff(P_[0]), np.diff(P_[1])))]); x, y = np.interp(s_, d_, P_[0]), np.interp(s_, d_, P_[1]) - max(0, s_ - d_[-1]); k = max(0, abs(q) - .45) / .55
            fold = math.sin(z * 31 + sx * 1.3 + 1.2 * math.sin(z * 11)) * .011 * k + .006 * noise.noise(Vector((z * 9, q * 4, sx))) ; x += .017 * min(1, abs(q) * 4) + fold + .010 * k; y += .019 * (1 - min(1, abs(q) * 1.6)) + .003 * noise.noise(Vector((z * 12, q * 9, 5)))
            v = bm.verts.new((sx * x, -(z + .006 * math.sin(q * 9 + i * .02) * k), y)); v[uvc] = (1, s_ / LEN, 0, 1); row.append(v)
        G.append(row)
    for a_, b_ in zip(G, G[1:]):
        for j in range(ns - 1): bm.faces.new((a_[j], b_[j], b_[j + 1], a_[j + 1]))
    bm.normal_update()
    if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    rim = [G[i][0] for i in range(nz)] + [G[-1][j] for j in range(1, ns)] + [G[i][-1] for i in range(nz - 2, -1, -1)] + [G[0][j] for j in range(ns - 2, 0, -1)]; bm.normal_update(); inn = []                                                          # the turned edge, two folds thick
    for v in rim: w_ = bm.verts.new(v.co - v.normal * .015); w_[uvc] = (.55, v[uvc][1], 0, 1); inn.append(w_)
    for a_ in range(len(rim)):
        b_ = (a_ + 1) % len(rim); f_ = bm.faces.new((rim[a_], rim[b_], inn[b_], inn[a_])); f_.normal_update(); c_ = f_.calc_center_median()
        if f_.normal.dot(c_ - Vector((0, -(Z0 + Z1) / 2, .92))) < 0: f_.normal_flip()
    for sx in (0, -1):                                                          # the fringe: twisted ends of the warp
        for i in range((nz - 1) * 2 + 1):
            a_, b_ = G[min(nz - 1, i // 2)][sx].co, G[min(nz - 1, (i + 1) // 2)][sx].co; c_ = (a_ + b_) / 2 - Vector((0, 0, .002)); out_ = Vector((1 if c_.x > 0 else -1, 0, 0)); wob = noise.noise(Vector((i * 1.7, sx, 2))) * .008; L_ = .050 + .010 * noise.noise(Vector((i * 3.1, sx, 7))); R_ = []
            for t_, r_ in ((0, .0045), (.35, .0036), (1, .0056)): m_ = c_ - Vector((0, 0, L_ * t_)) + Vector((-.004 * out_.x, wob * t_, 0)); R_.append([bm.verts.new(m_ + (out_ * math.cos(w_) + Vector((0, 1, 0)) * math.sin(w_)) * r_) for w_ in (0, 2.094, 4.189)]); [v.__setitem__(uvc, (.8 if t_ < 1 else 1, 1.1, 1, 1)) for v in R_[-1]]
            for x_, y_ in zip(R_, R_[1:]): [bm.faces.new((x_[q], x_[(q + 1) % 3], y_[(q + 1) % 3], y_[q])) for q in range(3)]
    fr = [f for f in bm.faces if all(v[uvc][2] > .5 for v in f.verts)]
    bmesh.ops.recalc_face_normals(bm, faces=fr); bmesh.ops.triangulate(bm, faces=bm.faces); cm = bpy.data.meshes.new("donkey_cloth"); bm.to_mesh(cm); bm.free(); o = bpy.data.objects.new("donkey_cloth", cm); col.objects.link(o); cm.materials.append(mt)
    for p in cm.polygons: p.use_smooth = True
    W = weights(cm); keep_ = [bones.index(k) for k in ("body", "hips", "chest")]; W = W[:, keep_] + 1e-6; W /= W.sum(1, keepdims=True)
    for k_, w_ in zip(("body", "hips", "chest"), W.T):
        g_ = o.vertex_groups.new(name=k_)
        for v, x in enumerate(w_): g_.add([v], float(x), "REPLACE")
    o.parent = arm; m = o.modifiers.new("a", "ARMATURE"); m.object = arm; out.append(o); print("CLOTH", len(cm.polygons))
bpy.data.objects.remove(ob); bpy.ops.object.select_all(action="DESELECT")
for o in out: o.select_set(True)
dst = f"{R}/public/world/things/{K}.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=86, export_animations=False, export_vertex_color="MATERIAL", export_all_influences=False)
subprocess.run(["node", f"{R}/tools/world/things/pack.mjs", dst], check=True); print("RIG", K, os.path.getsize(dst) // 1024, "kB")
