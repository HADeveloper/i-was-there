"""raw scans -> seamless colour (webp) + normal.xy/roughness (jpg) in public/library/tex. .venv/bin/python tools/library/textures.py [name ...]"""
import json, pathlib, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
HERE = pathlib.Path(__file__).resolve().parent; RAW = HERE / "raw"; TEX = HERE.parent.parent / "public/library/tex"; TEX.mkdir(parents=True, exist_ok=True); (HERE / "work").mkdir(exist_ok=True); R = np.random.default_rng(5)
def load(n, crop=.03): a = np.asarray(Image.open(RAW / f"{n}.png").convert("RGB")).astype(np.float32) / 255; h, w = a.shape[:2]; c = int(min(h, w) * crop); return a[c:h - c, c:w - c]
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT)
wblur = lambda a, s: cv2.GaussianBlur(np.pad(a, [(int(3 * s) + 1,) * 2] * 2 + [(0, 0)] * (a.ndim - 2), mode="wrap"), (0, 0), s)[int(3 * s) + 1:-int(3 * s) - 1, int(3 * s) + 1:-int(3 * s) - 1]
lum = lambda a: a @ np.array([.3, .59, .11], np.float32)
def flat(a, s=140, k=.85): b = blur(a, s); return np.clip(a * (1 - k + k * b.mean((0, 1)) / np.maximum(b, .02)), 0, 1)
def noise(h, w, s): n = blur(R.random((h, w)).astype(np.float32), s); return (n - n.min()) / np.ptp(n)
def seamless(a, o=150):
    for ax in (0, 1):
        a = np.swapaxes(a, 0, ax); n = a.shape[0] - o; t = np.linspace(0, 1, o)[:, None]; m = noise(o, a.shape[1], 9) * .5 + noise(o, a.shape[1], 30) * .5; w = np.clip((t - .5 + (m - .5) * .55) * 5 + .5, 0, 1); w[0] = 0; w[-1] = 1; w = w[..., None]
        out = a[:n].copy(); out[:o] = a[:o] * w + a[n:n + o] * (1 - w); a = np.swapaxes(out, 0, ax)
    return a
def size(a, w, h=None): return cv2.resize(a, (w, h or w), interpolation=cv2.INTER_AREA)
def grade(a, mean, sat=1.0, con=1.0):
    """bring the average to a chosen sRGB colour, keep the variation"""
    m = a.mean((0, 1)); g = lum(a)[..., None]; a = g + (a - g) * sat; a = a.mean((0, 1)) + (a - a.mean((0, 1))) * con; return np.clip(a * (np.array(mean, np.float32) / 255 / np.maximum(a.mean((0, 1)), .01)), 0, 1)
def nr(name, h, rough, strength, wrap=True):
    """height in arbitrary units -> normal.xy + rough"""
    B = wblur if wrap else blur; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5
    n = np.stack([-gx * strength, gy * strength, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)   # image rows run down, v runs up
    im = Image.fromarray((np.clip(np.stack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, np.clip(rough, 0, 1)], -1), 0, 1) * 255 + .5).astype(np.uint8))
    if name in ("rug", "door"): im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)   # soft or far away: half size is plenty
    im.save(TEX / f"{name}_n.jpg", quality=82, subsampling=0)
def col(name, a, q=86): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(TEX / f"{name}.webp", quality=q, method=6)
def height(a, fine=1.0, mid=1.0, big=.6): l = lum(a); return (l - wblur(l, 2.5)) * fine + (wblur(l, 1.2) - wblur(l, 9)) * mid * 1.6 + (wblur(l, 6) - wblur(l, 40)) * big * 2
def nocracks(a, th=.11):
    """paint out long hairline cracks, which would repeat from block to block; keep pits and tooling"""
    g = blur(lum(a).astype(np.float32), 1.0); bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))); m = (bh > th).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8); keep = np.zeros_like(m)
    for i in range(1, n):
        L = max(st[i, 2], st[i, 3])
        if L > 55 and st[i, 4] < L * 11: keep[lab == i] = 1
    keep = cv2.dilate(keep, np.ones((7, 7))); print("cracks", round(float(keep.mean()), 4)); return cv2.inpaint((a * 255).astype(np.uint8), keep, 5, cv2.INPAINT_TELEA).astype(np.float32) / 255
def simple(name, src, mean, sat=1, con=1, S=1024, rough=(.75, .5), k=2.2, fl=.85, f=(1, 1, .6), crop=.03, pre=None):
    a = load(src, crop); a = pre(a) if pre else a; a = seamless(flat(a, k=fl)); a = size(a, S); a = grade(a, mean, sat, con); h = height(a, *f); l = lum(a); nl = (l - l.mean()) / (l.std() + 1e-6); col(name, a); nr(name, h, rough[0] - rough[1] * .12 * nl + (h < -.03) * .15, k * S / 100); print(name)

