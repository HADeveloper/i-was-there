"""The newborn lamb carried in someone's arms, seen from half a metre: curled up, legs folded under, head turned to the one who holds it. Two sleeves hold it.
blender -b --factory-startup -P tools/world/things/held.py  ->  public/world/things/held.glb : skin, coat (what the fur stands on), eye, sleeves.
three's axes: x right, y up, z towards the viewer. Vertex colour alpha = length of the fur; uv = (how much it moves with the head, how much with the left ear)."""
import bpy, bmesh, os, math, sys, subprocess
import numpy as np
from mathutils import Vector, noise
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; col = C.scene.collection
B = lambda p: Vector((p[0], -p[2], p[1])); n_ = lambda v: v / np.linalg.norm(v); A = lambda *v: np.array(v, float)
def act(o): bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o
def ap(o, kind, **k):
    act(o); m = o.modifiers.new("m", kind); [setattr(m, a, b) for a, b in k.items()]; bpy.ops.object.modifier_apply(modifier="m")
# --- the head has its own axes: f along the muzzle, u up, s to the lamb's left
SK = A(-.112, .078, .060); f = n_(A(.40, -.36, .84)); s = n_(np.cross(A(0, 1, 0), f)); u = np.cross(f, s); hp = lambda t, side, up: SK + f * t + s * side + u * up
balls = []
def chain(pts, step=.3):
    for p, q in zip(pts, pts[1:]):
        p, q = np.array(p, float), np.array(q, float); n = max(2, int(np.linalg.norm(q[:3] - p[:3]) / (min(p[3], q[3]) * step))); balls.extend([p + (q - p) * i / n for i in range(n + 1)])
def H(t, side, up, r): return (*hp(t, side, up), r)
TR = [(.148, -.008, -.03, .066), (.10, .010, -.045, .078), (.03, .014, -.048, .078), (-.04, .010, -.036, .074), (-.095, .004, -.010, .062)]; chain(TR)          # trunk
chain([(-.095, .02, -.012, .058), (-.112, .05, .006, .047), (*hp(-.014, 0, -.004), .036)])                                                                 # neck
chain([H(-.004, 0, .004, .0355), H(.026, 0, .006, .031), H(.052, 0, 0, .0245), H(.078, 0, -.005, .0195), H(.094, 0, -.008, .0165)])                      # skull to nose
chain([H(.02, 0, -.018, .023), H(.055, 0, -.016, .0165), H(.084, 0, -.0175, .0125)])                                                                       # jaw
for k in (1, -1):
    chain([H(.012, k * .017, -.010, .0215), H(.042, k * .011, -.012, .0165), H(.07, k * .007, -.012, .0135)]); balls.append(np.array(H(.092, k * .0065, -.0065, .0105))); balls.append(np.array(H(.088, k * .006, -.014, .0105)))   # cheeks, nostril wings, lip
    chain([H(.018, k * .024, .020, .0085), H(.036, k * .0235, .0195, .0075), H(.048, k * .0195, .013, .006)])                                              # brow
