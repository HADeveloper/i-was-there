# The places the stories happen in. Runs inside build.py.
RNG = np.random.default_rng(77)
def room(mat, x0, x1, z0, z1, y, h, holes=(), cell=.09, depth=.10, wob=.04, tint=1., fmat="floor", famp=.008, fdepth=.014, skip=(), fcell=.12, soft=.4):
    c = kit.W((x0 + x1) / 2, y + h / 2, (z0 + z1) / 2); kit.ROOMS[kit.Frame.stack[-1][0]] = [*c, kit.yawW(), x1 - x0 + .5, h + .8, z1 - z0 + .5]
    kit.WEAR.update(top=99., y0=y); ring(mat, [(x0, z1), (x1, z1), (x1, z0), (x0, z0)], y - .1, y + h + .22, holes, cell=cell, depth=depth, wob=wob, inward=True, topwob=0, tint=tint, thick=0, skip=skip, soft=soft)
    slab(fmat, x0 - .1, x1 + .1, z0 - .1, z1 + .1, y + (.026 if y == 0 else 0), fcell, famp, fdepth)      # a finger above the ground outside, which is cut to the same level
def ceiling(x0, x1, z0, z1, y, along="z", gap=.56, r=.085, main=None, tint=.5):
    """poles, brushwood and mud, seen from below"""
    slab("mudroof", x0 - .2, x1 + .2, z0 - .2, z1 + .2, y + .02, .25, .03, .03, down=True, tint=.55)
    a0, a1 = (x0, x1) if along == "z" else (z0, z1); n = int((a1 - a0) / gap)
    for k in range(n + 1):
        c = a0 + (k + .5) * (a1 - a0) / (n + 1) + .05 * math.sin(k * 3.3); rr = r * (1 + .18 * math.sin(k * 5.1))
        beam((c, y - rr * .7, z0 - .1), (c + .05 * math.sin(k * 2), y - rr * .7, z1 + .1), rr, 10, tint=tint) if along == "z" else beam((x0 - .1, y - rr * .7, c), (x1 + .1, y - rr * .7, c + .05 * math.sin(k)), rr, 10, tint=tint)
    L = (a1 - a0); m = int(L / .10); 
    for k in range(m):      # split sticks laid across the poles
        t = RNG.uniform(-.02, .02)
        if along == "z": z = z0 + (k + .5) * (z1 - z0) / m; tube("planks", [(x0, y + .012, z + t), ((x0 + x1) / 2, y + .012 + t * .3, z), (x1, y + .012, z - t)], RNG.uniform(.014, .024), 5, tint=RNG.uniform(.35, .6), caps_=False)
        else: x = x0 + (k + .5) * (x1 - x0) / m; tube("planks", [(x + t, y + .012, z0), (x, y + .012, (z0 + z1) / 2), (x - t, y + .012, z1)], RNG.uniform(.014, .024), 5, tint=RNG.uniform(.35, .6), caps_=False)
    if main: beam(main[0], main[1], main[2], 12, tint=tint * 1.05)
def trough(x, y, z, yaw=0, w=1.08, d=.56, h=.44):
    """the manger: one block of limestone, hollowed by hand and worn smooth along the lip"""
    with Frame(None, x, y, z, yaw):
        n = 26; m = 15; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m)); lx, lz = w / 2 - .085, d / 2 - .085
        def sup(t, a, b, e): c, s = np.cos(t), np.sin(t); return np.sign(c) * np.abs(c) ** e * a, np.sign(s) * np.abs(s) ** e * b
        t = np.linspace(0, 2 * pi, 57); prof = [(1.0, 0), (1.01, .08), (1.0, .2), (.99, .34), (.985, h - .05), (.97, h - .015), (.94, h)]; rows = []
        for s, yy in prof: a, b = sup(t, w / 2 * s, d / 2 * s, .30); rows.append(np.stack([a, np.full_like(a, yy), b], -1))
        for s, yy in [(.985, h - .004), (.93, h - .03), (.88, h - .12), (.80, h - .20), (.55, h - .24), (0, h - .25)]: a, b = sup(t, lx * s, lz * s, .38); rows.append(np.stack([a, np.full_like(a, yy), b], -1))
        P = np.stack(rows); q = fbm(P * [4, 5, 4] + 3, 3)[..., None] * .044 + (noise3(P * [23, 17, 23])[..., None]) * .009 - (np.clip(noise3(P * [7, 9, 7] + 2) - .35, 0, 1) * np.clip((P[..., 1] - h + .10) / .06, 0, 1))[..., None] * .10; q[:, -1] = q[:, 0]; out = unit(P * [1, 0, 1] + 1e-6); P = P + out * q + np.array([0, 1, 0]) * q * .5; P[:, -1] = P[:, 0]
        al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[2], axis=0), axis=1))]); F = quads(*P.shape[:2], True); Q = P.reshape(-1, 3); fn = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); N = np.zeros_like(Q)
        for k in range(3): np.add.at(N, F[:, k], fn)
        N = N.reshape(P.shape); N[:, 0] = N[:, -1] = N[:, 0] + N[:, -1]; grid("limestone", P, np.stack(np.broadcast_arrays(per[None] / 1.1, al[:, None] / 1.1), -1), flip=True, N=unit(N), tint=1.02)
        # straw heaped in it, hollowed a little where the child lies
        U, V = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1, 1, 13)); X, Z = U * lx * .95, V * lz * .95; hill = lambda X, Z: h - .045 + .06 * np.clip(1 - (Z / lz) ** 2, 0, 1) * np.clip(1.15 - (X / lx) ** 4, 0, 1) - .05 * np.exp(-((X / .26) ** 2 + (Z / .10) ** 2)); Y = hill(X, Z) + .012 * noise3(np.stack([X * 14, X * 0, Z * 14], -1)); Y -= .12 * (np.maximum(np.abs(U), np.abs(V)) > .99)
        slabP = np.stack([X, Y, Z[::-1]], -1); grid("straw", slabP, np.stack([X / .8, -Z / .8], -1), tint=1.)
        def spot(n): return RNG.uniform(-lx * .98, lx * .98, n), RNG.uniform(-lz * .98, lz * .98, n)
        strands("straw", 1500, spot, 0, RNG, (.08, .24), .0021, .22, (1.05, 1, .92), fn=hill)
        def edge(n): a = RNG.uniform(0, 2 * pi, n); u, v = sup(a, lx * 1.02, lz * 1.06, .4); return u, v
        strands("straw", 260, edge, h + .015, RNG, (.12, .28), .0021, .40, (1.05, 1, .92), droop=.1)
        solid(0, 0, w, d, 0, h); return W(0, h - .02, 0)
def heap(x, z, y, rx, rz, h, n=260, tint=(1, 1, .95)):
    f = lambda X, Z: h * np.clip(1 - ((X - x) / rx) ** 2 - ((Z - z) / rz) ** 2, 0, 1) ** .8
    U, V = np.meshgrid(np.linspace(-1.05, 1.05, 17), np.linspace(1.05, -1.05, 17)); X, Z = x + U * rx, z + V * rz; grid("straw", np.stack([X, y - .012 + f(X, Z) * (1 + .3 * noise3(np.stack([X * 6, X * 0, Z * 6], -1))), Z], -1), np.stack([X / .9, -Z / .9], -1), tint=np.array(tint) * .95)
    def a(n): t = RNG.uniform(0, 2 * pi, n); r = np.sqrt(RNG.random(n)) * 1.12; return x + np.cos(t) * r * rx, z + np.sin(t) * r * rz
    strands("straw", n, a, y, RNG, (.1, .3), .0024, .25, tint, fn=f)
def table(x, y, z, w, d, h, yaw=0, round_=False):
    with Frame(None, x, y, z, yaw):
        n = max(2, int(d / .2)); 
        for i in range(n): rbox("planks", (0, h - .025, -d / 2 + (i + .5) * d / n), (w - .02 * (i % 2), .05, d / n - .006), r=.12, amp=.004, grain=0, tint=.85 + .1 * (i % 2))
        for a in (-1, 1):
            for b in (-1, 1): beam((a * (w / 2 - .09), 0, b * (d / 2 - .08)), (a * (w / 2 - .11), h - .04, b * (d / 2 - .09)), .032, 8, tint=.7)
        solid(0, 0, w, d, 0, h)
def stool(x, y, z, h=.34, r=.17):
    lathe("planks", (x, y + h - .05, z), [(0, 0), (r * .9, 0), (r, .015), (r, .04), (r * .95, .05), (0, .046)], n=18, amp=.02, tint=.85)
    for k in range(3): a = k * 2.1 + .4; beam((x + math.cos(a) * r * 1.02, y, z + math.sin(a) * r * 1.02), (x + math.cos(a) * r * .6, y + h - .04, z + math.sin(a) * r * .6), .02, 7, tint=.7)
def mat_(x, y, z, w, d, yaw=0, thick=.03, tint=(1, 1, 1), mat="weave"): rbox(mat, (x, y + thick / 2, z), (w, thick, d), yaw=yaw, r=.3, n=4, amp=.008, tint=tint)
def bedroll(x, y, z, yaw=0, tint=(1, .95, .88)): 
    with Frame(None, x, y, z, yaw): mat_(0, 0, 0, .8, 1.8, thick=.06, tint=tint); tube("weave", [(-.36, .11, -.78), (0, .12, -.8), (.36, .11, -.78)], .095, 10, amp=.1, tint=.9)
def oven(x, y, z):
    """a tannur: a clay beehive open at the top, on a ring of stones"""
    lathe("terracotta", (x, y, z), [(.46, 0), (.47, .18), (.43, .42), (.33, .62), (.235, .72), (.21, .75), (.185, .73), (.20, .66), (.33, .45), (.38, .1), (0, .06)], n=30, amp=.05, tint=.78)
    for k in range(11): a = k * 2 * pi / 11; (abs(math.sin(a) - 1) > .15) and rbox("limestone", (x + math.cos(a) * .56, y + .07, z + math.sin(a) * .56), (.24, .2, .2), yaw=-a + pi / 2, r=.3, amp=.03, tint=.8)
    lathe("dark", (x, y + .1, z), [(0, 0), (.3, .0), (.3, .001)], n=12); solidr(x, z, .58, -.3, .8)
