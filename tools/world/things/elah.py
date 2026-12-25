"""What the valley of Elah needs (1 Samuel 17): the keeper's notched stick and knife, the king's helmet and coat of scales, the giant's spear, javelin and the shield another man carries for him, David's bag and sling, the ring of wagons with their loads, the spear rack, the king's tent, and what tells a Philistine from an Israelite far off.
blender -b --factory-startup -P tools/world/things/elah.py [-- name ...]  ->  public/world/things/elah.glb
Hand things are baked to pictures (close.py's way, on the processor); the rest carries painted vertices. three's axes: x right, y up, z towards the viewer."""
import os
H = os.path.dirname(os.path.abspath(__file__)); src = open(f"{H}/war.py").read(); __file__ = f"{H}/war.py"; exec(src[:src.index("want = sys.argv")])
BRONZE, WOODC, IRON, LEATHER = (.42, .255, .095), (.20, .130, .075), (.17, .165, .16), (.16, .090, .048)
def tone(c, k=.5, f=9., seed=0): return lambda x, y, z: [v * (1 - k / 2 + k * (nz(x * f, y * f, z * f + seed) * .5 + .5)) for v in c]
def grainy(c, along=1, k=.55):                                             # wood: streaks along one axis
    def g(x, y, z): p = [x * 26, y * 26, z * 26]; p[along] *= .09; return [v * (1 - k / 2 + k * (nz(*p) * .5 + .5)) for v in c]
    return g
def metal(rough, name="metal"): m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = .85; v = t.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"; t.links.new(v.outputs[0], b.inputs["Base Color"]); return m
bronze, iron = metal(.38, "bronze"), metal(.5, "iron")
def move(o, p=(0, 0, 0), r=(0, 0, 0), s=1.):                                # turned about three's axes x, y, z, then set down at p
    from mathutils import Euler, Matrix
    M = Matrix.Translation(B(*p)) @ Matrix.Rotation(r[1], 4, "Z") @ Matrix.Rotation(r[0], 4, "X") @ Matrix.Rotation(-r[2], 4, "Y") @ Matrix.Scale(s, 4); o.data.transform(M); return o
def box(w, h, d, n=1, soft=.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); o = ob("b", bm)
    for v in o.data.vertices: v.co.x *= w; v.co.y *= d; v.co.z *= h
    if soft: ap(o, "BEVEL", width=soft, segments=n)
    [setattr(p, "use_smooth", False) for p in o.data.polygons]; return o
def ball(a, b, c, seg=14, ring=9): return lathe([(math.sin(t) * 1., -math.cos(t)) for t in np.linspace(0.001, math.pi - .001, ring)], seg), (a, b, c)
def lump(w, h, d, seed, seg=16, ring=11):                                  # a full sack, slumped where it rests
    o, _ = ball(1, 1, 1, seg, ring)
    for v in o.data.vertices:
        x, y, z = v.co.x, v.co.z, -v.co.y; k = 1 + .16 * nz(x * 1.7 + seed, y * 1.7, z * 1.7) + .05 * nz(x * 5, y * 5 + seed, z * 5); q = lambda t: math.copysign(abs(t) ** .72, t); y_ = max(q(y), -.86) * k; v.co = B(q(x) * w / 2 * k * (1 + .10 * max(0, -y)), (y_ + .86) * h / 1.86, q(z) * d / 2 * k * (1 + .10 * max(0, -y)))
    return o
def sack(w, h, d, seed, c=(.36, .275, .17), seg=16, ring=11):
    o = paint(lump(w, h, d, seed, seg, ring), lambda x, y, z: [v * (.62 + .5 * min(1, y / h * 1.6) + .22 * nz(x * 11, y * 11 + seed, z * 11)) for v in c]); return o

