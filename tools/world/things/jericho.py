"""Jericho (Joshua 2 and 6): Rahab's house in the city wall, inside and out, with its door, bar and ladder; bundles of flax; a date palm near and far; the ark of the covenant wholly under its blue cloth on two staves; the captain's curved sword; a flake of flint.
blender -b --factory-startup -P tools/world/things/jericho.py [-- name ...]  ->  public/world/things/jericho.glb
The house carries uv in metres and, in its vertex colours, how much open sky each point sees (red) and small worn shades (green); src/world/war/jericho_wall.ts gives it its brick, stone and plaster. Everything else carries painted vertices.
three's axes: x right (east), y up, z towards the viewer (south). The house: origin on the plain under the middle of its wall, the outer face at x = 4, floor at 5.6, roof at 8.6."""
import os
H = os.path.dirname(os.path.abspath(__file__)); src = open(f"{H}/elah.py").read(); __file__ = f"{H}/elah.py"; exec(src[:src.index("# --- the stick")])
FLOOR, CEIL, ROOF, TOP = 5.6, 8.1, 8.6, 9.5; X0, X1, ZO = -3.5, 4.0, 3.4; IX0, IX1, IZ = -3.0, 2.6, 2.8
WIN = (-.55, .45, 6.55, 7.65); SIDE = (1.45, 2.35, 6.50, 7.60); DOOR = (.15, 1.15, 5.6, 7.45); HATCH = (-2.65, -1.75, 1.55, 2.45)     # z z y y | x x y y | z z y y | x x z z
def named_mat(n): m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; return m
class Shell:
    """faces on planes, cut fine, with holes; uv in metres"""
    def __init__(s): s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new("UVMap"); s.at = {}; s.mats = []
    def v(s, p): k = tuple(round(float(c), 4) for c in p); q = s.at.get(k); q = q or s.at.setdefault(k, s.bm.verts.new(B(*k))); return q
    def face(s, pts, uvs, mat, out):
        vs = [s.v(p) for p in pts]
        if len(set(vs)) < 3: return
        a, b, c = [np.array(p, float) for p in pts[:3]]
        if np.cross(b - a, c - a).dot(out) < 0: vs, uvs = vs[::-1], uvs[::-1]
        try: f = s.bm.faces.new(vs)
        except ValueError: return
        if mat not in s.mats: s.mats.append(mat)
        f.material_index = s.mats.index(mat); f.smooth = True
        for l, t in zip(f.loops, uvs): l[s.uv].uv = t
    def grid(s, us, vs, place, mat, out, holes=(), uv=None):
        us, vs = sorted({round(float(a), 4) for a in us}), sorted({round(float(a), 4) for a in vs}); uv = uv or (lambda a, b: (a, b))
        for a0, a1 in zip(us, us[1:]):
            for b0, b1 in zip(vs, vs[1:]):
                a, b = (a0 + a1) / 2, (b0 + b1) / 2
                if any(h[0] < a < h[1] and h[2] < b < h[3] for h in holes): continue
                c = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]; s.face([place(*q) for q in c], [uv(*q) for q in c], mat, np.array(out, float))
    def done(s, name, wob=.016):
        for v in s.bm.verts: x, y, z = v.co.x, v.co.z, -v.co.y; v.co += B(*[wob * nz(x * 1.1 + k * 9, y * 1.1, z * 1.1) + wob * .30 * nz(x * 4.3, y * 4.3 + k * 9, z * 4.3) for k in range(3)])
        o = ob(name, s.bm); [o.data.materials.append(named_mat(m)) for m in s.mats]; act(o); bpy.ops.object.shade_auto_smooth(angle=math.radians(38)) if hasattr(bpy.ops.object, "shade_auto_smooth") else None
        for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
        return o
