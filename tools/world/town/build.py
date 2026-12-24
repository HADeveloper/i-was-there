"""Builds Bethlehem, Elisabeth's house and the far rooms -> public/world/town/town.bin + town.json.   .venv/bin/python tools/world/town/build.py [--fast]"""
import json, math, sys, time
import numpy as np
import kit
from kit import *
T0 = time.time(); FAST = "--fast" in sys.argv; ROOT = HERE.parents[2]
PL = json.loads((ROOT / "content/world/town-plots.json").read_text()); PLOT = {p["id"]: p for p in PL["plots"]}; LANE = {l["id"]: l for l in PL["lanes"]}
pi = math.pi

# ------------------------------------------------------------------ parts
def jar(x, y, z, h=.5, r=.17, tint=1., tilt=(0, 0), n=18):
    k = h / .5; q = r / .17
    lathe("terracotta", (x, y, z), [(0, 0), (.07 * q, 0), (.09 * q, .015 * k), (.150 * q, .15 * k), (.17 * q, .25 * k), (.155 * q, .34 * k), (.10 * q, .405 * k), (.062 * q, .43 * k), (.058 * q, .46 * k), (.078 * q, .5 * k), (.068 * q, .503 * k), (.045 * q, .46 * k), (.05 * q, .40 * k), (.10 * q, .33 * k), (.0, .30 * k)], n=n, amp=.04, tint=tint, tilt=tilt)
    for s in (0, pi):     # two small loop handles
        a = np.linspace(-.3, pi * .8, 7); tube("terracotta", [(x + math.cos(s) * (r * .62 + .055 * q * math.sin(t)), y + h * .80 + .06 * k * math.cos(t), z + math.sin(s) * .1) for t in a], .011 * q, 6, tint=tint, caps_=False)
def bowl(x, y, z, r=.13, h=.07, mat="planks", tint=1.): lathe(mat, (x, y, z), [(0, 0), (r * .5, 0), (r * .85, h * .5), (r, h), (r * .93, h), (r * .76, h * .5), (r * .4, h * .2), (0, h * .18)], n=20, amp=.03, tint=tint)
def oil_lamp(id, x, y, z, yaw=0, watts=10, range=7, fill=None):
    """clay saucer lamp with a pinched spout; the flame is drawn by the game"""
    lathe("terracotta", (x, y, z), [(0, 0), (.03, 0), (.05, .012), (.056, .024), (.046, .033), (.02, .034), (.014, .028), (0, .026)], n=18, amp=.03, tint=.9)
    c, s = math.cos(yaw), math.sin(yaw); tube("terracotta", [(x + c * .04, y + .016, z - s * .04), (x + c * .068, y + .022, z - s * .068), (x + c * .085, y + .028, z - s * .085)], [.018, .014, .010], 8, tint=.62); lamp(id, x + c * .085, y + .062, z - s * .085, watts, range, fill)
def beam(a, b, r, n=9, tint=.62): a, b = np.array(a, float), np.array(b, float); m = max(4, int(np.linalg.norm(b - a) / .5)); S = np.linspace(0, 1, m)[:, None]; P = a + (b - a) * S; P[1:-1] += .02 * noise3(toworld(P[1:-1]) * 2.1)[:, None] * [1, .8, 1]; tube("planks", P, r * (1 + .12 * noise3(P * 3 + 9)), n, amp=.10, tint=tint)
def cloth(a, b, drop, col=(1, 1, 1), sag=.12, seed=0, mat="weave"):
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); U, V = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 9)); d = (b - a) / L; nn = np.array([-d[2], 0, d[0]]); fold = np.sin(U * (9 + seed % 4) + seed) * .05 * V ** .6 + .03 * np.sin(U * 23 + seed * 2) * V
    P = a + (b - a) * U[..., None] + np.stack([0 * U, -sag * 4 * U * (1 - U) - V * drop * (1 + .05 * np.sin(U * 7 + seed)), 0 * U], -1) + nn * fold[..., None]; grid(mat, P, np.stack([U * L / .6, V * drop / .6], -1), flip=True, tint=col)
def drystone(a, b, h, t=.42, base=-.9, mat="rubble", cell=.16, y=0., sol=True):
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); yaw = math.atan2(-(b - a)[1], (b - a)[0])
    with Frame(None, *((a + b) / 2)[[0]], y, ((a + b) / 2)[1], yaw):
        if base < -.5 and L > .8: skirt((-L / 2, t / 2), (L / 2, t / 2), (0, 1)); skirt((L / 2, -t / 2), (-L / 2, -t / 2), (0, -1))
        tp = ring(mat, [(-L / 2, t / 2), (L / 2, t / 2), (L / 2, -t / 2), (-L / 2, -t / 2)], base, h, cell=cell, depth=.09, wob=.05, topwob=.10); caps(mat, tp, t * .5, wob=.06)
        for k in range(int(L / .42)): rbox("limestone", (-L / 2 + .25 + k * .42 + .05 * noise3(np.array([a[0] + k, 1.3, a[1]])), h + .03, .02), (.36, .15 + .04 * (k % 3), t * .9), yaw=.2 * ((k * 7 % 5) / 5 - .4), r=.3, amp=.03, tint=.9)
        if sol: solid(0, 0, L, t + .04, base, h + .1)