def quern(x, y, z, yaw=0):
    """a saddle quern: a long dished stone and its rubbing stone"""
    with Frame(None, x, y, z, yaw):
        U, V = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(1, -1, 25)); rr = (np.abs(U) ** 4 + np.abs(V) ** 4) ** .25; X, Z = U * .20 / np.maximum(rr, 1) * 1, V * .36; k = np.clip(1 - np.maximum(np.abs(U), np.abs(V)) ** 6, 0, 1); Y = .20 + .07 * np.abs(V) ** 2 - .02 * (1 - U ** 2) ; Y = Y * np.where(np.maximum(np.abs(U), np.abs(V)) > .99, 0, 1) + .01 * noise3(np.stack([X * 11, X * 0, Z * 11], -1)); X = X * (1 + .15 * (Y < .05)); Z = Z * (1 + .08 * (Y < .05)); grid("basalt", np.stack([X, Y, Z], -1), np.stack([X, -Z], -1) / .9, tint=1.35)
        rbox("basalt", (0, .275, -.02), (.42, .085, .115), r=.42, n=5, amp=.01, tint=1.5); strands("straw", 60, (-.18, .18, -.3, .3), .215, RNG, (.01, .02), .004, .1, (1.5, 1.45, 1.25)); solid(0, 0, .5, .8, 0, .3)
def yard(x0, x1, z0, z1, y, cell, rim=False):
    """trodden earth; with rim its edge sinks into the hillside"""
    X, Z = np.meshgrid(lines(x0, x1, cell), lines(z0, z1, cell)[::-1]); P = np.stack([X, 0 * X, Z], -1); w = toworld(P); q = np.stack([w[..., 0], 0 * X, w[..., 2]], -1); Y = y + .045 * fbm(q * .55, 3)
    if rim: e = np.clip((.75 - np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Z - z0, z1 - Z)) + .5 * fbm(q * 1.1, 2)) / .7, 0, 1); e[[0, -1]] = 1; e[:, [0, -1]] = 1; Y = Y * (1 - e) + (np.minimum(land(w[..., 0], w[..., 2]) - w[..., 1], Y + .2) - .04) * e
    P[..., 1] = Y; earth(P)
