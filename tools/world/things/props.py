"""All hand props in one file. blender -b --factory-startup -P props.py  -> public/world/things/props.glb, one node per id.
Uses the real mesh art/mesh/things/<id>.glb when there is one, otherwise models a plain one here (shape + painted vertices). Base centre at the origin, front to +z (babe: on its back, head to -z)."""
import bpy, bmesh, os, math, sys
import numpy as np
from mathutils import Vector, noise
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(os.path.dirname(H))); real = f"{R}/art/mesh/things"
bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; col = C.scene.collection; V3 = lambda x, y, z: Vector((x, -z, y))
def act(o): bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o
def ob(name, bm): me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def lathe(p, seg=40):                                                     # p: (radius, y) up the outside and down the inside
    bm = bmesh.new(); rs = [[bm.verts.new(V3(max(r, 1e-4) * math.cos(a), y, max(r, 1e-4) * math.sin(a))) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)] for r, y in p]
    for a, b in zip(rs, rs[1:]):
        for i in range(seg): bm.faces.new((a[i], b[i], b[(i + 1) % seg], a[(i + 1) % seg]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return ob("l", bm)
def smooth_path(p, n=10): p = np.array(p, float); P = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); return [tuple(.5 * ((2 * P[i]) + (P[i + 1] - P[i - 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t + (-P[i - 1] + 3 * P[i] - 3 * P[i + 1] + P[i + 2]) * t ** 3)) for i in range(1, len(P) - 2) for t in np.linspace(0, 1, n, endpoint=False)] + [tuple(p[-1])]
def tube(p, r, seg=10): p = smooth_path(p, 6); n = len(p); return blob([(q, r[0] + (r[1] - r[0]) * i / (n - 1) if isinstance(r, tuple) else r) for i, q in enumerate(p)], None)
def blob(balls, vox, it=6):
    bm = bmesh.new()
    if vox is None:                                                        # a swept tube
        rs = []
        for i, (q, r) in enumerate(balls):
            a, b = np.array(balls[max(0, i - 1)][0]), np.array(balls[min(len(balls) - 1, i + 1)][0]); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); rs.append([bm.verts.new(V3(*(np.array(q) + r * (u * math.cos(t) + w * math.sin(t))))) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)])
        for a, b in zip(rs, rs[1:]):
            for i in range(10): bm.faces.new((a[i], b[i], b[(i + 1) % 10], a[(i + 1) % 10]))
        bm.faces.new(rs[0]); bm.faces.new(rs[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return ob("t", bm)
    for q, r in balls:
        sx = r if isinstance(r, tuple) else (r, r, r)
        for v in bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)["verts"]: v.co = V3(q[0], q[1], q[2]) + V3(v.co.x * sx[0], v.co.z * sx[1], v.co.y * sx[2])
    o = ob("b", bm); act(o); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = vox; bpy.ops.object.modifier_apply(modifier="r"); m = o.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = it; bpy.ops.object.modifier_apply(modifier="s"); return o
def box(x, y, z, w, h, d, cut=5, bev=.004):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.bevel(bm, geom=bm.edges, offset=bev / max(w, h, d), segments=2, affect="EDGES"); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .5], cuts=cut, use_grid_fill=True)
    for v in bm.verts: v.co = V3(x + v.co.x * w, y + v.co.z * h, z + v.co.y * d)
    return ob("x", bm)
def paint(o, a, b, scale=30, rough=0.0, stretch=(1, 1, 1), extra=None, dark=.45):
    act(o); me = o.data; me.update(); c = []; n = me.vertex_normals
    for v in me.vertices:
        p = Vector((v.co.x * stretch[0], v.co.y * stretch[1], v.co.z * stretch[2])) * scale; k = noise.fractal(p, 1, 2, 4) * .5 + .5; k = min(1, max(0, k)); q = [a[i] * (1 - k) + b[i] * k for i in range(3)]; s = 1 - dark * max(0, noise.noise(p * .31 + Vector((9, 2, 4)))) * .8; q = [x * s for x in q]
        if extra: q = extra(v.co.x, v.co.z, -v.co.y, q)
        c += [*q, 1.0]
    if rough:
        N = [x.vector.copy() for x in n]
        for v, m in zip(me.vertices, N): v.co += m * rough * noise.fractal(Vector((v.co.x * stretch[0], v.co.y * stretch[1], v.co.z * stretch[2])) * scale, 1, 2, 3)
    at = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", c); return o