cuts = lambda a, b, st, *more: list(np.linspace(a, b, max(1, round((b - a) / st)) + 1)) + [m for m in more if a < m < b]
def reveal(S, plane, h, a, b, mat, st=.24):                                  # the four sides of an opening through a wall, from depth a to depth b
    u0, u1, y0, y1 = h; P = (lambda d, u, y: (d, y, u)) if plane == "x" else (lambda d, u, y: (u, y, d)); N = (lambda u, y: (0, y, u)) if plane == "x" else (lambda u, y: (u, y, 0)); D = cuts(min(a, b), max(a, b), st)
    S.grid(D, cuts(y0, y1, st), lambda d, y: P(d, u0, y), mat, N(1, 0)); S.grid(D, cuts(y0, y1, st), lambda d, y: P(d, u1, y), mat, N(-1, 0)); S.grid(D, cuts(u0, u1, st), lambda d, u: P(d, u, y0), mat, N(0, 1)); S.grid(D, cuts(u0, u1, st), lambda d, u: P(d, u, y1), mat, N(0, -1))
def outside():
    S = Shell(); st = .42; F = 3.2; flare = lambda y: .95 * (1 - y / F) ** 1.15 if y < F else 0
    Y0, Y1 = cuts(0, F, .45), cuts(F, TOP, st, WIN[2], WIN[3], ROOF)
    for ys, mat in ((Y0, "rubble"), (Y1, "mudbrick")):
        S.grid(cuts(-ZO, ZO, st, WIN[0], WIN[1]), ys, lambda z, y: (X1 + flare(y), y, z * (1 + flare(y) / ZO)), mat, (1, 0, 0), [WIN]); S.grid(cuts(-ZO, ZO, st, DOOR[0], DOOR[1]), ys + ([DOOR[2], DOOR[3]] if ys is Y1 else []), lambda z, y: (X0, y, z * (1 + flare(y) / ZO)), mat, (-1, 0, 0), [DOOR])
        S.grid(cuts(X0, X1, st, SIDE[0], SIDE[1]), ys + ([SIDE[2], SIDE[3]] if ys is Y1 else []), lambda x, y: (x + flare(y) * max(0, x) / X1, y, -ZO - flare(y)), mat, (0, 0, -1), [SIDE]); S.grid(cuts(X0, X1, st), ys, lambda x, y: (x + flare(y) * max(0, x) / X1, y, ZO + flare(y)), mat, (0, 0, 1))
    reveal(S, "x", WIN, IX1, X1, "plaster"); reveal(S, "z", SIDE, -IZ, -ZO, "plaster"); reveal(S, "x", DOOR, X0, IX0, "plaster")
    # the roof and its parapet, worn down in one place
    t = .34; S.grid(cuts(X0 + t, X1 - t, .36, HATCH[0], HATCH[1]), cuts(-ZO + t, ZO - t, .36, HATCH[2], HATCH[3]), lambda x, z: (x, ROOF + .03 * math.sin(x * 1.3) * math.cos(z), z), "mudroof", (0, 1, 0), [HATCH])
    low = lambda x, z: TOP - .34 * float(sm(1.3, .4, abs(z + 1.2))) * (x > 3) - .05 - .10 * (nz(x * 1.4, z * 1.4, 4) * .5 + .5)
    S.grid(cuts(-ZO, ZO, st, WIN[0], WIN[1]), [0, 1], lambda z, k: (X1 - t * k, TOP - 0, z), "mudbrick", (0, 1, 0)); S.grid(cuts(-ZO, ZO, st, DOOR[0], DOOR[1]), [0, 1], lambda z, k: (X0 + t * k, TOP, z), "mudbrick", (0, 1, 0)); S.grid(cuts(X0, X1, st, SIDE[0], SIDE[1]), [0, 1], lambda x, k: (x, TOP, -ZO + t * k), "mudbrick", (0, 1, 0)); S.grid(cuts(X0, X1, st), [0, 1], lambda x, k: (x, TOP, ZO - t * k), "mudbrick", (0, 1, 0))
    ys = cuts(ROOF, TOP, .3); S.grid(cuts(-ZO, ZO, st, WIN[0], WIN[1]), ys, lambda z, y: (X1 - t, y, z), "plaster", (-1, 0, 0)); S.grid(cuts(-ZO, ZO, st, DOOR[0], DOOR[1]), ys, lambda z, y: (X0 + t, y, z), "plaster", (1, 0, 0)); S.grid(cuts(X0, X1, st, SIDE[0], SIDE[1]), ys, lambda x, y: (x, y, -ZO + t), "plaster", (0, 0, 1)); S.grid(cuts(X0, X1, st), ys, lambda x, y: (x, y, ZO - t), "plaster", (0, 0, -1))
    hx0, hx1, hz0, hz1 = HATCH; rim = ROOF + .07
    for f, o_ in ((lambda a, y: (hx0, y, a), (1, 0, 0)), (lambda a, y: (hx1, y, a), (-1, 0, 0))): S.grid(cuts(hz0, hz1, .3), [CEIL, ROOF], f, "plaster", o_)
    for f, o_ in ((lambda a, y: (a, y, hz0), (0, 0, 1)), (lambda a, y: (a, y, hz1), (0, 0, -1))): S.grid(cuts(hx0, hx1, .3), [CEIL, ROOF], f, "plaster", o_)
    for v in S.bm.verts:
        if abs(v.co.z - TOP) < 1e-3: v.co.z = low(v.co.x, -v.co.y)
    return S.done("outside", .022)