def door_leaf(w, h, t=.055, tint=.75, back=True):
    """hinge at x=0, leaf to +x, outside is +z"""
    n = max(2, int(round(w / .24))); g = w / n
    if back: grid("dark", np.array([[(-.03, 0, -.13), (w + .03, 0, -.13)], [(-.03, h + .03, -.13), (w + .03, h + .03, -.13)]]), np.array([[[0, 0], [1, 0]], [[0, 1], [1, 1]]], float))      # nothing to see between the boards
    for i in range(n): rbox("planks", ((i + .5) * g, h / 2 + .01 * ((i * 5) % 3), 0), (g - .012, h - .03 * ((i * 7) % 3) / 2, t), r=.12, amp=.004, grain=1, tint=tint * (.88 + .12 * ((i * 3) % 3) / 2))
    for y in (h * .2, h * .78): rbox("planks", (w / 2, y, -t * .8), (w * .92, .11, .045), r=.15, amp=.004, grain=0, tint=tint * .8)
    tube("planks", [(w * .86, h * .5, t * .5), (w * .86, h * .5, t * .5 + .05)], .02, 6, tint=.5); tube("planks", [(0, -.02, 0), (0, h + .02, 0)], .032, 8, tint=.55)
from kit import unit
def basket(x, y, z, r=.2, h=.2, tilt=(0, 0), tint=(.9, .8, .6)): lathe("weave", (x, y, z), [(0, 0), (r * .75, 0), (r * .95, h * .4), (r, h), (r * .93, h + .01), (r * .88, h * .4), (r * .7, .02), (0, .02)], n=22, amp=.03, tint=tint, tilt=tilt)
def moving_door(id, x, y, z, w, h, yaw=0, swing=1.45, start=0., tint=.75):
    """a real door: its own little mesh round its hinge; swings inwards (towards local -z)"""
    ch = "d_" + id; p = W(x, y, z)
    with Frame(ch, x, y, z, yaw): door_leaf(w, h, tint=tint, back=False); c = W(w / 2, h / 2, 0); DOORS[id] = dict(pos=c, hinge=p, yaw=yawW(), swing=swing, start=start, solid=dict(x=c[0], z=c[2], w=w, d=.12, yaw=yawW(), y0=p[1] - .2, y1=p[1] + h))
def frame_stones(x, z, w, h, y=0, tint=1., wood=True, t=.34, seed=0, chip=.05):
    """dressed jambs, a threshold and a lintel round an opening in a wall whose face is at local z, facing +z"""
    yy = y; k = 0
    for s in (-1, 1): rbox('plaster', (x + s * (w / 2 + .08), y + h / 2, z - t / 2 + .035), (.15, h, t - .04), n=2, amp=0, tint=.62, drop={(1, -1), (1, 1)})      # mortar between the stones
    while yy < y + h - .02:
        hh = min(.26 + .07 * ((k * 5 + seed) % 3), y + h - yy); hh = hh if y + h - yy - hh > .12 else y + h - yy
        for s in (-1, 1): ww = .20 + .13 * ((k + (s > 0) + seed) % 2); rbox("limestone", (x + s * (w / 2 + ww / 2 - .02), yy + hh / 2, z - t / 2 + .045), (ww, hh + .010, t), r=.07, amp=.012, tint=tint * (.9 + .05 * ((k * 3 + seed) % 4)), drop={(1, -1), (1, 1)})
        yy += hh; k += 1
    if wood: rbox("planks", (x, y + h + .09, z - t / 2 + .05), (w + .62, .17, t + .02), r=.16, amp=.016, grain=0, tint=.62, chip=chip)
    else: rbox("limestone", (x, y + h + .13, z - t / 2 + .06), (w + .66, .27, t + .02), r=.10, amp=.02, tint=tint)
def window(side_pts, i, u, v, w=.34, h=.42, lit=False, depth=.30):
    """bars, a wooden lintel and a dark or glowing back; side_pts is the block ring, i the side"""
    a, b = np.array(side_pts[i], float), np.array(side_pts[(i + 1) % 4], float); d = (b - a) / np.linalg.norm(b - a); yaw = math.atan2(-d[1], d[0]); c = a + d * u
    with Frame(None, c[0], 0, c[1], yaw):
        rbox("planks", (0, v + h + .055, -.12), (w + .3, .10, .30), r=.18, amp=.008, grain=0, tint=.6); rbox("limestone", (0, v - .04, -.10), (w + .16, .07, .30), r=.2, amp=.01, tint=.95)
        q = np.random.default_rng(int(abs(c[0] * 41 + c[1] * 97 + v * 13)) + 7)
        if lit: k = q.choice([-1, 1]); g = q.uniform(.50, .72); rbox("planks", (k * (w / 2 - g * w / 2), v + h / 2, -.17), (g * w, h - .01, .028), yaw=k * q.uniform(.03, .16), r=.12, n=3, amp=.004, grain=1, tint=q.uniform(.62, .85)); rbox("planks", (k * (w / 2 - g * w / 2), v + h * .72, -.150), (g * w * .9, .05, .02), r=.12, amp=.003, grain=0, tint=.6)
        else: [tube("planks", [(t * w + q.uniform(-.02, .02), v - .01, -.13), (t * w + q.uniform(-.01, .01), v + h * .5, -.128), (t * w + q.uniform(-.02, .02), v + h + .02, -.13)], q.uniform(.010, .016), 6, amp=.1, tint=q.uniform(.6, .85), caps_=False) for t in (-.18, .2)]
        q = np.array([[(-w / 2 - .03, v - .03, -depth), (w / 2 + .03, v - .03, -depth)], [(-w / 2 - .03, v + h + .03, -depth), (w / 2 + .03, v + h + .03, -depth)]]); grid("glow" if lit else "dark", q, np.array([[[0, 0], [1, 0]], [[0, 1], [1, 1]]], float))
        if lit: p = W(0, v + h / 2, -.02); n = dirworld(np.array([0, 0, 1.])); WINDOWS.append(dict(p=p, n=n.tolist(), a=w * h, ch=Frame.stack[-1][0])); WINDOWS.append(dict(p=W(0, v + h / 2, .02 - depth), n=n.tolist(), a=w * h * .5, ch=Frame.stack[-1][0]))