def join(name, *os_):
    act(os_[0]); [o.select_set(True) for o in os_]; bpy.ops.object.join() if len(os_) > 1 else None; o = C.view_layer.objects.active; o.name = o.data.name = name
    o.data.materials.clear(); o.data.materials.append(mat); [setattr(p, "use_smooth", True) for p in o.data.polygons]; act(o); bpy.ops.object.shade_auto_smooth(angle=.8) if False else None; return o
mat = bpy.data.materials.new("painted"); mat.use_nodes = True; bs = mat.node_tree.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = .9; vc = mat.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Color"; mat.node_tree.links.new(vc.outputs[0], bs.inputs["Base Color"])
clay = ((.24, .13, .075), (.36, .21, .13)); wood = ((.16, .095, .05), (.27, .17, .095)); linen = ((.50, .44, .34), (.66, .60, .49)); skin = (.42, .24, .15); hair = (.02, .014, .01); stone = ((.36, .33, .28), (.52, .49, .43))
def jar():
    p = smooth_path([(0, 0), (.055, .0), (.12, .09), (.165, .25), (.14, .36), (.062, .425), (.058, .46), (.078, .49)], 7) + smooth_path([(.066, .488), (.046, .455), (.05, .42), (.12, .35), (.14, .25), (.10, .08), (0, .03)], 6)
    ring = lambda x, y, z, c: [v * (.80 if math.sin(y * 260) > .75 else 1) * (.35 if math.hypot(x, z) < .05 and y < .47 else 1) for v in c]
    return join("jar", paint(lathe(p, 48), *clay, 16, .0025, extra=ring), *[paint(tube([(s * .055, .445, 0), (s * .115, .45, 0), (s * .15, .40, 0), (s * .145, .34, 0)], .012), *clay, 16) for s in (1, -1)])
def bowl(): return join("bowl", paint(lathe(smooth_path([(0, 0), (.05, 0), (.095, .03), (.12, .075)], 8) + smooth_path([(.112, .076), (.086, .035), (.045, .013), (0, .011)], 8), 44), *wood, 14, .0016, (1, 1, 5)))
def lamp():
    o = lathe(smooth_path([(0, 0), (.03, 0), (.052, .014), (.056, .028)], 6) + smooth_path([(.050, .029), (.045, .015), (.026, .006), (0, .006)], 6), 44)
    for v in o.data.vertices:
        z, x = -v.co.y, v.co.x
        if z > 0: k = max(0, 1 - abs(math.atan2(x, z)) / .75) ** 1.4 * math.hypot(x, z) / .056; v.co.y -= k * .026; v.co.x *= 1 - .45 * k; v.co.z += k * .004
    soot = lambda x, y, z, c: [v * (1 - .85 * max(0, min(1, (z - .055) / .02))) for v in c]; oil = paint(lathe([(0, .017), (.044, .017)], 30), (.10, .055, .015), (.12, .07, .02), 9); return join("lamp", paint(o, *clay, 40, .0008, extra=soot), oil, paint(tube([(0, .016, .035), (0, .024, .06), (0, .034, .077)], .004), (.02, .015, .01), (.05, .04, .03), 90))
def staff(): return join("staff", paint(tube([(0, 0, 0), (.012, .4, .006), (-.006, .85, -.005), (.01, 1.3, .004), (.004, 1.62, 0)], (.0155, .019)), *wood, 22, .0022, (1, 1, .12)))
def basket():
    o = lathe(smooth_path([(0, 0), (.13, 0), (.185, .05), (.205, .13), (.195, .20)], 9) + smooth_path([(.183, .20), (.19, .13), (.17, .05), (.12, .014), (0, .012)], 9), 96)
    for i, v in enumerate(o.data.vertices): a = math.atan2(v.co.y, v.co.x); r = math.hypot(v.co.x, v.co.y); k = .0035 * math.sin(a * 24 + math.pi * round(v.co.z / .012)); v.co.x += math.cos(a) * k; v.co.y += math.sin(a) * k
    we = lambda x, y, z, c: [v * (.62 + .5 * (.5 + .5 * math.sin(math.atan2(z, x) * 24 + math.pi * round(y / .012)))) for v in c]; rim = [(.19 * math.cos(a), .203, .19 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)]; return join("basket", paint(o, (.33, .24, .12), (.50, .39, .22), 40, extra=we), paint(tube(rim, .011), (.30, .21, .10), (.46, .35, .19), 60))