def outer(x0, x1, z0, z1, h, par, doors=(), wins=(), gaps=(), beams=(0,), mat="rubble", tint=1., cell=.15, base=-1.6, skip=(), roof=True, extra=()): block(x0, x1, z0, z1, h, par, doors, wins, mat, base, extra=extra, cell=cell, tint=tint, sol=False, skip=skip, beams=beams, gaps=gaps, depth=.09, roof=roof); roof_walk(x0, x1, z0, z1, h, par, gaps)
def wallsolid(x0, x1, z0, z1, y0, y1): solid((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y0, y1)
def face(x, z, tx, tz): return math.atan2(-(tx - x), -(tz - z))

def guest():
    p = PLOT["guest"]
    with Frame("h_guest", p["x"], p["y"], p["z"], p["yaw"]):
        X0, X1, Z0, Z1 = -4.1, 3.5, -3.7, 2.7; DX, DW, DH = -2.0, 1.0, 2.05; UX, UW, UH, UY = -.05, .95, 1.72, 2.5; H = 5.05     # outer box, low door, upper door
        outer(X0, X1, Z0, Z1, H, .5, [(0, DX - X0, DW, DH, 0), (0, UX - X0, UW, UH, UY)], [(0, 2.1 - X0, UY + .95, .42, .5, True), (0, -3.25 - X0, UY + 1.0, .36, .44, True), (0, -3.13 - X0, 1.25, .26, .28, True), (1, 3.2, UY + .9, .4, .46, True), (3, 3.0, UY + .9, .36, .44, False)], tint=np.array([1.04, 1.0, .94]), extra=[(0, DX - X0 + .94, DX - X0 + 1.20, 1.42, 1.76)])
        frame_stones(DX, Z1, DW, DH, 0, wood=True, seed=2); rbox("limestone", (DX, -.10, Z1 + .06), (DW + .5, .26, .62), r=.14, amp=.015, tint=1.0); frame_stones(UX, Z1, UW, UH, UY, wood=False, seed=1)
        moving_door("guest_door", DX - DW / 2 + .02, .02, Z1 - .27, DW - .04, DH - .04, swing=1.7, start=.0, tint=.85); moving_door("guest_upper", UX - UW / 2 + .02, UY + .02, Z1 - .27, UW - .04, UH - .04, swing=1.6, start=.0)
        # stairs across the front, up to a landing before the crowded room
        n = 10; stairs("rubble", 3.45, Z1 + .52, pi / 2, n, UY / n, .285, 1.0, base=-1.2); lx = 3.45 - n * .285; rbox("rubble", ((lx - .72) / 2, UY / 2 - .6, Z1 + .52), (lx + .72, UY + 1.2, 1.0), r=.04, n=6, amp=.012); solid((lx - .72) / 2, Z1 + .52, lx + .72, 1.0, -1.2, UY - .1); floor((lx - .72) / 2, Z1 + .4, lx + .72, 1.3, UY)
        for k in range(3): rbox("limestone", (-.55 + .5 * k, UY - .02, Z1 + .95), (.48, .12, .16), r=.2, amp=.01)
        place("guest_door", DX, .02, Z1 + 1.35, 0); place("guest_upper", UX + .1, UY, Z1 + .74, 0)
        # a clay lamp in a hollow of the wall beside the door, on a sill that stands out a little so its light rakes the stones
        bx = DX + 1.07; Q = np.stack([(q := np.meshgrid(np.linspace(-.16, .16, 7), np.linspace(1.38, 1.80, 8)))[0] + bx, q[1], 0 * q[0] + Z1 - .24], -1); grid("plaster", Q, Q[..., :2] / 2.5, tint=.8); rbox("limestone", (bx, 1.395, Z1 - .04), (.36, .065, .36), r=.2, n=5, amp=.012, tint=.95); rbox("limestone", (bx, 1.80, Z1 - .13), (.42, .10, .28), r=.16, n=5, amp=.014, tint=.92); oil_lamp('guest_out', bx, 1.43, Z1 + .0, -pi / 2, 5, 9)
        jar(-3.45, -.05, Z1 + .32, .62, .2, 1.0); woodpile(-3.4, Z1 + .55, 0, .9, RNG, .1)
    # --- the lower room
    x0, x1, z0, z1, h = -3.5, 1.5, -2.35, 2.15, 2.28; y = 0.
    with Frame("r_guest", p["x"], p["y"], p["z"], p["yaw"]):
        room("rubble", x0, x1, z0, z1, y, h, [(0, DX - DW / 2 - x0, DX + DW / 2 - x0, y - .1, DH), (0, -3.13 - .13 - x0, -3.13 + .13 - x0, 1.25, 1.53)], cell=.07, depth=.13, wob=.05, tint=np.array([1.0, .97, .93]), fmat="strawfloor", famp=.008, fdepth=.022, fcell=.09)
        for a, c in ((x0, x1),): slab("strawfloor", DX - .5, DX + .5, z1 - .1, Z1 + .02, y + .005, .15, .01, .02)
        ceiling(x0, x1, z0, z1, h + .10, "z", .52, .078, main=((x0 - .1, h - .10, .05), (x1 + .1, h - .08, -.02), .115))
        # the ox's stall, back left; the donkey's, front right
        beam((-1.95, -.05, -.45), (-1.93, h - .12, -.03), .085, 10, tint=.75); solidr(-1.94, -.25, .10, 0, 2)
        drystone((-1.98, -2.3), (-1.98, -1.15), .62, .30, -.1, "rubble", .09, y); beam((-1.98, .92, -2.4), (-1.96, .90, -.42), .042, 8, tint=.8)
        drystone((.42, 2.1), (.42, 1.35), .60, .28, -.1, "rubble", .09, y); beam((.42, .90, 2.2), (.42, .88, .62), .04, 8, tint=.8); beam((.42, -.05, .60), (.43, h - .05, .58), .06, 9, tint=.75); solidr(.42, .6, .08, 0, 2)
        top = trough(-.12, y, -1.42, .06); PLACES["manger"] = dict(pos=top, yaw=yawW(0))
        heap(-.05, -1.25, y, 1.15, .75, .07, 700); heap(.95, -1.35, y, .5, .55, .16, 380); heap(-2.8, -1.5, y, .62, .75, .10, 420, (.95, .9, .8)); heap(.85, 1.35, y, .55, .7, .09, 380, (.95, .9, .8))
        strands("straw", 2300, (x0, x1, z0, z1), y + .036, RNG, (.08, .28), .0022, .10, (.95, .9, .8)); strands("straw", 60, (DX - .5, DX + .5, z1, Z1 + .5), y + .03, RNG, (.08, .2), .0022, .08, (.95, .9, .8))
        # lamp on its ledge, right-hand wall
        rbox("limestone", (x1 - .06, 1.27, -.14), (.36, .09, .46), r=.18, amp=.012, tint=.9); oil_lamp("guest", x1 - .16, 1.315, -.14, pi, 2.3, 7, (-1.3, 1.25, .35, .7)); LAMPS["guest"]["group"] = ["guest", "manger"]
        # the lamp beside the child: a forked post with a saucer on it, at Mary's side of the manger
        beam((.46, -.05, -1.82), (.47, .99, -1.82), .032, 9, tint=.8); lathe("planks", (.47, .985, -1.82), [(0, 0), (.06, 0), (.095, .02), (.10, .04), (0, .042)], n=16, amp=.03, tint=.8); [beam((.47, .82, -1.82), (.47 + .075 * math.cos(a), .99, -1.82 + .075 * math.sin(a)), .010, 6, tint=.7) for a in (.5, 2.6, 4.7)]; oil_lamp("manger", .47, 1.027, -1.82, pi * 1.15, 6, 7); solidr(.47, -1.82, .08, 0, 1.1)
        jar(-3.08, y, 1.02, .78, .25, .95, n=30); solidr(-3.08, 1.02, .25, 0, .8); place("jar", -3.08, .78, 1.02, pi / 2); jar(-3.2, y, .48, .42, .14, .85, (.0, .05)); stool(-2.62, y, 1.42, .30, .15); bowl(-2.62, .30, 1.42, .14, .075, tint=1.05)
        # small working things: pegs, a yoke, rope, a fork
        for zz in (-.1, .25): tube("planks", [(x0 - .05, 1.55, zz), (x0 + .16, 1.60, zz)], .018, 6, tint=.6)
        a = np.linspace(0, 2 * pi, 19); tube("straw", [(x0 + .10 + .02 * math.sin(3 * t), 1.36 + .20 * math.cos(t), -.1 + .11 * math.sin(t)) for t in a], .014, 6, tint=.7, caps_=False); beam((x0 + .12, 0, .75), (x0 + .05, 1.62, .62), .018, 7, tint=.8)
        for k, (zz, L, c) in enumerate(((.9, .5, (.8, .62, .46)), (1.25, .42, (1.1, 1.0, .85)))): tube("planks", [(x1 + .05, 1.62, zz + .5), (x1 - .17, 1.66, zz + .5)], .018, 6, tint=.6)
        cloth((x1 - .12, 1.63, 1.80), (x1 - .13, 1.62, 1.36), .75, (.82, .66, .5), .05, 4)
        # an ox yoke on the back wall, a coil of rope, onions and herbs from the beams, a fork, a sieve, pots along the wall
        t = np.linspace(-1, 1, 15); tube("planks", np.stack([-2.75 + t * .62, 1.52 + .07 * np.cos(t * 6.3) - .02 * t ** 2, np.full(15, z0 + .12)], 1), .042 + .012 * np.cos(t * 6.3), 9, amp=.08, tint=.95)
        for q in (-3.05, -2.45): a = np.linspace(0, pi, 9); tube("planks", np.stack([q + .13 * np.cos(a), 1.50 - .30 * np.sin(a), np.full(9, z0 + .13)], 1), .012, 6, tint=.8, caps_=False)
        for q in (-3.2, -2.3): tube("planks", [(q, 1.55, z0 - .05), (q, 1.60, z0 + .18)], .018, 6, tint=.6)
        for i, (hx, hz) in enumerate(((-.55, -.9), (-.38, -.95), (-2.7, .3), (.72, .1))):
            tube("straw", [(hx, h - .02, hz), (hx + .01, h - .30, hz)], .004, 5, tint=.6, caps_=False); A = RNG.uniform(0, 2 * pi, 46); r0 = RNG.uniform(.01, .055, 46); y1 = h - .28 - .02 * (i % 2); Ls = RNG.uniform(.16, .30, 46)
            for a_, r_, l_ in zip(A, r0, Ls): tube("straw", [(hx, y1, hz), (hx + math.cos(a_) * r_ * .6, y1 - l_ * .5, hz + math.sin(a_) * r_ * .6), (hx + math.cos(a_) * r_ * 1.6, y1 - l_, hz + math.sin(a_) * r_ * 1.6)], [.003, .0035, .006], 4, tint=np.array([.75, .8, .55]) * RNG.uniform(.6, 1.1), caps_=False)
        jar(1.18, y, -2.05, .52, .17, .8); jar(.86, y, -2.15, .36, .12, 1.0); jar(1.22, y, -1.72, .26, .10, .9, (.25, .9)); basket(-1.35, y + .01, -2.02, .22, .24); heap(-1.35, -2.02, y + .14, .17, .17, .10, 130)
        beam((-3.38, .02, -.62), (-3.42, 1.75, -.95), .017, 7, tint=.9); 
        for q in (-.09, 0, .09): tube("planks", [(-3.42 + q, 1.70, -.94), (-3.42 + q * 1.4, 1.88, -.97), (-3.42 + q * 1.5, 2.0, -.93)], .009, 5, tint=.85)
        floor((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y); floor(DX, (z1 + Z1) / 2 + .1, DW + .3, Z1 - z1 + .5, y + .01)
        place("manger_in", DX + .02, y, 1.55, face(DX, 1.55, -.05, -1.35)); place("manger_mary", .98, .12, -1.22, face(.98, -1.22, -.05, -1.35)); place("manger_joseph", -1.10, y, -1.30, face(-1.1, -1.3, -.05, -1.35)); place("manger_ox", -2.78, y, -1.35, face(-2.78, -1.35, -2.0, .9)); place("manger_donkey", .98, y, 1.25, face(.98, 1.25, .7, -1.2))
        for q in ((X0, x0, Z0, Z1), (x1, X1, Z0, Z1), (X0, X1, Z0, z0), (X0, DX - DW / 2, z1, Z1), (DX + DW / 2, X1, z1, Z1)): wallsolid(*q, -1.6, UY - .08)
    # --- the crowded room above
    ux0, ux1, uz0, uz1 = -3.7, 3.1, -3.3, 2.3
    with Frame("r_upper", p["x"], p["y"] + UY, p["z"], p["yaw"]):
        room("plaster", ux0, ux1, uz0, uz1, 0, 2.35, [(0, UX - UW / 2 - ux0, UX + UW / 2 - ux0, -.1, UH)], cell=.2, depth=.009, wob=.03, soft=.6, tint=np.array([1., .98, .95])); slab("floor", UX - .5, UX + .5, uz1 - .1, Z1, .01, .2, .01); ceiling(ux0, ux1, uz0, uz1, 2.42, "z", .6, .08)
        for i, (x, z, w) in enumerate([(-2.6, -2.2, .3), (-1.3, -2.4, -.1), (.2, -2.3, .1), (1.6, -2.35, -.2), (2.4, -.6, 1.5), (-2.9, -.2, 1.4)]): bedroll(x, 0, z, w, [(1, .9, .8), (.75, .55, .45), (.62, .66, .72), (.9, .8, .6)][i % 4])
        table(-.2, 0, -.3, 1.5, .8, .32, .1); bowl(-.5, .32, -.3); bowl(.1, .32, -.45, .1); jar(2.7, 0, 1.6, .7, .22); jar(2.3, 0, 1.9, .5, .17); basket(-3.2, 0, 1.6, .25, .3); oil_lamp("guest_upper", .35, .33, -.15, 1.2, 10, 8, (-1.2, 1.5, 1.0, 1.0)); mat_(-.2, 0, -.3, 2.6, 2.0, .1, .02, (.8, .5, .42))
        floor((ux0 + ux1) / 2, (uz0 + uz1) / 2, ux1 - ux0, uz1 - uz0, 0); floor(UX, (uz1 + Z1) / 2 + .1, UW + .3, Z1 - uz1 + .5, 0)
        for q in ((X0, ux0, Z0, Z1), (ux1, X1, Z0, Z1), (X0, X1, Z0, uz0), (X0, UX - UW / 2, uz1, Z1), (UX + UW / 2, X1, uz1, Z1)): wallsolid(*q, -.08, H - UY - .05)

def star():
    p = PLOT["star"]
    with Frame("h_star", p["x"], p["y"], p["z"], p["yaw"]):
        X0, X1, Z0, Z1 = -3.4, 2.2, -2.9, 2.4; DX, DW, DH, H = -.2, .92, 1.6, 2.85
        outer(X0, X1, Z0, Z1, H, .45, [(0, DX - X0, DW, DH, 0)], [(0, -2.3 - X0, 1.75, .3, .32, True), (1, 2.6, 1.75, .3, .32, False)], [(1, 4.2, 5.2)], tint=np.array([1.05, 1.02, .97])); frame_stones(DX, Z1, DW, DH, wood=True, seed=4); rbox("limestone", (DX, -.09, Z1 + .1), (DW + .5, .22, .6), r=.14, amp=.015)
        moving_door("star_door", DX - DW / 2 + .02, .02, Z1 - .27, DW - .04, DH - .04, swing=1.6)
        stairs("rubble", X1 + .5, 2.35, 0, 11, H / 11, .29, .92, base=-1.5); zt = 2.35 - 11 * .29; rbox("rubble", (X1 + .5, H / 2 - .75, zt - .55), (.92, H + 1.5, 1.1), r=.05, n=6, amp=.012); solid(X1 + .5, zt - .55, .92, 1.1, -1.5, H - .1); floor(X1 + .35, zt - .55, 1.3, 1.1, H)
        drystone((-3.4, 2.4), (-3.5, 3.0), 1.0); jar(-2.6, 0, Z1 + .35, .6, .19); woodpile(1.2, Z1 + .45, 0, .9, RNG)
        place("star_door", DX, .02, Z1 + 1.2, 0); roof_things(X0, X1, Z0, Z1, H, np.random.default_rng(3))
    x0, x1, z0, z1, h = -2.9, 1.75, -2.45, 1.95, 2.45
    with Frame("r_star", p["x"], p["y"], p["z"], p["yaw"]):
        room("plaster", x0, x1, z0, z1, 0, h, [(0, DX - DW / 2 - x0, DX + DW / 2 - x0, -.1, DH), (0, -2.3 - .15 - x0, -2.3 + .15 - x0, 1.75, 2.07)], cell=.11, depth=.009, wob=.03, soft=.6, tint=np.array([1., .98, .95])); slab("floor", DX - .5, DX + .5, z1 - .1, Z1 + .02, .005, .15, .01, .01); ceiling(x0, x1, z0, z1, h + .05, "z", .55, .075)
        rbox("limestone", (x0 + .1, 1.22, -.75), (.38, .09, .5), r=.2, amp=.01, tint=.9); oil_lamp("star", x0 + .19, 1.265, -.75, 0, 12, 8, (.9, 1.3, .4, 1.6))
        mat_(.0, 0, -1.0, 2.2, 1.5, .05, .018, (.9, .8, .66)); stool(.15, 0, -1.45, .33, .19); bedroll(.95, 0, .75, .12, (.82, .7, .56)); jar(-2.5, 0, 1.45, .74, .23, n=26); solidr(-2.5, 1.45, .24, 0, .7); jar(-2.55, 0, .92, .45, .15); basket(1.35, 0, -2.0, .24, .26); table(-2.35, 0, -1.95, .75, .5, .55); bowl(-2.4, .55, -1.95); jar(-2.15, .55, -2.0, .24, .08)
        for k, l in enumerate((.9, .7, .55)): beam((1.62, .02 + 0, -.6 + k * .16), (1.72, l, -.6 + k * .16), .015, 6)
        for zz in (-.2, .1): tube("planks", [(x1 + .05, 1.6, zz), (x1 - .15, 1.65, zz)], .018, 6, tint=.6)
        cloth((x1 - .1, 1.62, .12), (x1 - .12, 1.6, -.24), .8, (.62, .5, .4), .03, 2)
        floor((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0); floor(DX, (z1 + Z1) / 2 + .1, DW + .3, Z1 - z1 + .5, .01)
        place("star_in", DX, 0, 1.35, face(DX, 1.35, .1, -1.4)); place("star_mary", .15, .33, -1.45, pi); place("star_sleep", .95, .06, .75, .12)
        for q in ((X0, x0, Z0, Z1), (x1, X1, Z0, Z1), (X0, X1, Z0, z0), (X0, DX - DW / 2, z1, Z1), (DX + DW / 2, X1, z1, Z1)): wallsolid(*q, -1.6, H - .05)

def hills():
    p = PLOT["hills"]
    with Frame("h_hills", p["x"], p["y"], p["z"], p["yaw"]):
        # court: x -9..9, z -2.3..8 ; the house along the back
        X0, X1, Z0, Z1 = -6.6, 1.2, -8.2, -2.4; DX, DW, DH, H = -2.2, .95, 1.72, 3.0
        yard(-9.0, 9.0, -3.7, 8.1, .03, .24); [spot(*q) for q in ((DX, Z1 + .7, 1.9), (0, 7.4, 1.5), (2.0, 2.7, 1.35, .8), (4.4, -2.9, 1.2, .9), (-1.6, 7.3, .8))]; slab("floor", -9, 9, -8.4, -3.6, .0, .8, .02); floor(0, 2.8, 17.8, 10.6, .03)
        outer(X0, X1, Z0, Z1, H, .45, [(0, DX - X0, DW, DH, 0)], [(0, -4.7 - X0, 1.7, .36, .4, True), (0, .1 - X0, 1.7, .36, .4, False), (3, 3, 1.75, .3, .34, False)], [(1, .1, 1.3)], tint=np.array([1.08, 1.04, .98])); frame_stones(DX, Z1, DW, DH, wood=False, seed=3); rbox("limestone", (DX, -.06, Z1 + .12), (DW + .6, .2, .6), r=.14, amp=.015)
        moving_door("hills_house", DX - DW / 2 + .02, .03, Z1 - .27, DW - .04, DH - .04, swing=1.6, start=1)
        outer(1.2, 7.0, -8.0, -3.4, 4.7, .5, [(0, 3.2, .9, 1.6, 0), (3, 3.7, .8, 1.65, H)], [(0, 1.3, 3.3, .36, .44, False), (0, 4.4, 3.3, .36, .44, False), (1, 2.3, 3.3, .34, .4, False)], tint=np.array([1.02, .99, .94]), skip=()); frame_stones(4.4, -3.4, .9, 1.6, wood=True, seed=5); wallsolid(1.2, 7.0, -8.0, -3.4, -1.5, 4.65)
        with Frame(None, 3.95, 0, -3.62): door_leaf(.9, 1.6)
        with Frame(None, 1.38, H, -4.7, -pi / 2): door_leaf(.8, 1.62)
        stairs("rubble", 3.35 + .45, Z1 + .28 - .0, pi / 2, 9, H / 9, .29, .95, base=-.5) if False else None
        # wall round the court with its gate
        for a, b, h in (((-9.2, 8.2), (-.95, 8.2), 1.9), ((.95, 8.2), (9.2, 8.2), 1.9), ((9.2, 8.2), (9.2, -3.2), 1.85), ((-9.2, -8), (-9.2, 8.2), 1.9), ((9.2, -3.2), (7.0, -3.3), 1.9), ((-9.2, -8), (-6.6, -8.1), 1.9)): drystone(a, b, h, .5, -1.4, cell=.16)
        for s in (-1, 1): rbox("limestone", (s * 1.03, .95, 8.2), (.34, 2.3, .6), r=.10, n=6, amp=.02); solid(s * 1.05, 8.2, .36, .6, -1, 2.1)
        beam((-1.35, 2.17, 8.2), (1.35, 2.15, 8.2), .1, 10, tint=.7); rbox("limestone", (0, -.02, 8.2), (1.9, .2, .8), r=.14, amp=.015); floor(0, 8.4, 1.8, 1.4, .05)
        moving_door("hills_gate", -.84, .1, 8.2, 1.68, 1.85, swing=1.5); place("hills_gate", 0, .05, 7.2, pi)
        quern(2.0, .04, 2.6, 0); mat_(2.0, .035, 3.35, .9, .7, .1, .025, (.9, .82, .7)); place("hills_court", 2.0, .04, 1.75, pi - .22); stool(3.3, .04, 2.2, .32, .18); basket(1.35, .04, 2.5, .2, .16)
        oven(-6.6, .03, 3.2); place("hills_oven", -5.5, .04, 3.3, pi / 2 ); woodpile(-8.2, 1.8, .03, 1.5, RNG, pi / 2); table(-4.6, .03, 4.6, .8, .5, .45, .3)
        for i, (x, z, h) in enumerate([(-7.9, -1.6, .8), (-7.4, -1.9, .6), (5.6, -2.95, .75), (6.2, -2.9, .55), (.4, -1.95, .6)]): jar(x, .03, z, h, h * .32, .9 + .05 * i, n=24); solidr(x, z, h * .3, 0, h)
        # vine on poles before the house
        P = [(-5.8, .4), (-3.6, .6), (-.4, .5), (-5.9, -2.3), (-.3, -2.3)]
        for x, z in P[:3]: beam((x, -.1, z), (x + .04, 2.35, z), .055, 8, tint=.8); solidr(x, z, .07, 0, 2.3)
        for z in (.45, -1.0, -2.2): beam((-6.3, 2.4, z), (.2, 2.36, z + .05), .042, 8, tint=.75)
        for k in range(9): x = -6.1 + k * .76; beam((x, 2.44, -2.4), (x + .08, 2.42, .9), .026, 6, tint=.75)
        for x, z in ((-5.75, .5), (-.36, .6)):
            t = np.linspace(0, 1, 10); tube("planks", np.stack([x + .10 * np.sin(t * 7), t * 2.45, z + .09 * np.cos(t * 9)], 1), .035 - .012 * t, 7, amp=.15, tint=.6); q = np.linspace(0, 1, 14); s = 1 if x < -3 else -1; tube("planks", np.stack([x + s * q * 2.9, 2.5 + .05 * np.sin(q * 17), z - q * 2.2 + .15 * np.sin(q * 11)], 1), .02 - .012 * q, 6, amp=.15, tint=.6, caps_=False)
        leaves(-6.3, .2, -2.4, .9, 2.48, 750)
        # a yard people work in: a bench by the door, herbs drying, grain on a mat, tools against the wall, water by the gate, weeds along every wall
        bench(-4.55, -1.98, 1.5); bench(4.4, 7.5, 1.4, 0, False)
        for i, (x, z, L) in enumerate(((-5.3, .45, .34), (-4.9, .46, .28), (-4.4, .46, .38), (-1.7, .49, .32), (-1.25, .49, .36), (-2.9, -1.0, .3), (-1.2, -.98, .34))): bunch(x, 2.36, z, L, (.62, .74, .40) if i % 3 else (.86, .66, .52))
        beam((-6.6, -.1, 6.9), (-6.6, 1.7, 6.9), .04, 7); beam((-4.0, -.1, 7.1), (-4.0, 1.68, 7.1), .04, 7); beam((-6.75, 1.66, 6.89), (-3.85, 1.64, 7.11), .028, 7); solidr(-6.6, 6.9, .06, 0, 1.7); solidr(-4.0, 7.1, .06, 0, 1.7)
        for i in range(9): bunch(-6.35 + i * .27, 1.64, 6.91 + i * .02, .26 + .05 * (i % 3), [(.56, .70, .36), (.80, .74, .46), (.70, .58, .62)][i % 3])
        mat_(5.6, .035, 1.1, 1.7, 1.2, .25, .02, (.95, .86, .7)); lathe("floor", (5.6, .05, 1.1), [(0, 0), (.62, 0), (.5, .03), (.25, .07), (0, .085)], n=26, amp=.12, tint=(1.35, 1.05, .62), sx=.8); basket(6.75, .04, 1.3, .24, .2); basket(6.6, .04, .75, .17, .16)
        for i, (x, z, h) in enumerate(((2.1, 7.62, .86), (2.62, 7.66, .62), (2.35, 7.2, .42), (-2.2, 7.6, .78), (-2.75, 7.7, .55), (-8.55, 5.4, .8), (-8.5, 6.0, .56), (8.6, 3.0, .7))): jar(x, .03, z, h, h * .32, .82 + .06 * (i % 4), n=22); solidr(x, z, h * .3, 0, h)
        bowl(2.1, .90, 7.62, .13, .05); rbox("limestone", (-1.55, .16, 7.55), (.5, .34, .5), r=.16, n=5, amp=.02); bowl(-1.55, .33, 7.55, .18, .09, "terracotta"); solid(-1.55, 7.55, .5, .5, 0, .35)
        for k, (x, l, a) in enumerate(((5.6, 1.6, .10), (5.95, 1.5, -.06), (6.4, 1.7, .05))):      # hoe, fork, rake
            beam((x, .03, 7.5), (x + a, l, 7.86), .017, 7, tint=.95)
            if k == 0: rbox("bronze", (x, .08, 7.42), (.15, .03, .20), r=.2, amp=.004, tint=.5)
            elif k == 1: [tube("planks", [(x + a, l, 7.86), (x + a + q, l + .16, 7.87), (x + a + q * 1.3, l + .30, 7.84)], .010, 6, tint=.9) for q in (-.09, 0, .09)]
            else: rbox("planks", (x, .06, 7.47), (.42, .035, .04), r=.2, n=4, amp=.003, grain=0, tint=.9); [tube("planks", [(x + q, .06, 7.47), (x + q, .0, 7.42)], .007, 5, tint=.8, caps_=False) for q in np.linspace(-.18, .18, 7)]
        heap(7.7, 7.2, .03, .7, .5, .32, 420); basket(6.95, .04, 7.45, .26, .30); broom(-3.35, 7.62, RNG)
        r = np.random.default_rng(77)
        for i in range(150):
            a = r.integers(0, 5); t = r.uniform(-1, 1); u = abs(r.normal(0, .10)); x, z = [(t * 8.8, 7.88 - u), (8.88 - u, 2.4 + t * 5.4), (-8.88 + u, 2.7 + t * 5.2), (-6.6 + (t + 1) * 3.9, -2.33 + u), (4.1 + t * 2.8, -3.28 + u)][a]
            if a == 0 and abs(x) < 1.35 or a == 3 and abs(x + 2.2) < .85: continue
            tuft(x, .0, z, r.uniform(.05, .11) * (1 + 1.4 * (r.random() < .22)), 13, r, [(.50, .62, .32), (.66, .64, .38), (.44, .54, .28)][i % 3])
        beam((4.4, 0, 5.9), (4.4, 1.9, 5.9), .045, 7); beam((7.9, 0, 5.3), (7.9, 1.85, 5.3), .045, 7); tube("straw", [(4.4, 1.82, 5.9), (6.1, 1.72, 5.6), (7.9, 1.8, 5.3)], .008, 5, tint=.6); cloth((4.7, 1.79, 5.85), (5.9, 1.72, 5.63), 1.05, (1.25, 1.2, 1.1), .02, 1); cloth((6.2, 1.71, 5.58), (7.3, 1.76, 5.4), .85, (.95, .72, .55), .02, 5)
    x0, x1, z0, z1, h = -6.1, .75, -7.75, -2.85, 2.55
    with Frame("r_hills", p["x"], p["y"] + .03, p["z"], p["yaw"]):
        room("plaster", x0, x1, z0, z1, 0, h, [(0, DX - DW / 2 - x0, DX + DW / 2 - x0, -.1, DH), (0, -4.7 - .18 - x0, -4.7 + .18 - x0, 1.7, 2.1)], cell=.14, depth=.009, wob=.03, soft=.6, tint=np.array([1.06, 1.04, 1.0])); slab("floor", DX - .5, DX + .5, z1 - .1, Z1 + .02, .005, .15, .01, .01); ceiling(x0, x1, z0, z1, h + .08, "z", .58, .08, main=((x0 - .1, h - .13, -5.2), (x1 + .1, h - .12, -5.3), .11))
        mat_(-2.6, 0, -5.5, 3.0, 2.3, .03, .02, (.95, .62, .5)); table(-2.6, .02, -5.5, 1.15, .72, .34, .04); bowl(-2.95, .36, -5.45); bowl(-2.3, .36, -5.65, .11); lathe("floor", (-2.6, .36, -5.35), [(0, 0), (.13, 0), (.15, .02), (.12, .045), (0, .05)], n=20, amp=.05, tint=(1.3, 1.0, .7)); oil_lamp("hills", -2.35, .365, -5.28, 1.9, 10, 9, (-1.2, 1.4, -4.2, 1.0))
        rbox("limestone", (x0 + .3, .22, -5.6), (.62, .44, 2.2), r=.08, n=5, amp=.015, tint=.95); solid(x0 + .3, -5.6, .62, 2.2, 0, .45); mat_(x0 + .3, .44, -5.6, .56, 2.0, 0, .05, (.7, .62, .56)); jar(.25, 0, -7.2, .8, .26); solidr(.25, -7.2, .27, 0, .8); jar(-.25, 0, -7.3, .5, .17); basket(-5.5, 0, -7.2, .28, .3); shelf(-2.6, 1.45, z0 + .16, 1.8)
        floor((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0); floor(DX, (z1 + Z1) / 2 + .1, DW + .3, Z1 - z1 + .5, .02); place("hills_table", -2.35, 0, -4.55, face(-2.35, -4.55, -2.6, -5.8))
        for q in ((X0, x0, Z0, Z1), (x1, X1, Z0, Z1), (X0, X1, Z0, z0), (X0, DX - DW / 2, z1, Z1), (DX + DW / 2, X1, z1, Z1)): wallsolid(*q, -1.6, H - .05)
def bunch(x, y, z, L=.3, tint=(.75, .8, .55)):
    """herbs tied at the stalks and hung head down"""
    tube("straw", [(x, y, z), (x + .008, y - .16, z)], .004, 5, tint=.6, caps_=False); n = 34; A, r0, q = RNG.uniform(0, 2 * pi, n), RNG.uniform(.01, .05, n), RNG.uniform(.6, 1.1, n); y1 = y - .13
    for a, r, l in zip(A, r0, q): tube("straw", [(x, y1, z), (x + math.cos(a) * r * .5, y1 - L * l * .5, z + math.sin(a) * r * .5), (x + math.cos(a) * r * 1.7, y1 - L * l, z + math.sin(a) * r * 1.7)], [.002, .004, .009], 4, tint=np.array(tint) * RNG.uniform(.55, 1.1), caps_=False)
def shelf(x, y, z, w):
    rbox("planks", (x, y, z), (w, .045, .28), r=.12, amp=.004, grain=0, tint=.8)
    for s in (-1, 1): beam((x + s * w * .4, y - .05, z - .18), (x + s * w * .4, y - .05, z + .14), .025, 6)
    q = np.random.default_rng(int(abs(x * 13 + w * 101)) + 3); t = -w * .43
    for kind in q.permutation(["jar", "jug", "bowls", "jar", "small", "basket", "gap"]):
        if t > w * .40: break
        zz = z + q.uniform(-.05, .05); c = q.uniform(.68, 1.12)
        if kind == "jar": h = q.uniform(.20, .33); r = h * q.uniform(.30, .42); jar(x + t + r, y + .024, zz, h, r, c, n=16); t += 2 * r + q.uniform(.02, .07)
        elif kind == "jug": h = q.uniform(.16, .22); r = h * .30; jar(x + t + r, y + .024, zz, h, r, c, (0, q.uniform(-.06, .06)), n=14); t += 2 * r + q.uniform(.03, .16)
        elif kind == "bowls": r = q.uniform(.09, .12); [bowl(x + t + r + .006 * k, y + .024 + .028 * k, zz, r * (1 - .05 * k), .055, "terracotta" if k % 2 else "planks", c) for k in range(3)]; t += 2 * r + q.uniform(.03, .08)
        elif kind == "small": [jar(x + t + .05 + .10 * k, y + .024, zz + .05 * (k % 2), .10 + .03 * k, .042, c * (1 - .1 * k), n=12) for k in range(2)]; t += .22 + q.uniform(0, .05)
        elif kind == "basket": basket(x + t + .11, y + .024, zz, .10, .10); t += .24
        else: t += q.uniform(.08, .16)
def leaves(x0, x1, z0, z1, y, n):
    x, z = RNG.uniform(x0, x1, n), RNG.uniform(z0, z1, n); a = RNG.uniform(0, 2 * pi, n); s = RNG.uniform(.05, .10, n); t = RNG.normal(0, .5, (n, 2)); Y = y + RNG.uniform(-.14, .10, n); L = np.array([(0, 0), (.9, -.6), (1.0, .1), (.55, .95), (-.2, .75), (-.55, .1), (-.2, -.7)]) * 1.0; m = len(L)
    X = L[None, :, 0] * np.cos(a)[:, None] - L[None, :, 1] * np.sin(a)[:, None]; Z = L[None, :, 0] * np.sin(a)[:, None] + L[None, :, 1] * np.cos(a)[:, None]; P = np.stack([x[:, None] + X * s[:, None], Y[:, None] + (X * t[:, :1] + Z * t[:, 1:]) * s[:, None], z[:, None] + Z * s[:, None]], -1).reshape(-1, 3); f = np.array([(0, i, i + 1) for i in range(1, m - 1)]); F = (f[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3)
    c = np.repeat(RNG.uniform(.6, 1.2, n), m)[:, None] * np.array([.34, .42, .18]); add("straw", P, F, np.repeat(RNG.random((n, 2)), m, 0) + np.tile(L * .05, (n, 1)), unit(np.tile([0, 1., 0], (len(P), 1)) + np.repeat(RNG.normal(0, .3, (n, 3)), m, 0)), c)

def square():
    with Frame("lane_square", 0, 41.8, 0):
        yard(-7.2, 7.2, -5.6, 6.1, .07, .20, rim=True); floor(0, .25, 14.2, 11.6, .07); spot(0, 0, 2.7)
        for r in range(3):
            for k in range(13): a = (k + .5 * (r % 2)) * 2 * pi / 13; rbox("limestone", (math.cos(a) * .82, .18 + r * .24, math.sin(a) * .82), (.40, .235, .30), yaw=-a + pi / 2, r=.16, amp=.018, tint=.85 + .06 * ((k * 5 + r) % 4))
        lathe("dark", (0, .3, 0), [(0, 0), (.7, 0), (.7, .001)], n=20); solidr(0, 0, .98, -.5, .85); beam((-1.05, 0, 0), (-1.0, 1.95, 0), .07, 9); beam((1.05, 0, 0), (1.0, 1.95, 0), .07, 9); beam((-1.25, 1.95, 0), (1.25, 1.93, 0), .075, 10); tube("straw", [(.1, 1.88, .05), (.12, 1.2, .07), (.1, .55, .05)], .012, 6, tint=.7); a = np.linspace(0, 4 * pi, 30); tube("straw", [(-.2 + .4 * t / 13, 1.94 + .09 * math.sin(t), .09 * math.cos(t)) for t in a], .012, 6, tint=.7)
        rbox("limestone", (1.75, .3, .5), (1.15, .46, .5), yaw=1.3, r=.12, n=5, amp=.015); solid(1.75, .5, 1.15, .5, 0, .5, 1.3); jar(-1.3, .06, .7, .6, .19); jar(-1.6, .06, .3, .5, .16); place("square", 0, .07, 3.4, 0)
def extras():
    r = np.random.default_rng(12)
    with Frame("h_sq", 0, 41.86, 0, 0):      # the square: an awning, benches, dung cakes drying, a line of washing
        awning(4.6, -4.9, 2.6, 1.7, 2.35, r); rbox("planks", (4.6, .62, -4.2), (2.0, .05, .7), r=.1, amp=.005, grain=0, tint=1.05); [beam((4.6 + s * .8, 0, -4.2 + t * .25), (4.6 + s * .75, .6, -4.2 + t * .22), .028, 6) for s in (-1, 1) for t in (-1, 1)]; solid(4.6, -4.2, 2.0, .7, 0, .7); basket(4.0, .645, -4.2, .22, .14); basket(4.6, .645, -4.15, .2, .12, tint=(.8, .66, .5)); bowl(5.2, .645, -4.2, .17, .09); jar(5.9, 0, -3.7, .7, .22); jar(3.4, 0, -4.5, .55, .18)
        bench(-4.6, -4.6, 1.5); bench(-5.9, 3.2, 1.3, pi / 2); woodpile(5.7, 4.6, 0, 1.3, r, -pi / 2); jar(5.6, 0, 3.4, .6, .19); jar(5.2, 0, 3.1, .42, .14); basket(-5.5, 0, 4.4, .26, .3)
        for i in range(17): lathe("floor", (2.6 + .27 * (i % 6) + r.uniform(-.03, .03), .01, 4.6 + .28 * (i // 6)), [(0, 0), (.10, 0), (.11, .012), (.06, .03), (0, .035)], n=11, amp=.08, tint=(.6, .5, .38))
        beam((-5.6, -.1, -3.2), (-5.6, 2.2, -3.2), .04, 7); beam((-5.7, -.1, 1.9), (-5.7, 2.15, 1.9), .04, 7); solidr(-5.6, -3.2, .06, 0, 2); solidr(-5.7, 1.9, .06, 0, 2); tube("straw", [(-5.6, 2.1, -3.2), (-5.65, 1.95, -.7), (-5.7, 2.08, 1.9)], .007, 5, tint=.6)
        for i, (a, b, c) in enumerate(((-2.8, -1.7, (1.2, 1.15, 1.05)), (-1.4, -.5, (.6, .64, .74)), (-.2, 1.2, (.92, .6, .45)))): cloth((-5.62, 2.02, a), (-5.66, 1.98, b), .95 - .1 * i, c, .03, i * 3)
        for i in range(60): a = r.choice(4); t = r.uniform(-1, 1); x, z = [(t * 7, -5.5), (t * 7, 6.0), (-7.1, t * 5.5), (7.1, t * 5.5)][a]; tuft(x, .02, z, r.uniform(.06, .16), 14, r, (.55, .6, .34))
    def across(A, B, y, items, seed):      # washing strung over a lane
        A, B = np.array(A, float), np.array(B, float); m = (A + B) / 2; tube("straw", [(A[0], y, A[1]), (m[0], y - .22, m[1]), (B[0], y - .05, B[1])], .007, 5, tint=.6)
        for i, (t0, t1, dr, c) in enumerate(items): f = lambda t: (A[0] + (B[0] - A[0]) * t, y - .22 * 4 * t * (1 - t) - .05 * t, A[1] + (B[1] - A[1]) * t); cloth(f(t0), f(t1), dr, c, .02, seed + i)
    with Frame("h_line1", 0, 0, 0): across((42.9, 13.8), (43.9, 19.2), 40.0, ((.18, .38, .9, (1.2, 1.12, 1.0)), (.44, .60, .7, (.95, .62, .46)), (.66, .84, .95, (.66, .68, .74))), 2)
    with Frame("h_line2", 0, 0, 0): across((-2.6, -8.6), (.9, -9.4), 44.7, ((.15, .45, .9, (.95, .66, .5)), (.52, .85, .8, (1.2, 1.12, 1.0))), 5)
    p = PLOT
    a = LANE["edge"]["pts"][-1]; dx, dz = .76, .65
    with Frame("lane_edge", a[0], a[1], a[2]):      # the look-out: a low wall across the view to the shepherds' fire
        drystone((3.2, -1.5), (.6, 2.0), .72, .45, -1.2, cell=.13); drystone((.6, 2.0), (-2.4, 2.2), .85, .45, -1.2, cell=.13); drystone((3.2, -1.5), (2.8, -4.6), .95, .45, -1.2, cell=.15); place("town_edge", .7, .05, -.2, math.atan2(-dx, -dz)); woodpile(-1.6, 1.4, .05, 1.0, RNG, .05); yard(-2.4, 3.2, -1.5, 2.2, .02, .2); spot(.5, -.2, 1.2, .75); floor(.4, .3, 5.4, 3.6, .02)
    e = LANE["east"]["pts"]; g, t = e[0], e[-1]; ux, uz = (t[0] - g[0]), (t[2] - g[2]); L = math.hypot(ux, uz); ux /= L; uz /= L; PLACES["lane_start"] = dict(pos=[g[0] + ux * 2.2, g[1] + .35, g[2] + uz * 2.2], yaw=math.atan2(-ux, -uz)); s = LANE["star"]["pts"]; PLACES["star_lane"] = dict(pos=[s[1][0], s[1][1] + .05, s[1][2]], yaw=math.atan2(-(s[2][0] - s[1][0]), -(s[2][2] - s[1][2])))
    # yard walls close the gaps between neighbours along each lane
    by = {}
    for q in PL["plots"]:
        if q.get("lane"): by.setdefault(q["lane"], []).append(q)
    pts = lambda q: [(q["x"] + a * q["w"] / 2 * math.cos(q["yaw"]) + (q["d"] / 2 - .3) * math.sin(q["yaw"]), q["z"] - a * q["w"] / 2 * math.sin(q["yaw"]) + (q["d"] / 2 - .3) * math.cos(q["yaw"])) for a in (-1, 1)]
    for ln, qs in by.items():
        for i, q in enumerate(qs):
            best = None
            for r in qs:
                if r is q or abs((q["yaw"] - r["yaw"] + pi) % (2 * pi) - pi) > 1.3: continue
                a, b = pts(q)[1], pts(r)[0]; d = math.dist(a, b)
                if .5 < d < 7 and (best is None or d < best[0]): best = (d, a, b, r)
            if best:
                d, a, b, r = best; h = .95 + .5 * ((i * 7) % 5) / 4
                with Frame("h_wall_%s%d" % (ln, i // 3)): drystone(a, b, h, .42, -1.3, y=max(q["y"], r["y"]), cell=.26)
def sets():
    # Herod's hall: 14 x 26 m, tall columns, a raised seat at the far end
    with Frame("r_hall", 0, -200, 0):
        x0, x1, z0, z1, h = -7.5, 7.5, -15, 11, 9.2; cut_floor(x0, x1, z0, z1, (3.1, 3.7)); zs = [7.5 - k * 3.9 for k in range(6)]
        palace([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [[-7.3, -5.55, -2.0, 2.0, 5.55, 7.3], None, [-7.3, -5.55, -2.0, 2.0, 5.55, 7.3], None], h, 1.0, 3.2, .42, .34, .42, .10, door=(2, 1.85), side=zs); FW(x0, x1, z0, z1, h)
        for s in (-1, 1):
            for k in range(6): z = 7.5 - k * 3.9; column(s * 4.4, 0, z, .52, 7.7)
            rbox("limestone", (s * 4.4, 8.05, (z0 + z1) / 2), (1.15, .7, z1 - z0), r=.04, n=6, amp=.0, tint=1.0)
        for k in range(12): rbox("planks", (0, h - .25, z0 + 1.1 + k * 2.15), (15.2, .5, .42), r=.06, n=3, amp=.004, grain=0, tint=.42)
        slab("planks", x0, x1, z0, z1, h, 1.0, 0, 0, down=True, tint=.32)
        for i, (w, d) in enumerate(((7.0, 4.2), (6.2, 3.6), (5.4, 3.0))): rbox("limestone", (0, .09 + i * .18, z0 + d / 2), (w, .18, d), r=.06, n=6, amp=0, tint=1.05); floor(0, z0 + d / 2, w, d, .18 * (i + 1)); 
        sz = z0 + 1.25; throne(0, .54, sz, 1.09, 1.0, True); mat_(0, .545, sz + 1.15, 1.5, 1.5, 0, .02, (1.0, .45, .36)); solid(0, sz, 1.5, 1.05, .3, 2.2)
        for i, (x, z) in enumerate(((-2.3, z0 + 3.0), (2.3, z0 + 3.0), (-3.2, -3.2), (3.2, -3.2), (-3.2, 4.6), (3.2, 4.6))): stand("hall%d" % (i + 1), x, .36 if i < 2 else 0, z, 1.75, 20 if i < 2 else 10)
        LAMPS["hall"] = dict(group=["hall%d" % (i + 1) for i in range(6)]); floor(0, (z0 + z1) / 2, x1 - x0, z1 - z0, 0); place("court_floor", 0, 0, z0 + 7.4, 0); place("court_seat", 0, 1.06, sz + .1, pi); place("court_priest", 1.65, .54, z0 + 2.1, pi + .35)
        for q in ((x0 - .5, x0, z0, z1), (x1, x1 + .5, z0, z1), (x0, x1, z0 - .5, z0), (x0, x1, z1, z1 + .5)): wallsolid(*q, -1, 6)
    with Frame("r_priv", 200, -200, 0):
        x0, x1, z0, z1, h = -2.2, 2.2, -2.4, 2.2, 2.9; cut_floor(x0, x1, z0, z1, None, .8); palace([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [[-2.1, -1.3, 1.3, 2.1], [-2.2, -1.35, 1.25, 2.2], [-2.1, -1.3, 1.3, 2.1], [-2.2, -1.25, 1.35, 2.2]], h, .72, 2.26, .24, .17, .24, .065, tint=.72, centre=(0, 2, 0), other=(1, 0, 1)); ceiling(x0, x1, z0, z1, h, "x", .5, .08, tint=.4)
        table(0, 0, -.25, 1.15, .7, .74); stool(0, 0, .75, .45, .2); throne(0, 0, -1.15, .475, .74, False); oil_lamp("private", .16, .745, -.25, pi * .6, 9, 7, (-.8, 1.5, -.2, 1.0)); place("private_lamp", .16, .8, -.25, 0); bowl(-.32, .74, -.35, .10, .05, "bronze"); place("private_seat", 0, 0, .8, 0); place("private_herod", 0, .46, -1.12, pi)
        floor(0, (z0 + z1) / 2, x1 - x0, z1 - z0, 0)
        for q in ((x0 - .5, x0, z0, z1), (x1, x1 + .5, z0, z1), (x0, x1, z0 - .5, z0), (x0, x1, z1, z1 + .5)): wallsolid(*q, -1, 3)
    T = np.array([1.0, .98, .95])
    for ch, X in (("r_naz1", -200), ("r_naz2", -400)):
        with Frame(ch, X, -200, 0):
            x0, x1, z0, z1, h = -2.7, 2.7, -2.3, 2.3, 2.5; room("basalt", x0, x1, z0, z1, 0, h, [(0, 1.4, 1.75, 1.5, 1.9)], cell=.10, depth=.12, wob=.05, tint=T * 1.15); ceiling(x0, x1, z0, z1, h + .05, "z", .55, .075); rbox("planks", (-1.6, .8, z1 + .02), (.95, 1.65, .08), r=.1, amp=.004, grain=1, tint=.7); rbox("basalt", (-1.6, 1.75, z1), (1.3, .24, .3), r=.1, amp=.015, tint=1.2)
            floor(0, 0, x1 - x0, z1 - z0, 0)
            for q in ((x0 - .5, x0, z0, z1), (x1, x1 + .5, z0, z1), (x0, x1, z0 - .5, z0), (x0, x1, z1, z1 + .5)): wallsolid(*q, -1, 3)
            if ch == "r_naz1":
                mat_(.9, 0, -.7, 1.7, 1.3, .1, .02, (.85, .76, .64)); basket(1.45, .10, -.25, .19, .17, (.0, 1.35)); 
                for i, (x, z, r) in enumerate(((1.05, -.05, .07), (.86, .12, .055), (1.2, .2, .06), (.7, -.05, .05))): lathe("weave", (x, .01, z), [(0, 0), (r * .7, r * .3), (r, r), (r * .7, r * 1.7), (0, r * 2)], n=12, amp=.15, tint=(1.35, 1.25, 1.1))
                jar(-2.3, 0, -1.8, .7, .22); jar(-1.85, 0, -1.95, .45, .15); shelf(.2, 1.35, z0 + .16, 1.6); rbox("basalt", (x0 + .08, 1.15, .4), (.34, .09, .44), r=.18, amp=.01, tint=1.3); oil_lamp("naz", x0 + .16, 1.195, .4, 0, 20, 8, (1.2, 1.4, .8, 1.6)); stool(1.7, 0, -1.35, .32); bedroll(-1.9, 0, .9, .1, (.62, .66, .74)); place("naz_mary", 1.35, 0, -.85, face(1.35, -.85, -1.2, -.6)); place("naz_angel", -1.35, 0, -.7, face(-1.35, -.7, 1.35, -.85)); place("naz_you", .1, 0, 1.6, face(.1, 1.6, .05, -1.2))
            else:
                bedroll(.7, 0, -.55, 1.45, (.75, .62, .5)); table(-1.75, 0, -1.75, 1.6, .6, .72); rbox("planks", (-1.7, .79, -1.75), (.9, .06, .1), yaw=.2, r=.1, amp=.004, grain=0); beam((-2.0, .82, -1.6), (-1.75, .80, -1.5), .02, 7); rbox("basalt", (-1.55, .83, -1.5), (.09, .09, .13), r=.15, amp=.004)
                for k in range(6): beam((2.35 + .04 * k % .3, 0, -2.0 + k * .17), (2.6, 1.7 + .1 * (k % 3), -2.0 + k * .16), .028 + .006 * (k % 3), 7, tint=.7 + .08 * (k % 3))
                strands("straw", 160, (-2.4, -.8, -1.6, -.6), .01, RNG, (.03, .09), .006, .2, (1.1, .95, .75)); jar(2.3, 0, 1.9, .6, .19); rbox("basalt", (x1 - .08, 1.15, .7), (.34, .09, .44), r=.18, amp=.01, tint=1.3); oil_lamp("naz_joseph", x1 - .16, 1.195, .7, pi, 15, 7, (-1., 1.4, .5, 1.2)); place("naz_joseph", .7, .06, -.55, 1.45); place("naz_dream", -.95, 0, -.35, -pi / 2); place("naz_dream_you", 1.6, 0, 1.6, face(1.6, 1.6, -.3, -.6))
def cut_floor(x0, x1, z0, z1, inner, tint=1.):
    """small cut stones, with mosaic borders 0.6 m wide round the walls and along the columns"""
    b = .6 if inner else .3
    def strip(a0, a1, c0, c1, along, flip=False):
        U = lines(a0, a1, .8); V = np.array([c0, c1]); UU, VV = np.meshgrid(U, V); P = np.stack([UU, 0 * UU, VV] if along == "x" else [VV, 0 * UU, UU], -1); uv = np.stack([UU / 1.2, (VV - c0) / (c1 - c0) * .5 * (.998) + .001], -1); up = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] > 0; grid("mosaic", P, uv, flip=not up, tint=tint)
    xs = [x0 + b] + ([-inner[1], -inner[0], inner[0], inner[1]] if inner else []) + [x1 - b]
    strip(z0, z1, x0, x0 + b, "z"); strip(z0, z1, x1 - b, x1, "z"); strip(x0 + b, x1 - b, z0, z0 + b, "x"); strip(x0 + b, x1 - b, z1 - b, z1, "x")
    for k, (p, q) in enumerate(zip(xs, xs[1:])):
        if k % 2: strip(z0 + b, z1 - b, p, q, "z")
        else: slab("marble", p, q, z0 + b, z1 - b, 0, .8, 0, 0, tint=tint)
def palace(pts, posts, h, dado, ptop, frz, crn, pw, rel, tint=.92, door=None, side=None, centre=(1, 0, 1), other=(0, 2, 0)):
    """a painted wall: stone dado, plaster pilasters standing out from it, painted panels between, a frieze, a cornice that really projects, plain stucco above. pts go round the room so that each wall runs left to right as you face it"""
    sheet = lambda a, d, n, u0, u1, y0, y1, o, s0, s1, t0, t1, c: grid("fresco", (lambda UU, VV: np.stack([a[0] + d[0] * UU + n[0] * o, VV, a[1] + d[1] * UU + n[1] * o], -1))(*np.meshgrid(lines(u0, u1, c), lines(y0, y1, c))), (lambda UU, VV: np.stack([UU, VV], -1))(np.meshgrid(np.linspace(s0, s1, len(lines(u0, u1, c))), [0])[0].repeat(len(lines(y0, y1, c)), 0), 1 - np.linspace(t1, t0, len(lines(y0, y1, c)))[:, None].repeat(len(lines(u0, u1, c)), 1) / 1024), tint=tint)
    for i in range(4):
        a, b = np.array(pts[i], float), np.array(pts[(i + 1) % 4], float); L = np.linalg.norm(b - a); d = (b - a) / L; n = np.array([-d[1], d[0]]); m = (a + b) / 2; yaw = math.atan2(-d[1], d[0]); q = posts[i]
        if q is None: q = sorted((np.array([0, z]) - m) @ d for z in side); q = [-L / 2 + .2] + [float(v) for v in q] + ([L / 2 - .2] if L / 2 - q[-1] > .9 else [])
        with Frame(None, m[0], 0, m[1], yaw):
            D = lambda u: door and door[0] == i and abs(u) < door[1]; A, dd, nn = np.array([0., 0.]), np.array([1., 0.]), np.array([0., 1.])
            sheet(A, dd, nn, -L / 2, L / 2, ptop, ptop + frz, .004, 0, L / (frz * 8), 640, 767, .5); sheet(A, dd, nn, -L / 2, L / 2, ptop + frz, ptop + frz + crn, .10, 0, L / (crn * 1024 / 96), 768, 863, .5)
            for y, w_, t_ in ((ptop + frz + crn + .035, .19, 1.25), (ptop + frz - .012, .13, 1.1)): rbox("plaster", (0, y, w_ / 2 - .02), (L, .07, w_), r=.25, n=4, amp=0, tint=tint * t_, drop={(2, -1)})
            grid("plaster", (lambda UU, VV: np.stack([UU, VV, 0 * UU], -1))(*np.meshgrid(lines(-L / 2, L / 2, .8), lines(ptop + frz + crn, h, .8))), (lambda UU, VV: np.stack([UU / 2.5, VV / 2.5], -1))(*np.meshgrid(lines(-L / 2, L / 2, .8), lines(ptop + frz + crn, h, .8))), tint=tint * np.array([1.18, 1.14, 1.06]))
            for k, u in enumerate(q):      # pilasters with foot and head
                if D(u): continue
                c = tint * np.array([1.30, 1.25, 1.14]); rbox("limestone", (u, dado / 2 - .01, rel / 2 - .01), (pw + .05, dado - .04, rel + .05), r=.06, n=4, amp=0, tint=tint * .92, drop={(2, -1), (1, -1)}); rbox("plaster", (u, (dado + ptop + frz) / 2, rel / 2 - .02), (pw, ptop + frz - dado, rel + .04), r=.05, n=4, amp=.0, tint=c, drop={(2, -1), (1, 1), (1, -1)})
                for y, hh, e in ((dado + .06, .10, .03), (ptop + frz - .13, .05, .02), (ptop + frz - .06, .09, .045)): rbox("plaster", (u, y, (rel + e) / 2 - .02), (pw + 2 * e, hh, rel + e + .04), r=.22, n=4, amp=0, tint=c, drop={(2, -1)})
                [rbox("plaster", (u + pw * v, (dado + ptop) / 2 + .06, rel + .004), (pw * .10, ptop - dado - .5 * pw - .2, .02), r=.45, n=4, amp=0, tint=c * .97, drop={(2, -1)}) for v in (-.3, -.1, .1, .3)]
            for k, (u0, u1) in enumerate(zip(q, q[1:])):
                w = u1 - u0 - pw; N_ = max(1, int(round(w / ((ptop - dado) * .533)))); mid = abs(u0 + u1) < .3; seq = centre if mid else other
                for j in range(N_):
                    g0 = u0 + pw / 2 + w * j / N_; g1 = g0 + w / N_
                    if D((g0 + g1) / 2): continue
                    c = seq[j % 3] if N_ > 1 else seq[1]; sheet(A, dd, nn, g0, g1, dado + .02, ptop, .002, (c * 341.33 + 3) / 1024, (c * 341.33 + 338) / 1024, 2, 638, .15)
                    rbox("limestone", ((g0 + g1) / 2, .13 + (dado - .22) / 2, .012), (w / N_ - .018, dado - .24, .05), r=.12, n=4, amp=0, tint=tint * np.array([[.80, .74, .66], [.62, .56, .52], [.72, .70, .62]][(j + k) % 3]), drop={(2, -1)})
            for s0, s1 in ([(-L / 2, -door[1]), (door[1], L / 2)] if door and door[0] == i else [(-L / 2, L / 2)]):
                for y, hh, w_, t_ in ((.065, .13, .10, .62), (dado - .035, .09, .10, .95)): rbox("limestone", ((s0 + s1) / 2, y, w_ / 2 - .02), (s1 - s0, hh, w_), r=.2, n=4, amp=0, tint=tint * t_, drop={(2, -1)})
                grid("plaster", np.array([[(s0, 0, .002), (s1, 0, .002)], [(s0, dado, .002), (s1, dado, .002)]]), np.array([[[0, 0], [3, 0]], [[0, .4], [3, .4]]], float), tint=.35 * tint)
def FW(x0, x1, z0, z1, h):
    """the great door"""
    rbox("planks", (0, 1.7, z1), (2.4, 3.4, .14), r=.05, n=5, amp=.002, grain=1, tint=.5)
    for s in (-1, 1): rbox("limestone", (s * 1.4, 1.8, z1), (.4, 3.6, .3), r=.06, n=5, amp=0); rbox("plaster", (s * 1.72, 1.7, z1), (.30, 3.4, .1), r=.06, n=4, amp=0, tint=1.1); [lathe("bronze", (s * .5 + t * .28, y, z1 - .075), [(0, 0), (.055, 0), (.045, .02), (.018, .035), (0, .038)], n=12, tilt=(-pi / 2, 0), tint=.9) for t in (-1, 1) for y in (.5, 1.2, 1.9, 2.6, 3.1)]
    rbox("limestone", (0, 3.75, z1), (3.4, .4, .34), r=.06, n=5, amp=0)
def column(x, y, z, r, h):
    """stuccoed drum with twenty flutes on a turned foot"""
    P = np.linspace(0, 2 * pi, 101); fl = 1 - .055 * np.abs(np.sin(P * 10)) ** .8; T_ = np.array([0, .02, .3, .6, .98, 1.]); rr = r * (1 - .13 * T_ ** 1.5); yy = .36 + T_ * (h - .92); fl = np.where(((T_ > .01) & (T_ < .99))[:, None], fl[None], 1.); R_ = rr[:, None] * fl; Q = np.stack([x + R_ * np.cos(P), y + yy[:, None] + 0 * R_, z + R_ * np.sin(P)], -1); t = np.gradient(R_, P, axis=1); N = np.stack([np.cos(P) * R_ + np.sin(P) * t, 0 * R_ + .03, np.sin(P) * R_ - np.cos(P) * t], -1); c = np.array([1.34, 1.28, 1.17]); grid("plaster", Q, np.stack(np.broadcast_arrays(P[None] / (2 * pi) * 1, yy[:, None] / 2.5), -1), flip=True, N=unit(N), tint=c)
    lathe("limestone", (x, y, z), [(r * 1.30, .10), (r * 1.34, .14), (r * 1.30, .19), (r * 1.12, .215), (r * 1.10, .25), (r * 1.18, .275), (r * 1.18, .315), (r * 1.03, .345), (r * .98, .37)], n=36, tint=1.0); rbox("limestone", (x, y + .05, z), (r * 2.75, .12, r * 2.75), r=.08, n=4, amp=0, tint=.95)
    lathe("plaster", (x, y, z), [(r * .86, h - .57), (r * .93, h - .54), (r * .93, h - .50), (r * .87, h - .47), (r * .90, h - .38), (r * 1.18, h - .24), (r * 1.24, h - .19)], n=36, tint=c); rbox("plaster", (x, y + h - .1, z), (r * 2.7, .2, r * 2.7), r=.08, n=4, amp=0, tint=c); solidr(x, z, r * 1.32, -.5, 5)
def throne(x, y, z, top, w, grand):
    """a chair of dark wood dressed with ivory and bronze: turned legs, arms, a tall carved back, cushions; the sitter faces +z. top = height of the cushion"""
    wood, ivory = np.array([.62, .50, .42]), np.array([1.22, 1.10, .90]); d = w * .80; s = top - y - .10; hb = (1.20 if grand else .70)
    with Frame(None, x, y, z):
        leg = lambda px, pz, y0, y1, r: (lathe("planks", (px, y0, pz), [(0, 0), (r * .75, 0), (r * .9, .05 * (y1 - y0)), (r * .5, .13 * (y1 - y0)), (r * 1.15, .24 * (y1 - y0)), (r * .6, .34 * (y1 - y0)), (r * .8, .55 * (y1 - y0)), (r * 1.25, .70 * (y1 - y0)), (r * .65, .80 * (y1 - y0)), (r, .92 * (y1 - y0)), (r, y1 - y0)], n=16, tint=wood), [lathe("limestone", (px, y0 + f * (y1 - y0), pz), [(r * .7, -.007), (r * 1.10, -.004), (r * 1.10, .004), (r * .7, .007)], n=16, tint=ivory) for f in (.13, .34, .80)])
        for a in (-1, 1):
            for b in (-1, 1): leg(a * w * .46, b * d * .43, 0, s, .05 * (.8 + .4 * grand))
            tube("planks", [(a * w * .46, s - .02, -d * .43), (a * w * .46, s + hb * .5, -d * .47), (a * w * .45, s + hb, -d * .56)], [.036, .034, .028], 10, tint=wood); lathe("bronze", (a * w * .45, s + hb - .01, -d * .56), [(.02, 0), (.034, .015), (.03, .04), (.045, .065), (.045, .085), (.02, .12), (0, .13)], n=14)
            leg(a * w * .47, d * .36, s + .02, s + .30, .026); rbox("planks", (a * w * .47, s + .32, -d * .05), (.062, .045, d * .92), r=.3, n=5, amp=0, grain=2, tint=wood); lathe("bronze", (a * w * .47, s + .315, d * .42), [(0, -.045), (.03, -.035), (.045, 0), (.03, .035), (0, .045)], n=14); rbox("limestone", (a * (w * .47 + .032), s + .32, -d * .05), (.006, .018, d * .8), r=.2, n=2, amp=0, tint=ivory)
            rbox("planks", (a * w * .46, s - .28 * grand - .10, 0), (.03, .035, d * .80), r=.3, n=4, amp=0, grain=2, tint=wood)
        rbox("planks", (0, s - .02, 0), (w * 1.02, .085, d), r=.18, n=5, amp=0, grain=0, tint=wood); rbox("limestone", (0, s - .02, d / 2 + .002), (w * .86, .034, .008), r=.2, n=2, amp=0, tint=ivory); [lathe("bronze", (t * w * .36, s - .02, d / 2 + .004), [(0, 0), (.026, 0), (.020, .010), (0, .014)], n=12, tilt=(pi / 2, 0)) for t in (-1, 0, 1)]
        tb = -.09      # the back leans a little
        rbox("planks", (0, s + hb * .50, -d * .50), (w * .86, hb * .92, .03), r=.1, n=3, amp=0, grain=1, tint=wood * .8, tilt=(tb, 0))
        for yy, hh in ((.10, .06), (.52, .035), (.93, .12)): rbox("planks", (0, s + hb * yy, -d * .485 - (yy - .5) * hb * .09), (w * .90, hh, .055), r=.25, n=5, amp=0, grain=0, tint=wood * 1.1, tilt=(tb, 0)); rbox("limestone", (0, s + hb * yy, -d * .485 - (yy - .5) * hb * .09 + .029), (w * .74, hh * .32, .006), r=.2, n=2, amp=0, tint=ivory, tilt=(tb, 0))
        for t in (-.29, 0, .29): rbox("planks", (t * w, s + hb * .72, -d * .485 - .22 * hb * .09), (w * .035, hb * .36, .045), r=.25, n=4, amp=0, grain=1, tint=wood * 1.1, tilt=(tb, 0))
        [rbox("limestone", (t * w, s + hb * .72, -d * .47 - .22 * hb * .09), (w * .17, hb * .26, .008), r=.2, n=4, amp=0, tint=ivory * .92, tilt=(tb, 0)) for t in (-.145, .145)]; [rbox("planks", (t * w, s + hb * .72, -d * .465 - .22 * hb * .09), (w * .11, hb * .19, .010), r=.2, n=4, amp=0, grain=1, tint=wood * .8, tilt=(tb, 0)) for t in (-.145, .145)]
        if grand: rbox("planks", (0, s + hb * 1.0, -d * .535), (w * .88, .11, .05), r=.45, n=6, amp=0, grain=0, tint=wood, tilt=(tb, 0)); lathe("bronze", (0, s + hb * 1.0, -d * .535 + .02), [(0, 0), (.055, 0), (.045, .015), (.02, .02), (0, .03)], n=18, tilt=(pi / 2, 0))
        rbox("weave", (0, top - y - .045, .01), (w * .86, .10, d * .90), r=.42, n=8, amp=.008, tint=(.98, .34, .30)); rbox("weave", (0, s + .33, -d * .40), (w * .66, .40, .12), r=.42, n=8, amp=.010, tint=(.88, .30, .34), tilt=(-.14, 0))
        if grand:      # footstool
            rbox("planks", (0, .125, d * .5 + .62), (.78, .05, .36), r=.2, n=5, amp=0, grain=0, tint=wood); rbox("limestone", (0, .125, d * .5 + .802), (.66, .02, .006), r=.2, n=2, amp=0, tint=ivory); rbox("weave", (0, .165, d * .5 + .62), (.70, .05, .30), r=.42, n=6, amp=.004, tint=(.98, .36, .30)); [lathe("bronze", (a * .32, 0, d * .5 + .62 + b * .13), [(0, 0), (.035, 0), (.036, .03), (.018, .06), (.028, .10)], n=12) for a in (-1, 1) for b in (-1, 1)]
def stand(id, x, y, z, h, watts):
    lathe("bronze", (x, y, z), [(0, 0), (.2, 0), (.21, .02), (.09, .05), (.03, .1), (.024, .3), (.035, .33), (.022, .37), (.02, h - .2), (.04, h - .17), (.024, h - .13), (.03, h - .08), (.14, h - .02), (.15, h), (.13, h - .005), (.03, h - .05), (0, h - .05)], n=22, tint=1); lamp(id, x, y + h + .07, z, watts, 16); solidr(x, z, .16, 0, 2)
def special():
    for f, pl in ((guest, .05), (star, .45), (hills, .30), (square, -1.), (extras, -.9), (sets, -1.)): kit.WEAR.update(plaster=pl, y0=0. if f not in (square, extras, sets) else -99., top=99.); f()
