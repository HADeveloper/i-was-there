"""The room, in metres. x right, y towards the window, z up. The player comes in by the door at y=0.
build() returns (bag, meta): all geometry, and what the web runtime needs to know (desks, flames, colliders)."""
import numpy as np, json, pathlib
import geo as G
from geo import *

HX, LY, HZ = 4.3, 14.6, 4.86          # half width, length, underside of the ceiling boards
PX = 3.15                             # pier faces
PIERS = [.3, 3.4, 6.5, 9.6, 12.7]; PW = .3
WIN = dict(hw=.92, hwi=1.26, z0=1.0, z1=3.95, d=.55)
MOON = (-.13, -1, -.60)          # the way moonlight travels
DOOR = dict(hw=.72, h=2.35)
BEAMZ = 4.24
OAK = np.array([1., 1., 1.])
# 48 stand-in spines, parked at u>=2; pack.py swaps in the photographed ones, so new photographs need no new bake
CELLS = [dict(uv=(2 + (i % 16) * .25, 1 + i // 16, 2 + (i % 16) * .25 + .2, 1.9 + i // 16), ar=.085 + .10 * ((i * 29) % 48) / 47) for i in range(48)]

bag = Bag(); colliders = []; flames = []; desks = []

def chunk_of(x, y):  # for frustum culling
    return ("w" if x < 0 else "e") + str(int(np.clip(y / 3.7, 0, 3)))
def put(mat, parts, mode="vx", chunk=None):
    parts = parts if isinstance(parts, list) else [parts]
    if chunk is None:
        c = np.concatenate([p.P for p in parts]).mean(0); chunk = chunk_of(c[0], c[1])
    bag.add(chunk, mat, mode, *parts)
def board(c, L, W, H, d=(1, 0, 0), up=(0, 0, 1), mat="oak", mode="vx", chunk=None, lm=None, **k):
    p = plank(L, W, H, lm=lm, **k); xf(p, frame(d, up), c); put(mat, p, mode, chunk); return p
def collide(x0, y0, x1, y1): colliders.append([round(float(v), 3) for v in (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))])

# ---------------------------------------------------------------- stone
def soot(s, z): return 1 - .12 * np.clip((z - 3.4) / 1.4, 0, 1)

def shell():
    # side walls (mostly behind shelves), end walls
    for sx in (-1, 1):
        for k in range(5):
            y0 = (PIERS[k - 1] + PW) if k else None
            if k == 0: continue
            y1 = PIERS[k] - PW
            f = (lambda s, t, d, sx=sx: np.stack([sx * (HX - d), s, t], -1))
            q = course_walls(f, y0, y1, 3.05, HZ, tintf=soot, dens=1.0, scale=1.05); [flipfix(p, (-sx, 0, 0)) for p in q]
            put("stone", q, "lm", chunk_of(sx, (y0 + y1) / 2))
        # window bay side walls
        y0, y1 = PIERS[4] + PW, LY + .02
        f = (lambda s, t, d, sx=sx: np.stack([sx * (HX - d), s, t], -1))
        q = course_walls(f, y0, y1, -.02, HZ, tintf=soot); [flipfix(p, (-sx, 0, 0)) for p in q]; put("stone", q, "lm", chunk_of(sx, 14))
        # piers: one path round three faces
        for i, py in enumerate(PIERS):
            a, b, w = HX - PX, 2 * PW, 0
            y_a, y_b = py - PW, py + PW; S = [0, a, a + b, 2 * a + b]
            def pier(s, t, d, sx=sx, ya=y_a, yb=y_b, a=a, b=b):
                s = np.asarray(s, float); r = .015
                x = np.where(s < a, HX - s, np.where(s < a + b, PX, PX + (s - a - b)))
                y = np.where(s < a, ya, np.where(s < a + b, ya + (s - a), yb))
                nx = np.where(s < a, 0., np.where(s < a + b, -1., 0.)); ny = np.where(s < a, -1., np.where(s < a + b, 0., 1.))
                # soften the arris
                for c, (x0, y0), (n0), (n1) in ((a, (PX, ya), (0, -1), (-1, 0)), (a + b, (PX, yb), (-1, 0), (0, 1))):
                    k = np.abs(s - c) < .0225; f = np.clip((s - c) / .044 + .5, 0, 1)
                    nx = np.where(k, n0[0] * (1 - f) + n1[0] * f, nx); ny = np.where(k, n0[1] * (1 - f) + n1[1] * f, ny)
                    ins = np.where(k, .010 * (1 - np.abs(s - c) / .0225), 0); x = np.where(k, x - nx * ins * .7, x); y = np.where(k, y - ny * ins * .7, y)
                l = np.sqrt(nx ** 2 + ny ** 2); nx, ny = nx / l, ny / l
                return np.stack([sx * (x + nx * d), y + ny * d, t], -1)
            s0 = 0 if i else a - .0   # first pier stands against the door wall
            s1 = S[3]
            if i == 0: s0 = a  # its near side is buried in the wall
            q = course_walls(pier, s0, s1, -.02, BEAMZ - .02, hrange=(.27, .4), wrange=(.34, .62), corners=(a, a + b) if i else (a + b,), tintf=soot, dens=1.05)
            for p in q:
                c = p.P.mean(0); 
                ctr = np.array([sx * (HX - .4), py, c[2]]); 
                if ((p.P - ctr) * p.N)[:, :2].sum() < 0: p.N *= -1; p.F = p.F[:, ::-1]
            put("stone", q, "lm", chunk_of(sx, py)); collide(sx * PX, y_a, sx * HX, y_b)
            # corbel under the beam
            for j, (dz, out) in enumerate([(.0, .34), (-.2, .2), (-.38, .08)]):
                h = .2 if j < 2 else .18
                cx = PX - out / 2 + .1
                c = plank(out + .2, 2 * PW - .06 - .04 * j, h, bev=.02, sub=.2, wob=.006); xf(c, None, (sx * cx, py, BEAMZ - .02 - h / 2 + dz)); 
                put("stone", c)
            # the wall head the beam is let into
            c = plank(HX - PX + .06, 2 * PW, HZ - BEAMZ + .06, bev=.02, sub=.2, wob=.004, scale=1.05, tint=np.full(3, .9)); xf(c, None, (sx * (HX + PX) / 2, py, (HZ + BEAMZ) / 2 - .02)); put("stone", c)
    # mortar behind everything, so no joint or corner opens on the void
    e = .06; M = lambda P4, n: put("stone", quad(P4, np.array([(0, 0), (6, 0), (6, 3), (0, 3)]), n, .55, sub=(14, 6)), chunk="shell")
    for sx in (-1, 1): M([(sx * (HX + .021), -e, -e), (sx * (HX + .021), LY + e, -e), (sx * (HX + .021), LY + e, HZ + e), (sx * (HX + .021), -e, HZ + e)], (-sx, 0, 0))
    dw = DOOR["hw"] + .2; M([(-HX, -.021, DOOR["h"] + .2), (HX, -.021, DOOR["h"] + .2), (HX, -.021, HZ + e), (-HX, -.021, HZ + e)], (0, 1, 0))
    for sx in (-1, 1): M([(sx * dw, -.021, -e), (sx * HX, -.021, -e), (sx * HX, -.021, HZ), (sx * dw, -.021, HZ)], (0, 1, 0))
    w = WIN; yb = LY + .021
    for sx in (-1, 1): M([(sx * w["hwi"], yb, -e), (sx * HX, yb, -e), (sx * HX, yb, HZ), (sx * w["hwi"], yb, HZ)], (0, -1, 0))
    M([(-w["hwi"], yb, -e), (w["hwi"], yb, -e), (w["hwi"], yb, w["z0"] - .1), (-w["hwi"], yb, w["z0"] - .1)], (0, -1, 0)); M([(-w["hwi"], yb, w["z1"] + .2), (w["hwi"], yb, w["z1"] + .2), (w["hwi"], yb, HZ), (-w["hwi"], yb, HZ)], (0, -1, 0))
    M([(-HX - e, -e, -.0145), (HX + e, -e, -.0145), (HX + e, LY + e, -.0145), (-HX - e, LY + e, -.0145)], (0, 0, 1))
    # door wall
    f = lambda s, t, d: np.stack([s, d, t], -1)
    hole = [(-DOOR["hw"] - .2, DOOR["hw"] + .2, 0, DOOR["h"] + .26)]
    q = course_walls(f, -PX - .02, PX + .02, -.02, HZ, holes=hole, tintf=soot); [flipfix(p, (0, 1, 0)) for p in q]; put("stone", q, "lm", "door")
    # window wall
    w = WIN; f = lambda s, t, d: np.stack([s, LY - d, t], -1)
    hole = [(-w["hwi"] - .0, w["hwi"], w["z0"] - .16, w["z1"] + .30)]
    q = course_walls(f, -HX - .02, HX + .02, -.02, HZ, holes=hole, tintf=soot); [flipfix(p, (0, -1, 0)) for p in q]; put("stone", q, "lm", "win")

def flipfix(p, n):
    if (p.N @ np.asarray(n, float)).sum() < 0: p.N *= -1; p.F = p.F[:, ::-1]
    return p

def ashlar(c, L, W, H, d=(1, 0, 0), up=(0, 0, 1), tint=1.0, bev=.014, **k):
    """a single dressed stone, vertex lit"""
    p = plank(L, W, H, bev=bev, sub=.14, wob=.003, scale=1.05, tint=np.full(3, tint), **k); xf(p, frame(d, up), c); put("stone", p)

def window():
    w = WIN; y0, y1 = LY, LY + w["d"]
    # splayed reveal in big stones: two jambs, sill, lintel
    for sx in (-1, 1):
        a = np.array([sx * w["hwi"], LY - .01]); b = np.array([sx * w["hw"], y1]); dl = np.linalg.norm(b - a); u = (b - a) / dl; n = np.array([-sx * u[1], sx * u[0]]) * 1.
        if n[0] * sx > 0: n = -n
        z = w["z0"] - .02
        q = []
        def f(s, t, d, a=a, u=u, n=n): return np.stack([a[0] + u[0] * s + n[0] * d, a[1] + u[1] * s + n[1] * d, t], -1)
        q = course_walls(f, -.0, dl, z, w["z1"] + .06, hrange=(.3, .5), wrange=(.5, .7), dens=1.2); [flipfix(p, (n[0], n[1], 0)) for p in q]; put("stone", q, "lm", "win")
    ashlar((0, LY + w["d"] / 2 - .1, w["z0"] - .09), 2 * w["hwi"] + .1, w["d"] + .3, .16, tint=1.05, bev=.02)          # sill, proud of the wall
    ashlar((0, LY + w["d"] / 2 - .0, w["z1"] + .17), 2 * w["hwi"] + .04, w["d"] + .04, .27, tint=.98, bev=.02)       # lintel
    # stone mullion and transoms, iron bars and leaded lights
    yg = y1 - .12
    ashlar((0, yg, (w["z0"] + w["z1"]) / 2), w["z1"] - w["z0"], .11, .10, d=(0, 0, 1), bev=.03)
    zt = w["z0"] + (w["z1"] - w["z0"]) * .62
    for sx in (-1, 1): ashlar((sx * w["hw"] / 2, yg, zt), w["hw"], .11, .09, bev=.025)
    lead = []
    for sx in (-1, 1):
        x0, x1 = (.05, w["hw"]) if sx > 0 else (-w["hw"], -.05)
        for z0, z1 in ((w["z0"], zt - .045), (zt + .045, w["z1"])):
            # diamond cames clipped to the light
            st = .19; asp = 1.55
            for k in np.arange(-30, 30):
                for sg in (-1, 1):
                    c = k * st; xs = np.linspace(x0, x1, 40); zs = z0 + (sg * (xs - x0) * asp + c * asp)
                    m = (zs >= z0) & (zs <= z1)
                    if m.sum() < 2: continue
                    t0 = np.array([xs[m][0], yg, zs[m][0]]); t1 = np.array([xs[m][-1], yg, zs[m][-1]])
                    if np.linalg.norm(t1 - t0) < .05: continue
                    lead.append(sweep(np.stack([t0, t1]), .0042, 4, cap=False, tint=.35))
            for zb in np.arange(z0 + .42, z1 - .1, .42): lead.append(sweep(np.array([[x0, yg - .02, zb], [x1, yg - .02, zb]]), .006, 5, cap=False, tint=.3))
    put("iron", lead, chunk="win")
    gl = quad([(-w["hw"], yg + .003, w["z0"]), (w["hw"], yg + .003, w["z0"]), (w["hw"], yg + .003, w["z1"]), (-w["hw"], yg + .003, w["z1"])], [(0, 0), (2 * w["hw"], 0), (2 * w["hw"], w["z1"] - w["z0"]), (0, w["z1"] - w["z0"])], (0, -1, 0)); put("glass", gl, chunk="win")

def door():
    h, hw = DOOR["h"], DOOR["hw"]
    for sx in (-1, 1):   # jamb stones
        z = 0
        for hh in (.62, .55, .6, .58):
            ashlar((sx * (hw + .11), .02, z + hh / 2), hh, .24, .30, d=(0, 0, 1), up=(0, 1, 0), bev=.022, tint=rng.uniform(.92, 1.06)); z += hh
    ashlar((0, .02, h + .135), 2 * hw + .44, .30, .27, bev=.025, tint=.97)
    q = quad([(-hw, -.05, 0), (hw, -.05, 0), (hw, -.05, h), (-hw, -.05, h)], [(1, 0), (0, 0), (0, 1), (1, 1)], (0, 1, 0), sub=(8, 12), C=[(0, 0), (2 * hw, 0), (2 * hw, h), (0, h)]); put("door", [own_chart(q)], "lm", "door")

def floor():
    # broken courses of big flags, laid across the room
    y = 0.0; parts = []; f = lambda s, t, d: np.stack([s, t, d], -1)
    while y < LY:
        h = rng.uniform(.46, .74)
        if LY - y - h < .4: h = LY - y
        x = -HX
        while x < HX - 1e-6:
            w = rng.uniform(.5, 1.05)
            if HX - x - w < .45: w = HX - x
            g = rng.normal(1, .10); wm = rng.normal(0, .025)
            worn = np.exp(-((abs(x + w / 2) - 1.6) / .9) ** 2) * .10
            parts.append(block(f, x, x + w, y, y + h, scale=.8, joint=.005, bev=.016, deep=.014, bump=.0022, step=.17, tilt=.0022, tint=np.array([g * (1 + wm), g, g * (1 - wm)]) * (1 + worn), chart0=(-HX, 0)))
            x += w
        y += h
    for p in parts: flipfix(p, (0, 0, 1))
    one_chart(parts, 1.25); put("flag", parts, "lm", "floor")
    # rug: slightly rumpled
    rw, rl, cy = 3.3, 5.0, 7.0
    u, v = np.meshgrid(np.linspace(-rw / 2, rw / 2, 56), np.linspace(-rl / 2, rl / 2, 84), indexing="ij")
    e = np.minimum(rw / 2 - abs(u), rl / 2 - abs(v)); z = .010 * np.sqrt(np.clip(e / .012, 0, 1))
    z = z + np.clip(fbm(np.stack([u * .9, v * .9, u * 0], -1), 3), 0, 1) * .016 * np.clip(e / .2, 0, 1) + .004 * np.clip(1 - e / .15, 0, 1) * (1 + noise3(np.stack([u * 3, v * 3, u * 0], -1)))
    wx = .02 * noise3(np.stack([v * .7, v * 0, v * 0], -1)); wy = .02 * noise3(np.stack([u * .7, u * 0 + 9, u * 0], -1)); a = .035
    P = np.stack([(u + wx) * np.cos(a) - (v + wy) * np.sin(a), (u + wx) * np.sin(a) + (v + wy) * np.cos(a) + cy, z + .001], -1)
    rug = flipfix(surf(P, np.stack([u / rw + .5, v / rl + .5], -1), 1.0, np.stack([u + rw / 2, v + rl / 2], -1)), (0, 0, 1)); put("rug", [own_chart(rug, 1.2)], "lm", "floor")
    # fringe
    fr = []
    for sg in (-1, 1):
        for x in np.arange(-rw / 2, rw / 2, .021):
            l = rng.uniform(.05, .085); dx = rng.normal(0, .012); y0 = sg * rl / 2
            p = np.array([[x, y0 - sg * .01, .006], [x + dx * .5, y0 + sg * l * .5, .005], [x + dx, y0 + sg * l, .0025]]); 
            p = np.stack([p[:, 0] * np.cos(a) - p[:, 1] * np.sin(a), p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a) + cy, p[:, 2]], 1)
            fr.append(sweep(p, [.0035, .003, .0045], 4, tint=np.array([.85, .78, .62]) * rng.uniform(.7, 1), cap=False))
    put("linen", fr, chunk="floor")

def ceiling():
    f = None
    # boards run along the room, one chart
    x = -HX; parts = []
    while x < HX - 1e-6:
        w = rng.uniform(.2, .32); w = HX - x if HX - x - w < .15 else w
        y = 0 - rng.uniform(0, 2.5)
        while y < LY:
            l = rng.uniform(2.6, 4.2); a, b = max(y, 0), min(y + l, LY); 
            if b - a > .05:
                z = HZ + rng.uniform(0, .006); g = .72 * rng.normal(1, .1); o = rng.random(2)
                sub = max(1, int((b - a) / .5))
                q = quad([(x + .003, a + .002, z), (x + w - .003, a + .002, z), (x + w - .003, b - .002, z), (x + .003, b - .002, z)],
                         np.array([(0, 0), (w, 0), (w, b - a), (0, b - a)]) * .8 + o, (0, 0, -1), g, sub=(1, sub), C=[(x + HX, a), (x + HX + w, a), (x + HX + w, b), (x + HX, b)]); parts.append(q)
            y += l
        x += w
    one_chart(parts, .55); put("oakrough", parts, "lm", "ceil")
    bk = quad([(-HX, 0, HZ + .02), (HX, 0, HZ + .02), (HX, LY, HZ + .02), (-HX, LY, HZ + .02)], [(0, 0)] * 4, (0, 0, -1), .02); put("oakrough", bk, chunk="ceil")
    for py in PIERS:
        board((0, py, BEAMZ + .21), 2 * HX, .34, .42, mat="oakrough", chunk="ceil", bev=.022, sub=.16, wob=.012, scale=.8, tint=OAK * .8)
        for sx in (-1, 1):  # knee braces
            a = np.array([sx * (PX + .02), py, 3.28]); b = np.array([sx * (PX - .92), py, BEAMZ + .05]); d = b - a; L = np.linalg.norm(d)
            m = (a + b) / 2; board(m, L, .15, .2, d=d, up=(0, 1, 0), mat="oakrough", chunk=chunk_of(sx, py), bev=.016, sub=.14, wob=.006, sag=0.0, scale=.8, tint=OAK * .82)
    ys = PIERS + [LY]
    for i, y0 in enumerate([0] + PIERS):
        y1 = ys[i]; 
        for x in np.arange(-HX + .3, HX, .54):
            if y1 - y0 < .4: continue
            board((x + rng.normal(0, .012), (y0 + y1) / 2, HZ - .085), y1 - y0, .13, .17, d=(0, 1, 0), mat="oakrough", chunk="ceil", bev=.012, sub=.22, wob=.006, sag=.012, scale=.8, tint=OAK * .8)

# ---------------------------------------------------------------- books
def bookmesh(w, h, d, cell, tint, top=True):
    """spine faces +y... local: x = thickness, y = towards the reader, z = up. origin: bottom centre of the spine line."""
    P = []; c = cell; parts = []
    k = 5; a = np.linspace(-1, 1, k); bul = min(.32 * w, .012)
    xs = a * w / 2; ys = bul * (1 - a * a); zz = np.array([0, .005, h * .5, h - .005, h])
    X, Z = np.meshgrid(xs, zz, indexing="ij"); Y = np.broadcast_to(ys[:, None], X.shape).copy(); Y[:, 0] -= .003; Y[:, -1] -= .003
    u0, v0, u1, v1 = c; U = u0 + (u1 - u0) * (a[:, None] * .5 + .5) * np.ones_like(X); V = v0 + (v1 - v0) * (Z / h)
    sp = surf(np.stack([X, Y, Z], -1), np.stack([U, V], -1), tint); flipfix(sp, (0, 1, 0)); parts.append(sp)
    L = ATL["leather"]; pg = ATL["pages"]; b = .0035
    lo = np.array([L[0] + rng.random() * (L[2] - L[0]) * .6, L[1] + rng.random() * (L[3] - L[1]) * .4]); sc = np.array([(L[2] - L[0]) * .9, (L[3] - L[1]) * 1.0])
    for sx in (-1, 1):
        x = sx * w / 2
        parts.append(quad([(x, 0, 0), (x, -d, 0), (x, -d, h), (x, 0, h)], lo + np.array([(0, 0), (d, 0), (d, h), (0, h)]) * sc, (sx, 0, 0), np.asarray(tint) * .8, sub=(1, 1)))
        if not top: continue
        xi = sx * (w / 2 - b); parts.append(quad([(x, 0, h), (xi, 0, h), (xi, -d, h), (x, -d, h)], lo + np.array([(0, 0), (0, b), (d, b), (d, 0)]) * sc, (0, 0, 1), np.asarray(tint) * .8, sub=(1, 1)))
    if not top: return parts
    ih = h - .0006; xi = w / 2 - b; o = rng.random() * .5
    q = quad([(-xi, -.001, ih), (xi, -.001, ih), (xi, -d + .004, ih), (-xi, -d + .004, ih)], [(pg[0] + (pg[2] - pg[0]) * (o + .5 * t), pg[1] + (pg[3] - pg[1]) * s) for s, t in ((0, 0), (1, 0), (1, 1), (0, 1))], (0, 0, 1), rng.uniform(.55, .95), sub=(1, 1)); parts.append(q)
    cap = quad([(-w / 2 * .8, bul * .6, h - .001), (w / 2 * .8, bul * .6, h - .001), (w / 2 * .95, -.001, h - .001), (-w / 2 * .95, -.001, h - .001)], lo + np.array([(0, 0), (w, 0), (w, .01), (0, .01)]) * sc, (0, 0, 1), np.asarray(tint) * .7); parts.append(cap)
    return parts

_r = lambda x: ((x + 4) / 2048, 1 - (1538 + 4 + 502) / 2048, (x + 506) / 2048, 1 - 1542 / 2048)
ATL = dict(leather=_r(0), pages=_r(512), parch=_r(1024), scroll=_r(1536))     # bottom row of the atlas textures.py paints

def booktint():
    g = np.clip(rng.normal(.95, .16), .5, 1.25); h = rng.normal(0, .05, 3); return np.clip(np.full(3, g) + h, .3, 1.4)

def scroll(L, r):
    """rolled parchment, axis along y, end at y=0"""
    pc, sc = ATL["parch"], ATL["scroll"]; tint = np.array([1, .95, .84]) * rng.uniform(.62, 1.0); seg = 12
    a = np.linspace(0, 2 * np.pi, seg + 1); ys = np.array([0, -.004, -.05, -L * .5, -L]); A, Y = np.meshgrid(a, ys, indexing="ij")
    rr = r * (1 + .05 * np.cos(A * 2 + rng.random() * 6)) * np.where(Y == 0, .93, 1); X, Z = np.cos(A) * rr, np.sin(A) * rr
    U = pc[0] + (pc[2] - pc[0]) * (.1 + .8 * A / 6.2832); V = pc[1] + (pc[3] - pc[1]) * (.05 + .9 * -Y / L)
    p = surf(np.stack([X, Y, Z], -1), np.stack([U, V], -1), tint)
    if ((p.P * np.array([1, 0, 1])) * p.N).sum() < 0: p.N *= -1; p.F = p.F[:, ::-1]
    ring = np.stack([np.cos(a[:-1]) * r * .93, np.zeros(seg), np.sin(a[:-1]) * r * .93], 1); E = np.concatenate([ring, [[0, -.006, 0]]]); th = rng.random() * 6
    uv = np.concatenate([np.stack([np.cos(a[:-1] + th), np.sin(a[:-1] + th)], 1) * .47 + .5, [[.5, .5]]]) * np.array([sc[2] - sc[0], sc[3] - sc[1]]) + np.array(sc[:2])
    i = np.arange(seg); e = orient(Part(E, np.tile([0, 1., 0], (seg + 1, 1)), uv, np.stack([i, (i + 1) % seg, np.full(seg, seg)], 1), tint))
    out = [p, e]
    return out

def fill_shelf(x0, x1, z, hmax, depth, T, chunk, kind="books"):
    """T maps local (x along shelf, y towards the reader from the shelf front, z) to the room"""
    parts = []
    if kind == "scrolls":
        r = .032; x = x0 + .04
        rows = int((hmax - .05) / (r * 1.8)); 
        for k in range(min(rows, 4)):
            x = x0 + .035 + (k % 2) * .033
            while x < x1 - .035:
                if rng.random() < .9 - .16 * k:
                    rr = rng.uniform(.024, .034); s = scroll(rng.uniform(.2, depth - .02), rr); xf(s, rot(0, 0, rng.normal(0, .06)), (x, -rng.uniform(0, .05), z + .034 + k * .057)); parts += s
                x += rng.uniform(.062, .075)
        for p in parts: T(p)
        bag.add(chunk, "books", "vx", *parts); return
    x = x0 + rng.uniform(.0, .02); fam = rng.integers(len(CELLS)); base = rng.uniform(.62, .9) * hmax
    while x < x1 - .03:
        if rng.random() < .028 and x1 - x > .35:     # a lying stack
            wst = rng.uniform(.2, .27); zz = z
            for _ in range(rng.integers(2, 5)):
                th = rng.uniform(.025, .06); hh = wst * rng.uniform(.85, 1.05)
                if zz + th > z + hmax - .05: break
                c = CELLS[rng.integers(len(CELLS))]; b = bookmesh(th, hh, rng.uniform(.15, .2), c["uv"], booktint())
                xf(b, rot(0, np.pi / 2, 0)); xf(b, rot(0, 0, rng.normal(0, .06)), (x + wst / 2 - hh / 2, -rng.uniform(.01, .05), zz + th / 2)); parts += b; zz += th + .001
            x += wst + rng.uniform(.01, .05); continue
        if rng.random() < .02: x += rng.uniform(.04, .16)     # someone borrowed one
        if rng.random() < .16: fam = rng.integers(len(CELLS)); base = rng.uniform(.6, .92) * hmax
        run = rng.random() < .3; n = rng.integers(3, 8) if run else 1; ci = int((fam + rng.integers(-3, 4)) % len(CELLS)); c = CELLS[ci]; tt = booktint(); h = min(base * rng.normal(1, .07), hmax - .015)
        for _ in range(n):
            if not run: h = min(base * rng.normal(1, .07), hmax - .015)
            w = np.clip(c["ar"] * h * rng.uniform(.85, 1.15), .016, .085)
            if x + w > x1: break
            lean = 0; b = bookmesh(w, h, min(h * .72, depth - .03), c["uv"], tt * rng.uniform(.92, 1.08), top=z + h < 1.75)
            if rng.random() < .035 and x + w + .07 < x1: lean = rng.uniform(.08, .2) * rng.choice([-1, 1])
            ex = abs(np.sin(lean)) * h
            R = rot(rng.normal(0, .004), lean, rng.normal(0, .012)); xf(b, R, (x + w / 2 + (ex if lean < 0 else 0), -rng.uniform(.004, .03) if rng.random() < .85 else -.055, z + abs(np.sin(lean)) * w / 2 + .0005)); parts += b
            x += w + ex + rng.uniform(.0004, .0016)
    for p in parts: T(p)
    bag.add(chunk, "books", "vx", *parts)

def shelf_unit(c, yaw, W, H=3.05, D=.34, chunk=None):
    """c: middle of the back on the floor. local x along, y out of the wall."""
    R = rot(0, 0, yaw); c = np.array([c[0], c[1], 0.]); chunk = chunk or chunk_of(*c[:2])
    def T(p): return p.xf(R, c)
    def bd(cc, L, w, h, d=(1, 0, 0), up=(0, 0, 1), **k):
        p = plank(L, w, h, **{**dict(bev=.004, sub=.17, wob=.0015, tint=OAK * .9), **k}); xf(p, frame(d, up), cc); [T(q) for q in p]; bag.add(chunk, "oak", "vx", *p)
    ups = [-W / 2 + .025, 0, W / 2 - .025]
    for x in ups: bd((x, D / 2, H / 2), H, D, .045, d=(0, 0, 1), up=(1, 0, 0))
    for x in ups: bd((x, D + .008, H / 2), H - .1, .062, .022, d=(0, 0, 1), up=(0, 1, 0), bev=.007)
    bk = quad([(-W / 2, .012, 0), (W / 2, .012, 0), (W / 2, .012, H), (-W / 2, .012, H)], [(0, 0), (W, 0), (W, H), (0, H)], (0, 1, 0), .35, sub=(8, 10)); T(bk); bag.add(chunk, "oak", "vx", bk)
    zs = [.1, .50, .88, 1.24, 1.58, 1.90, 2.20, 2.48, 2.76]; zs = zs + [H - .02]
    for z in zs[:-1]:
        for x0, x1 in zip(ups[:-1], ups[1:]): bd(((x0 + x1) / 2, D / 2, z), x1 - x0 - .045, D - .02, .026, sag=rng.uniform(.0, .006), sub=.12)
    bd((0, D / 2 + .02, H + .0), W + .0, D + .06, .05, bev=.012); bd((0, D + .035, H - .06), W, .03, .08, bev=.012)
    bd((0, D - .02, .045), W, .03, .09)
    for i, z in enumerate(zs[:-1]):
        for k, (x0, x1) in enumerate(zip(ups[:-1], ups[1:])):
            hm = zs[i + 1] - z - .026 if i < len(zs) - 2 else H - .1 - z - .013
            scr = (i in (6, 7) and rng.random() < .42) or rng.random() < .05
            fill_shelf(x0 + .026, x1 - .026, z + .013, hm, D - .03, lambda p: T(p.xf(None, (0, D - .035, 0))), chunk, "scrolls" if scr else "books")

# ---------------------------------------------------------------- desks
def candle(c, h, r, chunk=None, lit=True, tilt=0, dish=True):
    c = np.asarray(c, float); prof = [(r, 0), (r * 1.02, h * .4), (r, h - .006), (r * .93, h + .002), (r * .7, h - .002), (r * .2, h - .004), (1e-4, h - .004)]
    # melted runs
    p = lathe(prof, 16, (8, 8), 1.0, wob=.05); d = [p]
    for _ in range(rng.integers(2, 5)):
        a = rng.uniform(0, 6.28); l = rng.uniform(.2, .8) * h; zz = np.linspace(h, h - l, 6); rr = r * (1 + .02); q = np.stack([np.cos(a) * rr * np.ones(6), np.sin(a) * rr * np.ones(6), zz], 1); d.append(sweep(q, np.array([.12, .17, .15, .14, .17, .22]) * r * 1.3, 5))
    for q in d:   # store height below the flame in the tint blue channel: the shader makes the wax glow
        g = np.clip(1 - (h - q.P[:, 2]) / .07, 0, 1); q.T = np.stack([np.ones_like(g), np.ones_like(g), g], 1)
    xf(d, None, c); put("wax", d, chunk=chunk)
    put("iron", sweep(np.array([[0, 0, h - .006], [.001, 0, h + .004], [.002, 0, h + .010]]) + c, .0011, 4, tint=.2), chunk=chunk)
    if lit: flames.append(dict(p=(c + [0.002, 0, h + .022]).tolist(), s=.042, k="candle"))

def chain(a, b, r=.0085, chunk=None, tint=.5):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); n = max(2, int(L / (r * 2.9))); u = d / L; F = frame(u, (0, 1, 0)); out = []
    th = np.linspace(0, 2 * np.pi, 9)
    for i in range(n):
        ring = np.stack([np.cos(th) * r * 1.75, np.sin(th) * r, th * 0], 1)
        if i % 2: ring = ring[:, [0, 2, 1]]
        out.append(sweep(ring @ F.T + a + d * (i + .5) / n, r * .27, 4, tint=tint, cap=False))
    put("iron", out, chunk=chunk)

