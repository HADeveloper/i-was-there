"""Headless Blender 5.2 stages.   tools/gpu.sh blender -b -P tools/library/bake.py -- STAGE [args]
  prep                      build the room, pack the lightmap, save work/room.npz (no GPU)
  lm BASIS SAMPLES [RES]    lightmap pass (0 flat, 1..3 tilted normals)
  vx BASIS SAMPLES          per-vertex pass
  env SAMPLES               panorama used for reflections
  shot NAME W H SAMPLES     look-dev render through the real camera
After the passes: .venv/bin/python tools/library/pack.py"""
import bpy, sys, os, json, time, pathlib, pickle
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); WORK = HERE / "work"; WORK.mkdir(exist_ok=True)
TEX = HERE.parent.parent / "public/library/tex"
A = sys.argv[sys.argv.index("--") + 1:]; stage = A[0]; T0 = time.time()
def log(*a): print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)
BASIS = [None, (np.sqrt(2 / 3), 0, 1 / np.sqrt(3)), (-1 / np.sqrt(6), 1 / np.sqrt(2), 1 / np.sqrt(3)), (-1 / np.sqrt(6), -1 / np.sqrt(2), 1 / np.sqrt(3))]
ATLAS = 2048
NOBAKE = {"glass", "night", "lampglass", "lampmetal"}
AVG = dict(stone=(.50, .44, .35), flag=(.36, .32, .26), oak=(.12, .07, .04), oakrough=(.16, .11, .075), books=(.16, .10, .06), leather=(.14, .07, .035), rug=(.25, .09, .07), linen=(.5, .42, .3), iron=(.03, .03, .032),
    bronze=(.25, .16, .07), wax=(.75, .66, .48), wax2=(.35, .03, .02), terracotta=(.42, .22, .12), reed=(.42, .30, .15), bread=(.45, .27, .12), gold=(.8, .55, .2), alabaster=(.7, .6, .47), resin=(.4, .18, .06), letter=(.6, .5, .35), writing=(.6, .5, .35), door=(.08, .05, .03))

def pack_charts(groups):
    """groups: {id: (w,h)} already scaled to metres*density. Returns px/m and {id:(atlas,x,y,rot)}"""
    def attempt(D, pad=4):
        items = []
        for k, (w, h) in groups.items():
            W, H = int(np.ceil(w * D)) + pad * 2, int(np.ceil(h * D)) + pad * 2; r = H > W
            if r: W, H = H, W
            if W > ATLAS: W, H, r = H, W, not r
            items.append((H, W, k, r))
        items.sort(reverse=True, key=lambda t: (t[0], t[1])); out = {}; sky = [[(0, ATLAS, 0)] for _ in range(2)]
        for H, W, k, r in items:   # skyline, bottom-left
            best = None
            for a in range(2):
                S = sky[a]
                for i, (sx, sw, sy) in enumerate(S):
                    if sx + W > ATLAS: continue
                    y = 0; need = W; j = i
                    while need > 0 and j < len(S): y = max(y, S[j][2]); need -= S[j][1]; j += 1
                    if y + H <= ATLAS and (best is None or (a, y + H, sx) < best[0]): best = ((a, y + H, sx), a, sx, y)
            if best is None: return None
            _, a, x, y = best; n = []
            for sx, sw, sy in sky[a]:
                l, rr = sx, sx + sw
                if rr <= x or l >= x + W: n.append((sx, sw, sy)); continue
                if l < x: n.append((l, x - l, sy))
                if rr > x + W: n.append((x + W, rr - x - W, sy))
            n.append((x, W, y + H)); n.sort(); m = []
            for s in n:
                if m and m[-1][2] == s[2] and m[-1][0] + m[-1][1] == s[0]: m[-1] = (m[-1][0], m[-1][1] + s[1], s[2])
                else: m.append(s)
            sky[a] = m; out[k] = (a, x + pad, y + pad, r)
        return out
    lo, hi = 10., 400.
    for _ in range(22):
        mid = (lo + hi) / 2; 
        if attempt(mid): lo = mid
        else: hi = mid
    return lo, attempt(lo)

