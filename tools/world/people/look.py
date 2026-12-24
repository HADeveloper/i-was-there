"""Quick clay pictures of a dressed mannequin: blender -b --factory-startup -P look.py -- w_man.npz out.png"""
import bpy, sys, numpy as np, math
a = sys.argv[sys.argv.index('--') + 1:]; Z = np.load(a[0]); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.show_cavity = True; sc.display.shading.cavity_type = 'BOTH'; sc.display.shading.show_shadows = True; sc.display.shading.color_type = 'OBJECT'
for k, c in (('B', (.6, .42, .3, 1)), ('T', (.75, .68, .55, 1)), ('S', (.42, .3, .2, 1)), ('C', (.3, .33, .4, 1))):
    if k + 'V' not in Z: continue
    V = Z[k + 'V']; m = bpy.data.meshes.new(k); m.from_pydata(np.c_[V[:, 0], -V[:, 2], V[:, 1]].tolist(), [], Z[k + 'F'].tolist()); m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    for i, x in enumerate((0, 1.45, 2.9)): o = bpy.data.objects.new(k, m); o.rotation_euler = (0, 0, (0, -.9, math.pi)[i]); o.location.x = x; o.color = c; sc.collection.objects.link(o)
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 4.4; o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); o.location = (1.45, -6, .88); o.rotation_euler = (math.pi / 2, 0, 0); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = 1700, 720; sc.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