def lamp(c, top, chunk):
    """hanging glass oil lamp in a bronze ring; c = flame position"""
    c = np.asarray(c, float); z = -.055
    prof = [(1e-4, -.125), (.012, -.123), (.022, -.112), (.034, -.085), (.043, -.05), (.05, -.01), (.0555, .03), (.0575, .045)]
    g = lathe(prof, 28, (4, 4), 1.0); h = g.P[:, 2]; g.T = np.stack([np.clip((h + .125) / .17, 0, 1), np.ones_like(h), np.ones_like(h)], 1); put("lampglass", g.xf(None, c), chunk=chunk)
    th = np.linspace(0, 2 * np.pi, 33); ring = np.stack([np.cos(th) * .0535, np.sin(th) * .0535, th * 0 + .014], 1); R = [sweep(ring, .0042, 6, cap=False)]
    ring2 = np.stack([np.cos(th) * .0535, np.sin(th) * .0535, th * 0 + .03], 1); R.append(sweep(ring2, .0025, 5, cap=False))
    R.append(lathe([(1e-4, -.150), (.006, -.147), (.009, -.14), (.005, -.133), (.014, -.128), (.02, -.121), (.024, -.111)], 14))
    put("lampmetal", xf(R, None, c), chunk=chunk)
    hub = c + [0, 0, .27]
    for k in range(3):
        a = k * 2.0944 + .5; p = c + [np.cos(a) * .055, np.sin(a) * .055, .02]; chain(p, hub + [np.cos(a) * .012, np.sin(a) * .012, 0], .0045, chunk, .9)
    put("bronze", xf([lathe([(1e-4, -.012), (.016, -.008), (.018, 0), (.01, .01), (.004, .02), (1e-4, .024)], 14)], None, hub), chunk=chunk)
    chain(hub + [0, 0, .02], top, .0085, chunk)
    flames.append(dict(p=c.tolist(), s=.05, k="lamp"))