def block(x0, x1, z0, z1, h, par=.45, doors=(), wins=(), mat="rubble", base=-1.6, cell=None, roof=True, tint=1., sol=True, beams=(0,), skip=(), extra=(), depth=.075, gaps=()):
    """one house volume. doors: (side,u,w,h,y). wins: (side,u,v,w,h,lit)"""
    kit.WEAR['top'] = h + par; pts = [(x0, z1), (x1, z1), (x1, z0), (x0, z0)]; holes = [(s, u - w / 2, u + w / 2, y, y + hh) for s, u, w, hh, y in doors] + [(s, u - w / 2, u + w / 2, v, v + hh) for s, u, v, w, hh, _ in wins] + list(extra)
    tp = ring(mat, pts, base, h + par, holes, cell=cell or CELL, coarse={2: 2} if cell is None else None, depth=depth, thick=.34, tint=tint, skip=skip, low=[(*g, h + .03) for g in gaps]); caps(mat if mat != "plaster" else "plaster", tp, .30, h, tint=tint)
    if mat == "rubble" and base == -1.6 and x1 - x0 > 1.6:      # bigger squared stones bond the front corners
        for sx, xx in ((-1, x0), (1, x1)):
            y, k = -.12, int(abs(x0 * 7 + z1 * 3)) % 2; q = np.random.default_rng(int(abs(x0 * 31 + z1 * 17 + xx * 5)) + 3)
            while y < h + par - .30:
                hh = q.uniform(.22, .33); L, D = (q.uniform(.40, .56), q.uniform(.24, .30)) if k % 2 else (q.uniform(.24, .30), q.uniform(.40, .56)); o = .030 - .012 * y; rbox('plaster', (xx + sx * (o - .022 - .09), y + hh / 2, z1 + o - .022 - .09), (.18, hh + .05, .18), n=2, amp=0, tint=.70, drop={(1, 1), (1, -1), (0, -sx), (2, -1)}); rbox("limestone", (xx + sx * (o - L / 2), y + hh / 2, z1 + o - D / 2), (L, hh + .004, D), r=.07, amp=.014, tint=np.asarray(tint) * q.uniform(.86, 1.0), drop={(0, -sx), (2, -1), (1, -1)}); y += hh; k += 1
    if mat == "rubble" and base == -1.6:
        for i in range(4): a, b = np.array(pts[i], float), np.array(pts[(i + 1) % 4], float); d = (b - a) / np.linalg.norm(b - a); skirt(a, b, (-d[1], d[0]), [(u - w / 2 - .12, u + w / 2 + .12) for q, u, w, hh, y in doors if q == i and y < .1])
        [spot(x0 + u, z1 + .55, 1.35, .95) for q, u, w, hh, y in doors if q == 0 and y < .1]
    if roof: slab("mudroof", x0 + .26, x1 - .26, z0 + .26, z1 - .26, h, .45, .05, .02)
    for s, u, v, w, hh, lit in wins: window(pts, s, u, v, w, hh, lit)
    for s in beams:                      # roof beams poke through the wall
        a, b = np.array(pts[s], float), np.array(pts[(s + 1) % 4], float); L = np.linalg.norm(b - a); d = (b - a) / L; yaw = math.atan2(-d[1], d[0])
        with Frame(None, a[0], 0, a[1], yaw):
            q = np.random.default_rng(int(abs(a[0] * 31 + a[1] * 17 + h * 7)) + 5); u = .45
            while u < L - .3: r = q.uniform(.045, .072); e = q.uniform(.02, .15) - .012 * h; y = h - .22 + q.uniform(-.02, .02); (q.random() < .88) and (tube("planks", [(u, y, -.25), (u + q.uniform(-.01, .01), y - .004, e)], r, 8, amp=.12, tint=np.array([1.12, .98, .82]) * q.uniform(.8, 1.1), captint=np.array([1.25, 1.05, .82]) * q.uniform(.7, .95)), tube("plaster", [(u, y, -.10), (u, y, -.012 * h + .012)], [r * 1.5, r * 1.25], 9, amp=.14, tint=.80)); u += q.uniform(.62, .84)
    if sol:
        solid((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + .08, z1 - z0 + .08, base, h - .02)
        roof_walk(x0, x1, z0, z1, h, par)
    return pts
def roof_walk(x0, x1, z0, z1, h, par, gaps=()):
    """floor and parapet solids; gaps: (side, u0, u1) where stairs arrive"""
    floor((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, h); S = [((x0, z1), (x1, z1)), ((x1, z1), (x1, z0)), ((x1, z0), (x0, z0)), ((x0, z0), (x0, z1))]
    ROOFS.append((Frame.stack[-1], S, h, par, gaps))
ROOFS = []; CELL = .17
def parapet_solids():
    for fr, S, h, par, gaps in ROOFS:
        Frame.stack.append(fr)
        for i, (a, b) in enumerate(S):
            a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; cut = [(g[1], g[2]) for g in gaps if g[0] == i]; e = 0; segs = []
            for g0, g1 in sorted(cut): segs.append((e, g0)); e = g1
            segs.append((e, L)); nn = np.array([-d[1], d[0]]); yaw = math.atan2(-d[1], d[0])
            for s0, s1 in segs:
                if s1 - s0 > .05: c = a + d * (s0 + s1) / 2 - nn * .13; solid(c[0], c[1], s1 - s0, .32, h - .1, h + max(par, .5) + .05, yaw)
        Frame.stack.pop()

# ------------------------------------------------------------------ lanes
def lane(l):
    pts = np.array(l["pts"], float); w = l["w"] + .9; seg = np.linalg.norm(np.diff(pts[:, [0, 2]], axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)]); L = s[-1]; rng = np.random.default_rng(len(l["id"]) * 7 + 1)
    at = lambda t: np.stack([np.interp(t, s, pts[:, k]) for k in range(3)], -1); sm = lambda t: at(np.clip(t, 0, L))[..., [0, 2]] * .4 + (at(np.clip(t - .9, 0, L)) + at(np.clip(t + .9, 0, L)))[..., [0, 2]] * .3
    st = [0.]; g0 = lambda t: (at(min(t + .5, L))[1] - at(max(t - .5, 0))[1])      # a sloping earth path, held here and there by a row of field stones
    while st[-1] < L - 1.6: st.append(min(L, st[-1] + rng.uniform(2.5, 3.9)))
    if L - st[-1] > 1e-6: st[-1] = L
    drop = [0.] + [float(np.clip(g0(t) * rng.uniform(.7, 1.05), -.13, .13)) if abs(g0(t)) > .06 and rng.random() < .85 else 0. for t in st[1:-1]] + [0.]      # + the path climbs here
    side = lambda X, Z, near: land(X, Z); rut = .58 if l["id"] in ("east", "star", "west", "outside") else 0
    for kk, (a, b) in enumerate(zip(st, st[1:])):
        with Frame(f"lane_{l['id']}_{kk // 3}"):
            ya, yb = at(a)[1] + .05 - max(0, -drop[kk]), at(b)[1] + .05 - max(0, drop[kk + 1]); S = lines(a, b, .22); U = np.array(sorted({*np.round(lines(-w / 2, w / 2, .22, [q * r + e for r in (-1, 1) for q in ([rut] if rut else []) for e in (-.10, 0, .10)]), 3)})); m = sm(S); d = unit(sm(S + .35) - sm(S - .35)); nn = np.stack([-d[:, 1], d[:, 0]], 1); UU, SS = np.meshgrid(U, S)
            X = m[:, 0][:, None] + nn[:, 0][:, None] * UU; Z = m[:, 1][:, None] + nn[:, 1][:, None] * UU; q3 = np.stack([X, X * 0, Z], -1); ends = np.clip(np.minimum(SS, L - SS) / 1.0, 0, 1); f = np.clip((SS - a) / (b - a), 0, 1); Y = ya + (yb - ya) * f - .03 * (1 - ends) + ends * (.030 * fbm(q3 * .8, 3) - .022 * np.exp(-((UU + .25 * np.sin(SS * .5)) / .75) ** 2))
            ru = sum(np.exp(-((UU - r * rut) / .085) ** 2) for r in (-1, 1)) * np.clip(.5 + 1.6 * fbm(q3 * .5 + 8, 2), 0, 1) * ends if rut else 0 * UU; Y = Y - .034 * ru; e = np.clip((np.abs(UU) / (w / 2) + .22 * fbm(q3 * 1.1 + 31, 2) - .48) / .50, 0, 1); e[:, [0, -1]] = 1; e = e * e * (3 - 2 * e); Y = Y * (1 - e) + (np.minimum(land(X, Z), Y + .25) - .04) * e
            P = np.stack([X, Y, Z], -1); up = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] > 0; earth(P, flip=not up, tint=1 - .22 * ru * ends)
            c = sm((a + b) / 2); dd = sm(b) - sm(a); FLOORS.append(dict(x=c[0], z=c[1], w=w, d=float(np.linalg.norm(dd)) + .06, yaw=math.atan2(-dd[0], -dd[1]), y=ya, slope=yb - ya))
            dr = drop[kk + 1]
            if dr:      # the row of stones at b: earth spills over and between them
                t = m[-1]; h = d[-1] * (-1 if dr > 0 else 1); n1 = nn[-1]; top = at(b)[1] + .05; O = np.array([.10, 0, -.07, -.17, -.30]); R_ = np.array([-.02, .0, -.035, -abs(dr) - .005, -abs(dr) - .045]); UU, OO = np.meshgrid(U, -O); jag = .05 * noise3(np.stack([U * 1.9, U * 0 + b, U * 0], -1)); XX = t[0] + n1[0] * UU + h[0] * (OO + jag); ZZ = t[1] + n1[1] * UU + h[1] * (OO + jag); e = np.clip((np.abs(UU) / (w / 2) - .72) / .28, 0, 1); YY = (top + R_[:, None] + 0 * UU) * (1 - e) + (land(XX, ZZ) - .05) * e
                P = np.stack([XX, YY, ZZ], -1); up = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] > 0; earth(P, flip=not up, stones=0., relief=0.); q = -w / 2 + rng.uniform(.25, .6); yaw = math.atan2(-n1[1], n1[0])
                while q < w / 2 - .35:
                    g = rng.uniform(.20, .56)
                    if rng.random() < .84: c = t + n1 * (q + g / 2) - h * rng.uniform(.00, .07); hh = rng.uniform(.20, .28); rbox("limestone", (c[0], top - hh / 2 + rng.uniform(-.015, .03) - .03 * math.exp(-((q + g / 2) / .7) ** 2), c[1]), (g, hh, rng.uniform(.22, .34)), yaw=yaw + rng.uniform(-.16, .16), r=.24, n=4, amp=.05, tint=rng.uniform(.74, .96), drop={(1, -1)})
                    q += g + rng.uniform(.0, .07)

