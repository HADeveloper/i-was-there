"""The shepherd's staff: a crooked olive stick, worn dark where hands have held it, a cord wound under the grip, and the child's hand that holds it when it is yours.
blender -b --factory-startup -P tools/world/things/staff.py  ->  public/world/things/staff.glb      nodes: staff, and under it staff_hand (only shown in your own hand, see index.ts)
three's axes throughout: x right, y up, z towards the viewer. The foot stands on 0, the grip is at GRIP. The hand is grown from smooth sums of capsules in a python that has scikit-image, painted and baked here."""
import os, sys, math, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); NPZ = os.environ.get("HAND_NPZ", f"{R}/art/tmp/things/staff_hand.npz"); GRIP = .92; sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def grow():                                                                # the hand, round a stick that runs up the y axis at the origin
    from skimage.measure import marching_cubes
    from scipy.ndimage import gaussian_filter, map_coordinates
    h = .0012; lo, hi = np.array((-.055, -.215, -.055)), np.array((.105, .070, .275)); ax = [np.arange(a, b, h) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).astype("f4"); V = lambda *p: np.array(p, "f4")
    def cap(a, b, ra, rb): v = b - a; q = G - a; t = np.clip((q @ v) / (v @ v), 0, 1); return np.linalg.norm(q - t[..., None] * v, axis=-1) - (ra + (rb - ra) * t)
    def smin(a, b, k): u = np.clip(.5 + .5 * (a - b) / k, 0, 1); return a + (b - a) * u - k * u * (1 - u)
    pol = lambda deg, r, y: V(r * math.cos(math.radians(deg)), y, -r * math.sin(math.radians(deg)))
    W = V(.0345, -.014, .054); FW = [(.0258, 1.00, .0079, 197), (.0088, 1.05, .0081, 203), (-.0082, 1.0, .0077, 199), (-.0238, .84, .0068, 186)]; joints, nails = [], []
    palm = cap(W, W + V(-.004, .002, -.024), .0170, .0175); fingers = []
    for i, (y, L, r, end) in enumerate(FW):
        k = pol(43 - 2 * abs(i - 1), .0335 - .0012 * i, y * .98 - .001); palm = smin(palm, cap(W * V(1, .6, .85) + V(0, y * .55, 0), k, .0122, .0098), .010)
        p1 = pol(100 if i < 3 else 95, r + .0170, y); p2 = pol(100 + 47 * L ** .5, r + .0156, y - .0006); p3 = pol(end, r + .0150, y - .0016); f = cap(k, p1, r * 1.14, r * 1.04); f = smin(f, cap(p1, p2, r * 1.03, r * .97), .003); f = smin(f, cap(p2, p3, r * .97, r * .90), .003); f = smin(f, np.linalg.norm(G - k * V(1.03, 1, 1.05), axis=-1) - r * 1.02, .006); fingers.append(f); joints += [(p1, r), (p2, r)]; d = p3 - p2; d /= np.linalg.norm(d); o = p3 * V(1, 0, 1); o /= np.linalg.norm(o); o = o - d * (o @ d); o /= np.linalg.norm(o); nails.append((p3 + d * r * .28 + o * r * .52, d, o, r))
    palm = smin(palm, cap(V(.030, -.004, .036), V(.0265, -.016, -.004), .0125, .0115), .010)
    t0, t1, t2, t3 = V(.0300, .000, .041), pol(-68, .0315, .0165), pol(-119, .0262, .0325), pol(-158, .0246, .0395); th = smin(cap(t0, t1, .0140, .0112), cap(t1, t2, .0106, .0092), .005); th = smin(th, cap(t2, t3, .0094, .0082), .003); d = t3 - t2; d /= np.linalg.norm(d); o = t3 * V(1, 0, 1); o = o / np.linalg.norm(o) + V(0, .45, 0); o = o - d * (o @ d); o /= np.linalg.norm(o); nails.append((t3 + d * .0022 + o * .0045, d, o, .0088)); joints += [(t2, .0092)]
    web = cap(V(.028, .012, .020), t1, .0085, .0080); palm = smin(palm, web, .012); D = smin(palm, th, .008)
    for f in fingers: near = smin(palm, f, .0075); D = np.minimum(D, near)
    E = W + V(.030, -.150, .190); d = (E - W) / np.linalg.norm(E - W); D = smin(D, cap(W - d * .004, E, .0182, .0255), .012)
    D = np.maximum(D, .0136 - np.hypot(G[..., 0], G[..., 2]) - 9 * (G[..., 2] > .03))                                         # never inside the stick
    for c, d1, o1, r in nails:                                             # nails: a shallow bed with a lip
        q = G - c; s1 = np.cross(d1, o1); a, b, n = q @ d1, q @ s1, q @ o1; m = sm(1.12, .92, ((np.abs(a) / (r * .74)) ** 3 + (np.abs(b) / (r * .70)) ** 3) ** (1 / 3)) * (np.abs(n) < r); D = D + .00042 * m
    # the sleeve: a loose woollen tube that sags from the wrist, with folds running round it
    c0, c1 = W + d * .040, E + d * .02; q = G - c0; ln = np.linalg.norm(c1 - c0); s = q @ d; t = np.clip(s / ln, 0, 1); rad = q - s[..., None] * d + V(0, .008, 0) * np.sin(np.pi * t)[..., None]; r = np.linalg.norm(rad, axis=-1); up = np.cross(d, V(1, 0, .3)); up /= np.linalg.norm(up); sd = np.cross(d, up); a = np.arctan2(rad @ sd, rad @ up)
    n = gaussian_filter(np.random.default_rng(3).random(G.shape[:3]), 13).astype("f4"); n = (n - n.mean()) / n.std(); rr = .0385 + .017 * t + .0034 * np.sin(s * 112 + 2.1 * np.sin(a + 1) + n * .8) * np.clip(1.3 - np.cos(a - .6), .3, 1.6) + .0016 * np.sin(a * 5 + s * 30) + n * .0014
    tube = np.maximum(np.abs(r - rr) - .0019 - .0013 * np.exp(-(s / .005) ** 2), np.maximum(-s + .0025 * np.sin(a * 3 + 1), s - ln)); A = np.minimum(D, tube); P, F, N, _ = marching_cubes(A, 0, spacing=(h,) * 3); F = F[:, ::-1]; at = lambda f, p: map_coordinates(f, ((p) / h).T, order=1, mode="nearest"); N = np.stack([at(A, P + e * h) - at(A, P - e * h) for e in np.eye(3)], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    cloth = at(tube, P) < at(D, P); stick = lambda p: np.hypot(p[:, 0], p[:, 2]) - .0145; ao = np.ones(len(P))
    for e, k in ((.003, .30), (.008, .30), (.018, .30)): ao -= k * np.clip(1 - np.minimum(at(A, P + N * e), stick(P + N * e)) / e, 0, 1)
    X = P + lo; j = np.zeros(len(P)); nail = np.zeros(len(P)); rim = np.zeros(len(P)); tip = np.zeros(len(P)); moon = np.zeros(len(P))
    for c, r in joints: j = np.maximum(j, np.exp(-(np.linalg.norm(X - c * (1 + .0), axis=1) / (r * 1.25)) ** 4))
    for c, d1, o1, r in nails: q = X - c; s1 = np.cross(d1, o1); aa, b, nn = q @ d1, q @ s1, q @ o1; m = ((np.abs(aa) / (r * .74)) ** 3 + (np.abs(b) / (r * .70)) ** 3) ** (1 / 3); ok = np.abs(nn) < r; nail = np.maximum(nail, sm(1.02, .94, m) * ok); rim = np.maximum(rim, np.exp(-((m - 1.04) / .07) ** 2) * ok); moon = np.maximum(moon, sm(.80, .92, aa / (r * .74)) * (m < 1) * ok); tip = np.maximum(tip, np.exp(-(np.linalg.norm(q, axis=1) / (r * 1.7)) ** 2))
    q = X - c0; s = q @ d; rv = np.linalg.norm(q - s[:, None] * d, axis=1); inner = cloth & ((N * (q - s[:, None] * d)).sum(1) < 0); np.savez(NPZ, V=X, F=F, cloth=cloth, ao=np.clip(ao, 0, 1), joint=j, nail=nail, rim=rim, tip=tip, moon=moon, inner=inner, s=s, a=np.arctan2((q) @ sd, (q) @ up)); print("GROWN", len(X), len(F), int(cloth.sum()))
if __name__ == "__main__" and "bpy" not in sys.modules:
    try: import bpy
    except ImportError: grow(); sys.exit()
import bpy, bmesh
from mathutils import Vector, noise
src = open(f"{HERE}/close.py").read(); exec(compile(src[src.index("R = os.path"):src.index("# --- a flat round barley loaf")].replace("os.path.abspath(__file__)", "os.path.abspath(HERE + '/close.py')"), "close.py", "exec")); src2 = src[src.index("def tube("):src.index("def chest(")]; exec(src2); three = lambda o: (lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]])(np.array([q.co[:] for q in o.data.vertices])); fb = lambda p, s, o=4: np.array([noise.fractal(Vector(q) * s, 1, 2, o) for q in p])
if "--keep" not in sys.argv: subprocess.run([os.environ.get("GROW_PY") or os.path.abspath(f"{__file__}/../../../../../i-was-there-tools/people/.venv/bin/python"), f"{HERE}/staff.py"], check=True, env={k: v for k, v in {**os.environ, "HAND_NPZ": NPZ}.items() if not k.startswith("PYTHON")})      # any python with numpy, scipy and scikit-image
def attr(o, name, v): a = o.data.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(v, np.float32))
def read(s, name): return s.new("ShaderNodeAttribute", attribute_name=name).outputs["Fac"]
def over(low, high, s, size, look, reach=.004):                            # the fine shape and its paint, baked on to the light one
    s.t.nodes.active = s.target; high.data.materials.clear(); high.data.materials.append(s.m); im = {}; tm = bpy.data.materials.new(low.name + "_bake"); tm.use_nodes = True; tn = tm.node_tree.nodes.new("ShaderNodeTexImage"); tm.node_tree.nodes.active = tn; low.data.materials.clear(); low.data.materials.append(tm)
    for k, kind in (("c", "EMIT"), ("n", "NORMAL")):
        i = im[k] = bpy.data.images.new(f"{low.name}_{k}", *size, is_data=k == "n"); tn.image = i; s.t.links.new((s.em if k == "c" else s.bs).outputs[0], s.out.inputs[0]); act(low, high); bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.2); i.pack()
    t = tm.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = look; tn.image = im["c"]; t.links.new(tn.outputs[0], b.inputs["Base Color"]); a = t.nodes.new("ShaderNodeTexImage"); a.image = im["n"]; q = t.nodes.new("ShaderNodeNormalMap"); t.links.new(a.outputs[0], q.inputs["Color"]); t.links.new(q.outputs[0], b.inputs["Normal"]); tm.name = low.name; bpy.data.objects.remove(high); return low