def desk(i, c, yaw):
    """c: floor point under the middle of the desk; the reader stands on local -y... local +y goes into the wall"""
    R = rot(0, 0, yaw); c = np.array([c[0], c[1], 0.]); ch = chunk_of(*c[:2]); W, D, H = 1.96, .60, .93
    w = lambda p: (R @ np.asarray(p, float)) + c
    def bd(cc, L, wd, h, d=(1, 0, 0), up=(0, 0, 1), mode="vx", lm=None, **k):
        p = plank(L, wd, h, lm=lm, **{**dict(bev=.007, sub=.1, wob=.002), **k}); xf(p, frame(d, up), cc); xf(p, R, c); put("oak", p, mode, ch)
    for k, (y, wd) in enumerate(((-.2, .195), (.0, .2), (.2, .195))): bd((rng.normal(0, .004), y, H - .03), W + rng.normal(0, .008), wd - .003, .062, lm=1.7, mode="lm", sub=.2, jitter=.05)
    for sx in (-1, 1):
        for y, wd in ((-.13, .25), (.13, .25)): bd((sx * .72, y, (H - .06) / 2 + .03), H - .12, wd, .062, d=(0, 0, 1), up=(1, 0, 0))
        bd((sx * .72, 0, .045), .62, .13, .09, d=(0, 1, 0), bev=.012); bd((sx * .72, 0, H - .1), .56, .1, .075, d=(0, 1, 0), bev=.012)
    bd((0, 0, .26), 1.62, .14, .05, up=(0, 1, 0), bev=.008)
    for sx in (-1, 1): bd((sx * .80, 0, .26), .10, .026, .026, d=(0, 0, 1))
    # slanted rest
    tilt = np.radians(24); rw, rd = .98, .50; yb = .0; f0 = np.array([0, yb - .235, H + .035]); u = np.array([0, np.cos(tilt), np.sin(tilt)]); nn = np.array([0, -np.sin(tilt), np.cos(tilt)])
    for k in range(3): bd(f0 + u * (rd * (k + .5) / 3), rw + rng.normal(0, .003), rd / 3 - .002, .024, up=nn, mode="lm", lm=1.9, sub=.2, jitter=.05)
    bd(f0 + u * .008 + nn * .022, rw, .016, .034, up=nn, bev=.005)     # ledge the book sits on
    for sx in (-1, 1):  # cheeks
        a = [(sx * .455, yb - .23, H), (sx * .455, yb + .22, H), (sx * .455, yb + .22, H + .22), (sx * .455, yb - .23, H + .022)]
        for s2 in (-1, 1): q = quad([(p[0] + s2 * .012, p[1], p[2]) for p in a], [(p[1], p[2]) for p in a], (s2, 0, 0), .9, sub=(4, 2)); q.xf(R, c); put("oak", q, chunk=ch)
    q = quad([(-.455, yb + .222, H), (.455, yb + .222, H), (.455, yb + .222, H + .225), (-.455, yb + .222, H + .225)], [(0, 0), (.0, .9), (.22, .9), (.22, 0)], (0, 1, 0), .8, sub=(6, 2)); q.xf(R, c); put("oak", q, chunk=ch)
    bc = f0 + u * .262 + nn * .0125     # where the back cover lies
    desks.append(dict(i=i, p=w(bc).tolist(), yaw=yaw, tilt=float(tilt), stand=w((0, -.98, 0)).tolist(), c=c.tolist(), lamp=len(flames)))
    lc = np.array([.0, -.10, 2.02]); lamp(w(lc), w((0, -.10, 3.02)), ch)
    # iron arm from the shelf top
    p = smooth_path([(0, .62, 3.0), (0, .55, 3.10), (0, .2, 3.13), (0, -.06, 3.12), (0, -.13, 3.09), (0, -.10, 3.03)], 26); put("iron", sweep(np.array([w(q) for q in p]), .011, 8, tint=.8), chunk=ch)
    p = smooth_path([(0, .64, 2.82), (0, .5, 2.95), (0, .25, 3.06), (0, .1, 3.13)], 14); put("iron", sweep(np.array([w(q) for q in p]), .008, 6, tint=.8), chunk=ch)
    hw = W / 2 + .02; pts = np.array([w((x, y, 0)) for x in (-hw, hw) for y in (-.33, .45)]); collide(*pts.min(0)[:2], *pts.max(0)[:2])
    # occluder: the closed book, only for the bake
    if i != 6: b = plank(.40, .46, .075, bev=.006, sub=.2); xf(b, frame((1, 0, 0), nn), bc + nn * .04); xf(b, R, c); bag.add("bakeonly", "leather", "vx", *b)
    # left: a candle and a few loose things; right: the story's own object
    ln = rng.uniform(.10, .2); z = H + .0015
    if i % 3 != 1:
        x, y = -.74 + rng.normal(0, .03), .06; dish(w((x, y, z)), ch); candle(w((x, y, z + .006)), ln, .017, ch)
    if i % 2 == 0:
        for k in range(rng.integers(2, 4)):
            pass
    zz = z; tt = rng.uniform(-.3, .3)
    for k in range([2, 0, 3, 0, 2, 1, 0, 3, 0, 2][i]):
        th = rng.uniform(.03, .055); b = bookmesh(th, .24 - .02 * k, .17 - .01 * k, CELLS[rng.integers(len(CELLS))]["uv"], booktint()); xf(b, rot(0, np.pi / 2, 0)); xf(b, rot(0, 0, tt + rng.normal(0, .12)), None); m = np.concatenate([q.P for q in b]); xf(b, None, np.array([-.74, .10 if i % 3 == 1 else -.12, zz + th / 2]) - [m[:, 0].mean(), m[:, 1].mean(), 0]); xf(b, R, c); put("books", b, chunk=ch); zz += th
    prop(i, lambda p: xf(p, R, c), H + .001, ch)

