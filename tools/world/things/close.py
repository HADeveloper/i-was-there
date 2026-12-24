"""The props seen from half a metre, in your own hands or on Mary's lap: the barley loaf, the cedar chest of myrrh, the small child.
blender -b --factory-startup -P tools/world/things/close.py  ->  public/world/things/close.glb
Loaf and chest are modelled here and their colour and relief baked to one picture each (on the processor); the child is painted point by point.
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
def ball(x, y, z, r, s=(1, 1, 1), sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts: v.co = B(x + v.co.x * r * s[0], y + v.co.z * r * s[1], z - v.co.y * r * s[2])
    return ob("b", bm)

# --- the young child, not yet two, sitting on his mother's lap in a small linen tunic
def lumps(chains, vox, it=6):
    bm = bmesh.new()
    for pts in chains:
        for p, q in zip(pts, pts[1:]):
            p, q = np.array(p, float), np.array(q, float); k = max(1, int(np.linalg.norm(q[:3] - p[:3]) / (min(p[3], q[3]) * .35)))
            for i in range(k + 1):
                c = p + (q - p) * i / k
                for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=c[3])["verts"]: v.co += B(*c[:3])
    o = ob("l", bm); ap(o, "REMESH", mode="VOXEL", voxel_size=vox); ap(o, "SMOOTH", factor=.5, iterations=it); [setattr(p, "use_smooth", True) for p in o.data.polygons]; return o
def three(o): v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); return np.c_[v[:, 0], v[:, 2], -v[:, 1]]
def dye(o, c): a = o.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[np.clip(c, 0, 1), np.ones(len(c))].astype(np.float32).ravel()); return o
fb = lambda p, s, o=4: np.array([noise.fractal(Vector(q) * s, 1, 2, o) for q in p])
SKIN = np.array((.50, .285, .175)); HC = np.array((0, .378, .012))
EYE = {}
def head():
    nr, ns = 84, 144; th = np.concatenate([np.linspace(.004, 1.05, 62), np.linspace(1.05, math.pi - .01, nr - 61)[1:]]); T, A = np.meshgrid(th, np.linspace(0, 2 * math.pi, ns, endpoint=False), indexing="ij"); d = np.stack([np.sin(T) * np.cos(A), np.sin(T) * np.sin(A), np.cos(T)], -1).reshape(-1, 3)
    def ell(c, r): c, r = np.array(c), np.array(r); a = ((d / r) ** 2).sum(1); b = (d * c / r ** 2).sum(1); return (b + np.sqrt(np.maximum(b * b - a * (((c / r) ** 2).sum() - 1), 1e-9))) / a
    k = 130; r = np.log(np.exp(k * ell((0, .018, -.012), (.0675, .072, .082))) + np.exp(k * ell((0, -.032, .018), (.0560, .0490, .0525))) + np.exp(k * ell((0, -.004, .018), (.0605, .060, .053)))) / k - .0035; p = d * r[:, None]; x, y = p[:, 0], p[:, 1]; front = sm(.0, .035, p[:, 2]); g = lambda cx, cy, sx, sy: np.exp(-((np.abs(x) - cx) / sx) ** 2 - ((y - cy) / sy) ** 2) if cx else np.exp(-(x / sx) ** 2 - ((y - cy) / sy) ** 2)
    ex, ey = .0250, -.0085; z = .003 * g(0, .040, .045, .030) - .0078 * g(ex, ey + .001, .0155, .0115) + .0022 * g(.024, .0125, .017, .006) + .0030 * g(0, -.010, .0065, .016) + .0045 * g(0, -.024, .0062, .011) + .0098 * g(0, -.0325, .0076, .0066) + .0055 * g(.0088, -.0350, .0046, .0046) - .0045 * g(.0046, -.0400, .0026, .0017) + .0085 * g(.034, -.038, .019, .017) - .0020 * g(.0195, -.047, .0060, .0100) * 0
    ly = -.0545 + 6 * x * x; z += .0030 * g(0, -.0545, .017, .011) + .0032 * np.exp(-(x / .0135) ** 4 - ((y - ly - .0034 + .0010 * np.exp(-(x / .0028) ** 2)) / .0027) ** 2) + .0040 * np.exp(-(x / .0115) ** 4 - ((y - ly + .0040) / .0033) ** 2) - .0034 * np.exp(-(x / .0155) ** 4 - ((y - ly) / .0011) ** 2) - .0012 * g(0, -.0465, .0022, .0045) - .0026 * g(0, -.0655, .011, .0035) + .0050 * g(0, -.0745, .0125, .0085) - .0018 * g(.0168, -.0540, .0028, .0035); p[:, 2] += z * front
    # eyes: the lids are drawn over a ball that sits behind them
    Rb = .0106; ax = np.abs(x) - ex; i0 = np.argmin((p[:, 0] - ex) ** 2 + (y - ey) ** 2 + 9 * (p[:, 2] < 0)); cz = p[i0, 2] - Rb + .0012; rr = ax ** 2 + (y - ey) ** 2; tilt = ey + .035 * ax; u = np.clip(1 - (ax / .0101) ** 2, 0, 1); hi, lo = .0041 * u ** .66, .0032 * u ** .85; ins = np.where(np.abs(ax) < .0101, np.minimum(tilt + hi - y, y - tilt + lo), -np.hypot(np.abs(ax) - .0101, y - tilt)); ins = np.where(p[:, 2] < 0, -1, ins); lid = np.where(rr < (Rb + .0016) ** 2, cz + np.sqrt(np.maximum((Rb + .0014) ** 2 - rr, 0)), -1); near = np.exp(-np.maximum(-ins, 0) / .0055); out = ins <= 0
    p[:, 2] = np.where(out & (p[:, 2] > 0), np.maximum(p[:, 2], lid * near + p[:, 2] * (1 - near)) - .0011 * np.exp(-((y - tilt - hi - .0030) / .0009) ** 2) * (np.abs(ax) < .012), p[:, 2]); p[:, 2] = np.where(~out, cz + np.sqrt(np.maximum(Rb ** 2 - rr, 0)) - .0022 * sm(0, .0008, ins) + .0010 * (1 - sm(0, .0008, ins)), p[:, 2])
    c = np.tile(SKIN, (len(p), 1)); fr = front[:, None]; mixc = lambda c, q, w: c * (1 - (w * front)[:, None]) + np.array(q) * (w * front)[:, None]
    mott = fb(p, 55, 3); c *= 1 + (.13 * fb(p, 30) + .06 * fb(p, 210, 2))[:, None] * np.array((1, 1.05, 1.1)); c = c * (1 + np.array((.05, -.06, -.07)) * mott[:, None]); c = mixc(c, (.43, .27, .175), .35 * g(0, -.052, .026, .016)); c = mixc(c, (.55, .33, .20), .30 * g(0, .040, .035, .025)); c = mixc(c, (.58, .235, .155), np.clip(.55 + .35 * mott, 0, 1) * g(.034, -.036, .018, .014)); c = mixc(c, (.58, .25, .17), .45 * g(0, -.034, .008, .007)); c = mixc(c, (.40, .20, .13), .40 * g(ex, ey - .001, .016, .010)); lipw = np.maximum(np.exp(-(x / .0125) ** 4 - ((y - ly - .0030) / .0024) ** 4), np.exp(-(x / .0112) ** 4 - ((y - ly + .0040) / .0032) ** 4)); c = mixc(c, (.47, .175, .130), .66 * lipw); c = mixc(c, (.20, .05, .04), .85 * np.exp(-(x / .0145) ** 4 - ((y - ly) / .0009) ** 2)); c = mixc(c, (.16, .06, .04), .8 * g(.0046, -.0402, .0021, .0014)); c = mixc(c, (.045, .024, .016), .80 * np.exp(-np.maximum(-ins, 0) / .0010) * (y > tilt) + .45 * np.exp(-np.maximum(-ins, 0) / .0006) * (y <= tilt)); c = mixc(c, (.34, .17, .11), .5 * np.exp(-((y - tilt - hi - .0030) / .0010) ** 2) * (np.abs(ax) < .012))
    by = ey + .0165 + .0022 * np.sin(np.clip((ax + .016) / .030, 0, 1) * math.pi) - .0015 * sm(.0, .014, ax); brow = np.exp(-((y - by) / (.0027 - .0010 * sm(-.004, .015, ax))) ** 2) * sm(-.0155, -.009, ax) * sm(.0165, .008, ax); c = mixc(c, (.085, .045, .026), .40 * brow * (.70 + .6 * fb(p * np.array((1, .3, 1)), 420, 2)))
    line = .050 - .10 * np.maximum(0, np.abs(x) - .030) - 1.1 * np.maximum(0, np.abs(x) - .046) - .6 * np.maximum(0, .02 - p[:, 2]) * (np.abs(x) > .045) + .003 * fb(p, 90); hairy = sm(-.004, .003, y - line) * (y > -.045); hairy = np.maximum(hairy, sm(.012, -.004, p[:, 2]) * sm(-.050, -.040, y)); c = c * (1 - hairy[:, None]) + np.array((.016, .009, .006)) * hairy[:, None]
    p += d * (hairy * .0060)[:, None]
    bm = bmesh.new(); V = [bm.verts.new(B(*q)) for q in p + HC]
    for i in range(nr - 1):
        for j in range(ns): a, b = i * ns + j, i * ns + (j + 1) % ns; bm.faces.new((V[a], V[a + ns], V[b + ns], V[b]))
    bm.faces.new(V[:ns]); bm.faces.new(V[-ns:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = dye(ob("head", bm), c); eyes = []
    for s in (1, -1):
        e = ball(s * ex, ey + HC[1], cz + HC[2], Rb, sub=5); act(e); eb = bmesh.new(); eb.from_mesh(e.data); bmesh.ops.delete(eb, geom=[v for v in eb.verts if -v.co.y < cz + HC[2] + Rb * .45], context='VERTS'); eb.to_mesh(e.data); eb.free(); q = three(e) - np.array((s * ex, ey + HC[1], cz + HC[2])); q /= Rb; g0 = np.array((-s * .02, 0, 1)); g0 /= np.linalg.norm(g0); a = np.arccos(np.clip(q @ g0, -1, 1)) * Rb; w = np.tile(np.array((.54, .48, .43)), (len(q), 1)); iris = np.array((.115, .052, .022)) * (.75 + .5 * sm(.0016, .0047, a))[:, None]; k1 = sm(.0058, .0051, a)[:, None]; w = w * (1 - k1) + iris * k1; k1 = np.exp(-((a - .0054) / .0006) ** 2)[:, None] * .8; w = w * (1 - k1) + np.array((.03, .015, .01)) * k1; k1 = sm(.0026, .0021, a)[:, None]; w = w * (1 - k1) + .004 * k1; w *= (.30 + .70 * sm(.0050, .0010, q[:, 1] * Rb))[:, None]; eyes.append(dye(e, w))
    # hair: short soft ringlets, each a small tapering coil rooted on the scalp
    pts = p[(hairy > .7)]; pick = [int(np.argmax(pts[:, 1]))]; far = np.linalg.norm(pts - pts[pick[0]], axis=1)       # evenly over the scalp: each new one where the gap is widest
    while len(pick) < 250: i = int(np.argmax(far)); pick.append(i); far = np.minimum(far, np.linalg.norm(pts - pts[i], axis=1))
    coils, cols = [], []
    for i in pick:
        q = pts[i]; n = q - np.array((0, .005, -.01)); n /= np.linalg.norm(n); down = np.array((0, -1., .25 * (q[2] > .02))) + rng.normal(0, .45, 3); t = down - n * np.dot(down, n); t /= np.linalg.norm(t) + 1e-9; b = np.cross(n, t); L = rng.uniform(.018, .028); rad = rng.uniform(.0042, .0060); turn = rng.uniform(.95, 1.25) * rng.choice((1, -1)); ph = rng.uniform(0, 6.28); P = []
        for k in np.linspace(0, 1, 6): a = ph + turn * 2 * math.pi * k; P.append(q + n * (.0015 + .0050 * math.sin(k * 2.6) + rad * .55 * (1 + math.sin(a))) + b * rad * math.cos(a) + t * L * k)
        # three sides, five rings and a tip: 27 triangles a ringlet, open at the root where the scalp hides it
        P = np.array(P) + HC; bm = bmesh.new(); rows = []; u = n
        for i in range(5):
            f = P[i + 1] - P[max(0, i - 1)]; f /= np.linalg.norm(f); u = u - f * np.dot(u, f); u /= np.linalg.norm(u); w = np.cross(f, u); R0 = .0060 * (1 - .62 * (i / 5) ** 2); rows.append([bm.verts.new(B(*(P[i] + R0 * (u * math.cos(h) + w * math.sin(h))))) for h in (0, 2.0944, 4.1888)])
        tip = bm.verts.new(B(*P[5]))
        for i in range(4): [bm.faces.new((rows[i][j], rows[i][(j + 1) % 3], rows[i + 1][(j + 1) % 3], rows[i + 1][j])) for j in range(3)]
        [bm.faces.new((rows[4][j], rows[4][(j + 1) % 3], tip)) for j in range(3)]; o2 = ob("curl", bm); shade = rng.uniform(.6, 1.5); kk = np.append(np.repeat(np.linspace(0, .8, 5), 3), 1); dye(o2, np.array((.024, .0125, .0075))[None] * shade * (.55 + .85 * kk)[:, None]); coils.append(o2)
    # under them a coarse cap of the same dull hair, so that no shine of skin shows between two curls
    G, H = (p + d * .0020 + HC).reshape(nr, ns, 3), hairy.reshape(nr, ns); bm = bmesh.new(); ri, ci = [*range(20, 62, 6), *range(62, nr - 1, 2), nr - 1], list(range(0, ns, 6)); V = {(i, j): bm.verts.new(B(*G[i, j])) for i in ri for j in ci}
    for i, i2 in zip(ri, ri[1:]):
        for j in ci:
            j2 = (j + 6) % ns
            if min(H[i, j], H[i2, j], H[i, j2], H[i2, j2]) > .9: bm.faces.new((V[i, j], V[i2, j], V[i2, j2], V[i, j2]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); cap = ob("cap", bm); dye(cap, np.tile((.013, .0072, .0046), (len(cap.data.vertices), 1))); coils.append(cap); print("CAP", len(cap.data.polygons) * 2)
    print("CURLS", len(coils)); ears = []
    for s in (1, -1):
        e = ball(s * .0655, HC[1] - .016, HC[2] - .012, 1, (.0065, .0165, .0105), 4); q = three(e); r = q - np.array((s * .0655, HC[1] - .016, HC[2] - .012)); dent = np.exp(-(r[:, 1] / .0095) ** 2 - ((r[:, 2] - .001) / .0055) ** 2) * (r[:, 0] * s > 0); q[:, 0] -= s * dent * .0055; q[:, 0] += s * np.maximum(0, -r[:, 2]) * .45; [setattr(v, "co", B(*a)) for v, a in zip(e.data.vertices, q)]; ears.append(dye(e, SKIN * (1 - .45 * dent)[:, None] * np.array((1.08, .92, .9))))
    EYE.update({s: np.array((s * ex, ey + HC[1], cz + HC[2])) for s in (1, -1)}); return [o, *ears], eyes, coils
def child():
    face, eyes, hair = head()
    tun = lumps([[(0, .07, -.01, .085), (0, .16, -.008, .078), (0, .235, -.006, .060), (0, .268, -.004, .040)], *[[(s * .050, .255, -.004, .032), (s * .088, .215, .012, .034), (s * .100, .165, .045, .034)] for s in (1, -1)], *[[(s * .040, .055, .02, .060), (s * .060, .062, .09, .053), (s * .066, .052, .140, .050)] for s in (1, -1)], [(0, .05, .03, .055), (0, .05, .12, .046)]], .0055, 12); p = three(tun); n = np.array([v.normal[:] for v in tun.data.vertices]); fold = np.sin(p[:, 0] * 120 + 3 * fb(p, 9, 2) + p[:, 1] * 22) * sm(.25, .10, p[:, 1]) + .7 * np.sin((p[:, 1] * 95 + np.abs(p[:, 0]) * 70) + 4 * fb(p, 12, 2)); amt = .0022 * fold + .0012 * fb(p, 18, 2)
    neck = np.hypot(p[:, 0], (p[:, 2] + .001) * 1.05); top = (p[:, 1] > .262) & (neck < .040)
    for v, a, k in zip(tun.data.vertices, n, amt): v.co += Vector(a) * float(k)
    w = .5 + .5 * np.sin(p[:, 0] * 2100) * np.sin((p[:, 1] + p[:, 2]) * 2100); lin = np.array((.56, .47, .34))[None] * (.86 + .16 * w + .10 * fb(p, 14))[:, None] * (.72 + .28 * sm(-1.2, .8, fold))[:, None]; hem = np.exp(-((p[:, 2] - .172) / .0035) ** 2) + np.exp(-((p[:, 1] - .252 + .10 * neck) / .0028) ** 2) * (neck < .06); lin = lin * (1 - .75 * np.clip(hem, 0, 1))[:, None] + np.array((.24, .055, .035)) * (.75 * np.clip(hem, 0, 1))[:, None]; dye(tun, lin)
    def hand(w, f, up, s):                                                    # wrist, where the fingers point, back of the hand
        w, f, up = np.array(w), np.array(f, float), np.array(up, float); f /= np.linalg.norm(f); up -= f * np.dot(up, f); up /= np.linalg.norm(up); a = np.cross(up, f) * s; P = lambda x, y, z, r: (*(w + a * x + up * y + f * z), r); c = [[P(0, 0, -.004, .0150), P(0, 0, .014, .0135)], [P(-.007, 0, .018, .0095), P(.007, 0, .018, .0095)]]
        for i, L in enumerate((.021, .025, .024, .019)): x = -.0115 + i * .0077; c.append([P(x, 0, .024, .0054), P(x * 1.12, -.001 - .002 * i % 2, .024 + L * .55, .0050), P(x * 1.15, -.006, .024 + L, .0043)])
        c.append([P(-.013, -.003, .006, .0070), P(-.021, -.005, .018, .0057), P(-.023, -.006, .029, .0048)]); return c
    arms = [[(.099, .172, .042, .0215), (.094, .150, .074, .0185), (.080, .140, .104, .0150)], *hand((.079, .139, .107), (-.55, -.18, .8), (.1, 1, .2), 1), [(-.099, .172, .042, .0215), (-.092, .176, .080, .0185), (-.076, .192, .110, .0150)], *hand((-.075, .193, .113), (.25, .55, .8), (-.2, .8, -.6), -1)]
    legs = []
    for s in (1, -1): legs += [[(s * .067, .046, .150, .034), (s * .070, .010, .182, .0315), (s * .071, -.035, .192, .0255), (s * .071, -.068, .192, .0195)], [(s * .071, -.076, .188, .0185), (s * .074, -.080, .215, .0165), (s * .077, -.085, .236, .0135)], *[[(s * (.0665 + .0062 * i), -.086 - .0005 * i, .244 - .0016 * i, .0058 if i else .0072), (s * (.0665 + .0066 * i), -.088, .252 - .0024 * i, .0050 if i else .0066)] for i in range(5)]]
    sk = lumps([*arms, *legs, [(0, .25, -.004, .031), (0, .300, .002, .0285), (0, .325, .004, .030)]], .0021, 4); p = three(sk); c = SKIN[None] * (1 + .10 * fb(p, 30))[:, None]; tip = np.maximum(sm(.215, .262, p[:, 2]), sm(.105, .160, p[:, 2]) * (p[:, 1] > .1)); knee = .7 * np.exp(-((p[:, 1] - .02) / .035) ** 2 - ((p[:, 2] - .19) / .05) ** 2); c = c * (1 - .45 * np.maximum(tip, knee))[:, None] + np.array((.56, .24, .165)) * (.45 * np.maximum(tip, knee))[:, None]; crease = np.exp(-((p[:, 1] + .062) / .003) ** 2) * (p[:, 2] < .205); c *= 1 + (.10 * fb(p, 70, 3))[:, None] * np.array((.8, 1.1, 1.2)); dye(sk, c); ap(sk, "DECIMATE", ratio=min(1, 10000 / (len(sk.data.polygons) * 2))); ap(tun, 'DECIMATE', ratio=min(1, 12000 / (len(tun.data.polygons) * 2)))
    def mat(name, rough): m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; v = t.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"; t.links.new(v.outputs[0], b.inputs["Base Color"]); return m
    for name, rough, os_ in (("skin", .58, [sk, *face]), ("eyes", .10, eyes), ("hair", .85, hair), ("linen", .95, [tun])):
        m = mat("child_" + name, rough)
        for o in os_: o.data.materials.clear(); o.data.materials.append(m)
    # he can turn his head and his eyes: body > head (turns at the top of the neck) > two eyes
    def pivot(o, c): o.data.transform(__import__("mathutils").Matrix.Translation(-B(*c))); o.location = B(*c); return o
    body, hd = join("child", sk, tun), join("child_head", *face, *hair); nk = np.array((0, .305, 0)); pivot(hd, nk); hd.parent = body
    for e, s, n in zip(eyes, (1, -1), "LR"): e.name = e.data.name = "child_eye" + n; pivot(e, EYE[s]); e.location = B(*(EYE[s] - nk)); e.parent = hd
    return body
want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; out = [f() for f in (loaf, chest, child) if not want or f.__name__ in want]
out += [o for o in S.objects if o.name.startswith("child_")]
for o in out: ap(o, "TRIANGULATE"); print("CLOSE", o.name, len(o.data.polygons), [round(x, 3) for x in o.dimensions])
act(*out); dst = os.environ.get("OUT") or f"{R}/public/world/things/close.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=88, export_vertex_color="MATERIAL")
subprocess.run(["node", f"{R}/tools/world/things/pack.mjs", dst, "--limit", "child_head/child_skin=4080,child_eyeL=350,child_eyeR=350"], check=True)