# ------------------------------------------------------------------ ordinary houses
def roof_things(x0, x1, z0, z1, h, rng):
    """what people leave on a roof"""
    k = rng.integers(0, 5); cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    if k == 0:      # leaf booth on four poles
        w, d = min(2.4, x1 - x0 - 1.2), min(2.0, z1 - z0 - 1.2)
        for a in (-1, 1):
            for b in (-1, 1): beam((cx + a * w / 2, h - .05, cz + b * d / 2), (cx + a * w / 2, h + 1.9, cz + b * d / 2), .04, 6)
        for a in (-1, 1): beam((cx - w / 2 - .2, h + 1.9, cz + a * d / 2), (cx + w / 2 + .2, h + 1.92, cz + a * d / 2), .035, 6)
        strands("straw", 420, (cx - w / 2 - .2, cx + w / 2 + .2, cz - d / 2 - .2, cz + d / 2 + .2), h + 1.97, rng, (.5, 1.1), .02, .12, (.62, .6, .42))
    elif k == 1:    # drying rack with cloth
        beam((cx - 1.1, h - .05, cz), (cx - 1.1, h + 1.6, cz), .04, 6); beam((cx + 1.1, h - .05, cz), (cx + 1.1, h + 1.55, cz), .04, 6); beam((cx - 1.3, h + 1.55, cz), (cx + 1.3, h + 1.52, cz), .03, 6); cloth((cx - .9, h + 1.56, cz + .03), (cx + .3, h + 1.55, cz + .03), .95, (.95, .9, .82), .02, 3)
    elif k == 2:
        for i in range(rng.integers(2, 5)): jar(cx + rng.uniform(-1.2, 1.2), h, cz + rng.uniform(-.8, .8), rng.uniform(.4, .75), rng.uniform(.15, .24), rng.uniform(.7, 1.1), n=12)
    elif k == 3: lathe_roller(cx + .6, h + .13, cz, rng); strands("straw", 160, (cx - 1.4, cx - .1, cz - .7, cz + .7), h, rng, (.2, .5), .01, .15)
    else:           # figs on a mat
        rbox("weave", (cx, h + .02, cz), (1.7, .02, 1.1), yaw=.2, n=2, amp=0, tint=.9)