def dish(c, ch, s=1.0):
    put("bronze", xf([lathe(np.array([(1e-4, .001), (.03, 0), (.045, .004), (.058, .013), (.059, .015), (.055, .0145), (.043, .007), (.03, .005), (1e-4, .005)]) * s, 26)], None, c), chunk=ch)

# ---------------------------------------------------------------- the ten small things
def coil(R0, r, turns, layers, jitter=.004, start=0.0, tail=None):
    n = 60 * turns; t = np.linspace(0, turns, n); a = t * 2 * np.pi + start; lay = np.floor(t / (turns / layers)); k = t / (turns / layers) - lay
    rad = R0 + jitter * 2 * fbm(np.stack([t * 1.7, t * 0, t * 0 + 3], 1)); z = r + np.interp(t, np.arange(0, turns + 1), r * 1.75 * np.arange(0, turns + 1)) if layers == turns else r + lay * r * 1.8
    z = z + .15 * r * noise3(np.stack([a * .8, a * 0, a * 0], 1))
    return np.stack([np.cos(a) * rad, np.sin(a) * rad, z], 1)

def jar(H, R, neck, lip, base, n=26, th=.008):
    prof = [(1e-4, 0), (base, 0), (base * 1.05, .01 * H), (R * .86, H * .22), (R, H * .46), (R * .93, H * .64), (R * .66, H * .78), (neck, H * .86), (neck * .97, H * .92), (lip, H * .985), (lip, H), (lip - th * .7, H), (neck - th, H * .93), (neck - th, H * .85), (R * .8, H * .6), (1e-4, H * .5)]
    pr = smooth_path(np.array([(a, b, 0) for a, b in prof[1:12]]), 30)[:, :2]
    return np.concatenate([[prof[0]], pr, prof[12:]])