def loaf(): return join("loaf", paint(blob([((0, .012, 0), (.105, .02, .10)), ((.02, .02, .01), (.07, .02, .07))], .005), (.30, .17, .075), (.52, .35, .18), 26, .006, extra=lambda x, y, z, c: [v * (.35 if noise.noise(Vector((x, z, 0)) * 34) > .42 else 1) for v in c]))
def stool(): return join("stool", paint(blob([((0, .27, 0), (.17, .024, .15))], .008, 3), *wood, 12, .004, (1, 5, 1)), *[paint(tube([(.07 * math.cos(a), .26, .07 * math.sin(a)), (.125 * math.cos(a), .0, .125 * math.sin(a))], (.02, .015)), *wood, 20, .002, (1, 1, .2)) for a in (.5, 2.6, 4.7)])
def table(): return join("table", paint(lathe(smooth_path([(0, .27), (.40, .27), (.425, .285), (.42, .305)], 5) + [(.40, .308), (.3, .307), (.2, .308), (.1, .307), (0, .307)], 64), *wood, 9, .003, (1, 6, 1), extra=lambda x, y, z, c: [v * (.5 if abs((z + .5) % .14 - .07) > .066 else 1) for v in c]), *[paint(tube([(.27 * math.cos(a), .28, .27 * math.sin(a)), (.31 * math.cos(a), 0, .31 * math.sin(a))], (.03, .024)), *wood, 16, .003, (1, 1, .2)) for a in (.6, 2.7, 4.8)])
def tablet(): w, d = .16, .24; f = [box(0, .006, 0, w, .012, d, 6, .002)] + [box(s * (w / 2 - .005), .011, 0, .010, .018, d, 3, .002) for s in (1, -1)] + [box(0, .011, s * (d / 2 - .005), w, .018, .010, 3, .002) for s in (1, -1)]; return join("tablet", *[paint(o, (.34, .24, .14), (.50, .37, .23), 18, .0006, (1, 7, 1)) for o in f])
def quern():
    o = blob([((0, .05, z * .05), (.13, .05 + .012 * abs(z) / 4, .07)) for z in range(-4, 5)], .012, 4)
    for v in o.data.vertices:
        if v.co.z > .06: v.co.z -= .02 * max(0, 1 - (v.co.y / .22) ** 2)
    fl = lambda x, y, z, c: [.5, .43, .32] if y > .055 and noise.noise(Vector((x, z, 1)) * 28) > .15 else c; return join("quern", paint(o, (.10, .095, .09), (.19, .18, .17), 40, .004, extra=fl), paint(blob([((x * .03, .115, .05), (.04, .028, .042)) for x in range(-4, 5)], .008, 3), (.13, .12, .115), (.22, .21, .20), 40, .003))
def sack(): o = blob([((0, .12, 0), (.18, .13, .15)), ((.01, .26, 0), (.155, .13, .135)), ((0, .37, 0), (.09, .08, .085)), ((0, .44, .0), (.035, .05, .035)), ((.015, .50, .01), (.06, .035, .05))], .011, 3); w = lambda x, y, z, c: [v * (.7 + .4 * (.5 + .5 * math.sin(y * 420) * math.sin(math.atan2(z, x) * 90))) for v in c]; return join("sack", paint(o, (.085, .062, .045), (.17, .125, .09), 11, .012, extra=w), paint(tube([(.036 * math.cos(a), .445 + a * .0016, .036 * math.sin(a)) for a in np.linspace(0, 12.5, 26)], .005), (.35, .27, .16), (.45, .36, .22), 90))
def waterskin(): o = blob([((0, .10, z * .05), (.095 - abs(z) * .006, .09 - abs(z) * .008, .06)) for z in range(-4, 4)] + [((0, .12, .21), (.04, .04, .05)), ((0, .14, .26), (.02, .02, .04)), ((.07, .06, -.17), .025), ((-.07, .06, -.17), .025), ((.075, .05, .12), .024), ((-.075, .05, .12), .024)], .01, 4); return join("waterskin", paint(o, (.055, .033, .02), (.13, .08, .05), 14, .005), paint(tube([(.024 * math.cos(a), .135 + .024 * math.sin(a), .235 + a * .001) for a in np.linspace(0, 12.5, 26)], .0045), (.35, .27, .16), (.45, .36, .22), 90), paint(tube([(0, .15, .25), (0, .30, .12), (0, .29, -.08), (.0, .16, -.2)], .005), (.35, .27, .16), (.45, .36, .22), 90))
def chest():
    w, h, d, t = .28, .14, .19, .014; b = [box(0, t / 2, 0, w, t, d)] + [box(s * (w / 2 - t / 2), h / 2, 0, t, h, d) for s in (1, -1)] + [box(0, h / 2, s * (d / 2 - t / 2), w, h, t) for s in (1, -1)] + [box(0, h + .065, -d / 2 - .018, w, .135, t)]
    br = [box(sx * (w / 2 - .012), y, sz * (d / 2 - .012), .032, .03, .032, 1, .003) for sx in (1, -1) for sz in (1, -1) for y in (.016, h - .016)]; r = [((sx * .02 * i + .008 * (j % 2), .095 + .012 * noise.noise(Vector((i, j, sx))), -.07 + j * .02), .012 + .006 * abs(noise.noise(Vector((j, i, 3))))) for i in range(6) for j in range(8) for sx in (1, -1)]
    return join("chest", *[paint(o, *wood, 14, .0012, (.25, 1, 1.6)) for o in b], *[paint(o, (.22, .12, .04), (.34, .21, .08), 60) for o in br], paint(blob(r, .006, 1), (.09, .028, .008), (.24, .09, .02), 60, .003))
