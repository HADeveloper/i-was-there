"""The colours of Shushan: glazed brick, coloured marble, hangings, a carpet.  python paint.py [name...]  ->  public/world/shushan/<name>.webp
The lions, the guards and the carpet start from pictures made here on this machine (content/actors/shushan.json -> art/raw/shushan/)."""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter as G, zoom
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); RAW, OUT = f'{R}/art/raw/shushan', f'{R}/public/world/shushan'; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)
TEAL, BLUE, GOLD, CREAM, GREEN, BROWN = (38, 112, 118), (34, 66, 122), (206, 154, 58), (226, 214, 184), (74, 124, 84), (92, 58, 36)
def noise(h, w, s, seed=0):   # tiles in both directions
    r = np.random.default_rng(seed); n = np.zeros((h, w)); a = 1.; t = 0
    for q in s: g = r.random((max(2, round(h / q)), max(2, round(w / q)))); g = np.pad(g, ((2, 2), (2, 2)), 'wrap'); z = zoom(g, (h / (g.shape[0] - 4), w / (g.shape[1] - 4)), order=3); o = [int(round(2 * h / (g.shape[0] - 4))), int(round(2 * w / (g.shape[1] - 4)))]; n += a * z[o[0]:o[0] + h, o[1]:o[1] + w]; t += a; a *= .6
    return n / t
def save(a, name, q=86): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{OUT}/{name}.webp', quality=q, method=6); print(name, a.shape, os.path.getsize(f'{OUT}/{name}.webp') // 1024, 'KB')
def glaze(a, bw, bh, seed=1, joint=.42):
    """Every brick its own firing: a little lighter, a little greener, chipped here and there, with a fine sunk joint round it."""
    h, w = a.shape[:2]; a = a.astype(float); y, x = np.mgrid[0:h, 0:w]; row = (y // bh).astype(int); off = (row % 2) * bw / 2; col = ((x + off) // bw).astype(int) % round(w / bw); r = np.random.default_rng(seed); k = r.normal(1, .075, (h // bh + 2, round(w / bw) + 1)); t = r.normal(0, .03, (h // bh + 2, round(w / bw) + 1)); q = k[row, col]; a = a * np.stack([q * (1 - t[row, col]), q, q * (1 + t[row, col])], -1)
    u, v = (x + off) % bw, y % bh; d = np.minimum(np.minimum(u, bw - 1 - u), np.minimum(v, bh - 1 - v)).astype(float); j = np.clip(1 - d / 1.6, 0, 1); n = noise(h, w, (90, 24, 7), seed); a = a * (.86 + .28 * n)[..., None]; a = a * (1 - joint * j)[..., None] + np.array([70, 62, 50]) * (joint * .35 * j)[..., None]
    chip = np.clip((noise(h, w, (46, 13, 5), seed + 9) - .79) / .03, 0, 1)[..., None]; return a * (1 - chip * .7) + np.array([176, 150, 112]) * chip * .7
def art(name, size, cut=None):
    p = f'{RAW}/{name}.png'
    if os.path.exists(p): im = Image.open(p).convert('RGB'); return np.asarray((im.crop(cut) if cut else im).resize(size, 3), float)
    print('   no picture yet for', name); return np.zeros((size[1], size[0], 3)) + TEAL
S = 4                                                                 # drawn four times as large
def rosette(d, cx, cy, r, petals=12, col=CREAM, eye=GOLD, back=None):
    if back: d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=back)
    for i in range(petals): a = i / petals * 2 * np.pi; x, y = cx + np.cos(a) * r * .62, cy + np.sin(a) * r * .62; e = r * .20; pts = [(cx + np.cos(a) * r * .24 + -np.sin(a) * e * .35, cy + np.sin(a) * r * .24 + np.cos(a) * e * .35)] + [(x + np.cos(a + t) * e * 1.0 + np.cos(a) * e * .5, y + np.sin(a + t) * e * 1.0 + np.sin(a) * e * .5) for t in np.linspace(1.6, -1.6, 9)] + [(cx + np.cos(a) * r * .24 + np.sin(a) * e * .35, cy + np.sin(a) * r * .24 - np.cos(a) * e * .35)]; d.polygon(pts, fill=col)
    d.ellipse([cx - r * .24, cy - r * .24, cx + r * .24, cy + r * .24], fill=eye)