def prop(i, W, z, ch):
    X = .745
    A = lambda mat, parts, t=(X, 0, 0), R=None: put(mat, W(xf(parts if isinstance(parts, list) else [parts], R, np.asarray(t, float) + [0, 0, z])), chunk=ch)
    if i == 0:   # the scarlet cord
        red = np.array([.62, .035, .03]); p = coil(.075, .0065, 9, 3, .010); tail = smooth_path([p[-1], p[-1] + [.03, .05, -.004], (.12, .06, .02), (.13, -.02, .007), (.10, -.10, .0065), (.05, -.15, .0065), (.075, -.19, .0065)], 60)
        A("linen", rope(np.concatenate([p, tail[1:]]), .0068, 40, 3, 5, tint=red, per=.0045), (X, .04, 0))
        q = coil(.05, .0065, 4, 2, .012, 1.0); q[:, 2] += .031; A("linen", rope(q, .0068, 40, 3, 5, tint=red * .92, per=.0045), (X + .008, .035, 0))
    if i == 1:   # torch in a jar
        A("terracotta", lathe(jar(.27, .098, .052, .062, .062), 34, (3, 3), 1.0, wob=.02), (X, .03, 0))
        s = smooth_path([(0, 0, .06), (.03, .01, .26), (.075, .03, .52)], 14); A("oakrough", sweep(s, np.linspace(.013, .016, 14), 9, (3, 1.2), 1.1), (X, .03, 0))
        wrap = np.array([[.056 + .02 * t, .021 + .009 * t, .43 + .10 * t] for t in np.linspace(0, 1, 90)]); a = np.linspace(0, 2 * np.pi * 9, 90); wrap += np.stack([np.cos(a), np.sin(a), a * 0], 1) * .019; A("linen", sweep(wrap, .009, 6, (8, 8), np.array([.30, .22, .15])), (X, .03, 0))
        a = np.linspace(0, 1, 26); h = np.stack([-.10 + .24 * a, -.17 + .05 * np.sin(a * 2.6), .017 + .02 * a ** 2], 1); A("bronze", sweep(h, .007 + .017 * a ** 1.5, 14, (6, 6), np.array([1.6, 1.35, .95])), (X, -.02, 0))
    if i == 2:   # five smooth stones
        for (x, y, a, b, c, t) in ((-.05, .02, .034, .028, .021, .8), (.03, .05, .031, .027, .022, .62), (.055, -.02, .029, .025, .018, .95), (-.01, -.05, .033, .025, .02, .7), (-.09, -.05, .027, .024, .018, .88)):
            A("flag", blob(a, b, c, 22, 12, .05, 1.2, (2.2, 2.2), np.array([t, t * .97, t * .92])), (X + x, y - .02, c * .94), rot(0, 0, rng.uniform(0, 6)))
        cup = np.stack(np.meshgrid(np.linspace(-1, 1, 14), np.linspace(-1, 1, 10), indexing="ij"), -1); rr = np.sqrt((cup ** 2).sum(-1)); P = np.stack([cup[..., 0] * .06 * (1 - .25 * cup[..., 1] ** 2), cup[..., 1] * .035 * (1 - .3 * cup[..., 0] ** 2), .004 + .012 * rr ** 2 + .003 * noise3(np.concatenate([cup * 2, cup[..., :1] * 0], -1))], -1)
        for sg in (1, -1): p = surf(P + [0, 0, sg * .001], cup * .06 + .5, .9); flipfix(p, (0, 0, sg)); A("leather", p, (X + .03, .19, 0))
        for sg in (-1, 1):
            A("linen", rope(smooth_path([(sg * .058, 0, .012), (sg * .10, -.01, .005), (sg * .13, -.08 - .03 * sg, .005), (sg * .10, -.16, .005), (sg * .02 - .05, -.205, .005), (-.12, -.19 - .02 * sg, .005)], 50), .0035, 60, 3, 4, tint=np.array([.55, .42, .27]), per=.005), (X + .03, .19, 0))
    if i == 3:   # waterpot
        A("terracotta", lathe(jar(.34, .125, .055, .068, .075), 38, (3, 3), np.array([.92, .86, .8]), wob=.025), (X + .02, .06, 0))
        for sg in (-1, 1): A("terracotta", sweep(smooth_path([(sg * .052, 0, .30), (sg * .095, 0, .315), (sg * .118, 0, .27), (sg * .104, 0, .215)], 14), .0105, 8, (6, 6), np.array([.9, .84, .78])), (X + .02, .06, 0), rot(0, 0, .5))
        A("terracotta", lathe([(1e-4, 0), (.028, 0), (.04, .02), (.047, .045), (.044, .045), (.036, .02), (1e-4, .008)], 26, (3, 3), np.array([1.05, 1, .95]), wob=.02), (X - .13, -.13, 0))
    if i == 4:   # ship's rope and the lot
        t = np.array([.78, .66, .48]); p = coil(.105, .0125, 4, 4, .006); A("linen", rope(p, .0125, 17, 3, 6, tint=t, per=.006), (X, .05, 0))
        p = coil(.078, .0125, 3, 3, .008, 2.0); A("linen", rope(p, .0125, 17, 3, 6, tint=t * .93, per=.006), (X, .05, 0))
        e = smooth_path([(.10, .05, .0125), (.13, -.03, .0125), (.08, -.13, .0125), (-.02, -.17, .0125)], 40); A("linen", rope(e, .0125, 17, 3, 6, tint=t, per=.006), (X, .05, 0))
        for k, (x, y, a) in enumerate(((-.12, -.17, .4), (-.165, -.13, -.5), (-.08, -.21, 1.3))): A("oak", plank(.062, .017, .011, bev=.003, sub=.05, scale=3, tint=np.array([2.3, 2.0, 1.6]) if k else np.array([1.0, .8, .6])), (X + x + .04, y - .0, .006), rot(0, 0, a))
    if i == 5:   # the king's ring and a sealed letter
        L = .30; u = np.linspace(0, 1, 40); v = np.linspace(-L / 2, L / 2, 8); U, V = np.meshgrid(u, v, indexing="ij"); x = (U - .5) * .24; curl = np.clip((abs(U - .5) - .36) / .14, 0, 1); zz = .0015 + curl ** 2 * .022 + .002 * noise3(np.stack([U * 4, V * 9, U * 0], -1)); pc = ATL["parch"]
        P = np.stack([x, V, zz], -1); uv = np.stack([pc[0] + (pc[2] - pc[0]) * U, pc[1] + (pc[3] - pc[1]) * (V / L + .5)], -1); pp = flipfix(surf(P, uv, 1.0), (0, 0, 1)); pb = flipfix(surf(P - [0, 0, .0008], uv, .7), (0, 0, -1)); A("letter", [pp], (X, -.02, 0), rot(0, 0, .18)); A("books", [pb], (X, -.02, 0), rot(0, 0, .18))
        for sg in (-1, 1): A("books", _center(scroll(L + .02, .016)), (X + sg * .118 * np.cos(.18), -.02 + sg * .118 * np.sin(.18), .017), rot(0, 0, .18))
        A("wax2", lathe([(1e-4, .0), (.02, 0), (.0225, .003), (.019, .006), (.015, .0045), (1e-4, .004)], 22, wob=.12), (X + .03, -.10, .003))
        th = np.linspace(0, 2 * np.pi, 41); ring = np.stack([np.cos(th) * .0115, th * 0, np.sin(th) * .0115 + .0125], 1); g = [sweep(ring, .0021 + .0016 * np.clip(np.sin(th), 0, 1) ** 3, 10, cap=False), lathe([(1e-4, .0225), (.0075, .0225), (.0085, .0245), (.0082, .0275), (.0065, .028), (.0055, .0272), (1e-4, .0272)], 22)]
        A("gold", xf([p.xf(None, None, 1.55) for p in g], rot(np.radians(62), 0, 0)), (X - .05, -.075, .008), rot(0, 0, .6))
    if i == 6:   # crook and lamb's bell
        s = smooth_path([(0, 0, 0), (.015, .012, .5), (-.004, .02, 1.05), (.006, .034, 1.42), (.02, .04, 1.60), (.075, .043, 1.70), (.14, .043, 1.67), (.15, .043, 1.585), (.115, .043, 1.545)], 60)
        r = .0145 + .0016 * noise3(np.stack([np.arange(60) * .5, np.zeros(60), np.zeros(60)], 1)); r[-6:] *= .85; put("oakrough", W(xf([sweep(s, r, 11, (3, 1.1), 1.25)], rot(-.10, .0, 0), (1.035, -.19, 0))), chunk=ch)
        bell = [lathe([(.036, 0), (.0375, .004), (.033, .012), (.029, .035), (.025, .052), (.014, .062), (1e-4, .064)], 26, (4, 4)), lathe([(1e-4, .058), (.024, .05), (.028, .034), (.032, .010), (.036, 0)][::-1], 26, (4, 4))]
        th = np.linspace(0, 2 * np.pi, 21); bell.append(sweep(np.stack([np.cos(th) * .009, th * 0, np.sin(th) * .009 + .069], 1), .0024, 6, cap=False)); bell.append(blob(.007, .007, .008, 10, 7, 0).xf(None, (.004, .012, .004)))
        A("bronze", xf(bell, rot(np.radians(68), 0, 0)), (X, -.03, .037), rot(0, 0, .7))
        st = smooth_path([(0, .0, .042), (.05, .05, .012), (.11, .04, .005), (.12, -.05, .005), (.05, -.12, .005), (-.05, -.13, .005)], 40); A("leather", sweep(st, .006, 6, (8, 8), .85, flat=.35), (X, .02, 0))
        w = []; 
        for _ in range(9): a = rng.uniform(0, 6.28); w.append(blob(.02, .017, .013, 12, 8, .35, 3, (8, 8), np.array([1.25, 1.2, 1.08])).xf(None, (np.cos(a) * .025, np.sin(a) * .02, .012 + rng.uniform(0, .012))))
        A("linen", w, (X - .10, .12, 0))
    if i == 7:   # the folded mat
        zz = .0; 
        for k in range(4):
            w, l, th = .33 - rng.uniform(0, .012), .27 - rng.uniform(0, .012), .013
            p = plank(w, l, th, bev=.006, sub=.03, scale=3.2, wob=.003, tint=np.full(3, 1.0)); A("reed", p, (X + rng.normal(0, .004), .02 + rng.normal(0, .004), zz + th / 2 + .001), rot(0, 0, rng.normal(0, .015))); zz += th + .0015
        for sg in (-1, 1):
            y = .02 + sg * .07; x = .172; pth = smooth_path([(-x, y, .004), (-x - .004, y, zz / 2), (-x + .004, y, zz + .003), (0, y + .004, zz + .0055), (x - .004, y, zz + .003), (x + .004, y, zz / 2), (x, y, .004)], 70); A("linen", rope(pth, .0055, 34, 3, 5, tint=np.array([.7, .58, .4]), per=.005), (X, 0, 0))
        k = coil(.016, .0055, 2, 2, .003); k[:, 2] += zz + .004; A("linen", rope(k, .0055, 34, 3, 5, tint=np.array([.7, .58, .4]), per=.005), (X, .09, 0))
    if i == 8:   # five loaves
        nb, seg = 9, 112; a = np.linspace(0, 2 * np.pi, seg + 1); out = []
        for k in range(nb):  # woven wall: weavers pass in and out of stakes
            r = .108 + .034 * (k / nb) ** .8; w = .0048 * np.cos(a * 14 + np.pi * (k % 2)); out.append(sweep(np.stack([np.cos(a) * (r + w), np.sin(a) * (r + w), .008 + k * .0088 + 0 * a], 1), .0055, 6, (30, 10), np.array([1, .86, .62]) * rng.uniform(.62, .85), cap=False))
        for k in range(28): b = k / 28 * 2 * np.pi + .11; out.append(sweep(np.array([[np.cos(b) * .107, np.sin(b) * .107, .003], [np.cos(b) * .126, np.sin(b) * .126, .045], [np.cos(b) * .143, np.sin(b) * .143, .092]]), .0032, 5, (30, 10), np.array([.8, .66, .45])))
        for d in (0, np.pi): out.append(sweep(np.stack([np.cos(a) * (.144 + .005 * np.cos(a * 26 + d)), np.sin(a) * (.144 + .005 * np.cos(a * 26 + d)), .092 + .005 * np.sin(a * 26 + d)], 1), .0056, 6, (30, 10), np.array([.9, .74, .5]), cap=False))
        A("reed", out, (X - .02, .01, 0)); A("reed", lathe([(1e-4, .006), (.105, .006)], 28, (3, 3), .7), (X - .02, .01, 0))
        for x, y, zz, rx, ry in ((-.045, .03, .058, .14, .1), (.05, .035, .062, -.1, .2), (.0, -.055, .066, .2, -.1), (-.028, .0, .092, -.12, -.16), (.042, -.018, .098, .1, .14)):
            b = blob(.062, .058, .022, 26, 12, .06, 1.4, (4.2, 4.2), np.array([1.0, .97, .92]) * rng.uniform(.9, 1.1)); b.UV = b.P[:, :2] / .15 + .5 + rng.uniform(-.06, .06, 2); A("bread", b, (X - .02 + x, .01 + y, zz), rot(rx, ry, rng.uniform(0, 6)))
    if i == 9:   # spices
        ala = np.array([1.0, .95, .86]); A("alabaster", lathe(jar(.17, .062, .030, .038, .036, th=.006), 34, (3, 3), ala, wob=.01), (X + .01, .05, 0))
        A("alabaster", xf([lathe([(1e-4, 0), (.03, 0), (.037, .004), (.036, .010), (.022, .016), (.008, .02), (.008, .027), (.012, .034), (.008, .040), (1e-4, .042)], 26, (3, 3), ala)], rot(np.radians(24), 0, 0)), (X - .085, -.03, .016), rot(0, 0, .7))
        u, v = np.meshgrid(np.linspace(-1, 1, 34), np.linspace(-1, 1, 34), indexing="ij"); P = np.stack([u * .13, v * .11, .003 + .010 * np.clip(fbm(np.stack([u * 1.7, v * 1.7, u * 0], -1), 3) + .15, 0, 1) + .003 * (u ** 2 + v ** 2)], -1); A("linen", flipfix(surf(P, np.stack([u * .13, v * .11], -1) * 5, np.array([.95, .93, .9])), (0, 0, 1)), (X, -.04, 0), rot(0, 0, .35))
        w = [blob(*(rng.uniform(.004, .0085, 3)), 9, 6, .3, 2, (9, 9), np.array([.62, .30, .12]) * rng.uniform(.6, 1.5)).xf(None, (rng.normal(-.02, .024), rng.normal(-.085, .017), .013)) for _ in range(34)]; A("resin", w, (X, 0, 0))