chain([(-.085, -.028, .03, .034), (-.045, -.042, .066, .0225), (-.012, -.050, .088, .0155)]); chain([(-.012, -.050, .088, .0150), (-.052, -.058, .104, .0098), (-.092, -.064, .110, .0092), (-.100, -.066, .111, .0112), (-.117, -.070, .110, .0108)])     # near foreleg, folded under
chain([(-.115, -.035, .012, .030), (-.105, -.07, .050, .018)]); chain([(-.105, -.07, .050, .0145), (-.140, -.075, .046, .0095), (-.165, -.10, .042, .0105)])
chain([(.112, -.006, .005, .060), (.085, -.022, .036, .045), (.058, -.036, .058, .030)]); chain([(.058, -.036, .058, .026), (.115, -.046, .066, .0165), (.158, -.052, .058, .0125)]); chain([(.158, -.052, .058, .0125), (.110, -.066, .084, .0092), (.074, -.070, .094, .0090), (.066, -.071, .096, .0112), (.048, -.074, .098, .0108)])   # hind leg
chain([(.200, .012, -.03, .020), (.224, -.02, -.012, .018), (.228, -.062, .0, .014)])
bm = bmesh.new()
for x, y, z, r in balls: bmesh.ops.create_icosphere(bm, subdivisions=3 if r > .02 else 2, radius=r, matrix=__import__("mathutils").Matrix.Translation(B((x, y, z))))
# ears: soft leaves that hang out and down from behind the eyes
EB = {}
for k in (1, -1):
    P = [hp(-.004, k * .028, .014), hp(-.010, k * .050, .012), hp(-.010, k * .070, -.002), hp(-.004, k * .083, -.024), hp(.002, k * .088, -.045)]; P = [q + (f * .020 + u * .006) * (i / 4) ** 1.0 * (k > 0) for i, q in enumerate(P)]; EB[k] = P; n, m = 26, 13; G = []
    for i in range(n):
        t = i / (n - 1); q = t * 4; j = min(3, int(q)); w = q - j; p0, p1, p2, p3 = P[max(0, j - 1)], P[j], P[j + 1], P[min(4, j + 2)]; c = .5 * (2 * p1 + (p2 - p0) * w + (2 * p0 - 5 * p1 + 4 * p2 - p3) * w * w + (3 * p1 - p0 - 3 * p2 + p3) * w ** 3); d = n_(.5 * ((p2 - p0) + 2 * (2 * p0 - 5 * p1 + 4 * p2 - p3) * w + 3 * (3 * p1 - p0 - 3 * p2 + p3) * w * w))
        ac = n_(np.cross(d, f)); face = np.cross(ac, d) ; hw = .0185 * (math.sin(math.pi * min(1, (t * .90 + .10)) ** .85) ** .75 if t < 1 else .05) + .0015; G.append([bm.verts.new(B(c + ac * hw * math.sin(a) - face * hw * .75 * (1 - math.cos(a)) * (1 - .5 * t) * (1 if np.dot(face, f) < 0 else -1))) for a in np.linspace(-1.15, 1.15, m)])
    F = [bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])) for i in range(n - 1) for j in range(m - 1)]; bm.normal_update()
    r = bmesh.ops.solidify(bm, geom=F, thickness=.0042)
for k in (1, -1):                                                              # the rim of the eyelids
    e = hp(.0355, k * .0262, .0085); o = n_(s * k * .86 + f * .42 + u * .22); a1 = n_(f - o * np.dot(f, o)); a2 = np.cross(o, a1)
    for a in np.linspace(0, 2 * math.pi, 30, endpoint=False): bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.0027, matrix=__import__("mathutils").Matrix.Translation(B(e + o * .0034 + a1 * math.cos(a) * .0112 + a2 * math.sin(a) * .0088)))
