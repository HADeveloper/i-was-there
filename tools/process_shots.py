"""Turns each picture in art/raw/<story>/ into what the stage needs, in public/stories/<story>/:
  <shot>.jpg     the picture
  <shot>.d.png   depth (r: front, g: behind; near = 1)
  <shot>.bg.jpg  the picture with near things filled in from what is behind them
  <shot>.m.png   masks (r flame, g water, b sky, a front-layer edge to cut)
Also finds the places named by "at" with an open-vocabulary detector and writes art/spots/<story>.auto.json.
Runs on the CPU so it doesn't fight the image model. Usage: .venv/bin/python tools/process_shots.py shepherd [shot…]
"""
import glob, json, os, sys
import cv2, numpy as np, torch
from PIL import Image
os.environ["TOKENIZERS_PARALLELISM"] = "false"; torch.set_num_threads(4)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sid = sys.argv[1]; only = set(sys.argv[2:])
S = [s for s in (json.load(open(p)) for p in glob.glob(f"{ROOT}/content/stories/*.json")) if s["id"] == sid][0]
OUT = f"{ROOT}/public/stories/{sid}"; os.makedirs(OUT, exist_ok=True); os.makedirs(f"{ROOT}/art/spots", exist_ok=True)

_d = _c = _g = None
def depth(im):
    global _d
    if _d is None:
        from transformers import pipeline
        _d = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device="cpu")
    d = _d(im)["predicted_depth"].squeeze().float().numpy(); d = cv2.resize(d, im.size, interpolation=cv2.INTER_CUBIC)
    lo, hi = np.percentile(d, .5), np.percentile(d, 99.7); return np.clip((d - lo) / (hi - lo + 1e-6), 0, 1).astype(np.float32)
def clipseg(im, words):
    global _c
    if _c is None:
        from transformers import CLIPSegForImageSegmentation, CLIPSegProcessor
        n = "CIDAS/clipseg-rd64-refined"; _c = CLIPSegProcessor.from_pretrained(n), CLIPSegForImageSegmentation.from_pretrained(n).eval()
    p, m = _c
    with torch.no_grad(): o = m(**p(text=words, images=[im] * len(words), padding=True, return_tensors="pt")).logits
    o = torch.sigmoid(o).numpy().reshape(len(words), 352, 352); return [cv2.resize(x, im.size, interpolation=cv2.INTER_CUBIC).clip(0, 1) for x in o]
def find(im, texts):
    global _g
    if _g is None:
        from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor
        n = "IDEA-Research/grounding-dino-tiny"; _g = AutoProcessor.from_pretrained(n), AutoModelForZeroShotObjectDetection.from_pretrained(n).eval()
    p, m = _g; out = []
    for t in texts:
        i = p(images=im, text=t.lower().rstrip(".") + ".", return_tensors="pt")
        with torch.no_grad(): o = m(**i)
        s = o.logits.sigmoid()[0].max(-1).values; k = int(s.argmax()); b = o.pred_boxes[0][k].tolist()
        out.append({"xy": [round(b[0], 3), round(b[1], 3)], "wh": [round(b[2], 3), round(b[3], 3)], "score": round(float(s[k]), 2)})
    return out