def prep():
    import scene; bag, meta = scene.build(); log("built")
    groups = {}
    for (ch, mat, mode), ps in bag.g.items():
        if mode != "lm": continue
        for p in ps:
            g = groups.setdefault(p.atlas, [np.array([1e9, 1e9]), -np.array([1e9, 1e9]), p.dens]); g[0] = np.minimum(g[0], p.C.min(0)); g[1] = np.maximum(g[1], p.C.max(0))
    D, where = pack_charts({k: tuple((b - a) * d) for k, (a, b, d) in groups.items()}); log("charts", len(groups), "px/m", D)
    recs = []; arr = {k: [] for k in ("P", "N", "UV", "T", "UV1", "F")}; n = 0
    for (ch, mat, mode), ps in sorted(bag.g.items(), key=lambda kv: (kv[0][2], kv[0][1], kv[0][0])):
        byat = {}
        for p in ps:
            if mode == "lm":
                a, x, y, r = where[p.atlas]; lo = groups[p.atlas][0]; c = (p.C - lo) * p.dens * D
                if r: c = c[:, ::-1]
                byat.setdefault(a, []).append((p, (c + [x, y]) / ATLAS))
            else: byat.setdefault(-1, []).append((p, np.zeros((len(p.P), 2))))
        for a, lst in byat.items():
            v0, f0 = n, sum(len(f) for f in arr["F"])
            for p, uv1 in lst:
                lo, sp = p.UV.min(0), np.ptp(p.UV, axis=0).max()
                if sp > 7: p.UV = (p.UV - lo) * (7 / sp) + lo - np.floor(lo)
                elif lo.min() < 0 or p.UV.max() > 7.9: p.UV = p.UV - np.floor(lo)
                # drop any whole-tile offset so uvs fit the exporter's range
                arr["P"].append(p.P); arr["N"].append(p.N); arr["UV"].append(p.UV); arr["T"].append(p.T); arr["UV1"].append(uv1); arr["F"].append(p.F + n); n += len(p.P)
            recs.append(dict(chunk=ch, mat=mat, mode=mode, atlas=a, v0=v0, v1=n, f0=f0, f1=f0 + sum(len(p.F) for p, _ in lst)))
    d = {k: np.concatenate(v) for k, v in arr.items()}
    np.savez(WORK / "room.npz", **{k: v.astype(np.int64 if k == "F" else np.float32) for k, v in d.items()})
    (WORK / "recs.json").write_text(json.dumps(recs)); (WORK / "meta.json").write_text(json.dumps(meta)); log("verts", n, "tris", len(d["F"]), "recs", len(recs))

def gpu(s, samples):
    s.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences
    try: pr.compute_device_type = "METAL"; pr.get_devices(); [setattr(d, "use", d.type != "CPU") for d in pr.devices]; s.cycles.device = "GPU"
    except Exception as e: log("cpu", e)
    c = s.cycles; c.samples = samples; c.use_adaptive_sampling = False; c.max_bounces = 5; c.diffuse_bounces = 5; c.glossy_bounces = 1; c.transmission_bounces = 2; c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.use_denoising = False