# --- the stick: thumb-thick, peeled on one side, a notch for every time he came out. The hand holds it at the bottom; the newest notch goes in at NEWEST
N, STEP, FIRST = 39, .0056, .062; NEWEST = FIRST + N * STEP
def stick(name, y0=0., y1=.335, jag=0):
    ys = np.arange(0, .335001, .0007); ys = ys[(ys >= y0) & (ys <= y1)]; seg = 40
    def ring(y):
        r = .0135 + .0011 * math.sin(y * 31) + .0008 * math.sin(y * 71 + 1); cx = .0045 * math.sin(y * 9 + .4); out = []
        for a in np.linspace(0, 2 * math.pi, seg, endpoint=False):
            q = r * (1 + .05 * nz(math.cos(a) * 1.3, math.sin(a) * 1.3, y * 26)); f = math.sin(a); face = sm(.55, .9, f); q -= face * (.0022 + .0004 * nz(math.cos(a) * 5, 1, y * 150)); i = round((y - FIRST) / STEP)
            if 0 <= i < N: d = abs(y - FIRST - i * STEP - .0005 * math.sin(i * 7.)); q -= sm(.25, .8, f) * max(0, 1 - d / .00165) * (.0042 + .0009 * math.sin(i * 3.1))
            tilt = 0
            if jag and abs(y - jag) < .02: tilt = (.0075 * nz(math.cos(a) * 2.2, math.sin(a) * 2.2, 3) + .004 * math.sin(a * 5)) * (1 - abs(y - jag) / .02)
            out.append((cx + math.cos(a) * q, y + tilt, math.sin(a) * q))
        return out
    bm = bmesh.new(); rs = [[bm.verts.new(B(*p)) for p in ring(y)] for y in ys]
    for a, b in zip(rs, rs[1:]):
        for i in range(seg): bm.faces.new((a[i], b[i], b[(i + 1) % seg], a[(i + 1) % seg]))
    for r in (rs[0], rs[-1]): c = bm.verts.new(sum((v.co for v in r), Vector()) / seg); [bm.faces.new((r[i], r[(i + 1) % seg], c)) for i in range(seg)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = ob(name, bm); s = Nodes(name + "wood"); X = s.xyz(); g, f = s.noise(1, 6, .6, s.stretch((70, 70, 6)), .8), s.noise(300, 5, .7)
    bark = s.mix(s.step(.35, .66, g), (.135, .080, .046), (.060, .036, .022)); bark = s.mix(s.math("MULTIPLY", s.step(.55, .70, f), .5), bark, (.25, .17, .11)); wood_ = s.mix(s.step(.35, .7, g), (.50, .345, .195), (.33, .205, .105)); wood_ = s.mix(s.math("MULTIPLY", s.step(.55, .7, f), .35), wood_, (.20, .12, .065))
    c = s.mix(s.step(-.0085, -.0105, X[1]), bark, wood_); lo_, hi_ = FIRST - .003, FIRST + (N - 1) * STEP + .003; w = s.math("SINE", s.math("MULTIPLY", s.math("SUBTRACT", X[2], FIRST), 2 * math.pi / STEP), 0.); w = s.math("ADD", w, 0.); cs = s.math("COSINE", s.math("MULTIPLY", s.math("SUBTRACT", X[2], FIRST), 2 * math.pi / STEP)); inz = s.math("MULTIPLY", s.step(lo_, lo_ + .001, X[2]), s.step(hi_, hi_ - .001, X[2])); c = s.mix(s.math("MULTIPLY", s.math("MULTIPLY", s.step(.62, .95, cs), inz), .82), c, (.050, .028, .016))
    if jag: c = s.mix(s.step(.006, .002, s.math("ABSOLUTE", s.math("SUBTRACT", X[2], jag))), c, (.62, .45, .27))
    s.done(c, s.math("ADD", g, s.math("MULTIPLY", f, .5)), .0010); o.data.materials.append(s.m); return bake(o, [s], 1024 if not jag else 512, [(.82, 0)])
def notch():                                                              # the one you cut tonight: pale, fresh wood
    o = tube([(-.0095, 0, 0), (0, 0, .0016), (.0095, 0, 0)], lambda t: .0024 * math.sin(math.pi * (.12 + .76 * t)), 8, lambda t, a: 1); return named(paint(move(o, (.0035, NEWEST, .0098)), lambda x, y, z: (.72, .54, .33), wood), "notch")
def knife():                                                              # iron blade, bone handle; the point is up, the edge to -x, held at the origin
    bl = []; bm = bmesh.new(); rows = []
    for t in np.linspace(0, 1, 26): y = .052 + .118 * t; w = .0095 * (1 - .15 * t) * (1 - max(0, (t - .72) / .28) ** 2.2) + .0002; c = .004 * t * t; rows.append([bm.verts.new(B(-w * 1.15 + c, y, 0)), bm.verts.new(B(w * .55 + c, y, .0014)), bm.verts.new(B(w * .85 + c, y, 0)), bm.verts.new(B(w * .55 + c, y, -.0014))])
    for a, b in zip(rows, rows[1:]): [bm.faces.new((a[i], b[i], b[(i + 1) % 4], a[(i + 1) % 4])) for i in range(4)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); blade = ob("blade", bm); hd = tube([(0, -.060, 0), (0, -.055, 0), (.001, -.02, 0), (0, .02, 0), (0, .050, 0), (0, .056, 0)], lambda t: [.006, .0115, .0100, .0092, .0098, .006][min(5, round(t * 5))], 20, lambda t, a: 1 - .25 * abs(math.sin(a)))
    s = Nodes("blade"); f, g = s.noise(130, 5, .7), s.noise(1, 5, .6, s.stretch((500, 30, 22))); c = s.mix(s.step(.4, .7, f), (.30, .285, .27), (.17, .150, .135)); c = s.mix(s.math("MULTIPLY", s.step(.55, .7, g), .5), c, (.45, .43, .40)); s.done(c, s.math("ADD", g, f), .0004); b = Nodes("bone"); f, g = b.noise(90, 5, .7), b.noise(1, 5, .6, b.stretch((160, 160, 12))); c = b.mix(b.step(.4, .7, g), (.52, .42, .28), (.36, .255, .15)); c = b.mix(b.math("MULTIPLY", b.step(.56, .72, f), .6), c, (.15, .09, .05)); b.done(c, b.math("ADD", g, b.math("MULTIPLY", f, .6)), .0007)
    for o, i in ((blade, 0), (hd, 1)): o.data.materials.append(s.m); o.data.materials.append(b.m); o.data.polygons.foreach_set("material_index", [i] * len(o.data.polygons))
    return bake(join("knife", blade, hd), [s, b], 512, [(.42, .8), (.72, 0)])
def helmet():                                                             # the king's: a beaten bronze dome with a rolled brim and a ridge; the mouth of it at y 0
    out = [(.128, .0), (.131, .004), (.128, .010), (.1235, .014), (.1215, .040), (.1165, .075), (.103, .112), (.078, .143), (.046, .163), (.018, .172), (.010, .182), (.004, .186), (0, .186)]; inn = [(.0, .166), (.044, .157), (.075, .137), (.100, .107), (.1135, .072), (.118, .038), (.1215, .006), (.128, .0)]
    o = lathe(path(out, 5) + path(inn, 5), 84)
    for v in o.data.vertices:
        a = math.atan2(v.co.y, v.co.x); r = math.hypot(v.co.x, v.co.y); k = 1 + .010 * nz(v.co.x * 34, v.co.y * 34, v.co.z * 34) + .010 * nz(v.co.x * 12, v.co.y * 12, v.co.z * 12); v.co.x *= k * .90; v.co.y *= k * 1.05
    riv = [move(ball(1, 1, 1, 8, 6)[0], (math.cos(a) * .1265 * .9, .026, math.sin(a) * .1265 * 1.05), s=.0042) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)]
    s = Nodes("helm"); X = s.xyz(); big, mid, fine = s.noise(14, 5), s.noise(60, 5, .6), s.noise(420, 4, .7); dent = s.noise(75, 1, .3); c = s.mix(s.step(.35, .68, big), (.60, .375, .150), (.40, .225, .080)); c = s.mix(s.math("MULTIPLY", s.step(.52, .72, mid), .55), c, (.23, .125, .050)); c = s.mix(s.math("MULTIPLY", s.step(.60, .72, fine), .5), c, (.72, .50, .24)); c = s.mix(s.math("MULTIPLY", s.step(.60, .75, s.noise(9, 5, .6, warp=.5)), .22), c, (.15, .22, .16))
    rr = s.math("SQRT", s.math("ADD", s.math("MULTIPLY", s.math("DIVIDE", X[0], .9), s.math("DIVIDE", X[0], .9)), s.math("MULTIPLY", s.math("DIVIDE", X[1], 1.05), s.math("DIVIDE", X[1], 1.05)))); s.done(c, s.math("ADD", s.math("MULTIPLY", dent, 1.2), s.math("MULTIPLY", fine, .15)), .0016); h = join("helmet", o, *riv); h.data.materials.append(s.m); return bake(h, [s], 1024, [(.34, .9)])