def room():
    S = Shell(); st = .28; ys = cuts(FLOOR, CEIL, st)
    S.grid(cuts(-IZ, IZ, st, WIN[0], WIN[1]), ys + [WIN[2], WIN[3]], lambda z, y: (IX1, y, z), "plaster", (-1, 0, 0), [WIN]); S.grid(cuts(-IZ, IZ, st, DOOR[0], DOOR[1]), ys + [DOOR[3]], lambda z, y: (IX0, y, z), "plaster", (1, 0, 0), [DOOR])
    S.grid(cuts(IX0, IX1, st, SIDE[0], SIDE[1]), ys + [SIDE[2], SIDE[3]], lambda x, y: (x, y, -IZ), "plaster", (0, 0, 1), [SIDE]); S.grid(cuts(IX0, IX1, st), ys, lambda x, y: (x, y, IZ), "plaster", (0, 0, -1))
    S.grid(cuts(X0, IX1, st), cuts(-IZ, IZ, st, DOOR[0], DOOR[1]), lambda x, z: (x, FLOOR, z), "floor", (0, 1, 0), [(X0, IX0, -9, DOOR[0]), (X0, IX0, DOOR[1], 9)]); S.grid(cuts(IX0, IX1, st, HATCH[0], HATCH[1]), cuts(-IZ, IZ, st, HATCH[2], HATCH[3]), lambda x, z: (x, CEIL, z), "straw", (0, -1, 0), [HATCH])
    # a bench of clay along the south wall, and a shelf let into the north one
    bx0, bx1, bz, by = -.9, 2.3, IZ - .46, FLOOR + .36; S.grid(cuts(bx0, bx1, st), cuts(bz, IZ, st), lambda x, z: (x, by, z), "plaster", (0, 1, 0)); S.grid(cuts(bx0, bx1, st), cuts(FLOOR, by, .2), lambda x, y: (x, y, bz), "plaster", (0, 0, -1)); [S.grid(cuts(bz, IZ, st), cuts(FLOOR, by, .2), lambda z, y, x=x: (x, y, z), "plaster", (o_, 0, 0)) for x, o_ in ((bx0, -1), (bx1, 1))]
    o = S.done("room", .014); R_ = np.random.default_rng(3); logs = []
    for i, x in enumerate(np.arange(IX0 + .32, IX1, .62)):                    # poplar beams from wall to wall under the reeds
        if HATCH[0] - .09 < x < HATCH[1] + .09: x = HATCH[1] + .13
        r = .075 + .02 * R_.random(); logs.append(tube([(x + .02 * nz(i, t * 3, 1), CEIL - r * .75 + .02 * nz(i, t * 2, 5), L1(-IZ - .05, IZ + .05, t)) for t in np.linspace(0, 1, 7)], lambda t: r * (1 + .12 * nz(t * 5, i, 2)), 9, None, False))
    logs.append(tube([(IX1 - .10, WIN[3] + .20 + .008 * nz(t * 4, 2, 2), L1(-1.05, .95, t)) for t in np.linspace(0, 1, 9)], lambda t: .043, 10))     # the beam over the window
    logs += [tube([(IX1 - .16, WIN[3] + .20, s), (IX1 + .06, WIN[3] + .20, s)], .055, 8) for s in (-1.0, .9)]
    for l in logs: uvwood(l); l.data.materials.append(named_mat("wood"))
    return join("room", o, *logs)