def band(w, h, kind, n):
    im = Image.new('RGB', (w * S, h * S), TEAL); d = ImageDraw.Draw(im); W, H = w * S, h * S; c = W / n
    if kind == 'rosette':
        d.rectangle([0, 0, W, H], fill=BLUE); d.rectangle([0, 0, W, H * .07], fill=GOLD); d.rectangle([0, H * .93, W, H], fill=GOLD)
        for i in range(n): rosette(d, (i + .5) * c, H / 2, min(c, H) * .40)
    if kind == 'teeth':
        d.rectangle([0, 0, W, H], fill=TEAL)
        for i in range(n): d.polygon([(i * c, H), ((i + 1) * c, H), ((i + .5) * c, 0)], fill=(GOLD, CREAM)[i % 2])
        d.rectangle([0, H * .9, W, H], fill=BLUE)
    if kind == 'palm':
        d.rectangle([0, 0, W, H], fill=TEAL)
        for i in range(n):
            x = (i + .5) * c
            for a in np.linspace(-1.35, 1.35, 9): L = H * (.70 - .16 * abs(a)); p = (x + np.sin(a) * L * .70, H * .84 - np.cos(a) * L); d.line([(x, H * .84), p], fill=(GOLD if round(a * 3) % 2 else CREAM), width=max(1, int(c * .055))); d.ellipse([p[0] - c * .038, p[1] - c * .038, p[0] + c * .038, p[1] + c * .038], fill=(GOLD if round(a * 3) % 2 else CREAM))
            d.arc([x - c / 2, H * .5, x + c / 2, H * 1.25], 180, 360, fill=CREAM, width=int(c * .05)); d.ellipse([x - c * .07, H * .78, x + c * .07, H * .92], fill=GOLD)
        d.rectangle([0, H * .95, W, H], fill=BLUE)
    return np.asarray(im.resize((w, h), 3), float)
def lion():        # one lion of two and a half metres between its borders, 1024 x 768: bricks 64 x 16
    b = art('lion', (1024, 512), (62, 40, 1006, 584)); im = Image.fromarray(b.astype(np.uint8)); bg = np.median(np.concatenate([b[:30].reshape(-1, 3), b[-14:].reshape(-1, 3), b[:, :14].reshape(-1, 3)]), 0); d = np.abs(b - bg).sum(-1); near = np.clip(1 - d / 90, 0, 1)[..., None]; x = np.abs(np.linspace(-1, 1, 1024)); e = np.clip((x - .93) / .07, 0, 1)[None, :, None]; k = np.maximum(near, e); b = b * (1 - k) + np.array(TEAL) * k
    top = np.vstack([band(1024, 32, 'teeth', 32), band(1024, 80, 'rosette', 13)]); low = np.vstack([band(1024, 80, 'rosette', 13), band(1024, 64, 'palm', 16)[::1]]); save(glaze(np.vstack([top, b, low]), 64, 16, 2), 'lion')
def archer():      # two guards, one after the other, 1024 x 1024 for two metres of wall: bricks 64 x 16
    a = art('archer', (400, 800)); bg = np.median(np.concatenate([a[:20].reshape(-1, 3), a[:, :12].reshape(-1, 3), a[:, -12:].reshape(-1, 3)]), 0); d = np.abs(a - bg).sum(-1); k = np.clip(1 - d / 90, 0, 1)[..., None]; x = np.abs(np.linspace(-1, 1, 400)); e = np.clip((x - .9) / .1, 0, 1)[None, :, None]; k = np.maximum(k, e); a = a * (1 - k) + np.array(TEAL) * k; one = np.zeros((800, 512, 3)) + TEAL; one[:, 56:456] = a
    two = one.copy(); c = two[..., 0] - two[..., 2] > 40; two[c] = two[c][:, [0, 1, 2]] * [1.06, 1.04, 1.25] + [8, 14, 30]; save(glaze(np.vstack([band(1024, 32, 'teeth', 32), band(1024, 80, 'rosette', 13), np.hstack([one, two]), band(1024, 80, 'rosette', 13), band(1024, 32, 'teeth', 32)[::-1]]), 64, 16, 3), 'archer')
def tile():        # plain glazed wall with a rosette here and there, 512 x 512 for a metre and a half; and the band of rosettes that goes round every room
    im = Image.new('RGB', (512 * S, 512 * S), TEAL); d = ImageDraw.Draw(im)
    for i in range(2):
        for j in range(2): rosette(d, (i * 256 + 128) * S, (j * 256 + 128) * S, 46 * S, 8, (GOLD, CREAM)[(i + j) % 2], (CREAM, GOLD)[(i + j) % 2])
    save(glaze(np.asarray(im.resize((512, 512), 3), float), 64, 16, 4), 'tile')
    save(glaze(np.vstack([band(1024, 24, 'teeth', 32), band(1024, 96, 'rosette', 10), band(1024, 112, 'palm', 10), band(1024, 24, 'teeth', 32)[::-1]]), 64, 16, 6, .3), 'border')
def marble(h, w, col, seed, vein, amt=.35):
    y, x = np.mgrid[0:h, 0:w]; n = noise(h, w, (170, 60, 22, 9), seed); m = noise(h, w, (110, 40, 14), seed + 1); v = np.clip(1 - np.abs(n - .5) / .012, 0, 1) * np.clip((m - .42) / .15, 0, 1); v = np.maximum(v, .7 * np.clip(1 - np.abs(m - .53) / .008, 0, 1)); return np.array(col) * (.80 + .40 * n)[..., None] * (1 - amt * v)[..., None] + np.array(vein) * (amt * v)[..., None]