def scales(o, c=BRONZE): return o
def coat(name="coat", rows=17, around=26, seg=1):                           # the king's coat of scales on its stand: every scale its own leaf, on leather
    def body(y):                                                          # half widths across and deep, by height, shoulders at 1.42
        t = (y - .62) / .80; return (L1(.34, .235, min(1, t * 1.5)) + .02 * math.sin(t * 6) + (.02 if t > .8 else 0), L1(.25, .165, min(1, t * 1.4)))
    bm = bmesh.new()
    for j in range(rows):
        y = .66 + j * (.76 / rows); w, d = body(y + .02)
        for i in range(around):
            a = (i + .5 * (j % 2)) / around * 2 * math.pi; ca, sa = math.cos(a), math.sin(a); q = (abs(ca) ** 2.6 + abs(sa) ** 2.6) ** (-1 / 2.6); p = np.array([ca * q * w, y, sa * q * d]); n = np.array([ca / w, .0, sa / d]); n /= np.linalg.norm(n); t = np.array([-n[2], 0, n[0]]); hw = .5 * 2 * math.pi * (w + d) / 2 / around * 1.10; hh = .050
            rng_ = .003 * nz(i * 3.1, j * 2.3, 1); pts = [(-hw, hh * .55, 0), (hw, hh * .55, 0), (hw, -hh * .15, .008), (hw * .62, -hh * .48, .012), (0, -hh * .62, .013), (-hw * .62, -hh * .48, .012), (-hw, -hh * .15, .008)]; vs = [bm.verts.new(B(*(p + t * u + np.array([0, v, 0]) + n * (o_ + .004 + rng_)))) for u, v, o_ in pts]; mid = bm.verts.new(B(*(p + n * (.0135 + rng_)))); [bm.faces.new((vs[k], vs[(k + 1) % 7], mid)) for k in range(7)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); s = ob("sc", bm); s.data.flip_normals() if False else None
    sh = paint(s, lambda x, y, z: [v * (.55 + .55 * (nz(x * 21, y * 21, z * 21) * .5 + .5) + .35 * max(0, nz(x * 5, y * 5, z * 5))) for v in (.50, .30, .115)], bronze)
    U, V = 40, 16; under = paint(sheet(U, V, lambda u, v: (lambda a, y: (lambda w, d, q: (math.cos(a) * q * w, y, math.sin(a) * q * d))(*[k * .985 for k in body(y)], (abs(math.cos(a)) ** 2.6 + abs(math.sin(a)) ** 2.6) ** (-1 / 2.6)))(-u * 2 * math.pi, L1(.60, 1.40, v)), lambda u, v: (u, v)), tone(LEATHER))
    top = paint(sheet(26, 10, lambda u, v: (lambda x, z: (x, 1.40 + .055 * (1 - (abs(x) / .27) ** 2.2) - .12 * abs(z / .17) ** 2.6, z))(L1(-.265, .265, u), L1(-.165, .165, v)), lambda u, v: (u, v)), tone((.30, .185, .08), .7, 40))
    return join(name, sh, under, top)