def lathe_roller(x, y, z, rng): tube("limestone", [(x - .4, y, z), (x + .4, y, z)], .13, 14, amp=.03, tint=.95)
def woodpile(x, z, y, w, rng, yaw=0):
    with Frame(None, x, 0, z, yaw): y = min(gy(a, b) for a in (-w / 2, 0, w / 2) for b in (-.25, .25)) - .03      # it stands on the ground that is there
    with Frame(None, x, y, z, yaw):
        for r in range(5):
            for k in range(int(w / .115) - r % 2): x0 = k * .115 - w / 2 + .05 + (r % 2) * .058; rr = rng.uniform(.034, .058); l = rng.uniform(.19, .31); yy = .045 + r * .092; c = np.array([1.25, 1.08, .9]) * rng.uniform(.62, 1.1); tube("planks", [(x0 + rng.uniform(-.02, .02), yy + rng.uniform(-.01, .01), -l), (x0 + rng.uniform(-.012, .012), yy, 0), (x0 + rng.uniform(-.02, .02), yy + rng.uniform(-.01, .01), l)], [rr, rr * rng.uniform(.9, 1.1), rr * rng.uniform(.8, 1.05)], 8, amp=.16, tint=c, captint=np.array([1.55, 1.32, 1.0]) * rng.uniform(.75, 1.0))
        solid(0, 0, w, .6, 0, .55)