def pave():        # "a pavement of red, and blue, and white, and black, marble" (Esther 1:6): 1024 for four metres
    N = 1024; im = Image.new('L', (N * 2, N * 2), 0); d = ImageDraw.Draw(im); K = N * 2 / 4                       # 0 white, 1 black, 2 red, 3 blue
    for i in range(4):
        for j in range(4):
            x, y = i * K, j * K; c = 2 if (i + j) % 2 else 3; d.rectangle([x, y, x + K, y + K], fill=1); m = K * .055; d.rectangle([x + m, y + m, x + K - m, y + K - m], fill=0); q = K / 2; r = K * .40; d.polygon([(x + q, y + q - r), (x + q + r, y + q), (x + q, y + q + r), (x + q - r, y + q)], fill=c); r = K * .27; d.polygon([(x + q, y + q - r), (x + q + r, y + q), (x + q, y + q + r), (x + q - r, y + q)], fill=0); r = K * .115
            for a in range(4): t = a * np.pi / 2 + np.pi / 4; d.ellipse([x + q + np.cos(t) * K * .40 * 1.0 - r * .55, y + q + np.sin(t) * K * .40 - r * .55, x + q + np.cos(t) * K * .40 + r * .55, y + q + np.sin(t) * K * .40 + r * .55], fill=5 - c)
            d.ellipse([x + q - r, y + q - r, x + q + r, y + q + r], fill=1)
    L = np.asarray(im); M = [marble(N, N, (214, 206, 190), 11, (150, 146, 140)), marble(N, N, (40, 38, 40), 13, (170, 164, 154), .5), marble(N, N, (136, 46, 36), 15, (214, 176, 150)), marble(N, N, (44, 74, 116), 17, (176, 186, 190))]; out = np.zeros((N, N, 3))
    for c, m in enumerate(M): k = (L == c).astype(float).reshape(N, 2, N, 2).mean((1, 3)); out += m * k[..., None]
    e = np.zeros((N, N)); A = L.astype(int); e = ((np.abs(np.diff(A, axis=0, append=A[:1])) > 0) | (np.abs(np.diff(A, axis=1, append=A[:, :1])) > 0)).astype(float).reshape(N, 2, N, 2).mean((1, 3)); out *= (1 - .45 * np.clip(e * 1.4, 0, 1))[..., None]; save(out * (.86 + .24 * noise(N, N, (300, 120), 21))[..., None], 'pave')
def hall():        # the floor of the great hall: big slabs of polished grey and red stone, a dark runner of red between white lines comes from geometry
    N = 1024; out = marble(N, N, (150, 142, 130), 31, (92, 86, 80), .4); y, x = np.mgrid[0:N, 0:N]; r = np.random.default_rng(7); k = r.normal(1, .07, (4, 4)); out *= k[y // 256, x // 256][..., None]; d = np.minimum(np.minimum(x % 256, 255 - x % 256), np.minimum(y % 256, 255 - y % 256)); out *= (1 - .55 * np.clip(1 - d / 2.2, 0, 1))[..., None]; save(out, 'slab')
def carpet():
    a = art('carpet', (1024, 1024)); a = a * (.93 + .14 * noise(1024, 1024, (5, 3), 41))[..., None]; save(a, 'carpet', 82)
def cloth():       # white, green and blue, woven with fine gold: one metre across, 512
    N = 512; y, x = np.mgrid[0:N, 0:N]; out = np.zeros((N, N, 3)); C = [((224, 218, 200), 0), ((60, 116, 84), 1), ((224, 218, 200), 0), ((44, 78, 138), 1)]; W = N // 4
    for i, (c, _) in enumerate(C): out[:, i * W:(i + 1) * W] = c
    u = x % W; g = (u < 5) | (u > W - 6); out[g] = (190, 146, 62); im = Image.fromarray(out.astype(np.uint8)).resize((N * 2, N * 2), 0); d = ImageDraw.Draw(im)
    for i in range(4):
        for j in range(4): cx, cy = (i * W + W / 2) * 2, (j * W + (W / 2 if i % 2 else W)) * 2; rosette(d, cx, cy, 30, 8, (206, 162, 76) if i % 2 else (52, 88, 142), (232, 222, 196))
    out = np.asarray(im.resize((N, N), 3), float); t = .90 + .10 * np.cos(x * np.pi / 1.5) * np.cos(y * np.pi / 1.5); out = out * (t * (.92 + .14 * noise(N, N, (60, 9, 4), 51)))[..., None]; save(out, 'cloth')
ALL = dict(lion=lion, archer=archer, tile=tile, pave=pave, hall=hall, carpet=carpet, cloth=cloth)
for n in sys.argv[1:] or ALL: ALL[n]()
