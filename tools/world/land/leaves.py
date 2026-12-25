"""paints the leaf sprigs: olive x2, thorn tree, cypress -> public/world/land/tex/leaves.webp (2x2 atlas with alpha). Painted 4x too big and shrunk."""
import pathlib, numpy as np, cv2
from PIL import Image
OUT = pathlib.Path(__file__).resolve().parents[3] / "public/world/land/tex"; R = np.random.default_rng(8); K = 2048
def leaf(im, al, p, ang, L, W, col, rib, bend=.15):
    """one lance-shaped leaf with a pale rib and light falling across it"""
    t = np.linspace(0, 1, 14); w = W * np.sin(np.pi * t ** .85) ** .8; cx = p[0] + np.cos(ang) * t * L - np.sin(ang) * bend * L * t * t; cy = p[1] + np.sin(ang) * t * L + np.cos(ang) * bend * L * t * t; dx, dy = np.gradient(cx), np.gradient(cy); n = np.hypot(dx, dy) + 1e-6; nx, ny = -dy / n, dx / n
    a = np.stack([cx + nx * w, cy + ny * w], -1); b = np.stack([cx - nx * w, cy - ny * w], -1); m = np.stack([cx, cy], -1); I = lambda q: np.round(q * 16).astype(np.int32); sh = R.uniform(.72, 1.2)
    cv2.fillPoly(al, [I(np.r_[a, b[::-1]])], 255, cv2.LINE_AA, 4); cv2.fillPoly(im, [I(np.r_[a, m[::-1]])], [float(c * sh * 1.1) for c in col], cv2.LINE_AA, 4); cv2.fillPoly(im, [I(np.r_[b, m[::-1]])], [float(c * sh * .82) for c in col], cv2.LINE_AA, 4); cv2.polylines(im, [I(m)], False, [float(c * sh) for c in rib], 5, cv2.LINE_AA, 4)
def tile(): return np.zeros((K, K, 3), np.uint8), np.zeros((K, K), np.uint8)
def stem(im, al, pts, w, col):
    for i in range(len(pts) - 1): q = [tuple(int(v) for v in p) for p in pts[i:i + 2]]; ww = max(3, int(w * (1 - .7 * i / len(pts)))); cv2.line(im, *q, col, ww, cv2.LINE_AA); cv2.line(al, *q, 255, ww, cv2.LINE_AA)
def olive(n, seed):
    """a bunch of shoots, small narrow leaves in pairs, grey-green above and silver below"""
    im, al = tile(); im[:] = (118, 124, 100); sh = []
    for br in range(n):
        x, y = K / 2, K * .98; a = -np.pi / 2 + (br - (n - 1) / 2) * (1.7 / n) + R.normal(0, .06); pts = [(x, y)]
        for i in range(int(R.uniform(15, 23))): a += R.normal(0, .07) + (-np.pi / 2 - a) * .02; x += np.cos(a) * 84; y += np.sin(a) * 84; pts.append((x, y))
        sh.append([p for p in pts if 90 < p[0] < K - 90 and p[1] > 110])
    for pts in sh:
        stem(im, al, pts, 15, (112, 104, 86)); lv = []
        for i in range(2, len(pts)):
            d = np.arctan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])
            for sd in (-1, 1): lv.append((pts[i], d + sd * R.uniform(.4, 1.2), R.uniform(120, 205)))
        for k in R.permutation(len(lv)): p, d, L = lv[k]; back = R.random() < .42; leaf(im, al, p, d, L, R.uniform(14, 20), (176, 182, 164) if back else (108, 118, 86), (200, 202, 182) if back else (150, 158, 126), R.uniform(-.2, .2))
        leaf(im, al, pts[-1], a, 150, 16, (120, 130, 96), (160, 166, 132))
    return im, al
def thorn():
    """an open spray: a few thin twigs, small oval leaves set apart on them; more sky than leaf, so that it stays ragged far off"""
    im, al = tile(); im[:] = (66, 76, 42); G = np.random.default_rng(33); lv = []; tw = (84, 68, 52)
    def twig(x, y, a, n, w, d):
        pts = [(x, y)]
        for i in range(n): a += G.normal(0, .13) + (-np.pi / 2 - a) * .015; x += np.cos(a) * 118; y += np.sin(a) * 118; pts.append((x, y))
        pts = [p for p in pts if 190 < p[0] < K - 190 and p[1] > 210]; stem(im, al, pts, w, tw)
        for i, p in enumerate(pts[1:]):
            for sd in (-1, 1):
                if G.random() < (.80 if d == 0 else .30): lv.append((p, a + sd * G.uniform(.5, 1.3), G.uniform(150, 225)))
            if d and i > 0 and i % 2: twig(p[0], p[1], a + (-1) ** (i // 2) * G.uniform(.7, 1.15), int(G.uniform(4, 7)), w * .6, d - 1)
        if len(pts) > 1: lv.append((pts[-1], a, 210))
    twig(K / 2, K * .98, -np.pi / 2, 14, 20, 1)
    for k in G.permutation(len(lv)): p, d, L = lv[k]; t = G.random(); leaf(im, al, p, d, L, L * G.uniform(.19, .25), (98, 108, 62) if t < .2 else (52, 68, 34) if t < .6 else (70, 86, 42), (126, 132, 84), G.uniform(-.25, .25))
    return im, al
def cypress():
    im, al = tile(); im[:] = (44, 54, 34)
    def br(x, y, a, L, w, d):
        pts = [(x, y)]; n = max(2, int(L / 46))
        for i in range(n): a += R.normal(0, .06) + (-np.pi / 2 - a) * .05; x += np.cos(a) * 46; y += np.sin(a) * 46; pts.append((x, y))
        c = np.array([64, 78, 46]) * R.uniform(.7, 1.35); stem(im, al, pts, w, [int(v) for v in c])
        if d:
            for i, p in enumerate(pts[1:]): br(p[0], p[1], a + (-1) ** i * R.uniform(.45, .85), L * .42 * (1 - i / n * .5), w * .8, d - 1)
    for k in range(5): br(K / 2 + (k - 2) * 90, K * .97, -np.pi / 2 + (k - 2) * .16, 1600 - abs(k - 2) * 220, 34, 2)
    return im, al
T = [olive(6, 1), olive(5, 2), thorn(), cypress()]; S = 512; A = np.zeros((S * 2, S * 2, 4), np.uint8)
for i, (im, al) in enumerate(T):
    im = im.copy(); m = al > 8; f = im.astype(np.float32); w = m.astype(np.float32); bf = cv2.blur(f * w[..., None], (161, 161)); bw = cv2.blur(w, (161, 161)); f = np.where(m[..., None], f, bf / np.maximum(bw, 1e-3)[..., None] * (bw > .001)[..., None] + f.mean((0, 1)) * (bw <= .001)[..., None])
    a = cv2.resize(al, (S, S), interpolation=cv2.INTER_AREA); c = cv2.resize(f, (S, S), interpolation=cv2.INTER_AREA); A[i // 2 * S:i // 2 * S + S, i % 2 * S:i % 2 * S + S] = np.dstack([c.clip(0, 255).astype(np.uint8), a])
Image.fromarray(A).save(OUT / "leaves.webp", quality=88, method=6, exact=True, alpha_quality=90); (OUT.parents[3] / "tools/world/land/shots").mkdir(exist_ok=True); bg = Image.new("RGBA", (1024, 1024), (150, 170, 200, 255)); bg.alpha_composite(Image.fromarray(A)); bg.convert("RGB").save(OUT.parents[3] / "tools/world/land/shots/leaves.jpg")