def _center(ps):
    m = np.concatenate([p.P for p in ps]); return xf(ps, None, -np.array([0, (m[:, 1].min() + m[:, 1].max()) / 2, 0]))

# ---------------------------------------------------------------- the middle of the room
def table():
    cy, L, W, H = 7.0, 3.6, 1.18, .80; ch = "table"
    for k, x in enumerate(np.linspace(-W / 2, W / 2, 6)[:-1]): board((x + W / 10, cy + rng.normal(0, .006), H - .035), L + rng.normal(0, .012), W / 5 - .003, .07, d=(0, 1, 0), mode="lm", lm=1.6, chunk=ch, bev=.009, sub=.25, wob=.003, jitter=.06)
    for sy in (-1, 1):
        y = cy + sy * (L / 2 - .5)
        for sx in (-1, 1):
            prof = [(1e-4, 0), (.075, 0), (.08, .02), (.075, .05), (.05, .07), (.055, .10), (.085, .2), (.095, .3), (.08, .4), (.052, .5), (.048, .54), (.07, .57), (.07, .60), (.055, .62), (.06, .73)]
            put("oak", lathe(prof, 22, (1.5, 1), .85).xf(None, (sx * .4, y, 0)), chunk=ch)
        board((0, y, .69), W - .12, .12, .08, chunk=ch); board((0, y, .11), W - .28, .11, .075, chunk=ch, bev=.01)
    board((0, cy, .13), L - 1.0, .10, .07, d=(0, 1, 0), chunk=ch, bev=.01)
    for sx in (-1, 1): board((sx * (W / 2 - .07), cy, .69), L - .3, .03, .1, d=(0, 1, 0), chunk=ch)
    collide(-W / 2 - .02, cy - L / 2 - .02, W / 2 + .02, cy + L / 2 + .02)
    z = H + .001
    # candelabrum: three arms
    c = np.array([.0, cy + .14, z]); put("bronze", lathe([(1e-4, 0), (.085, 0), (.09, .008), (.07, .02), (.03, .035), (.014, .05), (.012, .10), (.02, .115), (.02, .13), (.011, .145), (.010, .30), (.018, .315), (.012, .33), (.012, .36), (.026, .372), (.028, .38), (1e-4, .38)], 24, (4, 4)).xf(None, c), chunk=ch); candle(c + [0, 0, .378], .15, .0125, ch)
    for a in (.7, .7 + np.pi):
        d = np.array([np.cos(a), np.sin(a), 0]); p = smooth_path([c + [0, 0, .2], c + d * .06 + [0, 0, .165], c + d * .13 + [0, 0, .20], c + d * .15 + [0, 0, .29]], 20); put("bronze", sweep(p, .0065, 8), chunk=ch)
        e = c + d * .15 + [0, 0, .29]; put("bronze", lathe([(1e-4, -.004), (.012, 0), (.03, .010), (.031, .013), (.012, .008), (1e-4, .008)], 18).xf(None, e), chunk=ch); candle(e + [0, 0, .007], rng.uniform(.10, .16), .0125, ch)
    # tall candles down the middle, between the backs of the four Christmas books
    for x, y, h, r in ((.0, -.62, .27, .021), (.0, .90, .25, .021), (-.06, -1.34, .15, .026), (.03, -1.25, .08, .030), (.09, -1.38, .05, .027), (.04, 1.52, .11, .028)):
        dish((x, cy + y, z), ch, .85); candle((x, cy + y, z + .005), h, r, ch)
    # the four Christmas books: hills, road, shepherd, star, clockwise from the door
    for k, (sx, y) in enumerate(((-1, -.62), (-1, .90), (1, .90), (1, -.62))): bookrest(10 + k, sx, cy + y, H, ch)
    zz = z
    for k in range(3):
        th = rng.uniform(.03, .065); hh = rng.uniform(.24, .33) * (1 - .07 * k); b = bookmesh(th, hh, hh * .74, CELLS[rng.integers(len(CELLS))]["uv"], booktint()); xf(b, rot(0, np.pi / 2, 0)); m = np.concatenate([q.P for q in b]); xf(b, rot(0, 0, -.5 + rng.normal(0, .16)), None)
        m = np.concatenate([q.P for q in b]); xf(b, None, (-.34 - m[:, 0].mean(), cy + 1.56 - m[:, 1].mean(), zz + th / 2)); put("books", b, chunk=ch); zz += th + .001
    for x, y, a, l in ((.38, -1.38, .5, .3), (.42, -1.28, .8, .26), (-.40, .13, 1.45, .28)): put("books", xf(_center(scroll(l, .02)), rot(0, 0, a), (x, cy + y, z + .021)), chunk=ch)
    for x, y, a in ((-2.78, 6.5, .2), (2.80, 9.78, .7)): stool(x, y, a)

