"""The props seen from half a metre, in your own hands: the barley loaf and the cedar chest of myrrh (the child has his own file, child.py).
blender -b --factory-startup -P tools/world/things/close.py  ->  public/world/things/close.glb
Loaf and chest are modelled here and their colour and relief baked to one picture each (on the processor).
three's axes throughout: x right, y up, z towards the viewer."""
import bpy, bmesh, os, math, sys, subprocess
import numpy as np
from mathutils import Vector, noise
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; S = C.scene; col = S.collection; rng = np.random.default_rng(7)
B = lambda x, y, z: Vector((x, -z, y)); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def act(*o): bpy.ops.object.select_all(action="DESELECT"); [q.select_set(True) for q in o]; C.view_layer.objects.active = o[0]
def ob(name, bm): me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); col.objects.link(o); [setattr(p, "use_smooth", True) for p in me.polygons]; return o
def ap(o, kind, **k):
    act(o); m = o.modifiers.new("m", kind); [setattr(m, a, b) for a, b in k.items()]; bpy.ops.object.modifier_apply(modifier="m")
def join(name, *os_): act(*os_); bpy.ops.object.join() if len(os_) > 1 else None; o = C.view_layer.objects.active; o.name = o.data.name = name; return o
S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 12; S.render.bake.margin = 6
class Nodes:                                                               # a few lines of shader, written as sums
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.pos = s.new("ShaderNodeTexCoord").outputs["Object"]
    def new(s, k, **a): n = s.t.nodes.new(k); [setattr(n, x, y) for x, y in a.items()]; return n
    def put(s, sock, v): s.t.links.new(v, sock) if hasattr(v, "is_output") else setattr(sock, "default_value", v)
    def math(s, op, a, b=0., clamp=False): n = s.new("ShaderNodeMath", operation=op, use_clamp=clamp); s.put(n.inputs[0], a); s.put(n.inputs[1], b); return n.outputs[0]
    def stretch(s, v): n = s.new("ShaderNodeMapping"); s.put(n.inputs[0], s.pos); n.inputs["Scale"].default_value = v; return n.outputs[0]
    def noise(s, scale, detail=5, rough=.55, at=None, warp=0.): n = s.new("ShaderNodeTexNoise"); s.put(n.inputs["Vector"], at or s.pos); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough; n.inputs["Distortion"].default_value = warp; return n.outputs[0]
    def step(s, a, b, x): n = s.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); s.put(n.inputs[0], x); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return n.outputs[0]
    def mix(s, f, a, b): n = s.new("ShaderNodeMix", data_type="RGBA"); s.put(n.inputs[0], f); s.put(n.inputs[6], a if hasattr(a, "is_output") else (*a, 1)); s.put(n.inputs[7], b if hasattr(b, "is_output") else (*b, 1)); return n.outputs[2]
    def edge(s, r): g, b, d = s.new("ShaderNodeNewGeometry"), s.new("ShaderNodeBevel"), s.new("ShaderNodeVectorMath", operation="DOT_PRODUCT"); b.samples = 8; b.inputs[0].default_value = r; s.t.links.new(g.outputs["Normal"], d.inputs[0]); s.t.links.new(b.outputs[0], d.inputs[1]); return s.math("SUBTRACT", 1., d.outputs["Value"])
    def xyz(s): n = s.new("ShaderNodeSeparateXYZ"); s.put(n.inputs[0], s.pos); return n.outputs
    def image(s, arr, name, sx, sy):                                         # a drawn height map laid flat over x and depth
        h, w = arr.shape; im = bpy.data.images.new(name, w, h, float_buffer=True, is_data=True); im.pixels.foreach_set(np.repeat(arr[::-1].ravel()[:, None], 4, 1).astype(np.float32).ravel()); im.update(); X = s.xyz(); c = s.new("ShaderNodeCombineXYZ"); s.put(c.inputs[0], s.math("ADD", s.math("DIVIDE", X[0], sx), .5)); s.put(c.inputs[1], s.math("ADD", s.math("DIVIDE", X[1], sy), .5)); n = s.new("ShaderNodeTexImage", image=im, extension="EXTEND"); s.put(n.inputs[0], c.outputs[0]); return n.outputs[0]
    def done(s, colour, height, depth):
        s.out = s.new("ShaderNodeOutputMaterial"); s.em = s.new("ShaderNodeEmission"); s.put(s.em.inputs[0], colour); s.bs = s.new("ShaderNodeBsdfDiffuse"); b = s.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 1; b.inputs["Distance"].default_value = depth; s.put(b.inputs["Height"], height); s.put(s.bs.inputs["Normal"], b.outputs[0]); s.target = s.new("ShaderNodeTexImage"); s.t.nodes.active = s.target; return s.m