def process(k):
    im = Image.open(f"{ROOT}/art/raw/{sid}/{k}.png").convert("RGB"); rgb = np.asarray(im).astype(np.float32); h, w = rgb.shape[:2]
    fx = S["shots"][k].get("fx", []); d = depth(im); ds = cv2.bilateralFilter(d, 7, .05, 5)
    # Edges where something near stands in front of something far
    r = 9; far = cv2.erode(ds, np.ones((r, r))); near = cv2.dilate(ds, np.ones((r, r))); step = near - far
    cut = (step > .13) & (ds < (near + far) * .5 + .02) & (ds > far + .25 * step)      # stretched skin between the two
    cut = cv2.morphologyEx(cut.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    fg = ((step > .13) & (ds >= (near + far) * .5)).astype(np.uint8)
    hole = cv2.dilate(fg | cut, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))    # where the back layer must not show the near thing
    bigfar = cv2.erode(ds, np.ones((45, 45))); hole = ((hole > 0) & (ds > bigfar + .08)).astype(np.uint8)
    s = .5; small = cv2.resize(rgb.astype(np.uint8), None, fx=s, fy=s, interpolation=cv2.INTER_AREA); hs = cv2.resize(hole, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST)
    fill = cv2.resize(cv2.inpaint(small, hs, 5, cv2.INPAINT_TELEA), (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    a = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 1.5)[..., None]; bg = rgb * (1 - a) + fill * a
    db = np.where(hole > 0, bigfar, ds); db = cv2.GaussianBlur(np.minimum(db, ds), (0, 0), 3) - .012
    masks = np.zeros((h, w, 4), np.float32); words = []
    if {"fire", "lamp", "torches"} & set(fx): words.append(("fire flame", 0))
    if {"water", "storm", "sea", "rain"} & set(fx) or "water" in S["shots"][k].get("prompt", "") or "sea" in S["shots"][k].get("prompt", ""): words.append(("water", 1))
    words.append(("sky", 2))
    if len(words) == 1: words.append(("sky and clouds", 2))
    for (t, ch), m in zip(words, clipseg(im, [t for t, _ in words])): masks[..., ch] = np.maximum(masks[..., ch], np.clip((m - (.2 if ch == 0 else .35)) * 2.5, 0, 1))
    lum = rgb @ [.3, .59, .11] / 255; warm = np.clip((rgb[..., 0] - rgb[..., 2]) / 90, 0, 1)
    near_fire = cv2.dilate((masks[..., 0] > .1).astype(np.float32), np.ones((25, 25)))     # flame cores are nearly white, their edges orange
    masks[..., 0] = near_fire * np.clip((lum - .38) * 3, 0, 1) * np.maximum(warm, np.clip((lum - .7) * 5, 0, 1)); masks[..., 0] = cv2.GaussianBlur(masks[..., 0], (0, 0), 3); masks[..., 3] = cut
    im.save(f"{OUT}/{k}.jpg", quality=88, optimize=True, progressive=True)
    Image.fromarray(bg.clip(0, 255).astype(np.uint8)).resize((w // 2, h // 2), Image.LANCZOS).save(f"{OUT}/{k}.bg.jpg", quality=80, optimize=True)
    dq = np.zeros((h // 2, w // 2, 3), np.uint8)
    for c, x in ((0, ds), (1, db)): dq[..., c] = (cv2.resize(x, (w // 2, h // 2), interpolation=cv2.INTER_AREA).clip(0, 1) * 255).round()
    Image.fromarray(dq).save(f"{OUT}/{k}.d.png", optimize=True)
    mk = (cv2.resize(masks, (w // 2, h // 2), interpolation=cv2.INTER_AREA).clip(0, 1) * 255).astype(np.uint8)
    # alpha would be premultiplied by the browser, so the cut goes in its own row of the red-free image: stored inverted
    mk[..., 3] = 255 - np.where(mk[..., 3] > 127, 128, 0); Image.fromarray(mk, "RGBA").save(f"{OUT}/{k}.m.png", optimize=True)
    return im

# Which things does the player look for, and in which picture?
wants = {}
def walk(beats, cur):
    for i, b in enumerate(beats):
        base = b.get("_shot") or cur
        if b["t"] == "shot": cur = b["to"]
        if b.get("shot"): pass
        if b.get("at"): wants.setdefault(cur, set()).add(b["at"])
        for s in b.get("spots", []):
            wants.setdefault(cur, set()).add(s["at"]); walk(s.get("beats", []), cur)
        for o in b.get("options", []): walk(o.get("beats", []), cur)
        if b["t"] in ("walk", "act") and b.get("to"): cur = b["to"]
    return cur
walk(S["beats"], None)
sp = f"{ROOT}/art/spots/{sid}.auto.json"; spots = json.load(open(sp)) if os.path.exists(sp) else {}
for k in S["shots"]:
    raw = f"{ROOT}/art/raw/{sid}/{k}.png"
    if not os.path.exists(raw) or (only and k not in only): continue
    done = f"{OUT}/{k}.m.png"; stale = not os.path.exists(done) or os.path.getmtime(done) < os.path.getmtime(raw) or only
    texts = sorted(wants.get(k, [])); missing = [t for t in texts if stale or t not in spots.get(k, {})]
    if not stale and not missing: continue
    im = process(k) if stale else Image.open(raw).convert("RGB")
    if missing: spots.setdefault(k, {}).update(dict(zip(missing, find(im, missing))))
    json.dump(spots, open(sp, "w"), indent=1); print(k, {t: spots[k][t]["xy"] + [spots[k][t]["score"]] for t in missing}, flush=True)
