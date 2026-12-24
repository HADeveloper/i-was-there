"""Blender clean-up after the picture-to-3D step. blender -b --factory-startup -P clean.py -- in.glb out.glb '{"height":1.7,...}'
Welds, drops floaters, turns to face +z (three.js), feet on y=0, scales to metres, one atlas, writes a small GLB and a contact sheet."""
import bpy, bmesh, sys, json, math, os
import numpy as np
from mathutils import Matrix
a = sys.argv[sys.argv.index("--") + 1:]; src, out = a[0], a[1]; o = json.loads(a[2]) if len(a) > 2 else {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
ms = [x for x in bpy.data.objects if x.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for m in ms: m.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply()
for x in list(bpy.data.objects):
    if x is not ob: bpy.data.objects.remove(x)
me = ob.data
def co(): v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); return v.reshape(-1, 3)
size = np.ptp(co(), axis=0).max()
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=size * 1e-5)            # UVs live on corners, so seams survive the weld
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=size * 1e-6)
seen, parts = set(), []
for v in bm.verts:
    if v in seen: continue
    st, comp = [v], []; seen.add(v)
    while st:
        u = st.pop(); comp.append(u)
        for e in u.link_edges:
            w = e.other_vert(u)
            if w not in seen: seen.add(w); st.append(w)
    parts.append(comp)
parts.sort(key=len, reverse=True); drop = [v for p in parts[1:] if len(p) < o.get("floater", .03) * len(parts[0]) for v in p]
bmesh.ops.delete(bm, geom=drop, context="VERTS")
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
n0 = len(me.polygons)
if o.get("faces") and n0 > o["faces"] * 1.05:
    d = ob.modifiers.new("d", "DECIMATE"); d.ratio = o["faces"] / n0; d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d")
# Blender axes here: z up, three.js +z is Blender -y. `yaw` in degrees turns the model about z before anything else.
v = co()
if o.get("pitch"): c, s = math.cos(math.radians(o["pitch"])), math.sin(math.radians(o["pitch"])); v = v @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]], np.float32)
if o.get("axis") == "auto":                                              # four-legged: long axis to y, head at the end that was nearer the camera (or flip)
    p = v[:, :2] - np.median(v[:, :2], 0); w, E = np.linalg.eigh(np.cov(p.T)); d = E[:, 1]
    if d[1] > 0: d = -d
    o["yaw"] = math.degrees(math.atan2(-1, 0) - math.atan2(d[1], d[0])) + o.get("yaw", 0); print("auto yaw", o["yaw"])
r = math.radians(o.get("yaw", 0)); c, s = math.cos(r), math.sin(r); v = v @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]], np.float32)
lo, hi = v.min(0), v.max(0)
k = o["height"] / (hi[2] - lo[2]) if o.get("height") else o["length"] / max(hi[0] - lo[0], hi[1] - lo[1]) if o.get("length") else 1
mid = (lo + hi) / 2 if not o.get("feet") else None
if mid is None: f = v[v[:, 2] < lo[2] + .06 * (hi[2] - lo[2])]; mid = (f.min(0) + f.max(0)) / 2
v = (v - np.array([mid[0], mid[1], lo[2]], np.float32)) * k
me.vertices.foreach_set("co", v.reshape(-1)); me.update()
try: me.normals_split_custom_set(None)
except Exception: bpy.ops.mesh.customdata_custom_splitnormals_clear()
for p in me.polygons: p.use_smooth = True
name = os.path.splitext(os.path.basename(out))[0]; ob.name = me.name = name
for m in me.materials:
    m.name = name; m.use_backface_culling = True
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b:                                                                # cloth, skin and wool never have metal in them
        for l in list(b.inputs["Metallic"].links): m.node_tree.links.remove(l)
        b.inputs["Metallic"].default_value = 0
        for l in list(b.inputs["Alpha"].links): m.node_tree.links.remove(l)
        b.inputs["Alpha"].default_value = 1
for im in bpy.data.images:
    if im.size[0] > o.get("atlas", 2048): im.scale(o["atlas"], o["atlas"])
bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=o.get("q", 88), export_yup=True)
print(f"CLEAN {name}: {n0} -> {len(me.polygons)} faces, size {np.round((v.max(0) - v.min(0)), 3)} m, {os.path.getsize(out) // 1024} kB")
