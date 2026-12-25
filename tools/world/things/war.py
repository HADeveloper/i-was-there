"""What Gideon's night needs (Judges 7): the ram's horn, the jar and its pieces, the torch, and the camp of Midian: black goat-hair tents near and far, one thrown flat, spear and shield.
blender -b --factory-startup -P tools/world/things/war.py  ->  public/world/things/war.glb
Jar, horn and torch are seen from half a metre: their colour and relief are baked to pictures (close.py's way, on the processor). The rest carries painted vertices.
three's axes throughout: x right, y up, z towards the viewer. Tent: open to +z."""
import os
H = os.path.dirname(os.path.abspath(__file__)); src = open(f"{H}/close.py").read(); __file__ = f"{H}/close.py"; exec(src[:src.index("# --- a flat round barley loaf")])
nz = lambda *p: noise.noise(Vector(p)); L1 = lambda a, b, k: a + (b - a) * k
def path(p, n=8):
    p = np.array(p, float); P = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); return [.5 * ((2 * P[i]) + (P[i + 1] - P[i - 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t + (-P[i - 1] + 3 * P[i] - 3 * P[i + 1] + P[i + 2]) * t ** 3) for i in range(1, len(p)) for t in np.linspace(0, 1, n, endpoint=False)] + [p[-1]]
def lathe(p, seg):
    bm = bmesh.new(); rs = [[bm.verts.new(B(max(r, 1e-4) * math.cos(a), y, max(r, 1e-4) * math.sin(a))) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)] for r, y in p]
    for a, b in zip(rs, rs[1:]):
        for i in range(seg): bm.faces.new((a[i], b[i], b[(i + 1) % seg], a[(i + 1) % seg]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return ob("l", bm)
def tube(pts, rad, seg=10, shape=None, cap=True):                          # rad(t) or a number; shape(t, a) scales the ring
    pts = [np.array(q, float) for q in pts]; n = len(pts); bm = bmesh.new(); rs = []; u = None
    for i, q in enumerate(pts):
        d = pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]; d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)) if u is None else u - d * u.dot(d); u /= np.linalg.norm(u); w = np.cross(d, u); t = i / (n - 1); r = rad(t) if callable(rad) else rad
        rs.append([bm.verts.new(B(*(q + (u * math.cos(a) + w * math.sin(a)) * r * (shape(t, a) if shape else 1)))) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    for a, b in zip(rs, rs[1:]):
        for i in range(seg): bm.faces.new((a[i], b[i], b[(i + 1) % seg], a[(i + 1) % seg]))
    if cap: bm.faces.new(rs[0]); bm.faces.new(rs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return ob("t", bm)

# --- the jar: a small farmhouse pot with a wide mouth, turned by hand, sooty inside
def jar():
    out = path([(0, .0), (.045, 0), (.075, .02), (.112, .09), (.122, .16), (.104, .225), (.074, .262), (.070, .285), (.084, .308)], 6); inn = path([(.078, .311), (.061, .286), (.064, .262), (.094, .222), (.112, .16), (.102, .092), (.066, .026), (0, .012)], 6)
    o = lathe([tuple(q) for q in out + inn], 72)
    for v in o.data.vertices: a = math.atan2(v.co.y, v.co.x); k = 1 + .012 * nz(math.cos(a) * 1.4, math.sin(a) * 1.4, v.co.z * 7) + .004 * math.sin(v.co.z * 520 + a); v.co.x *= k; v.co.y *= k * .985; v.co.z += .003 * nz(math.cos(a), math.sin(a), 3)
    ear = [tube(path([(s * .098, .235, 0), (s * .138, .243, 0), (s * .152, .205, 0), (s * .118, .150, 0)], 6), .0105, 12, lambda t, a: 1 + .25 * abs(math.cos(a))) for s in (1, -1)]
    s = Nodes("clay"); X = s.xyz(); big, mid, fine, grit = s.noise(9, 5), s.noise(34, 6, .6), s.noise(150, 5, .65), s.noise(420, 3, .7); rings = s.noise(1, 3, .5, s.stretch((3, 3, 130)))
    c = s.mix(s.step(.3, .7, big), (.40, .185, .092), (.27, .118, .058)); c = s.mix(s.math("MULTIPLY", s.step(.46, .74, mid), .7), c, (.50, .29, .165)); c = s.mix(s.math("MULTIPLY", s.step(.56, .66, grit), .55), c, (.62, .48, .34)); c = s.mix(s.math("MULTIPLY", s.step(.62, .70, fine), .5), c, (.10, .045, .025))
    c = s.mix(s.math("MULTIPLY", s.step(.55, .68, s.noise(6, 4, .5, warp=.6)), .62), c, (.075, .040, .026))                                                    # a fire cloud from the kiln
    rr = s.math("SQRT", s.math("ADD", s.math("MULTIPLY", X[0], X[0]), s.math("MULTIPLY", X[1], X[1]))); inside = s.math("MULTIPLY", s.step(.074, .062, rr), s.step(.02, .06, X[2])); c = s.mix(s.math("MULTIPLY", inside, .55), c, (.05, .028, .018))
    s.done(c, s.math("ADD", s.math("MULTIPLY", rings, 1.1), s.math("ADD", s.math("MULTIPLY", fine, .4), s.math("MULTIPLY", grit, .25))), .0022); j = join("jar", o, *ear); j.data.materials.append(s.m); return bake(j, [s], 1024, [(.93, 0)])
def shards(j, n=13):                                                      # the same pot, cut along flat cracks; each piece keeps its colours, its middle is its origin
    rng = np.random.default_rng(4); C_ = [np.array([math.cos(a) * r, math.sin(a) * r, z]) for a, r, z in [(i * 2.4 + rng.uniform(-.4, .4), .09 + rng.uniform(-.02, .02), .02 + .28 * ((i * .618) % 1)) for i in range(n)]]; out = []
    for i, c in enumerate(C_):
        bm = bmesh.new(); bm.from_mesh(j.data); uv = bm.loops.layers.uv.active
        for k, d in enumerate(C_):
            if k == i or not bm.faces: continue
            nn = d - c; nn = nn / np.linalg.norm(nn) + rng.normal(0, .05, 3); geo = bm.verts[:] + bm.edges[:] + bm.faces[:]; r = bmesh.ops.bisect_plane(bm, geom=geo, plane_co=Vector((c + d) / 2), plane_no=Vector(nn), clear_outer=True); cut = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_valid]
            if len(cut) > 2:
                f = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=cut)["geom"]
                for q in f:
                    if isinstance(q, bmesh.types.BMFace):
                        for l in q.loops:
                            o_ = [m for m in l.vert.link_loops if m.face is not q and m[uv].uv.length > 0]; l[uv].uv = o_[0][uv].uv if o_ else (0, 0)
        if len(bm.faces) < 12: bm.free(); continue
        bmesh.ops.triangulate(bm, faces=bm.faces); o = ob(f"shard{len(out)}", bm); o.data.materials.append(j.data.materials[0]); m = np.mean([v.co[:] for v in o.data.vertices], 0)
        for v in o.data.vertices: v.co -= Vector(m)
        ap(o, "DECIMATE", ratio=min(1, 420 / max(1, len(o.data.polygons)))); o.location = Vector(m); out.append(o)
    return out

# --- a ram's horn, forty centimetres round the bend: ridged grey-brown at the root, worn yellow and thin at the mouth. The mouthpiece is at the origin, the bell goes away (-z) and up
def horn():
    p = path([(0, 0, 0), (.0, .004, -.07), (.004, -.012, -.145), (.014, -.030, -.215), (.034, -.012, -.285), (.058, .045, -.325), (.074, .112, -.322)], 12)
    R_ = lambda t: .0085 + .026 * t ** 1.25; ridge = lambda t, a: (1 + .22 * abs(math.cos(a * .5 + t * 2)) ** 3) * (1 + sm(.24, .5, t) * (.045 * math.sin(t * 150) + .05 * nz(t * 40, a, 1))) * (1 + .10 * math.cos(a * 3 + t * 3))
    o = tube(p, R_, 40, ridge, False); inn = tube([q for q in p[-9:]], lambda t: R_(1 - 8 / (len(p) - 1) * (1 - t)) * (.55 + .30 * t), 40, None, False)
    bm = bmesh.new(); bm.from_mesh(o.data); lip = [v for v in bm.verts if (np.array([v.co.x, v.co.z, -v.co.y]) - np.array(p[-1])).dot(np.array(p[-1]) - np.array(p[-2])) > -1e-4]; bm.free(); rim = tube([p[-1], p[-1] + (p[-1] - p[-2]) * .05], lambda t: R_(1) * L1(1.06, .86, t), 40, None, False)
    ap(rim, "SOLIDIFY", thickness=.004); mp = tube([p[0] + np.array([0, 0, .002]), p[0] - np.array([0, 0, .006])], lambda t: .0105 - .002 * t, 40, None, False); ap(mp, "SOLIDIFY", thickness=.003)
    s = Nodes("horn"); X = s.xyz(); t = s.math("ADD", s.math("MULTIPLY", X[1], 1.), s.math("MULTIPLY", X[2], 1.1)); g = s.noise(1, 5, .6, s.stretch((30, 9, 30)), 1.2); f = s.noise(1, 5, .65, s.stretch((190, 40, 190))); b = s.noise(16, 4)
    c = s.mix(s.step(.02, .22, X[1]), (.46, .315, .165), (.205, .125, .070)); c = s.mix(s.step(.26, .40, t), c, (.085, .058, .040)); c = s.mix(s.math("MULTIPLY", s.step(.40, .66, g), .60), c, (.34, .245, .150)); c = s.mix(s.math("MULTIPLY", s.step(.52, .70, f), .55), c, (.060, .038, .024)); c = s.mix(s.math("MULTIPLY", s.step(.55, .75, b), .35), c, (.58, .46, .30))
    s.done(c, s.math("ADD", g, s.math("MULTIPLY", f, .5)), .0016); h = join("horn", o, inn, rim, mp); h.data.materials.append(s.m); return bake(h, [s], 512, [(.52, 0)])

# --- a torch: a crooked branch, its head bound in rags soaked with pitch. The hand holds it at .16; the flame sits at .60
def torch():
    st = tube(path([(0, 0, 0), (.006, .15, .004), (-.005, .30, -.004), (.004, .44, .003), (0, .54, 0)], 9), lambda t: .0135 + .002 * math.sin(t * 9), 18, lambda t, a: 1 + .10 * nz(math.cos(a) * 1.5, math.sin(a) * 1.5, t * 6) + .22 * max(0, nz(t * 14, math.cos(a), 5)))
    wr = [tube([(math.cos(q) * r, y, math.sin(q) * r) for q, r, y in [(a, .021 + .013 * math.sin(math.pi * (a / 58)) ** .6 + .0035 * nz(a * 1.3, 0, k), .405 + .172 * a / 58 + .004 * nz(a * .8, 3, k)) for a in np.linspace(0, 58, 300)]], lambda t: .0108 + .002 * nz(t * 30, 1, 1), 7, None) for k in (0,)]
    top = lathe([(0, .604), (.012, .602), (.024, .592), (.030, .574), (.026, .56)], 20)
    for v in top.data.vertices: v.co *= 1 + .03 * nz(*(v.co * 60))
    s = Nodes("torchwood"); X = s.xyz(); g, f = s.noise(1, 6, .6, s.stretch((60, 60, 7)), .8), s.noise(120, 5, .7); c = s.mix(s.step(.35, .68, g), (.215, .135, .078), (.085, .050, .030)); c = s.mix(s.math("MULTIPLY", s.step(.55, .7, f), .5), c, (.32, .22, .14))
    s.done(c, s.math("ADD", g, s.math("MULTIPLY", f, .4)), .0022)
    r = Nodes("pitch"); w, k = r.noise(60, 6, .7), r.noise(260, 5, .7); d = r.mix(r.step(.40, .62, w), (.030, .021, .015), (.012, .009, .008)); d = r.mix(r.math("MULTIPLY", r.step(.58, .68, k), .6), d, (.125, .088, .055)); d = r.mix(r.math("MULTIPLY", r.step(.475, .425, r.xyz()[2]), .8), d, (.15, .105, .065)); r.done(d, r.math("ADD", w, r.math("MULTIPLY", k, .6)), .0030)
    st.data.materials.append(s.m); st.data.materials.append(r.m)
    for o in (*wr, top): o.data.materials.append(s.m); o.data.materials.append(r.m); o.data.polygons.foreach_set("material_index", [1] * len(o.data.polygons))
    return bake(join("torch", st, *wr, top), [s, r], 512, [(.92, 0), (.80, 0)])

# --- painted things: colour in the vertices, squares of it left to the shader
mat = bpy.data.materials.new("cloth"); mat.use_nodes = True; q = mat.node_tree.nodes; q["Principled BSDF"].inputs["Roughness"].default_value = .95; vc = q.new("ShaderNodeVertexColor"); vc.layer_name = "Color"; mat.node_tree.links.new(vc.outputs[0], q["Principled BSDF"].inputs["Base Color"]); wood = mat.copy(); wood.name = "wood"
def paint(o, f, m=mat):
    c = []; [c.extend((*np.clip(f(v.co.x, v.co.z, -v.co.y), 0, 1), 1.)) for v in o.data.vertices]; at = o.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", c); o.data.materials.clear(); o.data.materials.append(m); return o
def sheet(nu, nv, f, uv):                                                 # a cloth: f(u, v) -> place, uv in metres of cloth so that the weave runs the same way everywhere
    bm = bmesh.new(); U = bm.loops.layers.uv.new("UVMap"); vs = [[bm.verts.new(B(*f(i / nu, j / nv))) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            q = bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
            for l, (a, b) in zip(q.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[U].uv = uv(a / nu, b / nv)
    return ob("s", bm)
WX, POLES = 4.3, (-4.15, -1.4, 1.4, 4.15)
def roof(x, z):                                                            # black goat hair, stretched over three rows of poles and hanging between them
    a = min(range(3), key=lambda i: abs(x - (POLES[i] + POLES[i + 1]) / 2)); t = min(1, max(0, (x - POLES[a]) / (POLES[a + 1] - POLES[a]))); hang = 4 * t * (1 - t); end = 1 if abs(x) < 4.15 else 1 - (abs(x) - 4.15) * 1.3
    e = 1.30 if z < 0 else 1.62; k = max(0, 1 - abs(z) / 1.95); return (L1(e, 2.22, k ** 1.28) - hang * L1(.17, .13, k) - .05 * math.sin(math.pi * k) + .03 * nz(x * .9, z * .9, 1) - .32 * max(0, abs(z) - 1.95) + (end - 1) * .35)
def tent(name, nu, nv, wall, ropes, seg):
    strip = lambda x, y, z: (lambda q: [v * q for v in (.040, .031, .025)])(.75 + .5 * (nz(round(z / .62) * 7.3, x * .25, 2) * .5 + .5)); S_ = []
    S_.append(paint(sheet(nu, nv, lambda u, v: (lambda x, z: (x * (1 + .012 * math.sin(z * 3)), roof(x, z), z))(L1(-WX, WX, u), L1(-2.15, 2.3, v)), lambda u, v: (u * 8.6, v * 4.6)), lambda x, y, z: strip(x, y, z)))
    fold = lambda s, k, y: .055 * (1 - y) * math.sin(s * 5.2 + k) + .10 * (1 - y) * nz(s * .8, k, y * 2) + .02 * math.sin(s * 13 + k)
    band = lambda x, y, z: (lambda b: b)([.052, .042, .033] if (y % .55) > .10 else [.115, .092, .066])                                                     # a paler stripe along each side cloth
    for a, b, k, h0 in (((-WX, -2.02), (WX, -2.02), 1, None), ((-WX, -2.02), (-WX, 1.95), 2, None), ((WX, 1.95), (WX, -2.02), 3, None), ((-WX, 2.02), (-.9, 2.02), 4, None)):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = np.array([-(b[1] - a[1]), b[0] - a[0]]) / L
        def f(u, v, a=a, b=b, L=L, n=n, k=k): x, z = L1(a[0], b[0], u), L1(a[1], b[1], u); q = fold(u * L, k, v) - (1 - v) * .16 * (1 if k != 4 else -1) * (1 if k == 1 else 1); q = q if k != 4 else fold(u * L, k, v) + .1 * (1 - v); top = roof(max(-4.2, min(4.2, x)), max(-1.95, min(1.95, z))) - .02; return (x + n[0] * q * (-1 if k in (1,) else 1), L1(-.25, top, v), z + n[1] * q * (-1 if k == 1 else 1))
        S_.append(paint(sheet(max(3, int(nu * L / 8.6)), wall, f, lambda u, v, L=L: (u * L, v * 1.6)), band))
    if ropes:
        for x in POLES:
            for z, h in ((-1.95, 1.30), (0, 2.25), (1.95, 1.64)): S_.append(paint(tube([(x, -.3, z), (x + .02, h * .5, z), (x, h + .03, z)], .032, seg), lambda x, y, z: [v * (.8 + .5 * nz(x * 9, y * 4, z * 9)) for v in (.17, .115, .070)], wood))
            for s in (-1, 1): z0, h = (-2.12, 1.24) if s < 0 else (2.26, 1.50); S_.append(paint(tube([(x, h, z0), (x * 1.03, h * .47, z0 + s * 1.05), (x * 1.06, -.05, z0 + s * 2.1)], .011, max(3, seg - 3)), lambda x, y, z: (.20, .155, .10), wood)); S_.append(paint(tube([(x * 1.06, -.1, z0 + s * 2.08), (x * 1.06, .20, z0 + s * 2.2)], .022, max(4, seg - 2)), lambda x, y, z: (.16, .11, .07), wood))
    act(S_[0]); o = join(name, *S_); return o
def fallen():                                                              # overturned, and the tent lay along: the cloth flat on what is under it, poles snapped and pushed through
    lines = [((-3.6, -1.2), (.4, -.5), .30), ((-1.2, 1.5), (3.4, .3), .34), ((1.0, -1.9), (2.4, 1.7), .22), ((-3.2, 1.2), (-2.2, -1.6), .24)]
    def hgt(x, z):
        h = .035
        for (a, b), (c, d), k in lines: L = math.hypot(c - a, d - b); t = min(1, max(0, ((x - a) * (c - a) + (z - b) * (d - b)) / L / L)); e = math.hypot(x - a - (c - a) * t, z - b - (d - b) * t); h = max(h, k * (.35 + .65 * math.sin(math.pi * min(1, .15 + t))) * math.exp(-(e / .52) ** 1.15))
        h += .30 * math.exp(-(((x + 1.9) / .8) ** 2 + ((z - .2) / .6) ** 2)) + .22 * math.exp(-(((x - 2.9) / .6) ** 2 + ((z + 1.0) / .7) ** 2)); w = .5 + .5 * nz(x * .5, z * .5, 7); return h + .085 * abs(nz(x * 1.1 + z * .5, z * .7 - x * .4, 3)) * 2 * w + .045 * abs(math.sin((x * .8 + z * 1.7 + 1.4 * nz(x * .5, z * .5, 1)) * 2.6)) ** 3 + .03 * nz(x * 3, z * 3, 2)
    def f(u, v): x, z = L1(-4.9, 4.9, u), L1(-2.9, 2.9, v); q = 1 + .10 * nz(u * 3, v * 3, 9); x, z = x * q + .35 * nz(v * 4, 1, u * 2), z * (1 + .16 * nz(u * 4, 5, v)) + .30 * nz(u * 5, 2, 0); e = min(u, 1 - u, v, 1 - v); return (x, hgt(x, z) * min(1, .25 + e * 9) - .03 * (e < .01), z)
    cl = paint(sheet(84, 52, f, lambda u, v: (u * 9.8, v * 5.8)), lambda x, y, z: [v * (.70 + .5 * (nz(round(z / .62) * 7.3, x * .25, 2) * .5 + .5) + min(.5, y * .9)) for v in (.048, .037, .030)])
    po = [paint(tube([a, [L1(a[i], b[i], .5) + (.03 if i == 1 else 0) for i in range(3)], b], .034, 9), lambda x, y, z: [v * (.8 + .5 * nz(x * 9, y * 4, z * 9)) for v in (.20, .135, .082)], wood) for a, b in (((2.2, .22, 1.2), (5.5, .62, .55)), ((-3.2, .3, -1.0), (-5.5, .13, -1.9)), ((1.6, .1, -2.0), (.7, .95, -3.3)), ((-1.0, .05, 3.3), (1.4, .06, 3.75)))]
    act(cl); return join("fallen", cl, *po)
def spear():
    s = paint(tube([(0, 0, 0), (.006, .7, .004), (-.004, 1.4, 0), (0, 1.94, 0)], lambda t: .0145 - .003 * t, 10), lambda x, y, z: [v * (.8 + .5 * nz(x * 30, y * 4, z * 30)) for v in (.17, .105, .058)], wood)
    h = tube([(0, 1.90, 0), (0, 1.97, 0), (0, 2.02, 0), (0, 2.12, 0), (0, 2.27, 0)], lambda t: [.016, .012, .030, .026, .001][min(4, round(t * 4))], 8, lambda t, a: 1 if t < .3 else (.18 + .82 * abs(math.cos(a)))); act(s); return join("spear", s, paint(h, lambda x, y, z: (.20, .135, .070), wood))
def shield():
    o = lathe([(0, .10), (.05, .098), (.075, .07), (.2, .045), (.29, .005), (.30, -.004), (.29, -.004), (.2, .03), (0, .06)], 40); return paint(o, lambda x, y, z: (lambda r, k: [v * k for v in ((.17, .10, .055) if r > .085 and r < .275 else (.28, .19, .095))])(math.hypot(x, z), .75 + .5 * (nz(x * 14, y * 14, z * 14) * .5 + .5)), wood)
def named(o, n): o.name = o.data.name = n; return o
want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; out = []; W_ = lambda n: not want or n in want
if W_("jar"): j = jar(); ap(j, "TRIANGULATE"); out += [j, *shards(j)]
for n, f in (("horn", horn), ("torch", torch), ("tent0", lambda: tent("tent0", 44, 14, 6, True, 7)), ("tent1", lambda: tent("tent1", 15, 6, 2, True, 3)), ("tent2", lambda: tent("tent2", 6, 4, 1, False, 3)), ("fallen", fallen), ("spear", spear), ("shield", lambda: named(shield(), "shield"))):
    if W_(n): o = f(); ap(o, "TRIANGULATE"); out.append(o)
def light(o, k): act(o); bpy.ops.object.duplicate(); q = C.view_layer.objects.active; q.name = q.data.name = o.name + "1"; q.location = (0, 0, 0); ap(q, "DECIMATE", ratio=k / len(q.data.polygons)); return q
by = {o.name: o for o in out}; out += [light(by[n], k) for n, k in (("jar", 1500), ("horn", 900), ("torch", 700)) if n in by]             # in other men's hands
if "jar" in by: ap(by["jar"], "DECIMATE", ratio=.6)
for o in out: print("WAR", o.name, len(o.data.polygons), [round(x, 3) for x in o.dimensions])
act(*out); dst = os.environ.get("OUT") or f"{R}/public/world/things/war.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=88, export_vertex_color="MATERIAL")
if not os.environ.get("RAW"): subprocess.run(["node", f"{R}/tools/world/things/pack.mjs", dst], check=True)