def material(name, mat, basis, image=None, full=False):
    m = bpy.data.materials.new(name); t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); L = t.links.new
    b.inputs["Roughness"].default_value = .35 if mat in ("gold", "bronze") else .7
    if full and mat in ("gold", "bronze"): b.inputs["Metallic"].default_value = 1
    at = t.nodes.new("ShaderNodeAttribute"); at.attribute_name = "tint"
    mx = t.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    ci = [s for s in mx.inputs if s.type == "RGBA"]; co = [s for s in mx.outputs if s.type == "RGBA"][0]
    f = next((TEX / f"{mat}{e}" for e in (".webp", ".jpg", ".png") if (TEX / f"{mat}{e}").exists()), None)
    if f and mat != "books":
        im = bpy.data.images.load(str(f), check_existing=True); tx = t.nodes.new("ShaderNodeTexImage"); tx.image = im; uv = t.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UV0"; L(uv.outputs[0], tx.inputs[0]); L(tx.outputs[0], ci[0])
    else: ci[0].default_value = (*AVG.get(mat, (.4, .4, .4)), 1)
    if mat == "wax": ci[1].default_value = (1, 1, 1, 1)
    else: L(at.outputs["Color"], ci[1])
    L(co, b.inputs["Base Color"])
    if basis:
        nm = t.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "UV0"; nm.inputs["Color"].default_value = (*(np.array(BASIS[basis]) * .5 + .5), 1); L(nm.outputs[0], b.inputs["Normal"])
    if image: tx = t.nodes.new("ShaderNodeTexImage"); tx.image = image; uv = t.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UV1"; L(uv.outputs[0], tx.inputs[0]); t.nodes.active = tx; tx.select = True
    if full and mat in ("night",):
        em = t.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (.05, .09, .2, 1); em.inputs[1].default_value = 1.0; o = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); L(em.outputs[0], o.inputs[0])
    return m

def mesh(name, d, recs, mats):
    """one object from several records; keeps vertex order"""
    vi = np.concatenate([np.arange(r["v0"], r["v1"]) for r in recs]); remap = np.full(len(d["P"]), -1); remap[vi] = np.arange(len(vi))
    F = np.concatenate([d["F"][r["f0"]:r["f1"]] for r in recs]); F = remap[F]; mi = np.concatenate([np.full(r["f1"] - r["f0"], i) for i, r in enumerate(recs)])
    a, b, c = (d["P"][vi][F[:, k]] for k in range(3)); ok = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-12; F, mi = F[ok], mi[ok]
    me = bpy.data.meshes.new(name); me.vertices.add(len(vi)); me.vertices.foreach_set("co", d["P"][vi].ravel()); n = len(F)
    me.loops.add(n * 3); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32))
    names = {}; mm = np.zeros(len(recs), np.int32)
    for i, r in enumerate(recs):
        k = (r["mat"], r["atlas"])
        if k not in names: names[k] = len(names); me.materials.append(mats(r))
        mm[i] = names[k]
    me.polygons.foreach_set("material_index", mm[mi]); 
    for nm, k in (("UV0", "UV"), ("UV1", "UV1")): l = me.uv_layers.new(name=nm); l.data.foreach_set("uv", d[k][vi][F.ravel()].astype(np.float32).ravel())
    me.uv_layers["UV1"].active = True; me.uv_layers["UV1"].active_render = True
    at = me.color_attributes.new("tint", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.concatenate([d["T"][vi], np.ones((len(vi), 1))], 1).astype(np.float32).ravel())
    me.update(); me.normals_split_custom_set_from_vertices(d["N"][vi].tolist())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o, vi

