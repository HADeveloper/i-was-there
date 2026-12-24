"""Blender: lets one piece of cloth fall on a body. blender -b --factory-startup -P drape.py -- in.npz out.npz
in: BV,BF (what it falls on), GV,GF (closed starting shape), cut (json: which parts to open), rest (json: how much wider the real cloth is), frames, voxel, belt"""
import bpy, sys, json, numpy as np, time
a = sys.argv[sys.argv.index('--') + 1:]; Z = np.load(a[0], allow_pickle=True); P = json.loads(str(Z['par'])); t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
Q = lambda v: np.c_[v[:, 0], -v[:, 2], v[:, 1]]; Qi = lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]]     # y up <-> z up
def mk(n, V, F): m = bpy.data.meshes.new(n); m.from_pydata(Q(V).tolist(), [], F.tolist()); m.update(); o = bpy.data.objects.new(n, m); sc.collection.objects.link(o); return o
def co(m): v = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', v); return Qi(v.reshape(-1, 3))
B = mk('body', Z['BV'], Z['BF']); B.modifiers.new('c', 'COLLISION'); B.collision.thickness_outer = P.get('gap', .004); B.collision.thickness_inner = .01; B.collision.cloth_friction = P.get('friction', 12); B.collision.damping = .6
G = mk('cloth', Z['GV'], Z['GF']); bpy.context.view_layer.objects.active = G; r = G.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = P['voxel']; r.use_smooth_shade = True; bpy.ops.object.modifier_apply(modifier='r'); s = G.modifiers.new('s', 'SMOOTH'); s.iterations = 6; s.factor = .5; bpy.ops.object.modifier_apply(modifier='s')
print('N remeshed', len(G.data.vertices), co(G.data).min(0), co(G.data).max(0), flush=True)
import bmesh
bm = bmesh.new(); bm.from_mesh(G.data); bm.verts.ensure_lookup_table(); V = co(G.data); J = {k: np.array(v) for k, v in P['J'].items()}; kill = np.zeros(len(V), bool); x, y, z = V.T
kill |= y < P['hem'] + (.012 * np.sin(np.arctan2(x, z) * 3 + 1) if P['hem'] > .02 else 0) + (0 if not P.get('uneven') else np.where(z > 0, np.interp(x, [-.24, .24], P['uneven'][:2]), np.interp(x, [-.24, .24], P['uneven'][2:])) * 1. + .014 * np.sin(np.arctan2(x, z) * 5) )
nk = J['neck']; kill |= (np.hypot(x / 1.1, z - nk[2] - P.get('neckz', .012)) < P['neck']) & (y > nk[1] - .10)
if P.get('open'): kill |= (np.abs(x - .02) < P['open'] * np.clip((J['neck'][1] - y) / .2, .15, 1)) & (z > 0)
if P.get('one'): kill |= np.where(z > 0, x < P['one'][0] + (nk[1] - y) * P['one'][1], x < -.15) & (y < nk[1] + .3)
if P.get('wrap'):                                      # under the right arm, over the left shoulder: [height at the right side, at the breastbone] below the neck, front then back
    a_, b_, c_, d_ = P['wrap']; kill |= np.where(z > nk[2], y > nk[1] - np.interp(x, [-.24, -.02, .075], [a_, b_, -.3]), y > nk[1] - np.interp(x, [-.24, -.05, .06], [c_, d_, -.3]))
if P.get('swag'): kill |= (z > .0) & (y < nk[1] - np.interp(x, [-.20, -.13, -.02, .10, .20], P['swag'])) & (x < .20); kill |= (x < -.165) & (y < J['armR'][1] + .03) & (z > -.06)
if P.get('cape'): kill |= (z > P['cape'] + .02) & (y < J['armL'][1] - .02)
par = {}
for s_ in 'LR':
    S, E, W = J['arm' + s_], J['fore' + s_], J['hand' + s_]; T = E + (W - E) * P.get('sleeve', 1.); d = (T - E) / np.linalg.norm(T - E); k = 1 if s_ == 'L' else -1; outer = x * k > S[0] * k
    if P.get('sleeve') is not None: kill |= outer & ((V - T) @ d > 0) & (np.linalg.norm((V - T) - ((V - T) @ d)[:, None] * d, axis=1) < .19)
    elif P.get('armcut') is not None: d1 = (E - S) / np.linalg.norm(E - S); side = x * k > (abs(S[0]) + (S[1] - y) * abs(d1[0] / d1[1]) - .10 if P.get('sides') else abs(S[0]) - .02); kill |= side & (x * k > abs(S[0]) - .02) & ((V - S) @ d1 > P['armcut'] * np.linalg.norm(E - S))
bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(kill)], context='VERTS'); 
seen, parts = set(), []
for v in bm.verts:
    if v in seen: continue
    st, c = [v], []; seen.add(v)
    while st:
        u = st.pop(); c.append(u)
        for e in u.link_edges:
            w = e.other_vert(u)
            if w not in seen: seen.add(w); st.append(w)
    parts.append(c)
parts.sort(key=len, reverse=True); bmesh.ops.delete(bm, geom=[v for p in parts[1:] for v in p], context='VERTS'); 
for _ in range(14):                                  # hems are cut straight, not in steps
    new = {}
    for v in bm.verts:
        if v.is_boundary: n = [e.other_vert(v).co for e in v.link_edges if e.is_boundary]; new[v] = v.co * .4 + sum(n, v.co * 0) / len(n) * .6
    for v, c_ in new.items(): v.co = c_
bm.to_mesh(G.data); bm.free(); V = co(G.data); x, y, z = V.T
# the cloth is really wider than the shape it starts in: it has to fall into folds
W = V.copy(); R = P['rest']; ys = np.array([p[0] for p in R]); fs = np.array([p[1] for p in R]); f = np.interp(y, ys, fs); W[:, 0] *= f; W[:, 2] = (W[:, 2] - nk[2]) * f + nk[2]
for s_ in 'LR':
    S, E, H = J['arm' + s_], J['fore' + s_], J['hand' + s_]; k = 1 if s_ == 'L' else -1; d = (H - S) / np.linalg.norm(H - S); q = V - S; t = q @ d; rad = q - t[:, None] * d; w = np.clip((x * k - abs(S[0]) - .0) / .06, 0, 1) * (np.linalg.norm(rad, axis=1) < .17); w = (w * w * (3 - 2 * w))[:, None]; W = W * (1 - w) + (S + t[:, None] * d * P.get('long', 1.04) + rad * P.get('sleevewide', 1.35)) * w
if P.get('belt'): b = np.exp(-((y - P['belt'] ) / .012) ** 2) * (np.abs(x) < .26); W[:, 0] = W[:, 0] * (1 - b) + V[:, 0] * P.get('beltk', .74) * b; W[:, 2] = W[:, 2] * (1 - b) + V[:, 2] * P.get('beltk', .74) * b
rng = np.random.default_rng(P.get('seed', 1)); N = np.empty(len(V) * 3, 'f4'); G.data.vertices.foreach_get('normal', N); V2 = V + Qi(N.reshape(-1, 3)) * rng.normal(0, .0012, len(V))[:, None]; G.data.vertices.foreach_set('co', Q(V2).astype('f4').ravel())
G.shape_key_add(name='Basis'); sk = G.shape_key_add(name='rest'); sk.data.foreach_set('co', Q(W).astype('f4').ravel()); sk.value = 0
pin = G.vertex_groups.new(name='pin'); pv = np.zeros(len(V))
if P.get('pin'): pv = np.clip((y - P['pin'][0]) / (P['pin'][1] - P['pin'][0]), 0, 1) * (np.hypot(x, z - nk[2]) < P['pin'][2])
for i in np.flatnonzero(pv > 0): pin.add([int(i)], float(pv[i]), 'REPLACE')
c = G.modifiers.new('cl', 'CLOTH'); S = c.settings; S.quality = P.get('quality', 6); S.mass = .25; S.tension_stiffness = S.compression_stiffness = P.get('stiff', 12); S.shear_stiffness = 4; S.bending_stiffness = P.get('bend', .35); S.tension_damping = S.compression_damping = 8; S.shear_damping = 5; S.air_damping = 1.5; S.rest_shape_key = sk; S.vertex_group_mass = 'pin'; S.pin_stiffness = 1; c.collision_settings.distance_min = P.get('gap', .004); c.collision_settings.collision_quality = 3; c.collision_settings.use_self_collision = bool(P.get('self')); c.collision_settings.self_distance_min = .004
n = P.get('frames', 60); sc.frame_start, sc.frame_end = 1, n; c.point_cache.frame_start, c.point_cache.frame_end = 1, n; print('cloth verts', len(V), flush=True)
for i in range(1, n + 1): sc.frame_set(i)
s = G.modifiers.new('sm', 'SMOOTH'); s.iterations = 1; s.factor = .3; u = G.modifiers.new('su', 'SUBSURF'); u.levels = P.get('sub', 1); u.render_levels = u.levels
e = G.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); F = np.empty(len(e.loop_triangles) * 3, 'i4'); e.loop_triangles.foreach_get('vertices', F); np.savez(a[1], V=co(e), F=F.reshape(-1, 3)); print('DRAPED', len(e.vertices), f'{time.time()-t0:.0f}s', flush=True)
