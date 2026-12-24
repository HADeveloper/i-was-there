"""Turntable sheet of a GLB, to look at. blender -b --factory-startup -P look.py -- in.glb out.jpg [views=4] [px=480] [clay]"""
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; src, out = a[0], a[1]; N = int(a[2]) if len(a) > 2 else 4; px = int(a[3]) if len(a) > 3 else 480
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); S = bpy.context.scene
ms = [o for o in S.objects if o.type == "MESH"]; ms = [o for o in ms if o.name.endswith("_0")] or ms; [bpy.data.objects.remove(o) for o in list(S.objects) if o.type == "MESH" and o not in ms]; pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); mid = (lo + hi) / 2; R = max((hi - lo).z, math.hypot((hi - lo).x, (hi - lo).y)) * .54
if "clay" in a:
    m = bpy.data.materials.new("c"); [setattr(s, "material", m) for o in ms for s in o.material_slots]
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 2 * R; S.collection.objects.link(cam); S.camera = cam
cam.data.clip_start = R * .01; cam.data.clip_end = R * 20
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .58, .62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .7
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sun.data.energy = 3; sun.data.angle = .1; S.collection.objects.link(sun)
S.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE_NEXT"
S.render.resolution_x = S.render.resolution_y = px; S.view_settings.view_transform = "AgX"; S.render.image_settings.file_format = "PNG"; fs = []
for i in range(N):
    t = 2 * math.pi * i / N; d = Vector((math.sin(t), -math.cos(t), float(os.environ.get("EL", ".18")))).normalized()   # i=0 looks at the face (three.js +z)
    cam.location = mid + d * R * 6; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sun.rotation_euler = (math.radians(50), 0, t + math.radians(-35)); S.render.filepath = f"{out}.{i}.png"; bpy.ops.render.render(write_still=True); fs.append(S.render.filepath)
import numpy as np
A = []
for f in fs: im = bpy.data.images.load(f); p = np.empty(px * px * 4, np.float32); im.pixels.foreach_get(p); A.append(p.reshape(px, px, 4)); os.remove(f)
rows = [np.concatenate(A[i:i + 4], 1) for i in range(0, N, 4)][::-1]; Z = np.concatenate(rows, 0); im = bpy.data.images.new("o", Z.shape[1], Z.shape[0]); im.pixels.foreach_set(Z.reshape(-1)); im.filepath_raw = out; im.file_format = "JPEG"; im.save()