def recess(x, z1, w=2.0, d=1.5, h=1.95, y=0.):
    """a small dark front room behind an opening door"""
    ring("plaster", [(x - w / 2, z1 - .36), (x + w / 2, z1 - .36), (x + w / 2, z1 - .36 - d), (x - w / 2, z1 - .36 - d)], y, y + h, inward=True, cell=.3, depth=.02, skip=(0,), topwob=0, tint=.8); slab("floor", x - w / 2, x + w / 2, z1 - .36 - d, z1, y, .3, .01); slab("planks", x - w / 2, x + w / 2, z1 - .36 - d, z1 - .3, y + h, .5, .02, down=True, tint=.5); floor(x, z1 - .18 - d / 2, w, d + .4, y)
def house(p, k):
    rng = np.random.default_rng(int(p["id"][1:]) * 13 + 5); w, d = p["w"], p["d"]; W2, D2 = w / 2, d / 2; mark = OPEN.get(p["id"]); style = STYLE.get(p["id"]) or rng.choice(["step", "low", "tall", "step"]); mat = "rubble"; kit.WEAR.update(plaster=float(rng.choice([-.55, -.2, .1, .38, .8]) if not mark else (.15 if mark == "door_left" else -.3)), y0=0., top=99.); tint = np.array([1, .985, .96]) * rng.uniform(.88, 1.10); lit = lambda q: rng.random() < q
    global CELL
    CELL = .19 if p.get("lane") in ("east", "star") else .26; dw, dh = rng.uniform(.82, .95), rng.uniform(1.5, 1.66)
    def front_door(x, z):
        DOOR.update(x=x, z=z, w=dw, h=dh)
        frame_stones(x, z, dw, dh, 0, tint=.97, wood=rng.random() < .6, seed=int(p["id"][1:]))
        if mark: moving_door(mark, x - dw / 2 + .02, .01, z - .24, dw - .04, dh - .03, tint=.8); recess(x, z, h=dh + .3); place(mark, x, .02, z - .1, 0)
        else:
            with Frame(None, x - dw / 2, 0, z - .2): door_leaf(dw, dh, tint=rng.uniform(.6, .95))
        rbox("limestone", (x, -.12, z + .12), (dw + .35, .28, .5), r=.12, amp=.02, tint=.9)
    def body(x0, x1, z0, z1, h, par, doors=(), wins=(), gaps=(), skip=(), beams=(0,)):
        nonlocal_door = [q for q in doors if q[4] == 0 and q[0] == 0]; md = mark and nonlocal_door
        block(x0, x1, z0, z1, h, par, doors, wins, mat, tint=tint, sol=False, skip=skip, beams=beams, gaps=gaps)
        if md:      # leave room for the doorway to be walked into
            dx = x0 + nonlocal_door[0][1]; b = z1 - 1.9; solid((x0 + x1) / 2, (z0 + b) / 2, x1 - x0 + .08, b - z0 + .08, -1.6, h - .02)
            for a, c in ((x0, dx - dw / 2), (dx + dw / 2, x1)): solid((a + c) / 2, (b + z1) / 2, c - a + (.04), z1 - b + .04, -1.6, h - .02)
        else: solid((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + .08, z1 - z0 + .08, -1.6, h - .02)
        roof_walk(x0, x1, z0, z1, h, par, gaps)
    side = rng.choice([-1, 1]) if style == "step" else 1
    if style == "tall":
        h = rng.uniform(4.5, 5.2); dx = rng.uniform(-W2 + 1.2, W2 - 1.2); wins = [(0, u, rng.uniform(3.1, 3.5), .36, .46, lit(.3)) for u in (w * .25, w * .72)] + [(1, d * .5, 3.2, .34, .44, lit(.2)), (3, d * .5, 3.2, .34, .44, lit(.2))]
        if abs(dx + W2 - w * .5) > 1: wins.append((0, w * .5, 1.75, .28, .3, False))
        body(-W2, W2, -D2, D2, h, rng.uniform(.4, .6), [(0, dx + W2, dw, dh, 0)], wins); front_door(dx, D2); roof_things(-W2, W2, -D2, D2, h, rng)
    elif style == "low":
        h = rng.uniform(2.75, 3.1); n = 11; run = n * .29; zf = D2 - .95; sx = -W2 + .55 if rng.random() < .5 else W2 - .55; s = 1 if sx > 0 else -1; dx = -s * w * .14
        body(-W2, W2, -D2, zf, h, rng.uniform(.35, .5), [(0, dx + W2, dw, dh, 0)], [(0, W2 - s * w * .38, 1.85, .3, .32, lit(.4)), (1, d * .4, 1.9, .3, .32, lit(.15)), (3, d * .5, 1.9, .3, .32, False)], [(0, W2 + s * (W2 - .2) - 1.1 if s > 0 else .1, W2 + s * (W2 - .2) if s > 0 else 1.3)]); front_door(dx, zf)
        stairs("rubble", s * (W2 - 1.05 - run), zf + .47, -s * pi / 2, n, h / n, .29, .9); rbox("rubble", (s * (W2 - .55), h / 2 - .8, zf + .47), (1.1, h + 1.6, .92), r=.04, amp=.01, tint=.98); solid(s * (W2 - .55), zf + .47, 1.1, .92, -1.6, h - .1); floor(s * (W2 - .55), zf + .3, 1.1, 1.5, h)
        roof_things(-W2 + (1.5 if s < 0 else 0), W2 - (1.5 if s > 0 else 0), -D2, zf, h, rng)
    else:       # a tall part and a low part whose roof is the terrace of the upper room
        s = side; sp = W2 * rng.uniform(-.05, .2) * -s; h1, h2 = rng.uniform(2.5, 2.8), rng.uniform(4.7, 5.3); a0, a1 = (-W2, sp) if s < 0 else (sp, W2); b0, b1 = (sp, W2) if s < 0 else (-W2, sp); n = 10; zf = D2 - .95; cx = (a0 + a1) / 2; uo = (d * .42)
        # tall part, with the upper door in the wall over the terrace
        inner = 1 if s < 0 else 3; du = (D2 - (-.3)) if inner == 1 else (-.3 + D2)
        body(a0, a1, -D2, D2, h2, rng.uniform(.4, .55), [(0, cx - a0, dw, dh, 0), (inner, du, .8, 1.65, h1)], [(0, (a1 - a0) * .5, h1 + .75, .36, .46, lit(.45)), (2, (a1 - a0) * .5, 3.4, .34, .4, lit(.2)), (3 if s < 0 else 1, d * .5, h1 + .7, .34, .44, lit(.25))]); front_door(cx, D2)
        with Frame(None, sp, 0, -.3, pi / 2 if s < 0 else -pi / 2):
            frame_stones(0, 0, .8, 1.65, h1, wood=True, seed=k)
            with Frame(None, -.4, h1, -.2): door_leaf(.8, 1.65, tint=.8)
        body(b0, b1, -D2, zf, h1, .42, (), [(0, (b1 - b0) * .5, 1.7, .3, .32, lit(.35))], [(0, 0, 1.25) if s > 0 else (0, b1 - b0 - 1.25, b1 - b0)], beams=())
        e = W2 * -s; ld = e + s * .55; stairs("rubble", e + s * (1.1 + n * .27), zf + .47, s * pi / 2, n, h1 / n, .27, .9) if (b1 - b0) > 1.1 + n * .27 - .4 else None
        rbox("rubble", (ld, h1 / 2 - .8, zf + .47), (1.1, h1 + 1.6, .92), r=.04, amp=.01); solid(ld, zf + .47, 1.1, .92, -1.6, h1 - .1); floor(ld, zf + .3, 1.1, 1.5, h1); roof_things(a0, a1, -D2, D2, h2, rng)
        if rng.random() < .7: jar(b0 + .7 if s < 0 else b1 - .7, h1, -D2 + .8, .6, .2, n=12)
    life(DOOR.get('x', 0), DOOR.get('z', D2), -W2, W2, D2, rng, p)
    if rng.random() < .5: x = rng.choice([-1, 1]) * (W2 - .35); jar(x, -.05, D2 + .28, rng.uniform(.45, .7), .19, rng.uniform(.8, 1.1), n=14)
DOOR = {}
def tuft(x, y, z, r=.10, n=16, rng=None, tint=(.55, .62, .34)):
    a = rng.uniform(0, 2 * pi, n); L = rng.uniform(.5, 1.2, n) * r * 1.3; e = rng.uniform(.5, 1.35, n); d = np.stack([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)], 1); s = np.stack([-np.sin(a), 0 * a, np.cos(a)], 1) * .005 * (1 + r * 8); b = np.array([x, y, z]) + rng.normal(0, r * .25, (n, 3)) * [1, 0, 1]; m = b + d * (L * .55)[:, None]; t = b + d * L[:, None] - np.array([0, 1, 0]) * (L * .3)[:, None]
    P = np.stack([b - s, b + s, m - s * 1.2, m + s * 1.2, t], 1).reshape(-1, 3); F = (np.array([[0, 1, 3], [0, 3, 2], [2, 3, 4]])[None] + np.arange(n)[:, None, None] * 5).reshape(-1, 3); add("straw", P, F, np.repeat(rng.random((n, 2)), 5, 0), unit(np.tile([0, 1., 0], (len(P), 1)) + np.repeat(d, 5, 0) * .5), np.repeat(rng.uniform(.6, 1.2, n), 5)[:, None] * np.array(tint))