def face(o, c, r, f):                                                    # painted eyes, brows and mouth on a round head; f = (forward, up) as three.js vectors
    f, u = Vector(f[0]).normalized(), Vector(f[1]).normalized(); s = u.cross(f)
    def g(x, y, z, q):
        p = Vector((x, y, z)) - Vector(c)
        if p.length > r * 1.5: return q
        a, b, d = p.dot(s) / r, p.dot(u) / r, p.dot(f) / r
        if b > .55 - max(0, d) * .05 or d < -.15 + b * .1: return [*hair]
        q = [*skin]
        if d > .3:
            if abs(b - .02 + .05 * (abs(a) - .36) ** 2 * 9) < .03 and .2 < abs(a) < .54: return [.05, .025, .018]
            if math.hypot(a / .2, (b + .5) / .06) < 1: q = [.36, .13, .10]
            if math.hypot((abs(a) - .5) / .28, (b + .28) / .24) < 1: q = [.46, .22, .14]
        return q
    return g
def babe():
    b = [((0, .062, -.09 + i * .042), (.078 - .0052 * i, .06 - .0035 * i, .05)) for i in range(8)]; o = blob(b, .006, 5)
    for v in o.data.vertices: z = -v.co.y; k = ((z + v.co.x * .55) * 26) % 1; v.co.z += .0035 * (k - .5); v.co.x *= 1 + .02 * (k - .5)
    band = lambda x, y, z, c: [v * (.55 + .5 * min(1, 5 * (((z + x * .55) * 26) % 1))) for v in c]; h = (0, .072, -.185); hd = blob([(h, (.052, .054, .060)), ((0, .082, -.155), (.040, .036, .03)), ((0, .130, -.172), (.009, .010, .012)), ((.028, .1, -.155), .022), ((-.028, .1, -.155), .022)], .0035, 3)
    return join("babe", paint(o, *linen, 60, .001, extra=band), paint(hd, skin, skin, 40, 0, extra=face(None, h, .055, ((0, 1, .1), (0, .1, -1))), dark=0), paint(blob([((0, .058, -.19), (.062, .05, .066)), ((0, .04, -.17), (.07, .035, .07))], .005, 4), *linen, 50, .001))
def child():
    t = blob([((0, .08, -.01), (.10, .08, .085)), ((0, .16, -.01), (.082, .09, .066)), ((0, .23, -.01), (.068, .045, .05))] + [((s * (.045 + .01 * i), .055, .03 + i * .028), .043 - i * .002) for s in (1, -1) for i in range(5)] + [((s * (.075 + i * .008), .235 - i * .027, .0 + i * .017), .029 - i * .001) for s in (1, -1) for i in range(5)], .008, 4)
    h = (0, .335, .0); hd = blob([(h, (.066, .072, .07)), ((0, .30, .028), (.046, .04, .036)), ((0, .315, .073), (.009, .009, .01)), ((.03, .305, .045), .024), ((-.03, .305, .045), .024), ((0, .265, 0), .03), ((.066, .325, -.004), (.01, .018, .012)), ((-.066, .325, -.004), (.01, .018, .012))], .0045, 3); L = blob([((s * (.09 + i * .003), .045, .15 + i * .02), .026) for s in (1, -1) for i in range(4)] + [((s * .101, .055, .225), (.022, .034, .018)) for s in (1, -1)] + [((s * .112, .112, .075 + i * .012), .018) for s in (1, -1) for i in range(3)], .006, 3)
    curls = [((.062 * math.sin(a) * math.cos(b), .36 + .055 * math.sin(b), -.008 - .06 * math.cos(a) * math.cos(b)), .023) for a in np.linspace(-1.9, 1.9, 9) for b in (-.4, .25, .85, 1.4)]
    return join("child", paint(t, *linen, 14, .004), paint(hd, skin, skin, 40, 0, extra=face(None, h, .068, ((0, 0, 1), (0, 1, 0))), dark=0), paint(L, skin, (.46, .27, .17), 20), paint(blob(curls, .006, 1), hair, (.05, .035, .025), 60, .004))