def stone(): simple("stone", "limestone_4", (134, 121, 102), 1.0, .85, rough=(.80, .4), k=2.6, pre=lambda a: nocracks(a))
def flag(): simple("flag", "flagstone_6", (104, 95, 83), 1.1, 1.25, rough=(.50, -.6), k=1.5, pre=lambda a: nocracks(a, .08))
def oak(): simple("oak", "oak_12", (66, 47, 33), .72, .75, rough=(.50, .5), k=.95, fl=.8, f=(.7, 1, .5))
def oakrough(): simple("oakrough", "oakrough_13", (72, 57, 43), .75, .95, rough=(.84, .3), k=1.8, fl=.7)
def scuffs(a):   # tone down the pale scuffs, or every cover shows the same ones
    l = blur(lum(a), 1.0); t = blur(l, 30) + .07; k = np.clip((l - t) / .10, 0, 1); k = blur(cv2.dilate(k, np.ones((5, 5), np.uint8)), 2)[..., None]; return a * (1 - k * .9) + blur(np.minimum(a, t[..., None]), 14) * k * .9
def leather(): simple("leather", "leather_21", (128, 88, 58), .85, .85, rough=(.55, .5), k=1.1, pre=scuffs)
def terracotta(): simple("terracotta", "terracotta_51", (158, 98, 64), .95, 1.0, S=512, rough=(.85, .3), k=1.6)
def linen(): simple("linen", "linen_52", (206, 190, 160), .9, 1.0, S=512, rough=(.95, .1), k=1.6)
def reed(): simple("reed", "reed_53", (176, 142, 92), .9, 1.0, S=512, rough=(.75, .4), k=1.8)
def bronze(): simple("bronze", "bronze_55", (150, 108, 62), .9, 1.0, S=512, rough=(.42, -1.2), k=1.2)
def vellumedge():
    simple("vellumedge", "vellumedge_61", (188, 164, 124), .9, 1.0, S=512, rough=(.9, .2), k=.8, fl=.6)
    a = np.asarray(Image.open(TEX / "vellumedge.webp").convert("RGB")).astype(np.float32) / 255; m = a.mean((0, 1)); col("vellumedge", np.clip(m + (a - m) * .42, 0, 1))   # leaves, not slats
def bread(): a = size(load("bread_54", .02), 512); a = grade(a, (170, 118, 66), .95, 1); col("bread", a); nr("bread", height(a), .85 - .1 * lum(a), 9)
def parchment():   # one whole page, keeps its darker edge
    a = size(load("parchment_31", .045), 1024); a = grade(flat(a, k=.35), (222, 202, 162), .9, .9); col("parchment", a); nr("parchment", height(a, 1, .8, .3), .86 + 0 * lum(a), 9)
def rug():
    a = load("rug_41", .0)[26:1508, 22:1000]; m = lum(a); a = size(a, 1024, 1536); a = np.clip(a * .92, 0, 1); a = grade(a, tuple(a.mean((0, 1)) * 255 * .80), .95, 1.0); yy, xx = np.mgrid[:1536, :1024]; knots = .5 + .5 * np.sin(yy * np.pi / 2.0) * np.cos(xx * np.pi / 2.0); h = height(a, 1.0, .5, .3) + knots * .012 + blur(R.random(a.shape[:2]).astype(np.float32), .8) * .10; col("rug", a, 88); nr("rug", h, .95 + 0 * h, 10)
def door(): a = size(load("door_81", .0), 768, 1152); a = grade(a, (74, 50, 33), .85); col("door", a); nr("door", height(a), .62 - .1 * lum(a), 14)
def night(): a = size(load("night_71", .0), 768, 1152); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(TEX.parent / "night.webp", quality=88, method=6)
def smooth():
    n = wblur(R.random((256, 256)).astype(np.float32), 1.2); n2 = wblur(R.random((256, 256)).astype(np.float32), 12); n = (n - n.mean()) / n.std(); n2 = (n2 - n2.mean()) / n2.std(); a = np.clip(.90 + .02 * n2 + .008 * n, 0, 1); col("smooth", np.repeat(a[..., None], 3, 2)); nr("smooth", n * .02 + n2 * .10, .5 + .05 * n2, 2.2)
