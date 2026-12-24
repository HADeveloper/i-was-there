"""Pictures made by hand in numpy: masonry laid stone by stone with photographed limestone on every face, straw drawn stalk by stalk, mud, wood, cloth.
Each returns (colour 0..1 sRGB, height 0..1, roughness). Everything wraps."""
import pathlib
import numpy as np, cv2
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent; LIB = HERE.parents[1] / "library/raw"; N = 1024
def wb(a, s): p = int(3 * s) + 2; return cv2.GaussianBlur(np.pad(a, [(p, p)] * 2 + [(0, 0)] * (a.ndim - 2), mode="wrap").astype(np.float32), (0, 0), s)[p:-p, p:-p]
def nz(R, s, n=N): a = wb(R.random((n, n)).astype(np.float32), s); return (a - a.mean()) / (a.std() + 1e-9)
def fb(R, s, o=4, g=.5): return sum(nz(R, max(.6, s / 2 ** k)) * g ** k for k in range(o)) / 1.4
def photo(name, n=N): a = np.asarray(Image.open(LIB / f"{name}.png").convert("RGB")).astype(np.float32) / 255; a = a[40:-40, 40:-40]; b = cv2.GaussianBlur(a, (0, 0), 90); return cv2.resize(a / b * b.mean((0, 1)), (n, n), interpolation=cv2.INTER_CUBIC).clip(0, 1)
def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def cells(px, py, seeds, scale, n=N, k=2.6, chunk=64):
    """nearest and second-nearest stone for every pixel; scale = (w,h) of each stone, so big stones claim more"""
    F1 = np.full((n, n), 9., np.float32); F2 = F1.copy(); I = np.zeros((n, n), np.int32)
    for i, ((sx, sy), (w, h)) in enumerate(zip(seeds, scale)):
        R = 2.3; x0, x1, y0, y1 = int((sx - w * R) * n), int((sx + w * R) * n), int((sy - h * R) * n), int((sy + h * R) * n); xi, yi = np.arange(x0, x1), np.arange(y0, y1); ix = np.ix_(yi % n, xi % n); X = (px[ix] - sx + .5) % 1 - .5; Y = (py[ix] - sy + .5) % 1 - .5
        d = (np.abs(X / w) ** k + np.abs(Y / h) ** k) ** (1 / k); f1, f2, ii = F1[ix], F2[ix], I[ix]; c = d < f1; F2[ix] = np.where(c, f1, np.minimum(f2, d)); F1[ix] = np.where(c, d, f1); ii[c] = i; I[ix] = ii
    return F1, F2, I
def courses(R, rows, wmin, wmax, jit=.18, tall=.12):
    """seeds laid like a mason does it: uneven courses, some stones two courses high"""
    hs = R.uniform(.7, 1.35, rows); hs /= hs.sum(); y = 0; S, Z = [], []
    for r in range(rows):
        h = hs[r]; x = R.random(); end = x + 1
        while x < end - 1e-6:
            w = min(R.uniform(wmin, wmax) * (h * rows) ** .3, end - x); w = end - x if end - x - w < wmin * .5 else w; t = R.random() < tall; S.append(((x + w / 2) % 1, (y + h / 2 + R.normal(0, jit * h * .5) + (h * .35 if t else 0)) % 1)); Z.append((w * .5 * R.uniform(.9, 1.1), h * .5 * (1.5 if t else R.uniform(.85, 1.1)))); x += w
        y += h
    return S, Z
LAND = HERE.parents[2] / "art/raw/land"
# hewn faces cut out of one photographed wall: x0,y0,x1,y1 in 600ths of the picture
BLOCKS = [(120,55,217,110),(220,55,372,110),(375,55,510,110),(82,112,297,192),(300,112,436,192),(436,112,592,192),(72,193,218,264),(222,193,390,264),(394,193,596,264),(2,266,135,353),(137,266,301,353),(305,266,472,353),(474,266,598,353),(78,356,202,411),(205,356,362,411),(366,356,503,411),(2,413,168,481),(170,413,291,481),(296,413,434,481),(437,413,598,481),(52,483,240,530),(246,483,313,530),(318,483,383,530),(387,483,473,530),(475,483,545,530),(88,533,200,596),(203,533,428,596),(77,2,242,53),(243,2,458,53)]
def pic(path, n, flatten=True):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32) / 255; c = 24; a = a[c:-c, c:-c]
    if flatten: b = cv2.GaussianBlur(a, (0, 0), 120); a = (a / b * b.mean((0, 1))).clip(0, 1)
    return a
def tile(a, n, o=200):
    import textures_util as t; return cv2.resize(t.seamless(a.astype(np.float32), o), (n, n), interpolation=cv2.INTER_AREA if a.shape[0] > n else cv2.INTER_CUBIC).clip(0, 1)