# --- the stick. It bends where it once branched.
LEN = 1.60; KNOTS = [(.17, 1.0, .0050, .013), (.39, 3.9, .0065, .016), (.62, 2.2, .0040, .011), (1.09, 5.2, .0060, .014), (1.27, .8, .0045, .012), (1.42, 3.2, .0070, .016)]; BEND = [(.17, .035, -.02), (.39, -.075, .045), (.62, .055, -.06), (1.09, -.085, .02), (1.27, .06, .055), (1.42, .05, -.075)]
def axis(h):
    h = np.asarray(h, float); x = np.zeros_like(h); z = np.zeros_like(h)
    for k, a, b in BEND: r = np.sqrt((h - k) ** 2 + .03 ** 2); x += a * r; z += b * r
    f = lambda v, at: v - np.interp(h, [0, LEN], at); g = np.linspace(0, LEN, 3); ex, ez = [], []
    for e in (0., LEN): r = [math.sqrt((e - k) ** 2 + .0009) for k, _, _ in BEND]; ex.append(sum(b[1] * q for b, q in zip(BEND, r))); ez.append(sum(b[2] * q for b, q in zip(BEND, r)))
    return f(x, ex), f(z, ez)
def stick(nh, na, fine):
    hs = np.linspace(0, LEN, nh) if fine else np.unique(np.concatenate([np.linspace(0, LEN, nh - 16), LEN - .004 * np.arange(9) ** 1.2, .003 * np.arange(4)])); cx, cz = axis(hs); bm = bmesh.new(); rows = []; uv = bm.loops.layers.uv.new("UVMap")
    for h, x, z in zip(hs, cx, cz):
        base = .0132 + .0030 * h / LEN + .0105 * float(sm(1.50, 1.565, h)) * (1 + .25 * math.sin(h * 90)); end = min(1, math.sqrt(max(0, 1 - (max(0, h - (LEN - .020)) / .0202) ** 2))) * (.80 + .20 * float(sm(0, .012, h))); row = []
        for a in np.linspace(0, 2 * math.pi, na, endpoint=False):
            d = Vector((math.cos(a), 0, math.sin(a))); r = base * (1 + .07 * noise.noise(d * 1.1 + Vector((0, h * 5, 0))) + .05 * math.sin(2 * a + h * 6))
            for k, ka, kh, kr in KNOTS: da = (a - ka + math.pi) % (2 * math.pi) - math.pi; q = math.hypot((h - k) / kr * .75, da * base / kr); r += kh * math.exp(-q ** 2 * 1.4) - (kh * .55 * math.exp(-(q / .42) ** 2) if fine else 0)
            if fine: r += (.00055 * noise.fractal(Vector((d.x * 2.2, h * 9, d.z * 2.2)), 1, 2, 5) + .00045 * noise.noise(Vector((d.x * 9, h * 14, d.z * 9)))) * (1 - .75 * math.exp(-((h - .98) / .16) ** 4)); r -= .0011 * max(0, noise.noise(Vector((d.x * 4.5, h * 3.1 + 7, d.z * 4.5))) - .42) * 4
            row.append(bm.verts.new(B(x + d.x * r * end, h, z + d.z * r * end)))
        rows.append(row)
    for i in range(len(hs) - 1):                                          # four lengths of the stick lie side by side on the picture, each with a margin
        q = min(3, int((hs[i] + 1e-6) / (LEN / 4)))
        for j in range(na):
            f = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][(j + 1) % na], rows[i][(j + 1) % na]))
            for l, (u, h) in zip(f.loops, ((j, hs[i]), (j, hs[i + 1]), (j + 1, hs[i + 1]), (j + 1, hs[i]))): l[uv].uv = ((q + .03 + .94 * u / na) / 4, .02 + .96 * (h - q * LEN / 4) / (LEN / 4))
    for ring, h in ((rows[0], 0.), (rows[-1], LEN)):
        c = bm.verts.new(sum((v.co for v in ring), Vector()) / na)
        for j in range(na):
            f = bm.faces.new((c, ring[j], ring[(j + 1) % na])); 
            for l in f.loops: l[uv].uv = (.03 / 4 + .2 * (j % 3) / na, .02) if h == 0 else ((3 + .03 + .2 * (j % 3) / na) / 4, .98)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return ob("staff" if not fine else "fine", bm)