def stand():                                                              # what the armour hangs on: a post and a cross-piece on three feet
    P = [tube([(0, 0.02, 0), (.004, .8, 0), (0, 1.60, 0)], .026, 10), tube([(-.25, 1.40, 0), (0, 1.415, 0), (.25, 1.40, 0)], .021, 10)] + [tube([(0, .16, 0), (math.cos(a) * .30, .012, math.sin(a) * .30)], .021, 8) for a in (0.5, 2.6, 4.7)]
    return named(join("stand", *[paint(p, grainy(WOODC, 1), wood) for p in P]), "stand")

# --- the giant's: a shaft like a weaver's beam (17:7), a javelin for between his shoulders (17:6), and the tall shield another man bears before him
def gspear():
    s = paint(tube(path([(0, 0, 0), (.010, .9, .006), (-.006, 1.9, 0), (.004, 2.8, .003), (0, 3.42, 0)], 7), lambda t: .036 - .004 * t + .0015 * math.sin(t * 40), 14), grainy((.235, .140, .072), 1), wood)
    bind = [paint(tube([(math.cos(a) * (.0385 + .0008 * math.sin(a * 3)), y + .0062 * a / 6.283, math.sin(a) * .0385) for a in np.linspace(0, 6.283 * 11, 150)], .0046, 5), tone(LEATHER, .5, 40), wood) for y in (1.52, 3.28)]
    h = tube([(0, 3.34, 0), (0, 3.40, 0), (0, 3.52, 0), (0, 3.60, 0), (0, 3.72, 0), (0, 3.92, 0), (0, 4.12, 0)], lambda t: [.044, .043, .032, .074, .080, .055, .002][min(6, round(t * 6))], 12, lambda t, a: 1 if t < .4 else (.17 + .83 * abs(math.cos(a)) ** 1.5)); butt = tube([(0, .06, 0), (0, 0, 0), (0, -.10, 0)], lambda t: [.040, .040, .010][min(2, round(t * 2))], 12)
    return join("gspear", s, *bind, *[paint(o, tone((.24, .225, .21), .6, 24), iron) for o in (h, butt)])
def javelin():
    s = paint(tube([(0, -.75, 0), (0, 0, 0), (0, .72, 0)], .019, 10), tone(BRONZE, .4, 20), bronze); h = paint(tube([(0, .70, 0), (0, .80, 0), (0, .88, 0), (0, 1.12, 0)], lambda t: [.022, .020, .050, .002][min(3, round(t * 3))], 10, lambda t, a: 1 if t < .4 else (.2 + .8 * abs(math.cos(a)))), tone((.48, .30, .12), .4, 20), bronze); st = [paint(tube([(-.05, y, .03), (0, y + .004, .03), (.05, y, .03)], .009, 6), tone(LEATHER), wood) for y in (-.3, .3)]; return join("javelin", s, h, *st)