def bookrest(i, sx, y, H, ch):
    """a low slope on the table; the reader stands at the table's side, sx"""
    yaw = np.pi / 2 if sx > 0 else -np.pi / 2; R = rot(0, 0, yaw); c = np.array([sx * .345, y, 0.]); w = lambda p: (R @ np.asarray(p, float)) + c; tilt = np.radians(15); rw, rd = .95, .48
    f0 = np.array([0, -.235, H + .035]); u = np.array([0, np.cos(tilt), np.sin(tilt)]); nn = np.array([0, -np.sin(tilt), np.cos(tilt)])
    def bd(cc, L, wd, h, d=(1, 0, 0), up=(0, 0, 1), mode="vx", lm=None, **k):
        p = plank(L, wd, h, lm=lm, **{**dict(bev=.006, sub=.1, wob=.002), **k}); xf(p, frame(d, up), cc); xf(p, R, c); put("oak", p, mode, ch)
    for k in range(3): bd(f0 + u * (rd * (k + .5) / 3), rw + rng.normal(0, .003), rd / 3 - .002, .02, up=nn, mode="lm", lm=1.7, sub=.2, jitter=.05)
    bd(f0 + u * .008 + nn * .02, rw, .016, .030, up=nn, bev=.005)
    for s in (-1, 1):
        a = [(s * .44, -.23, H), (s * .44, .22, H), (s * .44, .22, H + .142), (s * .44, -.23, H + .024)]
        for s2 in (-1, 1): q = quad([(p[0] + s2 * .012, p[1], p[2]) for p in a], [(p[1], p[2]) for p in a], (s2, 0, 0), .9, sub=(4, 2)); q.xf(R, c); put("oak", q, chunk=ch)
    q = quad([(-.44, .222, H), (.44, .222, H), (.44, .222, H + .145), (-.44, .222, H + .145)], [(0, 0), (.0, .9), (.14, .9), (.14, 0)], (0, 1, 0), .8, sub=(6, 2)); q.xf(R, c); put("oak", q, chunk=ch)
    bc = f0 + u * .252 + nn * .0105
    desks.append(dict(i=i, p=w(bc).tolist(), yaw=yaw, tilt=float(tilt), stand=[sx * 1.16, y, 0.], c=c.tolist(), lamp=-1, light=[0., y + (.0 if y > 7 else .0), H + .62]))
    b = plank(.40, .46, .075, bev=.006, sub=.2); xf(b, frame((1, 0, 0), nn), bc + nn * .04); xf(b, R, c); bag.add("bakeonly", "leather", "vx", *b)