def lights(meta):
    sc = bpy.context.scene; k = 1.0
    w = sc.world or bpy.data.worlds.new("w"); sc.world = w; bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None); bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0
    for i, f in enumerate(meta["flames"]):
        l = bpy.data.lights.new(f"f{i}", "POINT"); lamp = f["k"] == "lamp"; l.energy = (24 if lamp else 6.0) * k; l.color = (1, .64, .33) if lamp else (1, .60, .29); l.shadow_soft_size = .016 if lamp else .010
        o = bpy.data.objects.new(l.name, l); o.location = f["p"]; o.location.z += .02; sc.collection.objects.link(o)
    W = meta["window"]
    l = bpy.data.lights.new("moon", "SUN"); l.energy = 9.0; l.color = (.46, .64, 1.0); l.angle = np.radians(.9); o = bpy.data.objects.new("moon", l); sc.collection.objects.link(o)
    from mathutils import Vector
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector(meta["moon"]).to_track_quat("-Z", "Y")
    l = bpy.data.lights.new("sky", "AREA"); l.shape = "RECTANGLE"; l.size = W["hw"] * 2; l.size_y = W["z1"] - W["z0"]; l.energy = 16; l.color = (.42, .60, 1.0); o = bpy.data.objects.new("sky", l); o.location = (0, W["y"] + .1, (W["z0"] + W["z1"]) / 2)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, -1, -.15)).to_track_quat("-Z", "Z"); sc.collection.objects.link(o)
    # black shell so no moonlight leaks round the walls
    X, Y, Z = 4.45, 14.6, 5.1; y1 = Y + .56; q = [[(-X, -.12, -.1), (X, -.12, -.1), (X, -.12, Z), (-X, -.12, Z)], [(-X, -.12, -.1), (-X, y1, -.1), (-X, y1, Z), (-X, -.12, Z)], [(X, -.12, -.1), (X, y1, -.1), (X, y1, Z), (X, -.12, Z)], [(-X, -.12, Z), (X, -.12, Z), (X, y1, Z), (-X, y1, Z)],
         [(-X, y1, -.1), (-W["hw"], y1, -.1), (-W["hw"], y1, Z), (-X, y1, Z)], [(X, y1, -.1), (W["hw"], y1, -.1), (W["hw"], y1, Z), (X, y1, Z)], [(-W["hw"], y1, -.1), (W["hw"], y1, -.1), (W["hw"], y1, W["z0"]), (-W["hw"], y1, W["z0"])], [(-W["hw"], y1, W["z1"]), (W["hw"], y1, W["z1"]), (W["hw"], y1, Z), (-W["hw"], y1, Z)]]
    me = bpy.data.meshes.new("shell"); me.from_pydata([v for f in q for v in f], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(q))]); m = bpy.data.materials.new("black"); next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0, 0, 0, 1); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new("shell", me))

def denoise(a, name):
    """OIDN through the compositor"""
    h, w = a.shape[:2]; im = bpy.data.images.new("dn", w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1), np.float32)], 2).astype(np.float32).ravel()); p = str(WORK / f"_dn_{name}.exr"); im.file_format = "OPEN_EXR"; im.filepath_raw = p; im.save()
    sc = bpy.data.scenes.new("dn"); g = bpy.data.node_groups.new("dn", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); sc.compositing_node_group = g
    i = g.nodes.new("CompositorNodeImage"); i.image = bpy.data.images.load(p); i.image.colorspace_settings.name = "Non-Color"; dn = g.nodes.new("CompositorNodeDenoise"); o = g.nodes.new("NodeGroupOutput"); g.links.new(i.outputs[0], dn.inputs["Image"]); g.links.new(dn.outputs[0], o.inputs[0])
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_depth = "32"; r.engine = "BLENDER_WORKBENCH"; r.use_compositing = True
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; out = str(WORK / f"_dn_{name}_out.exr"); r.filepath = out; bpy.ops.render.render(write_still=True, scene=sc.name)
    q = bpy.data.images.load(out); q.colorspace_settings.name = "Non-Color"; b = np.empty(w * h * 4, np.float32); q.pixels.foreach_get(b); os.remove(p); os.remove(out); return b.reshape(h, w, 4)[..., :3]

