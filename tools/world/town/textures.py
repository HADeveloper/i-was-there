"""art/raw/town/<name>.png (or a plain stand-in) -> public/world/town/<name>.webp, <name>_n.jpg (normal.xy, roughness) and work/h_<name>.npy (height used for the real relief)."""
import pathlib, sys
import numpy as np, cv2
from PIL import Image
import paint
USE = set(); QN = dict(rubble=58, strawfloor=62, limestone=66, ground=70); QC = dict(rubble=70, strawfloor=70, straw=70, ground=66)
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[2]; RAW = ROOT / "art/raw/town"; LIB = ROOT / "tools/library/raw"; OUT = ROOT / "public/world/town"; WORK = HERE / "work"; OUT.mkdir(parents=True, exist_ok=True); WORK.mkdir(exist_ok=True); R = np.random.default_rng(5)
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT)
from textures_util import *
def grade(a, mean, sat, con):
    g = lum(a)[..., None]; a = g + (a - g) * sat; m = a.mean((0, 1)); a = m + (a - m) * con; a = np.clip(a, 0, 1); return np.clip(a * (np.array(mean, np.float32) / 255 / np.maximum(a.mean((0, 1)), .01)), 0, 1)
#          mean sRGB        sat  con  rough  normal  stones(px blur for the big shapes, 0 = none)  sizes colour, normal
SPEC = dict(
 rubble=((176, 160, 134), .95, 1.0, .92, 1.0, 7, 2048, 2048), plaster=((172, 150, 120), .9, .9, .95, 1.0, 0, 1024, 512), ground=((158, 145, 122), .85, 1.05, .82, .8, 7, 2048, 1024),
 strawfloor=((132, 106, 68), .9, 1.05, .95, .5, 0, 1024, 1024), straw=((188, 154, 96), .95, 1.05, .9, .35, 0, 1024, 512), mudroof=((170, 152, 124), .85, .9, .96, 1.0, 0, 512, 512),
 planks=((112, 88, 64), .85, 1.05, .82, .55, 0, 512, 512), basalt=((82, 78, 74), .8, 1.0, .85, 1.0, 7, 1024, 512), floor=((140, 116, 88), .85, .9, .95, 1.0, 0, 1024, 512), weave=((150, 122, 92), .9, 1.0, .97, .4, 0, 512, 512),
 fresco=((150, 84, 58), .95, 1.0, .72, 1.0, 0, 2048, 1024), marble=((150, 142, 128), .8, 1.0, .38, 1.0, 0, 1024, 512), mosaic=((150, 142, 128), .8, 1.0, .38, 1.0, 0, 1024, 512), terracotta=((166, 108, 74), .9, 1.0, .85, 1.0, 0, 512, 256), limestone=((178, 164, 138), .9, .9, .88, .8, 0, 1024, 1024))
def run(n):
    """photographs, when they come, go to art/raw/town and win over the painted ones if listed in USE"""
    mean, sat, con, ro, k, big, sc, sn = SPEC[n]; f = RAW / f"{n}.png"
    if n in USE and f.exists():
        a = np.asarray(Image.open(f).convert("RGB")).astype(np.float32) / 255; c = int(a.shape[0] * .025); a = seamless(flat(a[c:-c, c:-c], k=.8)); a = grade(cv2.resize(a, (1024, 1024), interpolation=cv2.INTER_CUBIC).clip(0, 1), mean, sat, con); l = lum(a); d = l - wb(l, 60)
        if big: gap = np.clip((-(wb(l, 2) - wb(l, 26)) - .02) / .10, 0, 1); h = 1 - wb(gap, big) - wb(gap, 2.5) * .8 + d * .5
        else: h = wb(l, 1.2) - wb(l, 10) + .5 * (wb(l, 5) - wb(l, 60))
        h = h - h.mean(); h = np.clip(.5 + h / (np.percentile(np.abs(h), 97) + 1e-6) * .5, 0, 1); rough = np.clip(ro - .04 * (l - l.mean()) / l.std(), .05, 1); kind = "photo"
    else: a, h, rough = getattr(paint, n)(); a = a.astype(np.float32).clip(0, 1); h = h.astype(np.float32); rough = rough.astype(np.float32); kind = "painted"
    np.save(WORK / f"h_{n}.npy", cv2.resize(np.clip(rough if n == "ground" else h, 0, 1).astype(np.float32), (h.shape[0] // 2,) * 2, interpolation=cv2.INTER_AREA)); l = lum(a); fine = l - wb(l, 2.5)
    H = (h * k + fine * .35) * 22; gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * .5; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * .5; M = np.stack([-gx, gy, np.ones_like(H)], -1); M /= np.linalg.norm(M, axis=-1, keepdims=True)
    o = np.clip(np.stack([M[..., 0] * .5 + .5, M[..., 1] * .5 + .5, rough], -1), 0, 1); o = cv2.resize(o.astype(np.float32), (sn, sn), interpolation=cv2.INTER_AREA); (OUT / f"{n}_n.jpg").unlink(missing_ok=True)
    Image.fromarray((o * 255 + .5).astype(np.uint8)).save(OUT / f"{n}_n.webp", quality=QN.get(n, 80), method=6, use_sharp_yuv=True); Image.fromarray((cv2.resize(a, (sc, sc), interpolation=cv2.INTER_AREA) * 255 + .5).astype(np.uint8)).save(OUT / f"{n}.webp", quality=QC.get(n, 80), method=6); print(n, kind, (OUT / f"{n}.webp").stat().st_size // 1024, (OUT / f"{n}_n.webp").stat().st_size // 1024, "KB", flush=True)
for n in (sys.argv[1:] or SPEC): run(n)
