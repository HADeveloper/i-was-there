"""art/raw/town/<name>.png (or a plain stand-in) -> public/world/town/<name>.webp, <name>_n.jpg (normal.xy, roughness) and work/h_<name>.npy (height used for the real relief)."""
import pathlib, sys
import numpy as np, cv2
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[2]; RAW = ROOT / "art/raw/town"; LIB = ROOT / "tools/library/raw"; OUT = ROOT / "public/world/town"; WORK = HERE / "work"; OUT.mkdir(parents=True, exist_ok=True); WORK.mkdir(exist_ok=True); R = np.random.default_rng(5)
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT)
def wb(a, s): p = int(3 * s) + 1; return cv2.GaussianBlur(np.pad(a, [(p, p)] * 2 + [(0, 0)] * (a.ndim - 2), mode="wrap"), (0, 0), s)[p:-p, p:-p]
lum = lambda a: a @ np.array([.3, .59, .11], np.float32)
def noise(h, w, s): n = blur(R.random((h, w)).astype(np.float32), s); return (n - n.min()) / np.ptp(n)
def flat(a, s=150, k=.85): b = blur(a, s); return np.clip(a * (1 - k + k * b.mean((0, 1)) / np.maximum(b, .02)), 0, 1)
def seamless(a, o=170):
    o = min(o, min(a.shape[:2]) // 5)
    for ax in (0, 1):      # cut the join along dark gaps: take whichever picture is wanted by a noisy, low-cost path
        a = np.swapaxes(a, 0, ax); n = a.shape[0] - o; A, B = a[:o], a[n:n + o]; cost = np.abs(blur(A, 2) - blur(B, 2)).sum(-1) + .02; c = cost.copy()
        for x in range(1, c.shape[1]): q = c[:, x - 1]; c[:, x] += np.minimum(q, np.minimum(np.r_[9e9, q[:-1]], np.r_[q[1:], 9e9]))
        y = int(np.argmin(c[8:-8, -1])) + 8; cut = np.zeros(c.shape[1], int)
        for x in range(c.shape[1] - 1, -1, -1): cut[x] = y; lo = max(y - 1, 0); y = lo + int(np.argmin(c[lo:y + 2, x - 1])) if x else y
        w = 1 / (1 + np.exp(-(np.arange(o)[:, None] - cut[None]) / 2.0)); w[0] = 0; w[-1] = 1; w = w[..., None].astype(np.float32); out = a[:n].copy(); out[:o] = A * w + B * (1 - w); a = np.swapaxes(out, 0, ax)
    return a
def grade(a, mean, sat, con):
    g = lum(a)[..., None]; a = g + (a - g) * sat; m = a.mean((0, 1)); a = m + (a - m) * con; a = np.clip(a, 0, 1); return np.clip(a * (np.array(mean, np.float32) / 255 / np.maximum(a.mean((0, 1)), .01)), 0, 1)
#          mean sRGB        sat  con  rough  normal  stones(px blur for the big shapes, 0 = none)  sizes colour, normal
SPEC = dict(
 rubble=((176, 160, 134), .95, 1.0, .92, 2.6, 7, 1024, 1024), plaster=((172, 150, 120), .9, .9, .95, 1.6, 0, 1024, 512), cobble=((158, 145, 122), .85, 1.05, .82, 2.4, 7, 1024, 1024),
 strawfloor=((132, 106, 68), .9, 1.05, .95, 2.0, 0, 1024, 512), straw=((188, 154, 96), .95, 1.05, .9, 2.4, 0, 512, 512), mudroof=((170, 152, 124), .85, .9, .96, 1.3, 0, 512, 512),
 planks=((112, 88, 64), .85, 1.05, .82, 2.0, 0, 512, 512), basalt=((82, 78, 74), .8, 1.0, .85, 2.6, 7, 1024, 512), floor=((140, 116, 88), .85, .9, .95, 1.4, 0, 512, 512), weave=((150, 122, 92), .9, 1.0, .97, 2.0, 0, 512, 512),
 fresco=((150, 84, 58), .95, 1.0, .72, 1.0, 0, 1024, 512), marble=((150, 142, 128), .8, 1.0, .38, .6, 0, 1024, 512), terracotta=((166, 108, 74), .9, 1.0, .85, 1.4, 0, 512, 256), limestone=((178, 164, 138), .9, .9, .88, 1.8, 0, 512, 512))
SRC = dict(terracotta=LIB / "terracotta_51.png", limestone=LIB / "limestone_4.png")
def run(n):
    mean, sat, con, ro, k, big, sc, sn = SPEC[n]; f = SRC.get(n, RAW / f"{n}.png")
    if f.exists(): a = np.asarray(Image.open(f).convert("RGB")).astype(np.float32) / 255; c = int(a.shape[0] * .025); a = seamless(flat(a[c:-c, c:-c], k=.8)); a = cv2.resize(a, (1024, 1024), interpolation=cv2.INTER_CUBIC).clip(0, 1); real = True
    else: q = wb(R.random((1024, 1024)).astype(np.float32), 14); q = (q - q.mean()) / q.std() * .10; q += (R.random((1024, 1024)) - .5) * .06; a = np.repeat(np.clip(.5 + q, 0, 1)[..., None], 3, 2).astype(np.float32); real = False
    a = grade(a, mean, sat, con); l = lum(a); d = l - wb(l, 60)
    if big:     # dark joints are deep: big rounded stones from the joint mask, plus the surface's own grain
        gap = np.clip((-(wb(l, 2) - wb(l, 26)) - .02) / .10, 0, 1); body = 1 - wb(gap, big) * 1.0; body = body - wb(gap, 2.5) * .8; h = body + d * .5
    else: h = wb(l, 1.2) - wb(l, 10) + .5 * (wb(l, 5) - wb(l, 60))
    h = h - h.mean(); h = h / (np.percentile(np.abs(h), 97) + 1e-6) * .5; fine = (l - wb(l, 2.5)) / (l.std() + 1e-6)
    np.save(WORK / f"h_{n}.npy", cv2.resize(np.clip(h + .5, 0, 1).astype(np.float32), (512, 512), interpolation=cv2.INTER_AREA))
    H = h * (1.6 if big else .8) + fine * .10; gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * .5; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * .5; k *= 5; N = np.stack([-gx * k, gy * k, np.ones_like(H)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    rough = np.clip(ro - .10 * (l - l.mean()) / (l.std() + 1e-6) * .4 + np.clip(-h, 0, 1) * .12, .05, 1); o = np.clip(np.stack([N[..., 0] * .5 + .5, N[..., 1] * .5 + .5, rough], -1), 0, 1); o = cv2.resize(o.astype(np.float32), (sn, sn), interpolation=cv2.INTER_AREA)
    Image.fromarray((o * 255 + .5).astype(np.uint8)).save(OUT / f"{n}_n.jpg", quality=86, subsampling=0); Image.fromarray((cv2.resize(a, (sc, sc), interpolation=cv2.INTER_AREA) * 255 + .5).astype(np.uint8)).save(OUT / f"{n}.webp", quality=82, method=6); print(n, "real" if real else "stand-in", (OUT / f"{n}.webp").stat().st_size // 1024, (OUT / f"{n}_n.jpg").stat().st_size // 1024)
for n in (sys.argv[1:] or SPEC): run(n)
