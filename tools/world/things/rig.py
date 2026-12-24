"""Gives an animal its bones and weights and writes three levels of detail. blender -b --factory-startup -P rig.py -- <kind> [mesh.glb]
Without a mesh it models a plain stand-in from the same joints. Bones are plain points (no rest rotation): src/world/things/rig.ts moves them.
-> public/world/things/<kind>.glb : armature, <kind>_0, _1, _2. Joint fixes for a real mesh go in fit/<kind>.json: {"joint":[x,y,z],...}."""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, noise
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from animals import KINDS, EXTRA, EYE, LOD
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
    balls = []
    for k, (p, v, r) in B.items():
        if p is None: continue
        q, s = B[p][1], B[p][2]
        if k[:2] in ("f1", "h1", "ea") and "tip" not in k: q, s = v, r
        n = max(2, int((v - q).length / max(.006, min(r, s) * .35))); balls += [(q.lerp(v, i / n), (s + (r - s) * i / n) * (1 + (1.1 if K != 'donkey' else .5) * math.sin(math.pi * min(1, i / n * .92 + .08)) if "ear" in k else 1), 1 if "ear" in k else 0) for i in range(n + 1)]
    for ch in EXTRA[K]:
        for (x, y, z, r), (X, Y, Z, W) in zip(ch, ch[1:]):
            n = max(2, int(math.dist((x, y, z), (X, Y, Z)) / (min(r, W) * .3))); balls += [(Vector((sx * (x + (X - x) * t), -(z + (Z - z) * t), y + (Y - y) * t)), r + (W - r) * t, 0) for t in np.linspace(0, 1, n) for sx in ((1, -1) if ch[0][0] else (1,))]
    bm = bmesh.new()
    for c, r, flat in balls:
        g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)["verts"]
        for v in g:
            if flat: v.co.y *= .34
            v.co += c
    me = bpy.data.meshes.new(K); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(K, me); col.objects.link(ob); act(ob); L = max(v.y for _, v, _ in B.values()) - min(v.y for _, v, _ in B.values())
    m = ob.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = L / 190; bpy.ops.object.modifier_apply(modifier="r")
    m = ob.modifiers.new("s", "CORRECTIVE_SMOOTH"); m.factor = .5; m.iterations = 8; m.use_only_smooth = True; bpy.ops.object.modifier_apply(modifier="s")
    vg = ob.vertex_groups.new(name="trunk"); lo = J["f2"][2]; hi = J["neck2"][2] if K != "camel" else 9
    for v in ob.data.vertices:
        if v.co.z > lo and -v.co.y < J["neck2"][3]: vg.add([v.index], min(1, (v.co.z - lo) / (lo * .25)), "REPLACE")
    m = ob.modifiers.new("s2", "SMOOTH"); m.factor = .5; m.iterations = 26; m.vertex_group = "trunk"; bpy.ops.object.modifier_apply(modifier="s2"); ob.vertex_groups.clear()
    if K in ("sheep", "lamb"):
        u = 1 if K == "sheep" else .4; N = [v.normal.copy() for v in ob.data.vertices]
        for v, m in zip(ob.data.vertices, N):
            k = min(1, max(0, (v.co.z - J["f3"][2]) / (.1 * u))) * min(1, max(0, (J["head"][3] - .03 * u + v.co.y) / (.08 * u))); v.co += m * k * u * (.012 * noise.noise(v.co * 21 / u) + .016 * abs(noise.noise(v.co * 11 / u)))
    me = ob.data; V = np.array([v.co for v in me.vertices]); V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)               # back to three's axes for painting
    P = {k: np.array([v.x, v.z, -v.y]) for k, (p, v, r) in B.items()}; near = lambda k, r: np.clip(1.4 - np.linalg.norm(V - P[k], axis=1) / r, 0, 1)[:, None]
    base = dict(sheep=(.50,.415,.295), lamb=(.66,.60,.50), goat=(.045,.04,.037), donkey=(.17,.14,.115), ox=(.17,.07,.036), camel=(.36,.24,.135))[K]; dark = dict(sheep=(.085,.045,.027), lamb=(.62,.55,.47), goat=(.03,.027,.025), donkey=(.42,.38,.33), ox=(.12,.055,.035), camel=(.36,.25,.15))[K]
    S = P["eartipL"][0] * 0 + np.linalg.norm(P["nose"] - P["head"]); w = np.maximum(near("nose", S * 1.0), near("head", S * .5) * (K == "sheep")); w = np.maximum(w, near("eartipL", S * .5) * (K == "sheep")); w = np.maximum(w, near("eartipR", S * .5) * (K == "sheep"))
    w = np.maximum(w, np.clip((P["f3L"][1] * 1.0 - V[:, 1:2]) / (P["f3L"][1] * .25), 0, 1) * dict(sheep=1, donkey=.6, ox=.7).get(K, .4)); c = np.array(base) * (1 - w) + np.array(dark) * w
    hoof = np.clip((P["f4L"][1] * .55 - V[:, 1:2]) / (P["f4L"][1] * .15), 0, 1); c = c * (1 - hoof) + np.array((.05, .04, .035)) * hoof; c *= np.clip(.62 + V[:, 1:2] / P["body"][1] * .42, .5, 1.06)
    if K == "donkey":                                                          # pale belly and eye rings, dark mane, stripe down the back and across the shoulder
        top = np.clip((V[:, 1:2] - .93) / .08, 0, 1) * np.clip(1.6 - np.abs(V[:, :1]) / .02, 0, 1) * (V[:, 2:3] < P["head"][2] + .02); sh = np.clip(1.6 - np.abs(V[:, 2:3] - .30) / .018, 0, 1) * np.clip((V[:, 1:2] - .78) / .1, 0, 1); k = np.maximum(top, sh) * .8; c = c * (1 - k) + np.array((.03, .024, .02)) * k
        k = np.clip((.70 - V[:, 1:2]) / .08, 0, 1) * np.clip((V[:, 1:2] - .5) / .05, 0, 1) * .5; c = c * (1 - k) + np.array(dark) * k
    if K in ("ox", "goat"): h = EXTRA[K][1 if K == "ox" else 0]; k = np.max([np.clip(2 - np.linalg.norm(np.abs(V) * np.array([1, 0, 0]) + V * np.array([0, 1, 1]) - np.array(b[:3]), axis=1) / (b[3] * 1.25), 0, 1) for b in [tuple(np.array(p) + (np.array(q) - np.array(p)) * t) for p, q in zip(h, h[1:]) for t in (0, .34, .67, 1)]], 0)[:, None] * (V[:, 1:2] > h[0][1] + .01); c = c * (1 - k) + np.array((.20, .16, .11) if K == "ox" else (.07, .06, .05)) * k
    if K == "camel":                                                           # a woven cloth over the back, with stripes and a frayed edge, and a darker crown and hump
        e = noise.noise; j = np.array([e(Vector(v) * 9) for v in V])[:, None] * .02; k = ((V[:, 2:3] > -.47 + j) & (V[:, 2:3] < .30 + j) & (V[:, 1:2] > 1.17 + j)).astype(float); st = (np.floor((V[:, 1:2] - 1.17) / .052) % 4); cl = np.select([st == 0, st == 1, st == 2], [np.array((.17, .035, .022)), np.array((.05, .035, .03)), np.array((.17, .035, .022))], np.array((.34, .24, .12))); cl = cl * (.8 + .3 * np.sin(V[:, 2:3] * 420)); c = c * (1 - k) + cl * k
        nr = np.empty(len(V) * 3, np.float32); me.vertex_normals.foreach_get("vector", nr); nr = nr.reshape(-1, 3); W = np.array([v.co for v in me.vertices]) + nr * k * .022; me.vertices.foreach_set("co", W.astype(np.float32).ravel())
    q = np.clip(1.3 - np.linalg.norm(V - (P["nose"] + np.array([0, -J["nose"][4] * .1, J["nose"][4]])), axis=1) / (J["nose"][4] * .9), 0, 1)[:, None] * .75; c = c * (1 - q) + np.array((.03, .022, .02)) * q   # dark muzzle
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    mt = bpy.data.materials.new(K); mt.use_nodes = True; bs = mt.node_tree.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = .95; at = mt.node_tree.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Color"; mt.node_tree.links.new(at.outputs[0], bs.inputs["Base Color"]); me.materials.append(mt)
    x, y, z, r = EYE[K]; nv = len(me.vertices); ob.vertex_groups.new(name="on_body"); ob.vertex_groups.new(name="on_head"); bm = bmesh.new(); bm.from_mesh(me); cl = bm.verts.layers.float_color["Color"]; dl = bm.verts.layers.deform.verify()
    for sx in (1, -1):
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=__import__("mathutils").Matrix.Translation((sx * x, -z, y)))["verts"]: v[cl] = (.006, .004, .003, 1)
    if K == "camel":
        start = len(bm.verts)
        def add(vs, fn, col):
            for v in vs: v.co = fn(v.co); k = .75 + .5 * noise.noise(v.co * 40); v[cl] = (col[0] * k, col[1] * k, col[2] * k, 1)
        def rope(pts, r, col, closed=True):
            n = len(pts); R = []
            for i, q in enumerate(pts):
                q = Vector(q); d = (Vector(pts[(i + 1) % n if closed else min(n - 1, i + 1)]) - Vector(pts[i - 1 if closed else max(0, i - 1)])).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); w = d.cross(u); R.append([bm.verts.new(q + (u * math.cos(t) + w * math.sin(t)) * r) for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)]); [v.__setitem__(cl, (*[x * (.8 + .4 * (i % 2)) for x in col], 1)) for v in R[-1]]
            for a, b in zip(R, R[1:] + (R[:1] if closed else [])):
                for i in range(6): bm.faces.new((a[i], a[(i + 1) % 6], b[(i + 1) % 6], b[i]))
        T3 = lambda x, y, z: (x, -z, y); hd, no = np.array(J["head"][1:4]), np.array(J["nose"][1:4]); d = (no - hd) / np.linalg.norm(no - hd); up = np.array([0, d[2], -d[1]])
        ring = lambda t, rx, ry: [T3(*(hd + d * t + np.array([math.cos(a) * rx, 0, 0]) + up * math.sin(a) * ry)) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)]
        L = np.linalg.norm(no - hd); rope(ring(L * .72, .083, .083), .008, (.30, .22, .12)); rope(ring(.0, .108, .118), .008, (.30, .22, .12)); [rope([T3(*(hd + np.array([s * .106, 0, 0]))), T3(*(hd + d * L * .4 + np.array([s * .098, 0, 0]))), T3(*(hd + d * L * .72 + np.array([s * .084, 0, 0])))], .007, (.30, .22, .12), False) for s in (1, -1)]
        halter = len(bm.verts)
        for s in (1, -1):                                                       # packed goat-hair bags, hung from a cord over the cloth
            for z, r in ((-.30, 1), (.08, .92)): add(bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)["verts"], lambda v, s=s, z=z, r=r: Vector(T3(s * (.40 + .015 * r) + v.x * .115 * r, 1.27 + v.z * (.21 + .03 * v.x) * r - .035 * abs(v.y), z + v.y * .18 * r)) + Vector((0, 0, .02 * noise.noise(v * 2.3 + Vector((z, s, 0))))), (.075, .052, .036))
        for z in (-.30, .08): rope([T3(math.sin(a) * .42, 1.30 + math.cos(a) * (.50 if z < 0 else .40), z) for a in np.linspace(-1.5, 1.5, 24)], .009, (.32, .24, .13), False)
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
print("RIG", K, os.path.getsize(dst) // 1024, "kB")