def bench(x, z, w=1.2, yaw=0, stone=True):
    with Frame(None, x, 0, z, yaw):
        if stone: rbox("limestone", (0, .40, 0), (w, .13, .36), r=.2, n=5, amp=.015, tint=.98); [rbox("limestone", (s * w * .34, .15, 0), (.26, .42, .30), r=.18, amp=.02, tint=.85) for s in (-1, 1)]
        else: rbox("planks", (0, .42, 0), (w, .055, .28), r=.15, amp=.006, grain=0, tint=1.05); [beam((s * w * .4, -.05, t * .09), (s * w * .37, .4, t * .06), .024, 6) for s in (-1, 1) for t in (-1, 1)]
        solid(0, 0, w, .36, -.2, .48)
def broom(x, z, rng): 
    beam((x, .32, z + .16), (x + .10, 1.38, z - .02), .014, 6, tint=1.0); q = rng.uniform(-1, 1, (40, 2)); [tube("straw", [(x, .40, z + .15), (x - .02 + a * .05, .2, z + .20 + b * .03), (x - .03 + a * .10, .01, z + .24 + b * .05)], .0045, 4, tint=(.8, .72, .5), caps_=False) for a, b in q]
def curtain(x, z, w, h, rng):
    c = [(.95, .55, .42), (.62, .66, .74), (1.05, .95, .8), (.8, .62, .42)][rng.integers(4)]; beam((x - w / 2 - .12, h - .02, z + .06), (x + w / 2 + .12, h - .03, z + .06), .014, 6); cloth((x - w / 2, h - .03, z + .07), (x + w * .22, h - .03, z + .07), h - .22, c, .015, int(rng.integers(9)))