def uvwood(o):
    me = o.data; uv = (me.uv_layers.active or me.uv_layers.new(name="UVMap")).data; P = np.array([v.co[:] for v in me.vertices]); ext = P.max(0) - P.min(0); a = int(ext.argmax()); b, c = [i for i in range(3) if i != a]; m = P.mean(0)
    for f in me.polygons:
        for li in f.loop_indices: q = P[me.loops[li].vertex_index]; uv[li].uv = (math.atan2(q[c] - m[c], q[b] - m[b]) * .12, q[a])
def door():                                                                  # five boards on two battens; hinge at the origin, the leaf goes to +z, its inner face to +x
    P = []; w = DOOR[1] - DOOR[0] - .02; h = DOOR[3] - DOOR[2] - .03
    for i in range(5): b = box(.045, h - .015 * (i % 2), w / 5 - .008, 1, .006); move(b, (0, h / 2 + .01, w * (i + .5) / 5), (0, 0, 0)); P.append(b)
    P += [move(box(.05, .11, w * .94, 1, .008), (.045, y, w / 2)) for y in (.32, h - .34)] + [move(box(.07, .05, .13, 1, .01), (.10, 1.02, z)) for z in (.12, w - .12)]
    for b in P: uvwood(b); b.data.materials.append(named_mat("wood"))
    return join("door", *P)
def bar(): o = box(.075, .10, 1.34, 2, .014); [setattr(v, "co", v.co + B(.006 * nz(v.co.y * 3, 1, 1), .008 * nz(v.co.y * 3, 2, 1), 0)) for v in o.data.vertices]; uvwood(o); o.data.materials.append(named_mat("wood")); return named(o, "bar")
def ladder():                                                                # foot at the origin, leaning to -x... up through the hatch
    a, b = np.array((.62, 0, 0)), np.array((-.10, 3.65, 0)); P = [tube([a + (b - a) * t + np.array((.02 * nz(t * 3, s, 1), 0, s * (.23 - .03 * t))) for t in np.linspace(0, 1, 7)], lambda t: .034 - .006 * t, 8) for s in (1, -1)]
    P += [tube([a + (b - a) * t + np.array((0, 0, s * .27)) for s in (-1, 1)], .021, 7) for t in np.linspace(.08, .94, 11)]
    for q in P: uvwood(q); q.data.materials.append(named_mat("wood"))
    return join("ladder", *P)
# --- flax: pulled whole and laid to dry, a hundred pale stalks tied in the middle, brown seed heads at one end. Along x, lying on y = 0
def flax(name, n, seg, L=1.05, r=.105, seed=1, loose=False):
    R_ = np.random.default_rng(seed); bm = bmesh.new(); C_ = []
    for i in range(n):
        a, q = R_.uniform(0, 6.28), math.sqrt(R_.random()) * r; oy, oz = math.sin(a) * q * .62, math.cos(a) * q * 1.25; x0 = -L / 2 + R_.uniform(-.09, .09); x1 = x0 + L * R_.uniform(.86, 1.06); sp = R_.uniform(1.15, 1.9) if not loose else R_.uniform(1.6, 3.4); w = R_.uniform(.0032, .0052) * (1.9 if n < 60 else 1); tw = R_.uniform(0, 3.14); bend = R_.uniform(-.05, .05); shade = R_.uniform(.66, 1.12); green = R_.uniform(0, 1) ** 3; rows = []
        for k in range(seg + 1):
            t = k / seg; x = x0 + (x1 - x0) * t; f = 1 + (sp - 1) * (abs(t - .5) * 2) ** 1.5; y = max(.006, oy * f + r * .62 + bend * (t - .5) ** 2 * 3 - .05 * (abs(t - .5) * 2) ** 2 * (oy < 0)); z = oz * f + bend * .5 * math.sin(t * 3)
            for s in (-1, 1): rows.append(bm.verts.new(B(x, y + s * w * math.sin(tw), z + s * w * math.cos(tw))))
            c = np.array([.66, .54, .315]) * shade * (1 - .30 * green * np.array([1, .35, 1])); head_ = t > .93 or (k == seg); C_ += [tuple(c * (1 if not head_ else .55))] * 2
        for k in range(seg): bm.faces.new((rows[k * 2], rows[k * 2 + 1], rows[k * 2 + 3], rows[k * 2 + 2]))
        if n >= 60 and i % 2 == 0:                                            # seed balls
            e = B(x1, max(.01, oy * sp + r * .62), oz * sp)
            b_ = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.0085)["verts"] if i % 6 == 0 else []
            for v in b_: v.co += e; C_.append((.25, .15, .065))
    bm.verts.index_update(); o = ob(name, bm); lay = o.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(C_): lay.data[i].color = (*c, 1)
    o.data.materials.append(flaxmat); 
    if loose: return named(o, name)
    band = paint(tube([(.012 * math.sin(a * 3), r * .62 + math.sin(a) * r * .70, math.cos(a) * r * 1.32) for a in np.linspace(0, 6.4, 22)], .0085, 5), lambda x, y, z: (.33, .22, .10)); return join(name, o, band)
