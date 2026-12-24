"""Gives an animal its bones and weights and writes three levels of detail. blender -b --factory-startup -P rig.py -- <kind> [mesh.glb]
Without a mesh it models a plain stand-in from the same joints. Bones are plain points (no rest rotation): src/world/things/rig.ts moves them.
-> public/world/things/<kind>.glb : armature, <kind>_0, _1, _2. Joint fixes for a real mesh go in fit/<kind>.json: {"joint":[x,y,z],...}."""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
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
        from mathutils import noise; u = 1 if K == "sheep" else .4; N = [v.normal.copy() for v in ob.data.vertices]
        for v, m in zip(ob.data.vertices, N):
            k = min(1, max(0, (v.co.z - J["f3"][2]) / (.1 * u))) * min(1, max(0, (J["head"][3] - .03 * u + v.co.y) / (.08 * u))); v.co += m * k * u * (.012 * noise.noise(v.co * 21 / u) + .016 * abs(noise.noise(v.co * 11 / u)))
    me = ob.data; V = np.array([v.co for v in me.vertices]); V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)               # back to three's axes for painting
    P = {k: np.array([v.x, v.z, -v.y]) for k, (p, v, r) in B.items()}; near = lambda k, r: np.clip(1.4 - np.linalg.norm(V - P[k], axis=1) / r, 0, 1)[:, None]
    base = dict(sheep=(.47,.40,.30), lamb=(.66,.60,.50), goat=(.045,.04,.037), donkey=(.17,.14,.115), ox=(.17,.07,.036), camel=(.36,.24,.135))[K]; dark = dict(sheep=(.16,.085,.05), lamb=(.62,.55,.47), goat=(.03,.027,.025), donkey=(.42,.38,.33), ox=(.12,.055,.035), camel=(.36,.25,.15))[K]
    S = P["eartipL"][0] * 0 + np.linalg.norm(P["nose"] - P["head"]); w = np.maximum(near("nose", S * 1.0), near("head", S * .5) * (K == "sheep")); w = np.maximum(w, near("eartipL", S * .5) * (K == "sheep")); w = np.maximum(w, near("eartipR", S * .5) * (K == "sheep"))
    w = np.maximum(w, np.clip((P["f3L"][1] * 1.0 - V[:, 1:2]) / (P["f3L"][1] * .25), 0, 1) * dict(sheep=.75, donkey=.6, ox=.7).get(K, .4)); c = np.array(base) * (1 - w) + np.array(dark) * w
    hoof = np.clip((P["f4L"][1] * .55 - V[:, 1:2]) / (P["f4L"][1] * .15), 0, 1); c = c * (1 - hoof) + np.array((.05, .04, .035)) * hoof; c *= np.clip(.62 + V[:, 1:2] / P["body"][1] * .42, .5, 1.06)
    if K == "donkey":                                                          # pale belly and eye rings, dark mane, stripe down the back and across the shoulder
        top = np.clip((V[:, 1:2] - .93) / .08, 0, 1) * np.clip(1.6 - np.abs(V[:, :1]) / .02, 0, 1) * (V[:, 2:3] < P["head"][2] + .02); sh = np.clip(1.6 - np.abs(V[:, 2:3] - .30) / .018, 0, 1) * np.clip((V[:, 1:2] - .78) / .1, 0, 1); k = np.maximum(top, sh) * .8; c = c * (1 - k) + np.array((.03, .024, .02)) * k
        k = np.clip((.70 - V[:, 1:2]) / .08, 0, 1) * np.clip((V[:, 1:2] - .5) / .05, 0, 1) * .5; c = c * (1 - k) + np.array(dark) * k
    q = np.clip(1.3 - np.linalg.norm(V - (P["nose"] + np.array([0, -J["nose"][4] * .1, J["nose"][4]])), axis=1) / (J["nose"][4] * .9), 0, 1)[:, None] * .75; c = c * (1 - q) + np.array((.03, .022, .02)) * q   # dark muzzle
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    mt = bpy.data.materials.new(K); mt.use_nodes = True; bs = mt.node_tree.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = .95; at = mt.node_tree.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Color"; mt.node_tree.links.new(at.outputs[0], bs.inputs["Base Color"]); me.materials.append(mt)
    x, y, z, r = EYE[K]; nv = len(me.vertices); bm = bmesh.new(); bm.from_mesh(me); cl = bm.verts.layers.float_color["Color"]
    for sx in (1, -1):
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=__import__("mathutils").Matrix.Translation((sx * x, -z, y)))["verts"]: v[cl] = (.006, .004, .003, 1)
    bm.to_mesh(me); bm.free()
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
    W = weights(o.data); G = [o.vertex_groups.new(name=k) for k in bones]
    for v, w in enumerate(W):
        for j in np.nonzero(w)[0]: G[j].add([v], float(w[j]), "REPLACE")
    o.parent = arm; m = o.modifiers.new("a", "ARMATURE"); m.object = arm; out.append(o); print(K, i, len(o.data.polygons))
bpy.data.objects.remove(ob); bpy.ops.object.select_all(action="DESELECT")
for o in out: o.select_set(True)
dst = f"{R}/public/world/things/{K}.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=86, export_animations=False, export_vertex_color="MATERIAL", export_all_influences=False)
print("RIG", K, os.path.getsize(dst) // 1024, "kB")