def bake(o, mats, size, looks):
    act(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.1, island_margin=.006); bpy.ops.object.mode_set(mode="OBJECT"); im = {}
    for k, kind in (("c", "EMIT"), ("n", "NORMAL")):
        i = im[k] = bpy.data.images.new(f"{o.name}_{k}", size, size, is_data=k == "n")
        for n in mats: n.target.image = i; n.t.links.new((n.em if k == "c" else n.bs).outputs[0], n.out.inputs[0])
        act(o); bpy.ops.object.bake(type=kind); i.pack()
    for j, (n, (rough, metal)) in enumerate(zip(mats, looks)):
        m = bpy.data.materials.new(f"{o.name}{j}"); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; a = t.nodes.new("ShaderNodeTexImage"); a.image = im["c"]; t.links.new(a.outputs[0], b.inputs["Base Color"]); a = t.nodes.new("ShaderNodeTexImage"); a.image = im["n"]; q = t.nodes.new("ShaderNodeNormalMap"); t.links.new(a.outputs[0], q.inputs["Color"]); t.links.new(q.outputs[0], b.inputs["Normal"]); o.data.materials[j] = m
    return o

# --- a flat round barley loaf, torn from the oven wall: thin, blistered, scorched where it stood up, floury
def loaf():
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
    for v in bm.verts:
        d = v.co.normalized(); a = math.atan2(d.y, d.x); q = math.hypot(d.x, d.y); q = q ** .72; rim = 1 + .045 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, 2))) + .02 * noise.noise(Vector((math.cos(a) * 4, math.sin(a) * 4, 5))); x, y = math.cos(a) * q * .102 * rim, math.sin(a) * q * .098 * rim
        up = d.z > 0; t = (.0105 if up else .006) * abs(d.z) ** .55; bl = max(0, noise.noise(Vector((x, y, 0)) * 42 + Vector((3, 1, 0)))) ** 1.3 * .010 * (1 - q ** 5); wave = .004 * noise.noise(Vector((x, y, 4)) * 11) + .0045 * q ** 4 * (.5 + noise.noise(Vector((x, y, 9)) * 9)); v.co = Vector((x, y, .008 + (t + bl if up else -t) + wave))
    o = ob("loaf", bm); s = Nodes("loaf"); n1, n2, n3, n4 = s.noise(24, 6), s.noise(75, 6, .62), s.noise(260, 4, .7), s.noise(38, 3, .5)
    c = s.mix(s.step(.30, .70, n1), (.43, .215, .066), (.22, .088, .024)); c = s.mix(s.step(.45, .75, n2), c, (.27, .115, .035)); c = s.mix(s.math("MULTIPLY", s.step(.50, .66, n4), .85), c, (.105, .040, .014))
    char = s.step(.63, .72, s.math("ADD", n4, s.math("MULTIPLY", s.math("SUBTRACT", n2, .5), .35))); c = s.mix(s.math("MULTIPLY", char, .93), c, (.022, .013, .009))
    fl = s.math("MULTIPLY", s.step(.50, .66, s.noise(17, 5, .6, warp=.4)), s.step(.42, .62, n3)); c = s.mix(s.math("MULTIPLY", fl, .62), c, (.66, .52, .34)); c = s.mix(s.math("MULTIPLY", s.step(.70, .76, n3), .7), c, (.16, .07, .025))
    s.done(c, s.math("ADD", s.math("MULTIPLY", n2, .8), s.math("MULTIPLY", n3, .35)), .0035); o.data.materials.append(s.m); return bake(o, [s], 1024, [(.96, 0)])