flaxmat = bpy.data.materials.new("flax"); flaxmat.use_nodes = True; flaxmat.use_backface_culling = False; _v = flaxmat.node_tree.nodes.new("ShaderNodeVertexColor"); _v.layer_name = "Color"; flaxmat.node_tree.links.new(_v.outputs[0], flaxmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); flaxmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .8
# --- a date palm: rough trunk of old leaf stumps, a crown of long feathered leaves, dead ones hanging under it
def palm(name, fronds, leaf, seg, seed=2, tall=7.6):
    R_ = np.random.default_rng(seed); lean = .7; top = np.array((lean, tall, .2)); trunk = tube([(lean * t ** 1.8, tall * t, .2 * t ** 2) for t in np.linspace(0, 1, 15 if seg > 8 else 5)], lambda t: (.21 + .13 * (1 - t) ** 6 + .05 * float(sm(.9, 1, t))) * (1 + (.09 * ((t * 40) % 1) if seg > 8 else 0)), seg, None, False)
    P = [paint(trunk, lambda x, y, z: [v * (.75 + .5 * (nz(math.atan2(z, x) * 4, y * 7, 1) * .5 + .5)) * (.75 if (y * 5.2) % 1 < .25 else 1.05) for v in (.24, .185, .13)])]; bm = bmesh.new(); C_ = []
    for i in range(fronds):
        dead = i >= fronds * .82; a = i * 2.39996 + R_.uniform(-.2, .2); up = R_.uniform(-1.25, -.75) if dead else 1.25 - 1.55 * (i / (fronds * .82)) ** .9 + R_.uniform(-.1, .1); L = R_.uniform(2.5, 3.3) * (.72 if dead else 1); d = np.array((math.cos(a), 0, math.sin(a))); side = np.array((-math.sin(a), 0, math.cos(a))); p = top.copy(); an = up; rib = [p.copy()]; N_ = leaf; 
        for k in range(N_): an -= (.10 + .16 * k / N_) * 12 / N_ * (.35 if dead else 1); p = p + (d * math.cos(an) + np.array((0, 1, 0)) * math.sin(an)) * L / N_; rib.append(p.copy())
        g = np.array((.115, .150, .062)) * R_.uniform(.75, 1.3) if not dead else np.array((.30, .215, .115)) * R_.uniform(.7, 1.1); tw = R_.uniform(-.35, .35)
        for k in range(N_):
            t = (k + .5) / N_; q0, q1 = rib[k], rib[k + 1]; ln = .62 * math.sin(math.pi * min(1, .10 + t * .93)) ** .6 * (L / 3); dr = (q1 - q0) / np.linalg.norm(q1 - q0); upv = np.cross(side, dr); upv = upv if upv[1] > 0 else -upv
            for s in (-1, 1):
                wd = side * math.cos(tw) + upv * math.sin(tw) * s; tip = q0 + dr * ln * .72 + wd * s * ln * .72 + upv * .16 * ln - np.array((0, .22 * ln * (1 + t), 0)) + R_.normal(0, .02, 3); vs = [bm.verts.new(B(*c)) for c in (q0, q0 + (q1 - q0) * (.62 if leaf > 12 else .92), tip)]; bm.faces.new(vs); sh = R_.uniform(.8, 1.25); C_ += [tuple(g * .8 * sh), tuple(g * .8 * sh), tuple(g * 1.35 * sh)]
        if leaf > 12: r_ = [[bm.verts.new(B(*(rib[k] + side * s * .022 * (1 - k / N_ * .8)))) for s in (-1, 1)] for k in range(0, N_ + 1, 3)]; [bm.faces.new((x[0], x[1], y[1], y[0])) for x, y in zip(r_, r_[1:])]; C_ += [(.24, .22, .11)] * (2 * len(r_))
    o = ob("f", bm); lay = o.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); [setattr(lay.data[i], "color", (*c, 1)) for i, c in enumerate(C_)]; o.data.materials.append(flaxmat); return join(name, *P, o)