def trough():
    o = blob([((x * .1, .17, 0), (.12, .17, .26)) for x in range(-4, 5)], .02, 3)
    for v in o.data.vertices: x, y, z = v.co.x, v.co.z, -v.co.y; v.co.x = max(-.5, min(.5, x)); v.co.y = max(-.25, min(.25, v.co.y)); v.co.z = max(0, min(.32, y)); k = max(0, 1 - max(abs(x) / .42, abs(z) / .185) ** 6); v.co.z -= k * .16 if y > .25 else 0
    s = []; r = np.random.default_rng(1)
    for i in range(170): x, z, a = r.uniform(-.40, .40), r.uniform(-.165, .165), r.uniform(0, 3.14); L = r.uniform(.05, .13); y = .24 + r.uniform(0, .07); s.append(paint(tube([(x - L * math.cos(a), y, z - L * math.sin(a) * .5), (x, y + .02, z), (x + L * math.cos(a), y - .01, z + L * math.sin(a) * .5)], .0028), (.38, .28, .12), (.58, .45, .22), 30))
    return join("trough", paint(o, *stone, 9, .014), paint(blob([((x * .1, .21, 0), (.1, .055, .17)) for x in range(-3, 4)], .02, 3), (.24, .17, .07), (.42, .31, .14), 50, .01), *s)
def cloth():                                                               # folded strips of plain linen, one end hanging loose
    b = []
    for i in range(7):
        o = box(.006 * math.sin(i * 2.1), .008 + i * .0135, .004 * math.cos(i * 1.7), .21 - .006 * (i % 3), .0125, .15 - .008 * (i % 2), 10, .005)
        for v in o.data.vertices: v.co.z += .004 * noise.noise(v.co * 16 + Vector((i, 0, 0))) + (.006 * max(0, abs(v.co.x) / .1 - .75) * -1); v.co.x += .003 * noise.noise(v.co * 30)
        b.append(paint(o, *linen, 60, .0006, (1, 1, 1), extra=lambda x, y, z, c: [v * (.88 + .12 * math.sin(x * 1500) * math.sin(z * 1500)) for v in c], dark=.25))
    return join("cloth", *b)
out = []
for f in (cloth, jar, bowl, lamp, staff, basket, loaf, stool, table, tablet, quern, sack, waterskin, chest, babe, child, trough):
    n = f.__name__; p = f"{real}/{n}.glb"
    if os.path.exists(p): was = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); new = [o for o in bpy.data.objects if o not in was]; o = [x for x in new if x.type == "MESH"][0]; act(o); bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply(); o.name = o.data.name = n; [bpy.data.objects.remove(x) for x in new if x is not o]
    else: o = f(); m = o.modifiers.new("t", "TRIANGULATE"); act(o); bpy.ops.object.modifier_apply(modifier="t"); k = len(o.data.polygons); lim = 7000; (setattr(o.modifiers.new("d", "DECIMATE"), "ratio", lim / k), bpy.ops.object.modifier_apply(modifier="d")) if k > lim else 0
    print("PROP", n, "real" if os.path.exists(p) else "painted", len(o.data.polygons), [round(x, 3) for x in o.dimensions]); out.append(o)
if "--sheet" in sys.argv:
    for i, o in enumerate(out): o.location = ((i % 6) * 1.0 , -(i // 6) * 1.1, 0); s = .8 / max(o.dimensions); o.scale = (s, s, s)
bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in out]
dst = f"{R}/art/tmp/mesh/props_sheet.glb" if "--sheet" in sys.argv else f"{R}/public/world/things/props.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=85, export_vertex_color="MATERIAL"); print("PROPS", os.path.getsize(dst) // 1024, "kB")