def folio(c, yaw, ch):
    c = np.asarray(c, float); R = rot(0, 0, yaw); pc = ATL["parch"]; w, h = .25, .34; out = []
    for sx in (-1, 1):
        u = np.linspace(0, 1, 16); v = np.linspace(-.5, .5, 5); U, V = np.meshgrid(u, v, indexing="ij"); zz = .035 * (1 - (1 - np.clip(U / .22, 0, 1)) ** 2) * (1 - .35 * U) ; P = np.stack([sx * U * w, V * h, zz + .004], -1)
        uv = np.stack([U if sx > 0 else 1 - U, V + .5], -1); out.append(flipfix(surf(P, uv, 1.0), (0, 0, 1)))
        z1 = P[-1, 0, 2]; pg = ATL["pages"]; e = quad([(sx * w, -h / 2, .003), (sx * w, h / 2, .003), (sx * w, h / 2, z1), (sx * w, -h / 2, z1)], [(pg[0], pg[1]), (pg[0], pg[3]), (pg[0] + .05, pg[3]), (pg[0] + .05, pg[1])], (sx, 0, 0), .8, sub=(3, 1)); put("books", e.xf(R, c), chunk=ch)
        for sy in (-1, 1):
            m = len(u); A = np.stack([sx * u * w, np.full(m, sy * h / 2), P[:, 0, 2]], 1); B = A.copy(); B[:, 2] = .003; Q = np.stack([A, B], 1); uvs = np.stack([np.stack([pg[0] + (pg[2] - pg[0]) * (.1 + .05 * k + 0 * u), pg[1] + (pg[3] - pg[1]) * u], -1) for k in (1, 0)], 1); put("books", flipfix(surf(Q, uvs, .8), (0, sy, 0)).xf(R, c), chunk=ch)
        put("leather", xf(plank(w + .012, h + .02, .004, bev=.0015, sub=.1, scale=2), None, (sx * (w / 2 + .004), 0, .002)) and xf(plank(w + .012, h + .02, .004, bev=.0015, sub=.1, scale=2, tint=OAK * .6), R, c + R @ np.array([sx * (w / 2 + .004), 0, .002])), chunk=ch)
    put("writing", [p.xf(R, c) for p in out], chunk=ch)

def stool(x, y, a):
    R = rot(0, 0, a); c = np.array([x, y, 0.]); ch = "table"
    prof = [(1e-4, .415), (.15, .415), (.168, .42), (.172, .435), (.166, .452), (.13, .456), (1e-4, .452)]; put("oak", lathe(prof, 30, (1, 1)).xf(R, c), chunk=ch)
    s = bag.g[(ch, "oak", "vx")][-1]; s.UV = wrap01(((s.P - c) @ R)[:, :2] * 1.0 + rng.random(2))
    for k in range(3):
        b = k * 2.0944; p = np.array([[np.cos(b) * .10, np.sin(b) * .10, .43], [np.cos(b) * .17, np.sin(b) * .17, 0]]); put("oak", sweep(smooth_path(p, 6) @ R.T + c, np.array([.017, .02, .022, .02, .018, .016]), 9, (3, 1)), chunk=ch)
        q = (b + 2.0944); f = .36; A = lambda t: np.array([np.cos(t) * .14, np.sin(t) * .14, .16]); put("oak", sweep(np.stack([A(b), A(q)]) @ R.T + c, .009, 7, (3, 1)), chunk=ch)
    collide(x - .15, y - .15, x + .15, y + .15)

def sconces():
    """a candle on an iron pricket on each pier face"""
    for sx in (-1, 1):
        for i, py in enumerate(PIERS):
            if i == 0 or (i + (sx > 0)) % 2 == 0: continue
            x = sx * PX; ch = chunk_of(sx, py); z = 1.92
            put("iron", xf(plank(.24, .07, .010, bev=.003, sub=.1), frame((0, 0, 1), (-sx, 0, 0)), (x - sx * .010, py, z - .03)), chunk=ch)
            p = smooth_path([(x - sx * .012, py, z - .1), (x - sx * .08, py, z - .11), (x - sx * .15, py, z - .06), (x - sx * .15, py, z)], 18); put("iron", sweep(p, .007, 7), chunk=ch)
            c = np.array([x - sx * .15, py, z]); put("iron", lathe([(1e-4, 0), (.03, .001), (.048, .010), (.05, .013), (.046, .012), (.028, .005), (1e-4, .005)], 20).xf(None, c), chunk=ch)
            candle(c + [0, 0, .005], rng.uniform(.09, .2), .02, ch)

def floorthings():
    # a ladder against the shelves by the first alcove, a chest and a tall jar of scrolls in the window bay
    ch = "win"
    for sx, x in ((-1, -.62), (1, .55)):
        pass
    j = lathe(jar(.52, .17, .115, .135, .10, th=.012), 40, (2, 2), np.array([.85, .8, .75]), wob=.02); put("terracotta", j.xf(None, (1.32, 14.25, 0)), chunk=ch); collide(1.12, 14.05, 1.52, 14.6)
    for k in range(9):
        s = scroll(rng.uniform(.45, .62), rng.uniform(.016, .024)); a = rng.uniform(0, 6.28); r = rng.uniform(.01, .075); xf(s, rot(-np.pi / 2 + rng.normal(0, .1), rng.normal(0, .10), 0) @ np.eye(3)); m = np.concatenate([q.P for q in s]); xf(s, None, (1.32 + np.cos(a) * r, 14.25 + np.sin(a) * r, rng.uniform(.66, .80) - m[:, 2].max() + 0)); put("books", s, chunk=ch)
    # chest under the window
    bx, by, bw, bd, bh = -.15, 14.27, 1.0, .46, .44
    for k in range(3):
        board((bx, by - bd / 2, .06 + (k + .5) * .125), bw, .123, .03, up=(0, -1, 0), chunk=ch); 
        for sx in (-1, 1): board((bx + sx * bw / 2, by, .06 + (k + .5) * .125), bd, .123, .03, d=(0, 1, 0), up=(sx, 0, 0), chunk=ch)
    for k in range(3): board((bx, by - bd / 2 + (k + .5) * bd / 3, bh + .01), bw + .06, bd / 3 - .002, .032, chunk=ch)
    for x in (-.32, .32):
        put("iron", xf(plank(.42, .04, .006, bev=.002, sub=.1), frame((0, 0, 1), (0, -1, 0)), (bx + x, by - bd / 2 - .018, .24)), chunk=ch); put("iron", xf(plank(.5, .04, .006, bev=.002, sub=.1), frame((0, 1, 0), (0, 0, 1)), (bx + x, by, bh + .029)), chunk=ch)
    collide(bx - bw / 2 - .02, by - bd / 2 - .04, bx + bw / 2 + .02, LY)

def ladder():
    ch = "door"; a = np.array([2.72, .85, 0]); b = np.array([2.72, .42, 3.12]); d = b - a; L = np.linalg.norm(d)
    for sx in (-1, 1): board((a + b) / 2 + [sx * .2, 0, 0], L, .07, .032, d=d, up=(1, 0, 0), chunk=ch, bev=.007)
    for k in range(1, 10): p = a + d * (k / 10); put("oak", sweep(np.array([p - [.2, 0, 0], p + [.2, 0, 0]]), .015, 9, (3, 1), cap=False), chunk=ch)
    collide(2.48, .3, 2.98, .92)

def build(quick=False):
    shell(); window(); door(); floor(); ceiling()
    sd = .34
    order = []
    for k in range(4): order.append((-1, (PIERS[k] + PIERS[k + 1]) / 2))
    for k in range(4)[::-1]: order.append((1, (PIERS[k] + PIERS[k + 1]) / 2))
    seq = order[:4] + ["wl", "wr"] + order[4:]
    for i, o in enumerate(seq):
        if o == "wl" or o == "wr":
            x = -2.72 if o == "wl" else 2.72; shelf_unit((x, LY - .01), np.pi, 2.5, chunk="win" + o[1]); desk(i, (x, LY - sd - .50), 0.0)
        else:
            sx, y = o; shelf_unit((sx * (HX - .01), y), -np.pi / 2 if sx < 0 else np.pi / 2, 2.46); desk(i, (sx * (HX - sd - .50), y), np.pi / 2 if sx < 0 else -np.pi / 2)
    for sx in (-1, 1): shelf_unit((sx * 2.13, .01), 0.0, 1.98, chunk="door" + ("w" if sx < 0 else "e")); collide(sx * 1.12, 0, sx * PX, .42)
    table(); sconces(); floorthings(); ladder()
    meta = dict(bounds=[-HX, 0, HX, LY], desks=desks, flames=flames, colliders=colliders, window=dict(WIN, y=LY + WIN["d"] - .12), moon=MOON, start=[0, 1.35], table=[0, 7.0])
    return bag, meta