# --- the ark under its cloth wholly of blue (Numbers 4:6), the shapes of the mercy seat and the wings only guessed at; the staves run along x at shoulder height
def ark():
    a, b, base, top = .60, .37, 1.02, 1.02 + .72; nr, ns = 26, 112; bm = bmesh.new(); G_ = []; low = .80
    def wings(x, z): return .17 * float(sm(.52, .20, abs(x))) * math.exp(-(z / .20) ** 2) * (1 + .22 * math.exp(-((abs(x) - .22) / .12) ** 2))        # what the cover hides: a low long rise, no more
    for i in range(nr + 1):
        row = []
        for j in range(ns):
            th = 2 * math.pi * j / ns; c, s = math.cos(th), math.sin(th); e = (abs(c / a) ** 6 + abs(s / b) ** 6) ** (-1 / 6); ex, ez = c * e, s * e
            if i <= 12: t = i / 12; x, z = ex * t, ez * t; y = top + wings(x, z) + .012 * nz(x * 6, z * 6, 1); fold = 0
            else:
                t = (i - 12) / (nr - 12); arc = th * 7 + 1.3 * nz(c * 2, s * 2, 3); fold = (math.sin(arc * 1.6) * .5 + .5 * math.sin(arc * 2.9 + 1)) * t; out = .015 + .075 * t + .042 * fold; n_ = np.array((c / a, s / b)); n_ /= np.linalg.norm(n_); x, z = ex + n_[0] * out, ez + n_[1] * out; y = top - (top - low) * t + .05 * t * math.sin(th * 4 + 1) - .02 * fold * t; y = y if t > .02 else top - .01
            row.append(bm.verts.new(B(x, y, z)))
        G_.append(row)
    for r0, r1 in zip(G_, G_[1:]):
        for j in range(ns): bm.faces.new((r0[j], r0[(j + 1) % ns], r1[(j + 1) % ns], r1[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); cl = paint(ob("c", bm), lambda x, y, z: [v * (.72 + .50 * (nz(x * 5, y * 2.2, z * 5) * .5 + .5)) * (1.7 if abs(y - low - .085) < .018 else 1) for v in (.020, .052, .235)])
    P = [cl] + [paint(tube([(-1.95, 1.43, s * .43), (-.6, 1.435, s * .43), (.6, 1.435, s * .43), (1.95, 1.43, s * .43)], .034, 10), tone((.52, .345, .105), .3, 8)) for s in (1, -1)] + [paint(tube([(s * 1.95, 1.43, q * .43), (s * 1.99, 1.43, q * .43)], .040, 10), tone((.52, .345, .105), .3, 8)) for s in (1, -1) for q in (1, -1)]
    return join("ark", *P)
def sword():                                                                 # the curved bronze sword of Canaan: grip at the origin, blade down -y
    p = path([(0, .10, 0), (0, -.06, 0), (0, -.16, 0), (.05, -.24, 0), (.075, -.36, 0), (.03, -.47, 0), (-.03, -.53, 0)], 6); b = paint(tube(p[6:], lambda t: .030 * (1 - .55 * t ** 3), 10, lambda t, a: abs(math.cos(a)) ** 1.0 * .14 + abs(math.sin(a)) * 1.0), tone(BRONZE, .35, 30), bronze); g = paint(tube(p[:8], .0145, 9), grainy(WOODC, 1)); k, s_ = ball(1, 1, 1, 10, 7); [setattr(v, "co", Vector((v.co.x * .024, v.co.y * .024, v.co.z * .016 + .105))) for v in k.data.vertices]; return join("sword", b, g, paint(k, tone(BRONZE, .3, 30), bronze))
def flint():                                                                 # a struck flake: a thick back, one long edge
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); o = ob("flint", bm); R_ = np.random.default_rng(8); planes = [(lambda n: (n / np.linalg.norm(n), R_.uniform(.55, .85)))(R_.normal(0, 1, 3)) for _ in range(16)]
    for v in o.data.vertices:
        q = np.array(v.co[:]); [q := q - n * max(0, q.dot(n) - d) for n, d in planes]; v.co = Vector((q[0] * .017 * (1 - .35 * q[2]), q[1] * .0075 * (1 + .5 * q[0]), q[2] * .040))
    [setattr(p, "use_smooth", False) for p in o.data.polygons]; return named(paint(o, lambda x, y, z: [v * (.8 + .5 * nz(x * 90, y * 90, z * 90)) for v in ((.15, .13, .115) if y < .003 else (.40, .36, .30))]), "flint")

want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; out = []; W_ = lambda n: not want or n in want
for n, f in (("outside", outside), ("room", room), ("door", door), ("bar", bar), ("ladder", ladder), ("flax", lambda: flax("flax", 105, 4)), ("flax1", lambda: flax("flax1", 30, 2, seed=3)), ("wisp", lambda: flax("wisp", 26, 4, 1.0, .10, 5, True)), ("palm", lambda: palm("palm", 24, 22, 11)), ("palm1", lambda: palm("palm1", 13, 5, 4)), ("ark", ark), ("sword", sword), ("flint", flint)):
    if W_(n): o = f(); ap(o, "TRIANGULATE"); named(o, n); out.append(o)
by = {o.name: o for o in out}
# how much of the open sky each point of the house can see, door shut and hatch closed; and the small shades in corners
if "room" in by and "outside" in by:
    S = C.scene; S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 96; S.world = S.world or bpy.data.worlds.new("w"); lid = move(box(HATCH[1] - HATCH[0], .02, HATCH[3] - HATCH[2]), ((HATCH[0] + HATCH[1]) / 2, ROOF - .1, (HATCH[2] + HATCH[3]) / 2)); shut = move(box(.05, DOOR[3] - DOOR[2], DOOR[1] - DOOR[0]), (X0 + .3, (DOOR[2] + DOOR[3]) / 2, (DOOR[0] + DOOR[1]) / 2)); others = [o for o in out if o.name not in ("room", "outside")]; [setattr(o, "hide_render", True) for o in others]
    for n in ("room", "outside"):
        o = by[n]; res = []
        for far in (60., .45):
            S.world.light_settings.distance = far; a = o.data.color_attributes.new(f"ao{far}", "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color = a; o.data.color_attributes.render_color_index = o.data.color_attributes.find(a.name); act(o); bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); res.append(np.array([d.color[0] for d in a.data]))
        for a in [a.name for a in o.data.color_attributes]: o.data.color_attributes.remove(o.data.color_attributes[a])
        c = o.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); [setattr(c.data[i], "color", (float(res[0][i]), float(res[1][i]), 0, 1)) for i in range(len(res[0]))]; print("SKY", n, res[0].min().round(3), res[0].mean().round(3), res[0].max().round(3), "NEAR", res[1].mean().round(3))
    for m in ("plaster", "mudbrick", "rubble", "mudroof", "floor", "straw", "wood"):
        q = bpy.data.materials.get(m)
        if q: t = q.node_tree; v = t.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"; t.links.new(v.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"])
    [bpy.data.objects.remove(o) for o in (lid, shut)]
for o in out: print("JERICHO", o.name, len(o.data.polygons), [round(x, 3) for x in o.dimensions])
act(*out); dst = os.environ.get("OUT") or f"{R}/public/world/things/jericho.glb"; bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_vertex_color="MATERIAL")
if not os.environ.get("RAW"): subprocess.run(["node", f"{R}/tools/world/things/pack.mjs", dst], check=True)