def writing():
    a = np.asarray(Image.open(TEX / "parchment.webp").convert("RGB").resize((768, 1024))).copy(); im = Image.fromarray(a); L = Image.new("L", (1536, 2048), 0); D = ImageDraw.Draw(L)
    for y in range(230, 1840, 58):
        if R.random() < .06: continue
        x = 1536 - 190; end = 190 if R.random() > .15 else R.integers(300, 900)     # right to left
        while x > end:
            for _ in range(R.integers(2, 7)):
                w = R.integers(14, 24); t = R.random(); q = lambda dx, dy: (x - dx * w, y + dy * 26)
                D.line([q(0, 0), q(1, 0)], fill=235, width=6)
                if t < .75: D.line([q(.1, 0), q(.05 + .1 * R.random(), 1)], fill=210, width=4)
                if t > .4: D.line([q(.95, .1), q(.9, .55 + .5 * R.random())], fill=200, width=4)
                if t > .8: D.line([q(.1, 1), q(1, 1)], fill=220, width=6)
                x -= w + 6
            x -= R.integers(14, 24)
    m = np.asarray(L.resize((768, 1024), Image.LANCZOS)).astype(np.float32)[..., None] / 255 * (.70 + .3 * noise(1024, 768, 20)[..., None]); o = a / 255 * (1 - m * .85) + np.array([.16, .09, .05]) * m * .85; col("writing", o); nr("writing", height(o.astype(np.float32), .4, .5, .3), .86 - m[..., 0] * .1, 7)

def books():
    """cuts the photographed spines apart and lays them out in one atlas with leather, page edges, parchment and scroll ends"""
    A = np.zeros((2048, 2048, 3), np.float32); Hh = np.zeros((2048, 2048), np.float32); cells = []; x = y = 0; row = 510; spines = []
    for n, c in json.loads((HERE / "cuts.json").read_text()).items():      # where each spine sits in its photograph, read off by eye
        im = load(n, 0)
        for q in c["x"]: y0_, y1_ = q[2:4] if len(q) > 2 else c["y"]; spines.append((n, im[y0_ + 4:y1_ - 4, q[0] + 3:q[1] - 3]))
    skip = set(json.loads((HERE / "skip_spines.json").read_text())) if (HERE / "skip_spines.json").exists() else set()
    for i, (n, a) in enumerate(spines):
        if i in skip: continue
        w = int(round(a.shape[1] * row / a.shape[0])); 
        if x + w + 4 > 2048: x = 0; y += row + 2
        if y + row > 1536: break
        s = size(a, w, row); s = np.clip(s * (.27 / max(lum(s).mean(), .12)) ** .55, 0, 1); A[y:y + row, x + 2:x + 2 + w] = s; A[y:y + row, x:x + 2] = s[:, :1]; A[y:y + row, x + w + 2:x + w + 4] = s[:, -1:]; cells.append(dict(px=[x + 2, y, w, row], i=i, src=n)); x += w + 4
    reg = {}; y0 = 1538
    for k, (n, src) in enumerate((("leather", "leather"), ("pages", "vellumedge"), ("parch", "parchment"))):
        s = np.asarray(Image.open(TEX / f"{src}.webp").convert("RGB")).astype(np.float32) / 255; s = size(s, 510); A[y0:y0 + 510, k * 512:k * 512 + 510] = s; reg[n] = (k * 512 + 4, y0 + 4, 502, 502)
    yy, xx = np.mgrid[:510, :510]; r = np.hypot(xx - 255, yy - 255) / 255; th = np.arctan2(yy - 255, xx - 255); wob = noise(510, 510, 20) * 1.2; sp = .5 + .5 * np.cos((r * 9.5 + th / (2 * np.pi) + wob * .5) * 2 * np.pi); e = (np.array([.74, .62, .44]) * (.28 + .85 * sp[..., None] ** .7) * (1 - .4 * r[..., None] ** 3)); e[r < .10] *= .25; A[y0:y0 + 510, 1536:2046] = e; reg["scroll"] = (1540, y0 + 4, 502, 502)
    l = lum(A); h = (l - blur(l, 2.5)) + (blur(l, 1.2) - blur(l, 8)) * 1.4; h[y0:y0 + 510, 1536:2046] = sp * .25
    ro = .56 - (l - .3) * .25; ro[y0:, 512:] = .9; col("books", A, 88); nr("books", np.clip(h, -.2, .2), ro, 9, wrap=False); u = lambda p: [p[0] / 2048, 1 - (p[1] + p[3]) / 2048, (p[0] + p[2]) / 2048, 1 - p[1] / 2048]
    (HERE / "work/spines.json").write_text(json.dumps(dict(cells=[dict(uv=u(c["px"]), ar=c["px"][2] / c["px"][3], i=c["i"], src=c["src"]) for c in cells], regions={k: u(v) for k, v in reg.items()}))); print("spines", len(cells), "of", len(spines))
def sheet(): pass
ALL = [stone, flag, oak, oakrough, leather, terracotta, linen, reed, bronze, vellumedge, bread, parchment, rug, door, night, smooth, writing, books]
for f in ALL:
    if len(sys.argv) > 1 and f.__name__ not in sys.argv[1:]: continue
    try: f()
    except FileNotFoundError as e: print("missing", f.__name__, e)