def awning(x, z, w, d, h, rng):
    for s in (-1, 1): beam((x + s * w / 2, -.1, z + d), (x + s * w / 2 + .03, h - .3, z + d), .035, 7); solidr(x + s * w / 2, z + d, .05, 0, h)
    beam((x - w / 2 - .1, h - .3, z + d), (x + w / 2 + .1, h - .28, z + d), .028, 6); U, V = np.meshgrid(np.linspace(0, 1, 15), np.linspace(0, 1, 11)); P = np.stack([x - w / 2 + U * w, h - .28 * V - .14 * np.sin(U * pi) * np.sin(V * pi) + .02 * np.sin(U * 19 + V * 4), z + .02 + V * (d + .06)], -1); P2 = P.copy(); grid("weave", P2, np.stack([U * w / .9, V * d / .9], -1), flip=True, tint=(1.05, .92, .78))
def life(dx, zf, x0, x1, D2, rng, p):
    """what stands about a front door, keeping the way clear"""
    w, h = DOOR["w"], DOOR["h"]; opened = p["id"] in OPEN; hero = p["lane"] in ("east", "wrap", "star"); free = [s for s in (-1, 1) if (x1 - dx if s > 0 else dx - x0) > w / 2 + .75 and zf == D2]
    if not opened and rng.random() < .4: curtain(dx, zf, w, h, rng)
    for s in free:
        room = (x1 - dx if s > 0 else dx - x0) - w / 2 - .4; e = dx + s * (w / 2 + .42); k = rng.integers(0, 6); Frame.stack.append(lift(e + s * .4, zf + .28).__enter__().stack.pop())
        if k == 0 and room > 1.3: bench(e + s * .62, zf + .22, 1.15, stone=rng.random() < .6); jar(e + s * 1.45, 0, zf + .22, .42, .14, .95, n=14)
        elif k == 1 and room > 1.0: woodpile(e + s * .5, zf + .32, 0, .8, rng)
        elif k == 2: jar(e + s * .05, 0, zf + .24, .58, .18, 1.05, n=16); jar(e + s * .42, 0, zf + .20, .40, .13, .85, n=14); broom(e + s * .85, zf + .08, rng) if room > 1 else None
        elif k == 3 and room > 1: [lathe("floor", (e + s * (.1 + .24 * (i % 4)) , .72 + .23 * (i // 4), zf + .035), [(0, 0), (.095, .0), (.10, .012), (.06, .026), (0, .03)], n=11, amp=.08, tint=(.62, .52, .40), tilt=(pi / 2, 0)) for i in range(11)]; basket(e + s * .3, 0, zf + .3, .22, .22)
        elif k == 4 and room > 1.0: rbox("limestone", (e + s * .3, .16, zf + .26), (.62, .38, .42), r=.14, n=5, amp=.02); bowl(e + s * .3, .35, zf + .26); basket(e + s * .82, 0, zf + .26, .19, .26)
        else: broom(e, zf + .06, rng); basket(e + s * .5, 0, zf + .27, .23, .2)
        solid(e + s * min(room, 1.6) / 2, zf + .2, min(room, 1.6), .42, -.2, .6); Frame.stack.pop()
    for i in range(30 if hero else 12): x = rng.uniform(x0, x1); (abs(x - dx) > w / 2 + .1) and tuft(x, -.06, zf + rng.uniform(.02, .14), rng.uniform(.05, .10) * (1 + 1.3 * (rng.random() < .25)), 12, rng, (.62, .60, .36) if rng.random() < .5 else (.48, .58, .32))
OPEN = dict(h03="door_left", h06="door_right"); STYLE = dict(h03="tall", h06="tall", h02="step", h05="low", h01="low", h04="step", h07="step", h08="tall", h09="low")
exec((HERE / "special.py").read_text())
if __name__ == "__main__":
    for i, l in enumerate(PL["lanes"]):
        kit.WEAR.update(plaster=-1., y0=-99.)
        if l["id"] not in ("square",): lane(l)
    for i, p in enumerate(PL["plots"]):
        if p["id"][0] == "h" and p["id"] != "hills":
            with Frame("h_" + p["id"], p["x"], p["y"], p["z"], p["yaw"]): house(p, i)
    special(); parapet_solids(); finish_ground(); print("built", round(time.time() - T0, 1), "s")
    import export; export.run(FAST)