me = bpy.data.meshes.new("skin"); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new("skin", me); col.objects.link(ob); ap(ob, "REMESH", mode="VOXEL", voxel_size=.00165); ap(ob, "CORRECTIVE_SMOOTH", factor=.5, iterations=5, use_only_smooth=True)
def seg(V, a, b): a, b = np.array(a), np.array(b); d = b - a; t = np.clip((V - a) @ d / (d @ d), 0, 1); return np.linalg.norm(V - a - t[:, None] * d, axis=1), t
def co(me): V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); return np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1).astype(float)
def put(me, V): me.vertices.foreach_set("co", np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).astype(np.float32).ravel()); me.update()
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def headco(V): D = V - SK; return D @ f, D @ s, D @ u
# trunk smoothing, so no ball shows
V = co(ob.data); t, sd, up = headco(V); vg = ob.vertex_groups.new(name="t"); hd = ss(t, -.03, .0) * (np.linalg.norm(V - SK, axis=1) < .13)
for i, w in enumerate((1 - hd) * ss(V[:, 1], -.045, -.02)): vg.add([i], float(w), "REPLACE")
ap(ob, "SMOOTH", factor=.5, iterations=40, vertex_group="t"); vg = ob.vertex_groups.get("t"); W = 1 - ss(V[:, 1], -.045, -.02)
for i, w in enumerate(np.where((W > 0) | ((t > .0) & (hd > .5)), .8, 0)): vg.add([i], float(w), "REPLACE")
ap(ob, "SMOOTH", factor=.5, iterations=5, vertex_group="t")
# --- nostrils, mouth, sockets
V = co(ob.data); t, sd, up = headco(V); N = np.empty(len(V) * 3, np.float32); ob.data.vertex_normals.foreach_get("vector", N); N = N.reshape(-1, 3); N = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1)
def marks(V):
    t, sd, up = headco(V); a = np.abs(sd); H3 = np.stack([t, a, up], 1); fr = t > .06
    no, k = seg(H3, (.108, .0040, -.0060), (.0985, .0118, .0010)); nost = np.where(fr, 1 - ss(no, .0016, .0040), 0)
    mo = np.min([seg(H3, p, q)[0] for p, q in zip([(.110, 0, -.0150), (.103, .010, -.0165), (.086, .0165, -.0170)], [(.103, .010, -.0165), (.086, .0165, -.0170), (.066, .0175, -.0125)])], 0); mouth = np.where(t > .055, 1 - ss(mo, .0006, .0024), 0)
    ph = np.where(fr & (up < -.004) & (up > -.0155), 1 - ss(a, .0004, .0018), 0); eye = np.linalg.norm(H3 - np.array([.0355, .0262, .0085]), axis=1); return nost, mouth, ph, eye
nost, mouth, ph, eye = marks(V); V -= N * (nost * .0042 + mouth * .0011 + ph * .0010)[:, None]; put(ob.data, V)
def paint(o):
    me = o.data; V = co(me); NN = np.empty(len(V) * 3, np.float32); me.vertex_normals.foreach_get('vector', NN); NN = NN.reshape(-1, 3); NN = np.stack([NN[:, 0], NN[:, 2], -NN[:, 1]], 1); t, sd, up = headco(V); nost, mouth, ph, eye = marks(V); hax, _ = seg(V, SK, hp(.095, 0, -.008)); inhead = ss(hax, .062, .046) * ss(t, -.03, -.01); trunk = np.min([seg(V, p[:3], q[:3])[0] - max(p[3], q[3]) for p, q in zip(TR, TR[1:])], 0); fz = np.array([noise.noise(Vector(p) * 60) for p in V])
    ear = np.min([seg(V, *q)[0] for k in (1, -1) for q in zip(EB[k][1:], EB[k][2:])], 0); isear = ss(ear, .024, .016) * (np.abs(sd) > .036) * ss(trunk, .004, .012); eL = np.min([seg(V, *q)[0] for q in zip(EB[1][1:], EB[1][2:])], 0); eu = np.where(sd > .034, ss(sd, .034, .052), 0) * ss(eL, .034, .022)
    muz = ss(t, .012, .050) * inhead * ss(np.abs(sd), .05, .035); hw = ss(t, -.050, -.012) * ss(np.linalg.norm(V - SK, axis=1), .15, .125) * ss(V[:, 2], .0, .03)
    legs = [((-.03, -.045, .078), (-.012, -.050, .088)), ((-.012, -.050, .088), (-.117, -.070, .110)), ((-.105, -.07, .050), (-.165, -.10, .042)), ((.125, -.046, .066), (.158, -.052, .058)), ((.158, -.052, .058), (.048, -.074, .098))]; lg = 1 - ss(np.min([seg(V, *q)[0] for q in legs], 0), .012, .021)
    hoof = np.max([1 - ss(np.linalg.norm(V - np.array(p), axis=1), 0.0128, .0170) for p in ((-.117, -.070, .110), (-.168, -.104, .042), (.046, -.074, .098))], 0)
    cap = ss(up, .012, .024) * ss(t, .040, .012); fur = np.clip(1 - muz * (1 - .45 * cap), 0, 1) * (1 - .82 * lg) * (1 - .86 * isear); fur = np.maximum(fur * (1 - isear * ss(NN @ f, -.2, .1)), .055) * (1 - isear * ss(NN @ f, -.05, .15)) * (1 - ss(t, .076, .094) * inhead) * ss(eye, .0105, .0165) * (1 - hoof)
    cream = np.array((.62, .52, .385)); tan = np.array((.40, .245, .14)); pink = np.array((.33, .165, .135)); dark = np.array((.035, .02, .016)); c = np.tile(cream, (len(V), 1)) * (1 + .10 * fz)[:, None]
    def mx(c, k, d): k = np.clip(k, 0, 1)[:, None]; return c * (1 - k) + d * k
    c = mx(c, muz * .42 + isear * .45 + lg * .40, tan); inner = isear * ss(NN @ f, .05, .35) ; c = mx(c, inner * .45, pink)
    c = mx(c, ss(t, .091, .106) * inhead * ss(up, -.020, -.010) * .9, np.array((.27, .150, .130))); c = mx(c, np.exp(-(eye / .0165) ** 4) * .72, np.array((.07, .040, .028))); c = mx(c, (np.maximum(nost, mouth * .55)), dark); c = mx(c, ph * .35, dark); c = mx(c, hoof, np.array((.10, .075, .055)))
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([c, fur[:, None]], 1).astype(np.float32).ravel()); me.color_attributes.active_color = ca
    uv = me.uv_layers.new(name="UVMap"); ix = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", ix); uv.data.foreach_set("uv", np.stack([hw, 1 - eu], 1)[ix].astype(np.float32).ravel()); [setattr(p, "use_smooth", True) for p in me.polygons]