def staff():
    cuts = [LEN / 4 * i for i in (1, 2, 3)]; low, high = stick(121, 16, False), stick(900, 72, True); p = three(high); cx, cz = axis(p[:, 1]); a = np.arctan2(p[:, 2] - cz, p[:, 0] - cx); kn = np.zeros(len(p)); core = np.zeros(len(p))
    for k, ka, kh, kr in KNOTS: da = (a - ka + math.pi) % (2 * math.pi) - math.pi; q = np.hypot((p[:, 1] - k) / kr * .75, da * .0155 / kr); kn = np.maximum(kn, np.exp(-((q - .62) / .20) ** 2)); core = np.maximum(core, np.exp(-(q / .40) ** 2))
    attr(high, "knot", kn); attr(high, "core", core); attr(high, "worn", np.exp(-np.abs((p[:, 1] - .99) / .17) ** 3)); attr(high, "foot", np.exp(-(p[:, 1] / .10) ** 2)); attr(high, "bark", sm(.20, .36, np.array([noise.noise(Vector((math.cos(t) * 1.3, h * 6.5, math.sin(t) * 1.3))) + .25 * noise.noise(Vector((math.cos(t) * 5, h * 40, math.sin(t) * 5))) for t, h in zip(a, p[:, 1])]) + .16 * (p[:, 1] < .7)))
    s = Nodes("olive"); g = s.stretch((1, 1, .045)); g2 = s.stretch((1, 1, .11)); n1, n2, n3, n4 = s.noise(70, 5, .6, g, 1.2), s.noise(330, 4, .65, g), s.noise(24, 5, .6, g2), s.noise(900, 3, .6, g2); worn, bark, foot = read(s, "worn"), read(s, "bark"), read(s, "foot")
    c = s.mix(s.step(.39, .60, n1), (.265, .165, .084), (.105, .056, .026)); c = s.mix(s.math("MULTIPLY", s.step(.42, .66, n3), .60), c, (.225, .175, .120)); c = s.mix(s.math("MULTIPLY", s.step(.51, .64, n2), .80), c, (.062, .032, .015)); c = s.mix(s.math("MULTIPLY", s.step(.54, .66, n4), .30), c, (.42, .29, .165))
    c = s.mix(s.math("MULTIPLY", read(s, "knot"), .80), c, (.060, .030, .014)); c = s.mix(s.math("MULTIPLY", read(s, "core"), .80), c, (.030, .017, .009)); c = s.mix(s.math("MULTIPLY", bark, .88), c, s.mix(s.step(.35, .65, s.noise(160, 4, .6, g2)), (.070, .050, .036), (.028, .020, .015))); c = s.mix(s.math("MULTIPLY", worn, .62), c, (.088, .040, .016)); c = s.mix(s.math("MULTIPLY", foot, .75), c, (.115, .085, .058))
    s.done(c, s.math("ADD", s.math("ADD", s.math("MULTIPLY", n1, .7), s.math("MULTIPLY", n2, .55)), s.math("MULTIPLY", bark, .55)), .0024); over(low, high, s, (1024, 1024), .66); act(low)
    # the cord: fourteen turns of twisted goat hair under the grip, tucked in, two ends left hanging
    r0, turns, top = .0170, 14, GRIP - .052; pts, step = [], 18; pitch = .0041; rng = np.random.default_rng(5); wob = rng.normal(0, .00035, turns * step + 1)
    for i in range(turns * step + 1): t = i / step; h = top - t * pitch + wob[i]; x, z = (float(v) for v in axis(h)); a = 2 * math.pi * t; pts.append((x + r0 * math.cos(a), h, z + r0 * math.sin(a)))
    def end(p, a, L, lean): x, h, z = p; o = np.array((math.cos(a), 0, math.sin(a))); side = np.array((-math.sin(a), 0, math.cos(a))); return [tuple(np.array(p) + o * (.0018 * math.sin(min(1, t * 3) * 1.57)) + side * lean * t * t + np.array((0, -L * t, 0)) + side * .003 * math.sin(t * 7)) for t in np.linspace(0, 1, 9)]
    last = pts[-1]; bits = [tube(pts, .00215, 6), tube([(last[0], last[1] + .062, last[2]), *[(last[0] + .0021, last[1] + .062 * (1 - t), last[2] + .0004) for t in np.linspace(.1, .9, 5)], last], .0020, 6)]
    for L, lean, da in ((.074, .012, .0), (.052, -.010, .25)): a = da; x, z = (float(v) for v in axis(last[1])); bits.append(tube(end((x + (r0 + .001) * math.cos(a), last[1] - .001, z + (r0 + .001) * math.sin(a)), a, L, lean), [*[.0019] * 7, .0027, .0011], 6))
    x, z = (float(v) for v in axis(last[1])); bits.append(ball(x + (r0 + .0022) * 1, last[1] + .001, z + .001, .0048, (.8, .85, 1.1)))
    cord = join("cord", *bits); p = three(cord); tw = .5 + .5 * np.sin(np.arange(len(p)) * 1.05 + p[:, 1] * 900); cx, cz = axis(p[:, 1]); deep = sm(.0150, .0186, np.hypot(p[:, 0] - cx, p[:, 2] - cz)); col = np.array((.135, .092, .056)) * ((.55 + .45 * tw) * (.35 + .75 * deep) * (1 + .25 * fb(p, 60)))[:, None]; a = cord.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[np.clip(col, 0, 1), np.ones(len(col))].astype(np.float32).ravel())
    m = bpy.data.materials.new("cord"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .95; v = m.node_tree.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"; m.node_tree.links.new(v.outputs[0], b.inputs["Base Color"]); cord.data.materials.clear(); cord.data.materials.append(m); cord.name = cord.data.name = "staff_cord"; cord.parent = low; return low, cord
def ball(x, y, z, r, s):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for v in bm.verts: v.co = B(x + v.co.x * r * s[0], y + v.co.z * r * s[1], z - v.co.y * r * s[2])
    return ob("b", bm)
def hand():
    D = np.load(NPZ); bm = bmesh.new(); high = bpy.data.meshes.new("hand_fine"); V = D["V"]; high.from_pydata(np.c_[V[:, 0], -V[:, 2], V[:, 1]].tolist(), [], D["F"].tolist()); high.update(); o = bpy.data.objects.new("hand_fine", high); col.objects.link(o); [setattr(p, "use_smooth", True) for p in high.polygons]; bm.free()
    for k in ("ao", "joint", "nail", "rim", "tip", "moon", "inner", "cloth", "s", "a"): attr(o, k, D[k].astype(float))
    ap(o, "SMOOTH", factor=.4, iterations=2); act(o); bpy.ops.object.duplicate(); low = C.view_layer.objects.active; low.name = low.data.name = "staff_hand"; ap(low, "DECIMATE", ratio=7600 / len(D["F"])); act(low); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004); bpy.ops.object.mode_set(mode="OBJECT")
    s = Nodes("skin"); A = {k: read(s, k) for k in ("ao", "joint", "nail", "rim", "tip", "moon", "inner", "cloth", "s", "a")}; n1, n2, n3 = s.noise(55, 4), s.noise(210, 4, .6), s.noise(900, 3, .7); vor = s.new("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vor.inputs["Scale"].default_value = 620; s.put(vor.inputs["Vector"], s.pos); pores = s.step(0, .16, vor.outputs[0])
    skin = s.mix(s.step(.3, .7, n1), (.262, .106, .050), (.215, .080, .036)); skin = s.mix(s.math("MULTIPLY", s.step(.45, .75, n2), .35), skin, (.29, .100, .052)); skin = s.mix(s.math("MULTIPLY", A["tip"], .45), skin, (.33, .115, .066)); skin = s.mix(s.math("MULTIPLY", A["joint"], .40), skin, (.185, .062, .030)); skin = s.mix(s.math("MULTIPLY", s.math("SUBTRACT", 1., pores), .16), skin, (.10, .035, .018))
    nail = s.mix(A["moon"], s.mix(s.step(.4, .7, n2), (.36, .170, .105), (.31, .135, .080)), (.40, .28, .185)); skin = s.mix(A["nail"], skin, nail); skin = s.mix(s.math("MULTIPLY", A["rim"], .62), skin, (.075, .032, .018))                    # earth under the nails and round them
    sn = lambda v, f: s.math("ADD", s.math("MULTIPLY", s.math("SINE", s.math("MULTIPLY", v, f)), .5), .5); warp = sn(s.math("ADD", A["s"], s.math("MULTIPLY", n1, .004)), 1750.); weft = sn(A["a"], 74.); chk = s.math("ABSOLUTE", s.math("SUBTRACT", warp, weft)); slub = s.noise(120, 4, .6, s.stretch((1, 1, 1)))
    wool = s.mix(s.step(.1, .9, chk), (.052, .030, .016), (.150, .092, .050)); wool = s.mix(s.math("MULTIPLY", s.step(.45, .75, slub), .5), wool, (.185, .125, .074)); wool = s.mix(s.math("MULTIPLY", s.step(.55, .8, n1), .35), wool, (.060, .036, .021)); wool = s.mix(s.math("MULTIPLY", A["inner"], .8), wool, (.018, .010, .006))
    c = s.mix(A["cloth"], skin, wool); c = s.mix(s.math("MULTIPLY", s.math("SUBTRACT", 1., A["ao"]), .80), c, (.020, .0075, .004)); ridge = s.math("MULTIPLY", s.math("SINE", s.math("MULTIPLY", s.noise(130, 2, .5), 60.)), A["joint"]); hs = s.math("ADD", s.math("MULTIPLY", pores, .10), s.math("ADD", s.math("MULTIPLY", n3, .08), s.math("MULTIPLY", ridge, .13))); hs = s.math("MULTIPLY", hs, s.math("SUBTRACT", 1., A["nail"])); hw = s.math("ADD", s.math("MULTIPLY", chk, .75), s.math("MULTIPLY", slub, .7))
    h = s.math("ADD", s.math("MULTIPLY", hs, s.math("SUBTRACT", 1., A["cloth"])), s.math("MULTIPLY", hw, A["cloth"])); s.done(c, h, .0017); return over(low, o, s, (1024, 1024), .70, .0022)
st, cord = staff(); x, z = (float(v) for v in axis(GRIP)); dx, dz = (float(v) for v in np.array(axis(GRIP + .03)) - np.array(axis(GRIP - .03))); hd = hand(); hd.location = B(x, GRIP, z); hd.rotation_mode = "QUATERNION"; hd.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(B(dx, .06, dz).normalized()); hd.parent = st; print("AT", x, z, dx, dz)
for o in (st, cord, hd): print("STAFF", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), [round(v, 3) for v in o.dimensions])
act(st, cord, hd); dst = os.environ.get("OUT") or f"{R}/public/world/things/staff.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=86, export_vertex_color="MATERIAL"); subprocess.run(["node", f"{HERE}/pack.mjs", dst], check=True); print("BYTES", os.path.getsize(dst))