def masonry(seed, n=N, rows=10, wmin=.07, wmax=.21, base=(188, 172, 146), mortar=(138, 118, 92), joint=.15, warp=.012, kind="wall", depth_var=.32, warm=.065, grey=.45, chips=900, lich=.30, contrast=1.0, edge=.90):
    R = np.random.default_rng(seed); q = N; yy, xx = np.mgrid[:n, :n] / n; big = lambda a: cv2.resize(a.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC) if n != q else a; f_ = lambda s_, o=4, g=.5: big(fb(R, s_, o, g))
    k0 = 10 / rows if kind == "wall" else 1; px = (xx + k0 * (warp * f_(44, 2) + .0016 * f_(6, 2))) % 1; py = (yy + k0 * (warp * f_(44, 2) + .0016 * f_(6, 2))) % 1
    if kind == "wall": S, Z = courses(R, rows, wmin, wmax)
    else:
        S, Z = [], []
        for i in range(rows): c = R.random((24, 2)); d = [min([np.hypot((a - s[0] + .5) % 1 - .5, (b - s[1] + .5) % 1 - .5) for s in S] or [1]) for a, b in c]; S.append(tuple(c[int(np.argmax(d))])); w = R.uniform(wmin, wmax); Z.append((w, w * R.uniform(.7, 1.3)))
    F1, F2, I = cells(px, py, S, Z, n=n, k=3.0 if kind == "wall" else 2.4); m = len(S); sz = np.array([min(z) for z in Z]); e = (F2 - F1) / 2 * np.clip(sz / np.median(sz), .75, 1.4)[I]
    cnt = np.maximum(np.bincount(I.ravel(), None, m), 1); bad = np.bincount(I.ravel(), (e > joint * .4).ravel(), m) / cnt < .35; e = np.where(bad[I], np.maximum(e, (1 - F1) * .45), e)      # a stone squeezed out by its neighbours still gets a face
    s2 = R.random((chips, 2)); z2 = k0 * R.uniform(.010, .022, (chips, 1)) * R.uniform(.7, 1.5, (chips, 2)); G1, G2, J = cells((xx + .006 * k0 * f_(6, 2)) % 1, (yy + .006 * k0 * f_(6, 2)) % 1, s2, z2, n=n, k=2.4)
    wide = 1 + .5 * f_(90, 2); stone = sm(e, joint * .22 * wide, joint * .50 * wide); chink = (1 - sm(e, joint * .15, joint * .45)) * sm(G2 - G1, .10, .32) * (G1 < .95) * (R.random(chips) < (.7 if kind == "wall" else .35))[J]
    W_ = np.array(Z); C_ = np.array(S); X = ((px - C_[I, 0] + .5) % 1 - .5) / W_[I, 0]; Y = ((py - C_[I, 1] + .5) % 1 - .5) / W_[I, 1]
    P = pic(LAND / "drystone.png", 0, False); g = np.asarray(Image.open(LAND / "drystone.png").convert("RGB")).astype(np.float32) / 255; g = np.clip(g, 0, 1); K = g.shape[0] / 600; asp = W_[:, 0] / W_[:, 1]; ba = np.array([(b[2] - b[0]) / (b[3] - b[1]) for b in BLOCKS]); pick = np.array([R.choice(np.argsort(np.abs(np.log(ba / a)))[:9]) for a in asp]); B = np.array(BLOCKS, float)[pick] * K; fx = R.choice([-1, 1], m); fy = R.choice([-1, 1, 1], m) if kind == "wall" else R.choice([-1, 1], m)
    u = (B[I, 0] + B[I, 2]) / 2 + np.clip(X * fx[I] * edge, -.985, .985) * (B[I, 2] - B[I, 0]) / 2; v = (B[I, 1] + B[I, 3]) / 2 + np.clip(Y * fy[I] * edge, -.985, .985) * (B[I, 3] - B[I, 1]) / 2
    A = cv2.remap(g, u.astype(np.float32), v.astype(np.float32), cv2.INTER_CUBIC).clip(.03, 1); lm = A @ np.array([.3, .59, .11], np.float32); mean = np.bincount(I.ravel(), lm.ravel(), m) / np.maximum(np.bincount(I.ravel(), None, m), 1); det = (lm / mean[I]) ** contrast; sat = A / np.maximum(lm, .05)[..., None]
    off = R.uniform(-1, 1, m)[I] * depth_var; tilt = .16 * (R.normal(0, .6, m)[I] * X + R.normal(0, .6, m)[I] * Y); dome = sm(e, 0, .5) ** .6; L_ = np.log(np.maximum(det, .3)); face_h = dome * .66 + off * .30 + tilt + .55 * (wbn(L_, 3) - wbn(L_, 40)) + .10 * f_(30, 4)
    H = stone * (.42 + .5 * face_h); H = np.maximum(H, chink * (.32 + .12 * sm(G2 - G1, .1, .8) + .03 * f_(8, 3))) + (1 - stone) * (1 - chink) * (.10 + .03 * f_(5, 3))
    tone = R.normal(0, .10, m)[I]; hue = R.random(m); t = np.stack([np.where(hue < grey, 1.0, 1 + warm * .55), np.ones(m), np.where(hue < grey, 1 - warm * .15, 1 - warm)], 1)[I]
    C = np.array(base) / 255 * det[..., None] * (.55 + .45 * sat) * (1 + tone + .05 * f_(70, 3))[..., None] * t
    l = sm(f_(22, 5, .7), 1.1, 2.0) * (.4 + .6 * sm(f_(90, 2), -.3, .9)); C *= (1 - lich * l)[..., None]
    soil = tile(pic(LAND / "gravel.png", 0), q); soil = np.tile(soil, (max(1, n // q),) * 2 + (1,)); mo = soil / soil.mean((0, 1)) * np.array(mortar) / 255 * (1 + .08 * f_(40, 2))[..., None]; ch = np.array(base) / 255 * .92 * (1 + R.normal(0, .13, chips)[J])[..., None] * (.8 + .2 * det)[..., None]
    C = C * stone[..., None] + (1 - stone[..., None]) * (ch * chink[..., None] + mo * (1 - chink[..., None])); cav = np.clip(wbn(H, 12 * n / N) - H, 0, .4); C = C * (1 - .85 * cav)[..., None] * (1 - .22 * (1 - stone) * (1 - chink))[..., None]
    return C.clip(0, 1), H, (.93 if kind == "wall" else .90 - .25 * stone * sm(H, .5, .9)) + 0 * H
wbn = wb
def cracks(R, n, w=.012, warp=.02): 
    yy, xx = np.mgrid[:N, :N] / N; F1, F2, _ = cells((xx + warp * fb(R, 30)) % 1, (yy + warp * fb(R, 30)) % 1, R.random((n, 2)), np.full((n, 2), 1 / np.sqrt(n)), k=2); return 1 - sm(F2 - F1, 0, w)
def flecks(R, n, L, w, col, C, H, h=.03, curve=.15, var=.35):
    """stalks painted one over the other, each shading the ones below"""
    C = (C * 255).astype(np.float32); Hh = H.astype(np.float32); S = 4
    for i in range(n):
        x, y = R.random(2) * N; a = R.random() * np.pi * 2; l = R.uniform(*L); b = R.normal(0, curve); t = np.linspace(-.5, .5, 6); p = np.stack([x + np.cos(a + b * t) * l * t, y + np.sin(a + b * t) * l * t], 1); c = np.array(col[R.integers(len(col))], float) * R.uniform(1 - var, 1 + var * .6); W = max(1, int(round(R.uniform(*w))))
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                q = p + [ox, oy]
                if q[:, 0].max() < -8 or q[:, 0].min() > N + 8 or q[:, 1].max() < -8 or q[:, 1].min() > N + 8: continue
                P = (q * 2 ** S).astype(np.int32)[None]; cv2.polylines(C, [P[0] + [[int(1.5 * 16), int(2 * 16)]]], False, tuple(float(v) for v in c * (.42 if W > 1 else .8)), W + (W > 1), cv2.LINE_AA, S); cv2.polylines(C, P, False, tuple(float(v) for v in c), W, cv2.LINE_AA, S)
                if W > 1: cv2.polylines(C, [P[0] + [[-8, -8]]], False, tuple(float(min(255, v)) for v in c * 1.22), 1, cv2.LINE_AA, S)
                cv2.polylines(Hh, P, False, float(.35 + .65 * i / n), W, cv2.LINE_AA, S)
    return (C / 255).clip(0, 1), Hh
STRAWS = [(214, 178, 112), (198, 160, 94), (226, 196, 136), (176, 140, 82), (206, 182, 130)]
def earth(seed, base, pebbles=260, crack=60, cw=.03, chaff=700):
    R = np.random.default_rng(seed); f = fb(R, 50, 6, .6); g = fb(R, 3, 3); C = np.array(base) / 255 * (1 + .07 * f + .05 * g)[..., None]; H = .5 + .05 * f + .02 * g; k = cracks(R, crack, cw) * sm(fb(R, 80, 2), -.1, 1.1); C *= (1 - .32 * k)[..., None]; H -= .10 * k
    yy, xx = np.mgrid[:N, :N] / N; F1, _, I = cells(xx, yy, R.random((pebbles, 2)), R.uniform(.003, .010, (pebbles, 1)) * R.uniform(.7, 1.3, (pebbles, 2)), k=2.2); p = sm(-F1, -1, -.7); C = C * (1 - p[..., None]) + p[..., None] * np.array([.68, .62, .52]) * (1 + R.normal(0, .12, pebbles)[I])[..., None] * (1 + .05 * g)[..., None]; H += p * .10 * (1 - F1.clip(0, 1))
    if chaff: C, _ = flecks(R, chaff, (5, 26), (1, 1), STRAWS, C, H, var=.3)
    return C, H, .95 + 0 * H
def lay(R, T, hmin, hmax, amin, amax):
    """courses of roughly squared stones the way a village mason sets them; sizes in metres on a tile of T metres. Returns x0,y0,x1,y1 of every stone"""
    hs = []
    while sum(hs) < T: hs.append(R.uniform(hmin, hmax))
    hs = np.array(hs) * T / sum(hs); ys = np.concatenate([[0], np.cumsum(hs)]); out = []; kept = []; n = len(hs)
    for r in range(n):
        h, y = hs[r], ys[r]; free = [(R.random() * T,) * 2] if not kept else []
        if kept: k = sorted(kept); free = [(k[a][1], k[(a + 1) % len(k)][0] + (T if a == len(k) - 1 else 0)) for a in range(len(k))]
        else: free = [(free[0][0], free[0][0] + T)]
        kept = []
        for a, b in free:
            x = a
            while x < b - 1e-6:
                w = h * R.uniform(amin, amax) if R.random() > .16 else h * R.uniform(.5, .8); rest = b - x - w; w = b - x if rest < h * .55 else w
                q = R.random()
                if q < .09 and r < n - 1 and w < h * 1.6 and .3 < (x - a) / max(b - a, 1e-3) < .9: out.append((x, y, x + w, y + h + hs[r + 1])); kept.append((x % T, x % T + w))
                elif q < .24 and h > hmin * 1.25: m = h * R.uniform(.35, .65); out += [(x, y, x + w, y + m), (x, y + m, x + w, y + h)]
                else: out.append((x, y, x + w, y + h))
                x += w
        kept = [k for k in kept if k[1] <= T] ; 
    return np.array(out)
def coursed(seed, T, n=2048, h=(.15, .27), asp=(.95, 1.9), base=(184, 171, 149), joint=.009, warm=.045, grey=.5, flush=.55, spread=.085, contrast=.8, dark=.90, wob=.011):
    """squared rubble in lime and mud mortar: thin joints, half of them smeared flush, the others weathered back"""
    R = np.random.default_rng(seed); px = n / T; big = lambda a: cv2.resize(a.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC); f_ = lambda s_, o=4, g=.5: big(fb(R, s_, o, g)); S = lay(R, T, *h, *asp); m = len(S); yy, xx = np.mgrid[:n, :n] / px
    wx, wy = xx + wob * f_(26, 2) + .004 * f_(5, 3), yy + wob * 1.25 * f_(34, 2) + .004 * f_(5, 3); E = np.full((n, n), -1., np.float32); I = np.zeros((n, n), np.int32); X = np.zeros((n, n), np.float32); Y = X.copy(); soft = lambda a, b, k=.018: -k * np.logaddexp(-a / k, -b / k)
    for i, (x0, y0, x1, y1) in enumerate(S):
        w, hh = (x1 - x0) / 2, (y1 - y0) / 2; cx, cy = x0 + w, y0 + hh; pad = .07; xi = np.arange(int((x0 - pad) * px), int((x1 + pad) * px)); yi = np.arange(int((y0 - pad) * px), int((y1 + pad) * px)); ix = np.ix_(yi % n, xi % n)
        u = (wx[ix] - cx + T / 2) % T - T / 2; v = (wy[ix] - cy + T / 2) % T - T / 2; j = joint / 2 * R.uniform(.5, 1.6, 4); s4 = R.normal(0, .035, 4); bow = R.uniform(-.010, .004, 4)
        d = soft(soft(w - j[0] - u * (1 + 0) + s4[0] * v + bow[0] * (1 - (v / hh) ** 2) * -1, w - j[1] + u + s4[1] * v), soft(hh - j[2] - v + s4[2] * u, hh - j[3] + v + s4[3] * u), .008 + .012 * R.random())
        c = d > E[ix]; E[ix] = np.where(c, d, E[ix]); I[ix] = np.where(c, i, I[ix]); X[ix] = np.where(c, u / w, X[ix]); Y[ix] = np.where(c, v / hh, Y[ix])
    W_ = np.stack([S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]], 1); g = np.asarray(Image.open(LAND / "drystone.png").convert("RGB")).astype(np.float32) / 255; K = g.shape[0] / 600; ba = np.array([(b[2] - b[0]) / (b[3] - b[1]) for b in BLOCKS]); B = np.array(BLOCKS, float)[[R.choice(np.argsort(np.abs(np.log(ba / a)))[:9]) for a in W_[:, 0] / W_[:, 1]]] * K; fx, fy = R.choice([-1, 1], m), R.choice([-1, 1, 1], m); ed = .84
    A = cv2.remap(g, ((B[I, 0] + B[I, 2]) / 2 + np.clip(X * fx[I] * ed, -.93, .93) * (B[I, 2] - B[I, 0]) / 2).astype(np.float32), ((B[I, 1] + B[I, 3]) / 2 + np.clip(Y * fy[I] * ed, -.93, .93) * (B[I, 3] - B[I, 1]) / 2).astype(np.float32), cv2.INTER_CUBIC).clip(.03, 1)
    lm = A @ np.array([.3, .59, .11], np.float32); cnt = np.maximum(np.bincount(I.ravel(), None, m), 1); mean = np.bincount(I.ravel(), lm.ravel(), m) / cnt; det = np.clip((lm / mean[I]) ** contrast, .45, 1.6); sat = A / np.maximum(lm, .05)[..., None]; L_ = np.log(det)
    # mortar: fl says how full the joint is here; full joints lap over the edges of the stones
    fl = sm(f_(70, 3) + .35 * f_(12, 2), .1 - flush, 1.1 - flush); lap = (.0085 * fl - .003) * (1 + .6 * f_(7, 3)); stone = sm(E, lap, lap + .005); edge = 1 - sm(E, 0, .035)
    off = R.uniform(-1, 1, m)[I]; tilt = .5 * (R.normal(0, .5, m)[I] * X + R.normal(0, .5, m)[I] * Y); grit = f_(2.2, 2)
    Hs = .66 + .13 * off + .07 * tilt - .16 * edge ** 2 + .42 * (wb(L_, 3) - wb(L_, 40)) + .035 * f_(30, 4); Hm = .44 + .19 * fl + .03 * f_(9, 3) + .015 * grit; H = Hs * stone + Hm * (1 - stone)
    tone = np.clip(R.normal(0, spread, m), -.2, .16)[I]; hue = R.random(m); t = np.stack([np.where(hue < grey, .995, 1 + warm * .5), np.ones(m), np.where(hue < grey, 1.0, 1 - warm)], 1)[I]
    C = np.array(base) / 255 * det[..., None] * (.6 + .4 * sat / sat.mean((0, 1))) * (1 + tone + .045 * f_(70, 3))[..., None] * t; l = sm(f_(22, 5, .7), 1.2, 2.1) * (.4 + .6 * sm(f_(90, 2), -.3, .9)); C *= (1 - .20 * l)[..., None]
    mo = np.array(base) / 255 * [1.0, .985, .95] * ((dark - .16 * (1 - fl)) * (1 + .05 * f_(40, 2) + .035 * grit))[..., None]; C = C * stone[..., None] + mo * (1 - stone[..., None]); cav = np.clip(wb(H, 9) - H, 0, .3); C = C * (1 - (.75 if dark > 1 else 1.1) * cav)[..., None]
    return C.clip(0, 1), H.clip(0, 1), .94 + 0 * H
def rubble(): return coursed(11, 4.8, h=(.13, .235))
def basalt():
    C, H, r = coursed(23, 2.5, n=1024, h=(.14, .26), base=(84, 80, 76), warm=.03, contrast=1.0, dark=1.05, flush=.35, spread=.11); R = np.random.default_rng(4); pit = sm(nz(R, 1.6), 1.6, 2.6); return C * (1 - .45 * pit[..., None]), H - .05 * pit, r - .07
def ground(T=4., n=2048):
    """flat worn stones of every size, to lie in earth the game paints itself; the third value says how far each stands out (1 = the last to be buried)"""
    R = np.random.default_rng(31); r = np.sort(np.r_[R.uniform(.20, .34, 26), R.uniform(.13, .21, 90), np.exp(R.uniform(np.log(.05), np.log(.13), 5000))])[::-1]; S, Z = [], []
    for a in r:      # big ones first, small ones wherever there is room
        c = R.random(2); q = np.array(S) if S else np.zeros((0, 2)); z = np.array([max(k) for k in Z]) if Z else np.zeros(0)
        if len(S) and (np.hypot(*(np.abs((q - c + .5) % 1 - .5)).T) < (z * T * .88 + a * .88) / T).any(): continue
        e = R.uniform(.72, 1.0); S.append(tuple(c)); Z.append((a / T, a * e / T) if R.random() < .5 else (a * e / T, a / T))
    big = lambda a: cv2.resize(a.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC); f_ = lambda s_, o=4, g=.5: big(fb(R, s_, o, g)); yy, xx = np.mgrid[:n, :n] / n; px, py = (xx + .010 * f_(34, 2) + .0016 * f_(7, 2)) % 1, (yy + .010 * f_(34, 2) + .0016 * f_(7, 2)) % 1; F1, F2, I = cells(px, py, S, Z, n=n, k=2.7); m = len(S); sz = np.array([min(z) for z in Z]) * T
    e = np.minimum(1.06 - F1, (F2 - F1) * .55 - .02) * sz[I]; rim = sm(e, 0, .045); keep = np.clip(R.random(m) * .8 + .2 * (sz / sz.max()), 0, 1); out = rim * (.42 + .58 * keep[I]); a = pic(LIB / "limestone_4.png", 0); g = tile(a, n // 2, 180); ox, oy = R.integers(0, n // 2, m), R.integers(0, n // 2, m); ii = (np.arange(n)[None] + ox[I]) % (n // 2); jj = (np.arange(n)[:, None] + oy[I]) % (n // 2); A = g[jj, ii]; lm = A @ np.array([.3, .59, .11]); det = (lm / lm.mean()) ** .8
    tone = np.clip(R.normal(0, .075, m), -.15, .15)[I]; warm = R.uniform(0, 1, m)[I]; C = np.array([176, 163, 141]) / 255 * det[..., None] * (1 + tone + .05 * f_(60, 3))[..., None] * np.stack([1 + .02 * warm, 1 + 0 * warm, 1 - .05 * warm], -1); C *= (1 - .16 * (1 - sm(e, .0, .05)))[..., None]; C *= (1 - .18 * sm(f_(24, 5, .7), 1.1, 2.0))[..., None]
    H = .35 + .35 * sm(e, 0, .06) + .10 * (R.uniform(-1, 1, m)[I]) + .35 * (lm - wb(lm, 25)) + .03 * f_(30, 4); print("stones", m, "cover", (rim > .5).mean().round(2)); return C.clip(0, 1), H.clip(0, 1), out
def plaster():
    R = np.random.default_rng(8); f = fb(R, 60, 6, .6); g = fb(R, 3, 3); yy, xx = np.mgrid[:N, :N] / N; sw = sum(np.sin(2 * np.pi * (a * xx + b * yy) + 2.2 * fb(R, 90, 2) + c) for a, b, c in ((3, 5, 0), (-4, 6, 1), (2, 7, 2))) / 3; k = cracks(R, 26, .016, .03) * sm(fb(R, 70, 2), -.2, 1.0)
    so = tile(pic(LAND / "soil.png", 0), N); so = so / so.mean((0, 1)); so = 1 + (so - 1) * .12; C = np.array([186, 170, 146]) / 255 * so * (1 + .055 * f + .03 * g + .03 * sw)[..., None]; H = .5 + .05 * f + .012 * g + .05 * sw; C, _ = flecks(R, 2200, (6, 34), (1, 1), STRAWS, C, H, var=.25); C *= (1 - .22 * k)[..., None]; H -= .07 * k; return C, H, .95 + 0 * H
def straw():
    R = np.random.default_rng(9); C = np.full((N, N, 3), .20) * [1, .78, .48]; return (*flecks(R, 5200, (120, 420), (3, 7), STRAWS, C, np.zeros((N, N)), curve=.25), .82 + 0 * C[..., 0])
def strawfloor():
    R = np.random.default_rng(10); C, H, r = earth(14, (84, 65, 45), 120, 70, .03, 0); d = sm(fb(R, 70, 3), -1.6, .8); A, HA = flecks(R, 5200, (34, 150), (1, 4), STRAWS, C, np.zeros((N, N)), curve=.3); w = np.clip(sm(d + .30 * nz(R, 5) + .22 * nz(R, 1.5), -.1, .9), 0, 1)[..., None]; B, HB = flecks(R, 2600, (30, 120), (1, 3), STRAWS, C, np.zeros((N, N)), curve=.3); return A * w + B * (1 - w), .35 + .35 * HA * w[..., 0] + .30 * HB * (1 - w[..., 0]) + .1 * w[..., 0], .92 + 0 * H
def mudroof():
    R = np.random.default_rng(15); C, H, r = earth(15, (176, 156, 126), 200, 60, .02, 900); a = tile(pic(LAND / "soil.png", 0), N); l = a @ [.3, .59, .11]; return C * (.35 + .65 * a / a.mean((0, 1))), H + .5 * (l - wb(l, 25)), r
def floor():
    C, H, r = earth(16, (156, 129, 96), 60, 42, .016, 420); a = tile(pic(LAND / "gravel.png", 0), N); l = a @ [.3, .59, .11]; return C * (.45 + .55 * a / a.mean((0, 1))), H + .22 * (l - wb(l, 25)), r
def planks():
    a = tile(pic(LIB / "oakrough_13.png", 0), N, 60); R = np.random.default_rng(17); l = a @ np.array([.3, .59, .11]); C = a / a.mean((0, 1)) * np.array([124, 98, 72]) / 255; C = l[..., None] / l.mean() * np.array([124, 98, 72]) / 255 * .6 + C * .4; C = C * (1 + .07 * fb(R, 90, 3))[..., None]; return C, np.clip(.62 + 1.0 * (l - wb(l, 30)), 0, 1), .84 - .15 * (l - l.mean())
def weave():
    R = np.random.default_rng(18); yy, xx = np.mgrid[:N, :N]; p = 16; wx, wy = xx + 1.6 * nz(R, 20), yy + 1.6 * nz(R, 20); u, v = wx * 2 * np.pi / p, wy * 2 * np.pi / p; ov = np.sin(u / 2) * np.sin(v / 2) > 0; h = np.where(ov, np.abs(np.sin(u / 2)) * (.6 + .4 * np.abs(np.cos(v / 2))), np.abs(np.sin(v / 2)) * (.6 + .4 * np.abs(np.cos(u / 2)))); th = R.normal(0, .10, N)[(yy // 8) % N] * ~ov + R.normal(0, .07, N)[(xx // 8) % N] * ov
    C = np.array([188, 168, 136]) / 255 * np.ones((N, N, 1)); b = (yy % 512)
    for a, z, c in ((40, 88, (112, 74, 50)), (104, 120, (146, 66, 48)), (136, 152, (112, 74, 50)), (300, 316, (96, 78, 62)), (332, 340, (146, 66, 48))): m = ((b >= a) & (b < z))[..., None]; C = np.where(m, np.array(c) / 255, C)
    return C * (.62 + .45 * h + th + .04 * fb(R, 4, 2))[..., None], .3 + .5 * h, .97 + 0 * h
def fresco(n=2048):
    """one sheet for a palace wall. Rows from the top, in 1024ths: 0-640 three painted panels side by side (red, ochre, green-black, each 341 wide); 640-768 frieze of running waves; 768-864 painted cornice with egg and dentils; 864-1024 cream stucco. Strips repeat sideways."""
    R = np.random.default_rng(19); q = n / 1024; big = lambda a: cv2.resize(a.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC); f_ = lambda s_, o=4, g=.5: big(fb(R, s_, o, g)); yy, xx = np.mgrid[:n, :n] / q; w1, w2 = .75 * f_(40, 3), .75 * f_(40, 3); X, Y = xx + w1, yy + w2; srgb = lambda *c: np.array(c) / 255
    cream, black, red, gold, green, blue = srgb(206, 190, 158), srgb(46, 40, 36), srgb(122, 44, 32), srgb(176, 128, 62), srgb(52, 62, 50), srgb(66, 88, 98); C = np.ones((n, n, 3)) * cream
    k = np.clip((X // 341.33).astype(int), 0, 2); u = X - k * 341.33; d = np.minimum(np.minimum(u, 341.33 - u), np.minimum(Y, 640 - Y)); body = np.stack([red, gold * .96, green])[k]; rim = np.stack([black, red * .92, gold * .8])[k]
    put = lambda C, m, c: C * (1 - m[..., None]) + m[..., None] * c; aa = lambda v: np.clip(v * q * .7 + .5, 0, 1); P = put(np.ones_like(C) * rim, aa(d - 26), cream * .97); P = put(P, aa(d - 31), body); band = aa(d - 46) * aa(52 - d); P = put(P, band * .85, np.where((k == 1)[..., None], black, cream * .92))
    # a small hanging garland and a bird-sized roundel in the middle of each field, thinly painted
    cx, cy = u - 170.6, Y - 300; sw = aa(3.5 - np.abs(Y - (96 + 46 * (1 - (cx / 108) ** 2)))) * (np.abs(cx) < 108); lf = np.sin(cx * .62) * np.sin((Y - 96 - 46 * (1 - (cx / 108) ** 2)) * .5 + cx * .3); gar = (np.abs(cx) < 110) * aa(8.5 * (.6 + .4 * np.sin(cx * .33)) - np.abs(Y - (98 + 46 * (1 - (cx / 108) ** 2)))) * sm(lf, -.1, .3); P = put(P, sw * .5, green * .8); P = put(P, gar * .8, np.where((k == 2)[..., None], srgb(146, 140, 84), srgb(84, 96, 58)))
    rr = np.hypot(cx, cy); P = put(P, aa(30 - rr) * .55, np.where((k == 0)[..., None], black, red * .8)); P = put(P, aa(30 - rr) * aa(rr - 26.5) * .9, np.where((k == 1)[..., None], black, gold * 1.05)); star = aa(20 * (.55 + .45 * np.cos(8 * np.arctan2(cy, cx))) + 3 - rr); P = put(P, star * .85, cream * .95); C = np.where((Y < 640)[..., None], P, C)
    y = Y - 640; F = np.ones_like(C) * blue; T = 64.; a = (X % T) - T / 2; b = y - 66; r = np.hypot(a, b); th = np.arctan2(b, a); wave = aa(7 - np.abs(((r - (th + np.pi) * 4.6) % 28.9) - 14.4)) * aa(29 - r); F = put(F, wave, cream); F = put(F, aa(7 - np.abs(y - 98)), cream); F = put(F, np.maximum(aa(9 - y), aa(y - 118)), red); F = put(F, np.maximum(aa(2.5 - np.abs(y - 11)), aa(2.5 - np.abs(y - 116))), cream); C = np.where(((Y >= 640) & (Y < 768))[..., None], F, C)
    y = Y - 768; G = np.ones_like(C) * cream * .98; a = (X % 32) - 16; G = put(G, aa(9.5 - np.abs(a)) * aa(y - 58) * aa(86 - y), cream * 1.10); G = put(G, (1 - aa(9.5 - np.abs(a))) * aa(y - 58) * aa(86 - y), red * .62); e = np.hypot(a / 11.5, (y - 34) / 17.); G = put(G, aa((1.32 - e) * 12) * aa((e - 1) * 12), black * 1.5); G = put(G, aa((1 - e) * 12), gold); G = put(G, np.maximum(aa(3 - np.abs(y - 10)), aa(3 - np.abs(y - 54))), red); C = np.where(((Y >= 768) & (Y < 864))[..., None], G, C)
    f, g = f_(50, 6, .6), f_(3, 3); br = cv2.GaussianBlur(R.random((n, n)).astype(np.float32), (0, 0), sigmaX=22 * q, sigmaY=1.1 * q); br = (br - br.mean()) / br.std(); C = C * (1 + .075 * f + .03 * g + .016 * br)[..., None]
    w = (sm(f_(26, 6, .75), 2.0, 2.5) * .55 + sm(f_(5, 3), 2.2, 3.0) * .35).clip(0, 1); C = C * (1 - w[..., None]) + w[..., None] * srgb(184, 168, 140) * (1 + .05 * g)[..., None]; kr = big(cracks(R, 34, .007, .04) * sm(fb(R, 80, 2), .1, 1)); C *= (1 - .32 * kr)[..., None]
    H = .5 + .02 * f - .05 * kr - .05 * w + .012 * br; return C.clip(0, 1), H, .60 + .18 * w + .03 * f
def marble(n=1024):
    """cut coloured stone: squares set on their points in squares, 30 cm across, in cream, slate, dull red and ochre; T = 1.2 m"""
    R = np.random.default_rng(20); yy, xx = np.mgrid[:n, :n] / n * 4; i, j = np.floor(xx).astype(int) % 4, np.floor(yy).astype(int) % 4; u, v = xx % 1 - .5, yy % 1 - .5; m = np.abs(u) + np.abs(v); inner = m < .5; core = np.maximum(np.abs(u), np.abs(v)) < .135; quad = (u > 0) * 1 + (v > 0) * 2; pid = (j * 4 + i) * 8 + np.where(core, 6, np.where(inner, 5, quad)); rnd = R.random(200)
    e = np.minimum(np.minimum(.5 - np.abs(u), .5 - np.abs(v)), np.abs(m - .5) / 1.414); e = np.minimum(e, np.where(inner, np.abs(np.maximum(np.abs(u), np.abs(v)) - .135), 9)); gap = 1 - sm(e * n / 4, .6, 2.0); srgb = lambda *c: np.array(c) / 255; big = lambda a: cv2.resize(a.astype(np.float32), (n, n))
    cream, slate, red, ochre = srgb(184, 172, 148), srgb(74, 70, 68), srgb(126, 66, 52), srgb(168, 134, 86); odd = ((i + j) % 2)[..., None]; C = np.where(core[..., None], np.where(odd == 1, red, slate), np.where(inner[..., None], np.where(odd == 1, cream, cream * .95), np.where(odd == 1, slate, np.where(((i // 2 + j) % 2)[..., None] == 1, red, ochre))))
    vein = big(sm(np.abs(fb(R, 26, 5, .62)), .10, .0)); C = C * (1 + (rnd[pid] - .5) * .22 + .05 * big(fb(R, 40, 4)) + .03 * big(fb(R, 3, 2)))[..., None]; C = C * (1 - .18 * vein[..., None]) + .05 * vein[..., None]; wear = sm(big(fb(R, 60, 4)), .4, 1.8); C = C * (1 - .14 * wear[..., None]); C = C * (1 - gap[..., None]) + gap[..., None] * srgb(120, 106, 86); return C.clip(0, 1), .5 - .10 * gap + .04 * (rnd[pid] - .5), .42 + .3 * gap + .12 * wear + .06 * big(fb(R, 30, 4)) + .10 * (rnd[pid] - .5)
def mosaic(n=1024):
    """a border of small cubes: a meander between bands; the strip runs along u, T = 1.2 m, and fills v 0..1 (0.6 m) twice"""
    R = np.random.default_rng(23); c = 120; g = np.zeros((c // 2, c), int); K = ["11111111111111111111", "00000000000000000001", "01111111111111111101", "01000000000000000101", "01011111111111110101", "01010000000000010101", "01010111111100010101", "01010100000100010101", "01010100000100010101", "01010111110100010101", "01010000000100010101", "01011111111100010101", "01000000000000010101", "01111111111111110101", "00000000000000000101", "11111111111111111101", "00000000000000000001"]
    for y in range(17):
        for x in range(c): g[22 + y, x] = K[y][x % 20] == "1"
    b = np.full((c // 2, c), 0); b[:3] = 2; b[4:9] = 3; b[10:12] = 2; b[14:17] = 1; b[-3:] = 2; b[-9:-4] = 3; b[-12:-10] = 2; b[-17:-14] = 1; b[5:8, :] = np.where((np.arange(c) // 3) % 2, 4, 3); b[-8:-5, :] = np.where((np.arange(c) // 3) % 2, 4, 3); b[22:39] = np.where(g[22:39], 2, 0); G = np.vstack([b, b]); big = lambda a: cv2.resize(a.astype(np.float32), (n, n))
    yy, xx = np.mgrid[:n, :n] / n; wx, wy = (xx + .0011 * big(fb(R, 14, 2))) % 1 * c, (yy + .0011 * big(fb(R, 14, 2))) % 1 * c; i, j = wx.astype(int) % c, wy.astype(int) % c; e = np.minimum(np.minimum(wx % 1, 1 - wx % 1), np.minimum(wy % 1, 1 - wy % 1)); gap = 1 - sm(e, .05, .17); pal = np.array([(186, 174, 150), (128, 66, 52), (60, 56, 55), (168, 136, 90), (96, 104, 100)]) / 255; t = R.normal(0, .08, (c, c))[j, i]
    C = pal[G[j, i]] * (1 + t + .05 * big(fb(R, 40, 4)))[..., None]; C = C * (1 - gap[..., None]) + gap[..., None] * np.array([134, 120, 98]) / 255; return C.clip(0, 1), .5 - .15 * gap + .06 * t, .52 + .3 * gap + .2 * t
def terracotta():
    R = np.random.default_rng(21); f = fb(R, 60, 6, .6); rings = cv2.GaussianBlur(R.random((N, N)).astype(np.float32), (0, 0), sigmaX=120, sigmaY=2.2); rings = (rings - rings.mean()) / rings.std(); sp = sm(nz(R, 1.4), 2.2, 3); C = np.array([172, 116, 80]) / 255 * (1 + .07 * f + .05 * rings)[..., None]; ch = sm(fb(R, 90, 3), .6, 1.8)[..., None]; C = C * (1 - .38 * ch); C = C + sp[..., None] * .16; return C, .5 + .05 * rings + .03 * f, .84 + .03 * f
def limestone():
    R = np.random.default_rng(22); a = pic(LIB / "limestone_4.png", 0); g = cv2.GaussianBlur((a @ np.array([.3, .59, .11], np.float32)).astype(np.float32), (0, 0), 1); bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))); k = cv2.morphologyEx((bh > .055).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(k, connectivity=8); keep = np.isin(lab, [i for i in range(1, n) if max(st[i, 2], st[i, 3]) > 60]).astype(np.uint8); a = cv2.inpaint((a * 255).astype(np.uint8), cv2.dilate(keep, np.ones((9, 9))), 6, cv2.INPAINT_TELEA).astype(np.float32) / 255
    A = tile(a, N, 180); f = fb(R, 34, 6, .62); C = A / A.mean((0, 1)) * np.array([190, 173, 145]) / 255 * (1 + .05 * f + .05 * fb(R, 90, 2))[..., None]; l = sm(fb(R, 26, 5, .7), 1.2, 2.2)[..., None]; C = C * (1 - .22 * l); g = C @ [.3, .59, .11]; return C, .5 + (g - wb(g, 20)) * 1.4 + .05 * f, .88 + 0 * f