def mat(o, name): m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .9; v = m.node_tree.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"; m.node_tree.links.new(v.outputs[0], b.inputs["Base Color"]); m.node_tree.links.new(v.outputs[1], b.inputs["Alpha"]); o.data.materials.append(m)
ap(ob, "TRIANGULATE"); V = co(ob.data); t, sd, up = headco(V); vg = ob.vertex_groups.get("t"); fine = np.maximum(ss(np.linalg.norm(V - hp(.05, 0, 0), axis=1), .085, .06), ss(V[:, 1], -.045, -.055) * .55)
for i, w in enumerate(fine): vg.add([i], float(w), "REPLACE")
coat = ob.copy(); coat.data = ob.data.copy(); coat.name = "coat"; col.objects.link(coat)
def thin(o, n, k): r = n / len(o.data.polygons); ap(o, "DECIMATE", ratio=r, vertex_group="t", vertex_group_factor=k, invert_vertex_group=True) if r < 1 else 0; o.vertex_groups.clear()
thin(ob, 30000, 4); ap(coat, "DECIMATE", ratio=8000 / len(coat.data.polygons)); coat.vertex_groups.clear(); paint(ob); paint(coat); mat(ob, "skin"); mat(coat, "coat")
bm = bmesh.new(); bm.from_mesh(coat.data); lay = bm.verts.layers.float_color["Color"]; bmesh.ops.delete(bm, geom=[q for q in bm.faces if max(v[lay][3] for v in q.verts) < .02], context="FACES"); bm.to_mesh(coat.data); bm.free()
eyes = []
for k in (1, -1):
    e = hp(.0355, k * .0262, .0085); o = n_(s * k * .86 + f * .42 + u * .22); a1 = n_(f - o * np.dot(f, o)); a2 = n_(np.cross(o, a1)); a2 = a2 if a2[1] > 0 else -a2
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1); q = C.object; r = .0110; P = np.array([v.co for v in q.data.vertices]); put(q.data, e - o * .0042 + (P[:, 2:3] * o + P[:, :1] * a1 + P[:, 1:2] * a2) * r); L = np.empty(len(q.data.loops), np.int32); q.data.loops.foreach_get("vertex_index", L); q.data.uv_layers[0].data.foreach_set("uv", np.stack([P[:, 0] * .5 + .5, 1 - (P[:, 1] * .5 + .5)], 1)[L].astype(np.float32).ravel()); bpy.ops.object.shade_smooth(); eyes.append(q)
act(eyes[0]); eyes[1].select_set(True); bpy.ops.object.join(); eye_ = C.object; eye_.name = eye_.data.name = "eye"; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT")
# --- sleeves: one arm under the chest and the other round the haunch
bm = bmesh.new(); cl = bm.verts.layers.float_color.new("Color")
def sleeve(P, seed):
    P = [np.array(p, float) for p in P]; n, m = 90, 40; rows = []
    for i in range(n):
        q = i / (n - 1) * (len(P) - 1); j = min(len(P) - 2, int(q)); w = q - j; p0, p1, p2, p3 = P[max(0, j - 1)], P[j], P[j + 1], P[min(len(P) - 1, j + 2)]; c = .5 * (2 * p1 + (p2 - p0) * w + (2 * p0 - 5 * p1 + 4 * p2 - p3) * w * w + (3 * p1 - p0 - 3 * p2 + p3) * w ** 3); d = n_((p2 - p0 + (p3 - p1 - p2 + p0) * w)[:3]); a = n_(np.cross(d, A(0, 1, 0))); b = np.cross(a, d); row = []
        for h in np.linspace(0, 2 * math.pi, m, endpoint=False):
            t = i / (n - 1); wr = math.sin(t * 46 + 2.2 * math.sin(h + seed) + 3 * noise.noise(Vector((t * 5, math.cos(h) * .8, math.sin(h) * .8 + seed)))) * (.35 + .65 * abs(noise.noise(Vector((t * 7 + seed, math.cos(h), math.sin(h)))))) ; big = noise.noise(Vector((t * 3 + seed, math.cos(h) * .9, math.sin(h) * .9)))
            r = c[3] * (1 + .085 * wr + .22 * big); hang = max(0, -math.sin(h)) * .014 * (1 + big); p = c[:3] + a * math.cos(h) * r + b * (math.sin(h) * r - hang); v = bm.verts.new(B(p)); k = .82 + .22 * wr + .2 * noise.noise(Vector(p) * 90); v[cl] = (.105 * k, .066 * k, .040 * k, 1); row.append(v)
        rows.append(row)
    for x, y in zip(rows, rows[1:]): [bm.faces.new((x[i], x[(i + 1) % m], y[(i + 1) % m], y[i])) for i in range(m)]
    for e, sg in ((rows[0], 1), (rows[-1], -1)): bm.faces.new(e if sg > 0 else e[::-1])