# --- a small cedar chest: bronze corners and straps, a hasp, a rose and two palms cut into the lid
def relief(W, H, X, Y):                                                      # height drawn over the lid, 0 cut away .. 1 left standing; metres
    e = np.minimum(X / 2 - np.abs(W), Y / 2 - np.abs(H)); h = np.ones_like(W); h -= .8 * (sm(.0125, .0135, e) - sm(.0145, .0155, e)); h -= .8 * (sm(.0255, .0265, e) - sm(.0275, .0285, e))
    along = np.where(X / 2 - np.abs(W) < Y / 2 - np.abs(H), H, W); band = (e > .0155) & (e < .0255); k = np.abs(((along / .0100 + .5) % 1) - .5) * 2; m = np.abs((e - .0205) / .0050); h = np.where(band, 1 - .85 * sm(.08, -.08, np.abs(k + m - 1) - .22) * 1., h)
    inside = e > .0285; f = np.zeros_like(W); r, a = np.hypot(W, H), np.arctan2(H, W); pet = .030 * (.50 + .50 * np.abs(np.cos(a * 4))) ** .6; f = np.maximum(f, sm(.0010, -.0010, r - pet) * (1 - .7 * sm(.0009, .0003, np.abs(np.sin(a * 4)) * r / 4))); f *= 1 - .8 * (sm(.0065, .0072, r) - sm(.0082, .0090, r)); f = np.maximum(f, sm(.0344, .0338, r) * sm(.0318, .0324, r))
    for s in (-1, 1):
        x, y = (W - s * .066), H + .026; f = np.maximum(f, sm(.0006, -.0006, np.abs(x) - .0022 + y * .02) * (y > 0) * (y < .036) * (.55 + .45 * (np.sin(y * 1900) > -.4)))
        for q in np.linspace(-1.9, 1.9, 9):
            L = .026 - .003 * abs(q); t = np.linspace(0, 1, 14); px = np.sin(q) * L * t; py = .036 + np.cos(q) * L * t * .75 - .010 * t * t * abs(math.sin(q)); d = np.min(np.hypot(x[..., None] - px, y[..., None] - py) + .0012 * np.abs(t - .45), -1) if False else np.min([np.hypot(x - a_, y - b_) + .0016 * abs(c_ - .45) for a_, b_, c_ in zip(px, py, t)], 0); f = np.maximum(f, sm(.0024, .0014, d))
    return np.where(inside, .12 + .88 * f, h)