def world(basis=0, target=None, full=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    d = dict(np.load(WORK / "room.npz")); recs = json.loads((WORK / "recs.json").read_text()); meta = json.loads((WORK / "meta.json").read_text()); imgs = []
    if target == "lm":
        for a in range(2): im = bpy.data.images.new(f"lm{a}", ATLAS, ATLAS, float_buffer=True, alpha=False); im.colorspace_settings.name = "Non-Color"; imgs.append(im)
    # the normal override only goes on the object being baked, so bounces stay the same
    lm = [r for r in recs if r["mode"] == "lm"]; vx = [r for r in recs if r["mode"] == "vx" and (r["mat"] not in NOBAKE or (full and r["mat"] == "night"))]
    mk = lambda r, on: material(f"{r['mat']}{r['atlas']}", r["mat"], basis if on else 0, imgs[r["atlas"]] if target == "lm" and r["atlas"] >= 0 else None, full)
    L = mesh("LM", d, lm, lambda r: mk(r, target == "lm")); V = mesh("VX", d, vx, lambda r: mk(r, target == "vx")); lights(meta); sc.view_layers[0].update(); return sc, d, recs, meta, L, V, imgs

if stage == "prep": prep()
elif stage in ("lm", "vx"):
    basis, spp = int(A[1]), int(A[2]); sc, d, recs, meta, L, V, imgs = world(basis, stage); gpu(sc, spp); o = (L if stage == "lm" else V)[0]; log("scene ready")
    bpy.context.view_layer.objects.active = o; o.select_set(True); b = sc.render.bake; b.use_pass_direct = b.use_pass_indirect = True; b.use_pass_color = False
    if stage == "lm":
        b.margin = 6; b.target = "IMAGE_TEXTURES"; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=6, use_clear=True); log("baked")
        for a, im in enumerate(imgs):
            x = np.empty(ATLAS * ATLAS * 4, np.float32); im.pixels.foreach_get(x); x = x.reshape(ATLAS, ATLAS, 4)[..., :3]; x = denoise(x, f"{a}{basis}"); np.save(WORK / f"lm{a}_{basis}.npy", x.astype(np.float16)); log("atlas", a, "median", np.median(x), "p99", np.percentile(x, 99))
    else:
        me = o.data; at = me.color_attributes.new("bake", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = at; b.target = "VERTEX_COLORS"; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target="VERTEX_COLORS"); log("baked")
        at = me.color_attributes["bake"]; x = np.empty(len(at.data) * 4, np.float32); at.data.foreach_get("color", x); full = np.zeros((len(d["P"]), 3), np.float32); full[V[1]] = x.reshape(-1, 4)[:, :3]; np.save(WORK / f"vx_{basis}.npy", full); log("median", np.median(full[V[1]]), "p99", np.percentile(full[V[1]], 99))
elif stage in ("env", "shot"):
    sc, d, recs, meta, L, V, imgs = world(0, None, True); gpu(sc, int(A[-1])); sc.cycles.use_denoising = True; sc.cycles.glossy_bounces = 3; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; r = sc.render; r.resolution_percentage = 100
    if stage == "env":
        cam.data.type = "PANO"; cam.data.panorama_type = "EQUIRECTANGULAR"; cam.location = (0, 7.0, 1.9); cam.rotation_euler = (np.pi / 2, 0, 0); r.resolution_x, r.resolution_y = 1024, 512; r.image_settings.file_format = "OPEN_EXR"; r.filepath = str(WORK / "env.exr"); bpy.ops.render.render(write_still=True)
        q = bpy.data.images.load(r.filepath); q.colorspace_settings.name = "Non-Color"; b = np.empty(1024 * 512 * 4, np.float32); q.pixels.foreach_get(b); np.save(WORK / "env.npy", b.reshape(512, 1024, 4)[..., :3])
    else:
        from mathutils import Vector
        V_ = dict(start=((0, 1.2, 1.6), (0, 9, 1.5)), desk=((-2.3, 2.6, 1.6), (-3.5, 1.75, 1.05)), win=((1.6, 9.8, 1.6), (-.4, 14.6, 1.9)), table=((1.9, 4.2, 1.6), (-.2, 7.2, .75)), back=((0, 12.0, 1.6), (0, 0, 1.6)), up=((1.5, 3, 1.6), (-3, 9, 3.8)))
        p, q = V_[A[1]]; cam.location = p; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = (Vector(q) - Vector(p)).to_track_quat("-Z", "Y"); cam.data.angle = np.radians(82); cam.data.clip_start = .02; r.resolution_x, r.resolution_y = int(A[2]), int(A[3]); r.image_settings.file_format = "PNG"; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = float(os.environ.get("EXPO", 1.5)); r.filepath = str(WORK / f"shot_{A[1]}.png"); bpy.ops.render.render(write_still=True)
log("done", stage)