sleeve([(.40, -.27, .20, .062), (.27, -.150, .125, .054), (.13, -.108, .085, .047), (.0, -.100, .050, .043), (-.08, -.105, .02, .040)], 1.0); sleeve([(-.38, -.27, .22, .062), (-.26, -.170, .115, .054), (-.165, -.125, .02, .047), (-.05, -.115, -.05, .043), (.06, -.11, -.08, .040)], 5.0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("sleeves"); bm.to_mesh(me); bm.free(); sl = bpy.data.objects.new("sleeves", me); col.objects.link(sl); [setattr(p, "use_smooth", True) for p in me.polygons]; ap(sl, "TRIANGULATE"); ap(sl, "DECIMATE", ratio=.4); mat(sl, "sleeves")
bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in (ob, coat, eye_, sl)]
for o in (ob, coat, eye_, sl): print("HELD", o.name, len(o.data.polygons))
V = co(ob.data); d = np.linalg.norm(V - np.array((-.117, -.070, .110)), axis=1); ca = ob.data.color_attributes[0]; print('HELD hoof', ca.name, ca.domain, V[d.argmin()], d.min(), tuple(ca.data[int(d.argmin())].color), V.min(0), V.max(0))
for q in (-1, 1): print("HELD ear", q, EB[q][0], f)
dst = f"{R}/public/world/things/held.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_vertex_color="MATERIAL", export_animations=False); subprocess.run(["node", f"{R}/tools/world/things/pack.mjs", dst], check=True)