def slab(x, y, z, w, h, d, bev, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = B(x + v.co.x * w, y + v.co.z * h, z - v.co.y * d)
    bmesh.ops.bevel(bm, geom=bm.edges, offset=bev, segments=seg, profile=.6, affect="EDGES"); return ob("s", bm)
def tube(pts, r, n=8):
    bm = bmesh.new(); P = [np.array(p, float) for p in pts]; rs = []; up = None
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d) + 1e-12; u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)) if up is None else up - d * np.dot(up, d); u /= np.linalg.norm(u) + 1e-12; up = u; w = np.cross(d, u); k = r[i] if hasattr(r, "__len__") else r; rs.append([bm.verts.new(B(*(p + k * (u * math.cos(t) + w * math.sin(t))))) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    for a, b in zip(rs, rs[1:]): [bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n])) for i in range(n)]
    bm.faces.new(rs[0]); bm.faces.new(rs[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return ob("t", bm)
def chest():
    W, D, H, L = .250, .160, .088, .030; wood = [slab(0, .004, 0, W + .010, .008, D + .010, .0022), slab(0, .008 + H / 2, 0, W, H, D, .0022), slab(0, .0975 + L / 2, 0, W + .008, L, D + .008, .0045, 4)]; top = .0975 + L; gap = slab(0, .0967, 0, W - .006, .004, D - .006, .0005, 1)
    br = []
    for sx in (1, -1):
        for sz in (1, -1):
            br += [slab(sx * (W / 2 - .0135), .008 + .0145, sz * (D / 2 - .0135), .030, .030, .030, .0012, 2), slab(sx * (W / 2 - .0105), top - .0095, sz * (D / 2 - .0105), .032, .022, .032, .0030, 3)]
            for (dx, dy, dz) in ((.0205, .0225, .0016), (.0016, .0225, .0205), (.008, .0225, .0016), (.0016, .0225, .008)): br.append(ball(sx * (W / 2 - dx + (.0010 if dx < .002 else 0)), dy + .004, sz * (D / 2 - dz + (.0010 if dz < .002 else 0)), .0022))
        br += [slab(sx * .070, top - .004, -D / 2 + .012, .013, .011, .040, .0010, 2), slab(sx * .070, .075, -D / 2 - .0008, .013, .060, .003, .0008, 2), tube([(sx * .070 - .009, .0965, -D / 2 - .004), (sx * .070 + .009, .0965, -D / 2 - .004)], .0040, 10)]
        br += [tube([(sx * (W / 2 + .004), .066 - .014 * math.sin(t) - .001, .020 * math.cos(t)) for t in np.linspace(0, math.pi, 13)], .0022), *[ball(sx * (W / 2 + .001), .066, k * .020, .0052) for k in (1, -1)]]
    z = D / 2; br += [slab(0, .074, z + .0004, .034, .036, .003, .0010, 2), slab(0, .1035, z + .0056, .019, .046, .0030, .0010, 2), slab(0, top - .0005, z - .003, .019, .0035, .022, .0010, 2), tube([(.0068 * math.cos(t), .078 + .0068 * math.sin(t), z + .0072) for t in np.linspace(.0, 2 * math.pi, 15)], .0014, 7), tube([(-.0125, .078, z + .0085), (.0135, .078, z + .0085)], [.0020, .0016], 8), *[ball(s * .013, y, z + .0018, .0020) for s in (1, -1) for y in (.061, .087)]]
    n = Nodes("cedar"); g = n.stretch((1.2, 14, 14)); X = n.xyz(); a, b, big = n.noise(9, 7, .6, g, .8), n.noise(42, 5, .7, g), n.noise(16, 4); lid = n.step(.0975 + L - .003, .0975 + L - .0012, X[2]); gy, gx = np.mgrid[0:1024, 0:1536]; rel = relief((gx / 1535 - .5) * (W + .008), -(gy / 1023 - .5) * (D + .008), W + .008, D + .008).astype(np.float32); hi = n.math("ADD", n.math("MULTIPLY", lid, n.image(rel, "relief", W + .008, D + .008)), n.math("SUBTRACT", 1., lid))
    c = n.mix(n.step(.32, .68, a), (.24, .085, .035), (.115, .036, .016)); c = n.mix(n.math("MULTIPLY", n.step(.55, .72, b), .6), c, (.055, .018, .009)); c = n.mix(n.math("MULTIPLY", n.step(.50, .75, big), .35), c, (.33, .15, .07)); c = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", 1., hi), .80), c, (.028, .011, .006))
    wear = n.math("MULTIPLY", n.step(.012, .10, n.math("ADD", n.edge(.0045), n.math("MULTIPLY", n.math("SUBTRACT", big, .5), .10))), .75); c = n.mix(wear, c, (.42, .235, .125)); n.done(c, n.math("ADD", n.math("MULTIPLY", hi, 1.), n.math("ADD", n.math("MULTIPLY", b, .10), n.math("MULTIPLY", a, .10))), .0028)
    m = Nodes("bronze"); d, e, f = m.noise(60, 5, .6), m.noise(210, 4, .6), m.noise(28, 4); c = m.mix(m.step(.3, .7, d), (.30, .165, .060), (.19, .095, .036)); c = m.mix(m.math("MULTIPLY", m.step(.54, .70, f), .55), c, (.085, .105, .070)); c = m.mix(m.math("MULTIPLY", m.step(.012, .09, m.edge(.0022)), .7), c, (.52, .32, .13)); c = m.mix(m.math("MULTIPLY", m.step(.60, .70, e), .5), c, (.07, .04, .02)); m.done(c, m.math("ADD", d, m.math("MULTIPLY", e, .5)), .0007)
    for o in wood + [gap]: o.data.materials.append(n.m); o.data.materials.append(m.m)
    for o in br: o.data.materials.append(n.m); o.data.materials.append(m.m); o.data.polygons.foreach_set("material_index", [1] * len(o.data.polygons))
    return bake(join("chest", *wood, gap, *br), [n, m], 1024, [(.72, 0), (.46, .55)])
want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; out = [f() for f in (loaf, chest) if not want or f.__name__ in want]
for o in out: ap(o, "TRIANGULATE"); print("CLOSE", o.name, len(o.data.polygons), [round(x, 3) for x in o.dimensions])
act(*out); dst = os.environ.get("OUT") or f"{R}/public/world/things/close.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=88, export_vertex_color="MATERIAL")
subprocess.run(["node", f"{R}/tools/world/things/pack.mjs", dst], check=True)