def bigshield(name="bigshield", nu=20, nv=34, rim=True):                    # as tall as a common man: hide on a wooden frame, bronze at the edge and the boss
    f = lambda u, v: (lambda a, r: (lambda x, y: (x, y, .10 * (1 - (x / .43) ** 2)))(math.cos(a) * r * .43, .80 + math.sin(a) * r * .80 * (1 - .06 * math.cos(a) ** 2)))(u * 2 * math.pi, v)
    def col(x, y, z): r = math.hypot(x / .43, (y - .8) / .8); k = .7 + .5 * (nz(x * 9, y * 9, 2) * .5 + .5); c = (.30, .062, .045) if .34 < r < .60 else (.36, .27, .17); return [q * k for q in c]
    o = paint(sheet(nu * 2, max(4, nv // 4), f, lambda u, v: (u * 2, v)), col, wood); back = paint(sheet(nu * 2, 2, lambda u, v: tuple(np.array(f(1 - u, v)) - [0, 0, .014]), lambda u, v: (u, v)), tone(LEATHER), wood); e = paint(tube([f(t, 1.) for t in np.linspace(0, 1, nu * 2 + 1)], .017, 6), tone(BRONZE, .4, 14), bronze); b = paint(move(lathe([(.15, 0), (.145, .012), (.10, .045), (.05, .075), (0, .082)], 20), (0, .80, .10), (math.pi / 2, 0, 0)), tone((.50, .31, .12), .4, 14), bronze); return join(name, o, back, e, b)
def crest():                                                              # the ring of feathers a Philistine wears round his head (as Egypt drew them): the band sits on the brow, middle of the head at the origin
    F_ = []
    for i in range(26):
        a = i / 26 * 2 * math.pi; ca, sa = math.cos(a), math.sin(a); r0, r1 = .094, .118; h = .150 + .008 * math.sin(i * 5.); t = np.array([-sa, 0, ca]); p0, p1 = np.array([ca * r0 * .88, .02, sa * r0 * 1.08]), np.array([ca * r1 * .92, h, sa * r1 * 1.10]); bm = bmesh.new(); vs = [bm.verts.new(B(*(p + t * w))) for p, w in ((p0, -.009), (p0, .009), (L1(p0, p1, .7), .0150), (p1, .006), (p1, -.006), (L1(p0, p1, .7), -.0150))]; bm.faces.new(vs); bm.faces.new([bm.verts.new(v.co) for v in reversed(vs)]); F_.append(ob("f", bm))
    q = paint(join("fe", *F_), lambda x, y, z: [v * (.75 + .4 * (nz(x * 40, y * 9, z * 40) * .5 + .5)) for v in ((.46, .36, .23) if y < .10 else (.33, .065, .045))], wood)
    cup = paint(lathe([(.112, -.012), (.115, .006), (.112, .036), (.094, .075), (.05, .105), (0, .112)], 22), lambda x, y, z: [v * .9 for v in ((.44, .28, .10) if y < .036 else (.13, .075, .042))], wood)
    for v in cup.data.vertices: v.co.x *= .90; v.co.y *= 1.10
    return join("crest", cup, q)
def pshield():                                                            # the round shield of the rank and file, a hand's breadth of bronze in the middle; faces +z
    o = move(lathe([(0, .085), (.05, .082), (.075, .055), (.20, .040), (.325, .004), (.335, -.006), (.325, -.008), (.2, .026), (0, .04)], 30), (0, 0, 0), (math.pi / 2, 0, 0)); return named(paint(o, lambda x, y, z: (lambda r, k: [v * k for v in ((.48, .30, .115) if r < .085 or r > .312 else (.34, .072, .050) if .19 < r < .25 else (.30, .215, .125))])(math.hypot(x, y), .75 + .5 * (nz(x * 14, y * 14, z * 14) * .5 + .5)), wood), "pshield")
def shorn(name, f, ratio): o = f(); ap(o, "TRIANGULATE"); ap(o, "DECIMATE", ratio=ratio); return named(o, name)

# --- David's: the bag he had even in his scrip (17:40), and the sling
def bag():                                                                # hangs by its strap from the origin; the flap faces +z
    U, V = 26, 16
    def f(u, v): a = u * 2 * math.pi; ca, sa = math.cos(a), math.sin(a); h = L1(-.20, .0, v); k = (1 - (2 * min(v, .55) / 1.1 - 1) ** 4 * .75) if v < .55 else L1(1, .72, (v - .55) / .45); return (ca * .092 * (abs(ca) ** -.25 if abs(ca) > .02 else 1) * (.55 + .45 * k) * (1 + .05 * nz(a, v * 4, 1)), h + .008 * nz(a * 2, v * 3, 4), sa * .046 * k * (1 + .10 * nz(a * 2, v * 5, 2)))
    o = paint(sheet(U, V, f, lambda u, v: (u, v)), lambda x, y, z: [q * (.62 + .55 * (nz(x * 22, y * 22, z * 22) * .5 + .5) + .8 * max(0, y + .21) * .4) for q in (.255, .140, .070)], wood); fl = paint(sheet(16, 10, lambda u, v: (lambda x, t: (x * (1 - .28 * t * t), .004 - .118 * t + .010 * math.sin(t * 9), (.052 if t > .1 else .035) + .006 * math.sin(u * 7) + .004))(L1(-.088, .088, u), v), lambda u, v: (u, v)), tone((.225, .118, .058), .6, 25), wood); ap(fl, "SOLIDIFY", thickness=.004); cap = paint(sheet(12, 4, lambda u, v: (L1(-.086, .086, u), .004 + .004 * math.sin(v * math.pi), L1(-.034, .042, v)), lambda u, v: (u, v)), tone((.225, .118, .058)), wood); th = paint(tube([(-.012, -.118, .062), (0, -.10, .068), (.012, -.12, .062)], .0030, 6), tone((.42, .31, .19)), wood); return join("bag", o, fl, cap, th)
def sling():                                                              # folded in two, hanging from a belt or a fist at the origin
    c = [tube(path([(s * .004, 0, 0), (s * .012, -.16, .006), (s * .016, -.36, .004), (s * .022, -.52, 0)], 6), .0032, 6) for s in (1, -1)]; p = lump(.052, .060, .020, 3, 14, 9); move(p, (0, -.585, 0)); return join("sling", *[paint(o, tone((.13, .078, .045), .5, 40), wood) for o in (*c, p)])

# --- the camp
def wheel(x, z, r=.52, seg=30):                                            # three planks doweled into a disc
    o = lathe([(0, .060), (.075, .060), (.085, .035), (r - .01, .030), (r, .022), (r, -.022), (r - .01, -.030), (.085, -.035), (.075, -.060), (0, -.060)], seg); o = paint(move(o, (x, r, z), (0, 0, math.pi / 2)), lambda x_, y, z_: (lambda q, e: [v * q * (.45 if e else 1) for v in (.215, .145, .088)])(.65 + .6 * (nz(x_ * 3, y * 3, z_ * 24) * .5 + .5), abs(abs(z_ - z) - .17) < .012), wood); return o
def cart(name, seg, load):                                                # a two-wheeled ox cart standing on its pole; the pole runs to +z
    P = [wheel(s * .74, 0, seg=seg) for s in (1, -1)]; G = grainy((.235, .160, .098), 2); add = lambda o: P.append(paint(o, G, wood)); add(move(tube([(-.80, 0, 0), (.80, 0, 0)], .045, 8), (0, .52, 0)))
    for i in range(7): add(move(box(.165, .035, 2.05), (-.54 + i * .18, .62 + .004 * (i % 3), 0)))
    for s in (1, -1): add(move(box(.055, .085, 2.3), (s * .46, .565, .06))); add(move(box(.040, .065, 2.05), (s * .625, 1.08, 0))); [add(tube([(s * .61, .60, z), (s * .635, 1.12, z)], .021, 6)) for z in (-.95, -.48, 0, .48, .95)]
    for z in (-1.0, 1.0): add(move(box(1.22, .05, .04), (0, .98, z)))
    add(tube([(0, .60, .7), (0, .50, 1.7), (.02, .10, 3.2)], .042, 8)); add(move(box(.9, .07, .07), (.02, .13, 3.15)))
    r_ = np.random.default_rng(load + 3)
    if load == 0:
        for i, (x, y, z, s) in enumerate([(-.28, .64, -.62, 1), (.27, .64, -.58, 1.06), (-.25, .64, .05, 1.1), (.30, .64, .12, .95), (-.02, .64, .68, 1.08), (.02, 1.02, -.32, 1.0), (.05, 1.0, .30, .9)]): o = sack(.50 * s, .44 * s, .60 * s, i * 3.7 + 1, [(.36, .275, .17), (.30, .22, .135), (.40, .32, .21)][i % 3], *((16, 11) if seg > 20 else (8, 6))); P.append(move(o, (x, y, z), (0, r_.uniform(-.6, .6), 0)))
    else:
        for i in range(5): P.append(move(paint(jar_(.62, seg=16 if seg > 20 else 9), tone([(.36, .185, .105), (.42, .25, .15), (.30, .155, .09)][i % 3], .45, 7, i), wood), ((-.28, .26)[i % 2], .64, -.70 + i * .34), (.05, i, .04)))
    return join(name, *P)
def jar_(h, seg=22): k = h; o = lathe([(r * k, y * k) for r, y in path([(0, 0), (.09, .0), (.15, .10), (.285, .38), (.30, .55), (.235, .76), (.115, .885), (.095, .93), (.125, .985), (.120, 1.0), (.085, .96), (.075, .90)], 3 if seg > 14 else 1)], seg); return o
def stores(name="stores"):                                                # what the keeper keeps: jars, sacks, a stack of baskets of loaves
    P = [];
    for i, (x, z, h) in enumerate([(0, 0, .92), (.62, .10, .86), (1.22, -.06, .95), (.30, .52, .80), (.95, .56, .78)]): P.append(move(paint(jar_(h), tone([(.36, .185, .105), (.42, .25, .15), (.30, .155, .09)][i % 3], .45, 6, i * 3), wood), (x, 0, z), (.02, i * 2., .02)))
    for i, (x, y, z, s) in enumerate([(-1.05, 0, .10, 1.1), (-1.62, 0, .0, 1.), (-1.30, 0, .72, 1.05), (-1.98, 0, .60, .95), (-1.32, .40, .28, 1.), (-1.75, .40, .36, .9)]): P.append(move(sack(.60 * s, .50 * s, .66 * s, i * 2.3 + 9, [(.36, .275, .17), (.30, .22, .135), (.42, .34, .23)][i % 3]), (x, y, z), (0, i * 1.3, 0)))
    return join(name, *P)
def rack(name="rack", n=15):                                              # spears standing in their rack, shields leaning on it
    P = []; G = grainy(WOODC, 0)
    for z, y in ((0, 1.18), (.30, .34)): P.append(paint(tube([(-1.35, y, z), (0, y + .01, z), (1.35, y, z)], .034, 7), G, wood))
    for x in (-1.25, 1.25): P += [paint(tube([(x, 0, .42), (x, 1.28, -.03)], .036, 7), grainy(WOODC), wood), paint(tube([(x, 0, -.42), (x, 1.28, .03)], .036, 7), grainy(WOODC), wood), paint(tube([(x, .34, -.32), (x, .34, .34)], .028, 6), grainy(WOODC, 2), wood)]
    for i in range(n): o = spear(); ap(o, "DECIMATE", ratio=.55); P.append(move(o, (-1.12 + i * 2.24 / (n - 1) + .02 * math.sin(i * 5), .0, .37), (-.235 - .02 * math.sin(i * 3), i * .7, .02 * math.sin(i * 7))))
    for i, x in enumerate((-.85, -.12, .64)): o = shield(); ap(o, "DECIMATE", ratio=.6); P.append(move(o, (x, .285, .60 + .02 * i), (1.30, 0, 0)))
    return join(name, *P)
def table():                                                              # planks on two trestles: where the keeper counts
    P = [paint(move(box(1.7, .042, .21), (0, .73 + .002 * i, -.33 + i * .22)), grainy((.27, .185, .115), 0), wood) for i in range(4)]; P += [paint(tube([(x, 0, z), (x * .93, .72, z * .5)], .030, 7), grainy(WOODC), wood) for x in (-.68, .68) for z in (-.34, .34)] + [paint(tube([(x * .97, .30, -.26), (x * .97, .30, .26)], .022, 6), grainy(WOODC, 2), wood) for x in (-.68, .68)]; return join("table", *P)

# --- the king's tent: madder-red and cream cloth on tall poles, 8 m by 6, its front drawn aside to +z; you stand inside
TX, TZ, WALL, TOP = 4.0, 3.0, 2.15, 3.35
def ktop(x, z):
    k = max(0, 1 - abs(z) / TZ); t = (x + TX) / (2 * TX); poles = (0, .5, 1); a = 0 if t < .5 else 1; s = min(1, max(0, (t - poles[a]) / .5)); return L1(WALL, TOP, k ** 1.12) - .20 * 4 * s * (1 - s) * (.35 + .65 * k) - .07 * math.sin(math.pi * k) + .015 * nz(x, z, 1)
def ktent(name, nu, nv, wall):
    red, cream, dk = (.245, .052, .040), (.50, .405, .275), (.10, .032, .028)
    def stripes(q): return lambda x, y, z: (lambda s, k: [v * k for v in (cream if s < .16 else dk if .16 <= s < .20 or .96 < s else red)])(((q(x, y, z)) / .92) % 1, .72 + .42 * (nz(x * 3, y * 3, z * 3) * .5 + .5))
    fold = lambda s, k, y: .075 * (1.1 - y) * math.sin(s * 4.6 + k) + .06 * (1.1 - y) * nz(s * .9, k, y * 2) + .018 * math.sin(s * 14 + k); P = [paint(sheet(nu, nv, lambda u, v: (lambda x, z: (x, ktop(max(-TX, min(TX, x)), max(-TZ, min(TZ, z))) - .30 * max(0, abs(z) - TZ), z))(L1(-TX - .08, TX + .08, u), L1(-TZ - .22, TZ + .22, v)), lambda u, v: (u * 8, v * 6)), stripes(lambda x, y, z: x + 20))]
    for a, b, k in (((-TX, -TZ), (TX, -TZ), 1), ((-TX, TZ), (-TX, -TZ), 2), ((TX, -TZ), (TX, TZ), 3), ((-TX, TZ), (-1.35, TZ), 4), ((1.35, TZ), (TX, TZ), 5)):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = np.array([-(b[1] - a[1]), b[0] - a[0]]) / L
        def f(u, v, a=a, b=b, L=L, n=n, k=k):
            x, z = L1(a[0], b[0], u), L1(a[1], b[1], u); q = fold(u * L, k, v)
            if k in (4, 5): e = u if k == 4 else 1 - u; x += (-.55 if k == 4 else .55) * e ** 3 * math.sin(min(1, 1.15 * (1 - v)) * math.pi * .8); q += .10 * math.sin(u * L * 9) * e ** 2         # the front is gathered back
            return (x + n[0] * q, L1(-.12, ktop(max(-TX, min(TX, x)), max(-TZ, min(TZ, z))) + .015, v), z + n[1] * q)
        P.append(paint(sheet(max(6, int(nu * L / 8)), wall, f, lambda u, v, L=L: (u * L, v * 2.2)), stripes((lambda x, y, z: x + 20) if k in (1, 4, 5) else (lambda x, y, z: z + 20))))
    val = paint(sheet(nu, 3, lambda u, v: (lambda x: (x, ktop(x, TZ) + .02 - (1 - v) * (.26 + .05 * math.cos(x * 6.83 * 2)), TZ + .10 + .02 * math.sin(x * 5)))(L1(-TX, TX, u)), lambda u, v: (u * 8, v * .3)), lambda x, y, z: [v * (.8 + .3 * nz(x * 4, y * 4, 1)) for v in cream]); P.append(val)
    for x in (-TX + .06, 0, TX - .06):
        for z in (-TZ + .06, 0, TZ - .06):
            if x == 0 and z > 1: continue
            if x == 0 and z == 0: continue
            P.append(paint(tube([(x, -.3, z), (x + .015, 1.2, z), (x, ktop(x, z) - .02, z)], .045, 9), grainy((.24, .155, .09)), wood))
    P.append(paint(tube([(-TX, TOP - .06, 0), (0, TOP - .05, 0), (TX, TOP - .06, 0)], .045, 9), grainy((.24, .155, .09), 0), wood))
    for x in (-TX, 0, TX):
        for s in (-1, 1): h = WALL; P += [paint(tube([(x, h, s * TZ), (x * 1.02, h * .47, s * (TZ + 1.2)), (x * 1.05, -.05, s * (TZ + 2.4))], .013, 5), tone((.26, .20, .13)), wood)] if not (x == 0 and s == 1) else []
    act(P[0]); return join(name, *P)
def rug():                                                                # a woven floor: red ground, dark blue and cream figures
    def c(x, y, z):
        e = min(2.4 - abs(x), 1.7 - abs(z)); k = .75 + .35 * (nz(x * 30, 1, z * 30) * .5 + .5); u, w = abs((x * 1.6) % 1 - .5) * 2, abs((z * 1.6) % 1 - .5) * 2; q = (.095, .105, .165) if .16 < e < .34 else (.46, .37, .25) if e < .05 or .34 <= e < .39 else (.46, .37, .25) if e > .5 and abs(u + w - .8) < .11 else (.095, .105, .165) if e > .5 and u + w < .42 else (.27, .062, .045); return [v * k for v in q]
    return named(paint(sheet(56, 40, lambda u, v: (L1(-2.4, 2.4, u), .012 + .008 * nz(u * 9, v * 7, 1), L1(-1.7, 1.7, v)), lambda u, v: (u * 4.8, v * 3.4)), c), "rug")
def seat():                                                               # the king's chair: a low folding seat with a fleece
    P = [paint(tube([(s * .30, 0, z), (0, .24, z), (-s * .30, .47, z)], .024, 8), grainy(WOODC, 0), wood) for s in (1, -1) for z in (-.24, .24)] + [paint(tube([(s * .30, .47, -.30), (s * .30, .47, .30)], .024, 8), grainy(WOODC, 2), wood) for s in (1, -1)]; P.append(paint(sheet(18, 16, lambda u, v: (L1(-.33, .33, u), .47 - .055 * math.sin(u * math.pi) + .035 + .012 * nz(u * 9, v * 9, 1), L1(-.31, .31, v)), lambda u, v: (u, v)), tone((.50, .43, .32), .6, 34))); return join("seat", *P)

want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; out = []; W_ = lambda n: not want or n in want; MID = FIRST + 21 * STEP
for n, f in (("tally", lambda: stick("tally")), ("tally_a", lambda: stick("tally_a", 0, MID, MID)), ("tally_b", lambda: stick("tally_b", MID, .335, MID)), ("notch", notch), ("knife", knife), ("helmet", helmet), ("coat", coat), ("stand", stand), ("gspear", gspear), ("javelin", javelin), ("bigshield", bigshield), ("crest", crest), ("pshield", pshield), ("bag", bag), ("sling", sling), ("cart0", lambda: cart("cart0", 30, 0)), ("cart1", lambda: cart("cart1", 30, 1)), ("cart2", lambda: cart("cart2", 12, 0)),
             ("stores", stores), ("rack", rack), ("table", table), ("ktent", lambda: ktent("ktent", 64, 22, 14)), ("ktent1", lambda: ktent("ktent1", 16, 6, 3)), ("rug", rug), ("seat", seat), ("spear", spear)):
    if W_(n): o = f(); ap(o, "TRIANGULATE"); named(o, n); out.append(o)
by = {o.name: o for o in out}
for k, t in (("tally", 9000), ("tally_a", 5000), ("tally_b", 5000), ("helmet", 7000), ("cart0", 5200), ("cart1", 5200), ("cart2", 700), ("stores", 7000), ("rack", 5200), ("coat", 6200)):
    if k in by and len(by[k].data.polygons) > t: ap(by[k], "DECIMATE", ratio=t / len(by[k].data.polygons))
for o in out: print("ELAH", o.name, len(o.data.polygons), [round(x, 3) for x in o.dimensions])
act(*out); dst = os.environ.get("OUT") or f"{R}/public/world/things/elah.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=88, export_vertex_color="MATERIAL")
if not os.environ.get("RAW"): subprocess.run(["node", f"{R}/tools/world/things/pack.mjs", dst], check=True)
