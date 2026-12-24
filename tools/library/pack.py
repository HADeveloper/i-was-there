"""Turns the baked passes into what the web page loads: public/library/{room.glb,room.json,lm*.webp/jpg,env.webp}."""
import json, pathlib, subprocess, sys
import numpy as np, cv2
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent; W = pathlib.Path(__import__("os").environ.get("IWT_WORK", HERE / "work")); OUT = HERE.parent.parent / "public/library"; OUT.mkdir(exist_ok=True)
B = np.array([[0, 0, 1], [np.sqrt(2 / 3), 0, 1 / np.sqrt(3)], [-1 / np.sqrt(6), 1 / np.sqrt(2), 1 / np.sqrt(3)], [-1 / np.sqrt(6), -1 / np.sqrt(2), 1 / np.sqrt(3)]])
M = np.linalg.inv(np.concatenate([np.ones((4, 1)), B], 1)); LUM = np.array([.3, .6, .1])
def direction(E4):
    """four irradiances (flat + three tilted) -> E and a vector whose length says how one-sided the light is"""
    l = np.stack([e @ LUM for e in E4], -1); ad = l @ M.T; a = np.maximum(ad[..., 0], 0); d = ad[..., 1:]; d[..., 2] = np.maximum(d[..., 2], 1e-6); m = np.linalg.norm(d, axis=-1); q = np.clip(m / (m + a + 1e-6), 0, .97); return d / np.maximum(m, 1e-9)[..., None] * q[..., None]
def fill(a, ok):
    """push-pull fill of the empty texels, so nothing dark bleeds in"""
    lv = [(a * ok[..., None], ok.astype(np.float32))]
    while min(lv[-1][1].shape) > 2:
        x, w = lv[-1]; h, k = w.shape[0] // 2, w.shape[1] // 2; X = x.reshape(h, 2, k, 2, -1).sum((1, 3)); Q = w.reshape(h, 2, k, 2).sum((1, 3)); s = np.minimum(Q, 1); lv.append((X / np.maximum(Q, 1e-6)[..., None] * s[..., None], s))
    c = lv[-1][0]
    for x, w in lv[-2::-1]: c = cv2.resize(c, (w.shape[1], w.shape[0]), interpolation=cv2.INTER_LINEAR).reshape(*w.shape, -1); c = x + c * (1 - np.minimum(w, 1))[..., None]
    return c.astype(np.float32)
u8 = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)
def passes(n, t):   # tilted passes that aren't baked yet stand in as a dimmed flat one
    x = np.load(W / f"{n}_0.npy").astype(t); return [x if k == 0 else np.load(f).astype(t) if (f := W / f"{n}_{k}.npy").exists() else x * .75 for k in range(4)]
vx = passes("vx", np.float64); lm = [passes(f"lm{a}", np.float32) for a in range(2)]
recs = json.loads((W / "recs.json").read_text()); meta = json.loads((W / "meta.json").read_text()); d = np.load(W / "room.npz"); P, N, UV, T, UV1, F = (d[k] for k in ("P", "N", "UV", "T", "UV1", "F"))
LE = float(np.percentile(np.concatenate([lm[0][0].ravel()[::7], lm[1][0].ravel()[::7]]), 99.93)); LE = max(LE, 2.0); enc = lambda e: np.cbrt(np.clip(e / LE, 0, 1)); print("LE", LE)
for a in range(2):
    E = lm[a]; ok = E[0].sum(-1) > 1e-7; D = direction(E); D = fill(D.astype(np.float32), ok); Ef = fill(enc(E[0]).astype(np.float32), ok); D = cv2.GaussianBlur(D, (0, 0), 1.1); D = cv2.resize(D, (1024, 1024), interpolation=cv2.INTER_AREA)
    Image.fromarray(u8(Ef)[::-1]).save(OUT / f"lm{a}_e.webp", quality=93, method=6); Image.fromarray(u8(D * .5 + .5)[::-1]).save(OUT / f"lm{a}_d.webp", quality=90, method=6)
vE, vD = vx[0], direction(vx)
# lamp fittings aren't in the bake: give them their own light
for r in recs:
    if r["mat"] in ("lampmetal",): s = slice(r["v0"], r["v1"]); vE[s] = np.array([1, .64, .33]) * .4; vD[s] = [0, .1, .75]
if (W / "env.npy").exists():
    e = np.load(W / "env.npy")[::-1]; e = cv2.resize(np.minimum(e, 12), (512, 256), interpolation=cv2.INTER_AREA); Image.fromarray(u8(np.cbrt(e / 12))).save(OUT / "env.webp", quality=92)
# ---- geometry
SP = json.loads((HERE / "work/spines.json").read_text())["cells"]; import scene as SC; rank = sorted(range(len(SP)), key=lambda i: SP[i]["ar"]); vr = sorted(range(48), key=lambda i: SC.CELLS[i]["ar"]); vmap = {v: SP[rank[(k * len(SP)) // 48]] for k, v in enumerate(vr)}; used = {}
bk = np.zeros(len(P), bool)
for r in recs:
    if r["mat"] == "books": bk[r["v0"]:r["v1"]] = UV[r["v0"]:r["v1"], 0] >= 1.99
ci = np.round((np.floor((UV[:, 0] - 2) * 4 + 1e-3)) + 16 * np.floor(UV[:, 1] - 1 + 1e-4)).astype(int)
for i, v in enumerate(SC.CELLS):
    m = bk & (ci == i); t = vmap[i]["uv"]; UV[m] = np.array(t[:2]) + (UV[m] - np.array(v["uv"][:2])) / (np.array(v["uv"][2:]) - np.array(v["uv"][:2])) * (np.array(t[2:]) - np.array(t[:2]))
print("spine verts", bk.sum(), "left over", (UV[bk].max() > 1.001))
recs = [r for r in recs if r["chunk"] != "bakeonly"]
bins = []; prims = []; off = 0
def push(x):
    global off
    b = x.tobytes(); b += b"\0" * (-len(b) % 4); bins.append(b); o = off; off += len(b); return o
for r in recs:
    s = slice(r["v0"], r["v1"]); p = P[s][:, [0, 2, 1]] * [1, 1, -1]; n = N[s][:, [0, 2, 1]] * [1, 1, -1]; f = (F[r["f0"]:r["f1"]] - r["v0"]).astype(np.uint32)
    a, b, c = (p[f[:, k]] for k in range(3)); f = f[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-11]
    lo, hi = p.min(0), p.max(0); ce = (lo + hi) / 2; h = float((hi - lo).max() / 2 + 1e-4); cnt = len(p); col = lambda x: np.concatenate([x, np.full((cnt, 1), 255, np.uint8)], 1)
    uvq = np.clip(np.round(UV[s] / 8 * 65535), 0, 65535).astype(np.uint16); T3 = u8(T[s] / 2.5); m = r["mat"]
    at = dict(POSITION=(np.concatenate([np.round((p - ce) / h * 32767), np.zeros((cnt, 1))], 1).astype(np.int16), 5122, "VEC3", 8), NORMAL=(np.concatenate([np.round(n * 127), np.zeros((cnt, 1))], 1).astype(np.int8), 5120, "VEC3", 4), TEXCOORD_0=(uvq, 5123, "VEC2", 4), COLOR_0=(col(T3), 5121, "VEC4", 4))
    if r["mode"] == "lm": at["TEXCOORD_1"] = (np.clip(np.round(UV1[s] * 65535), 0, 65535).astype(np.uint16), 5123, "VEC2", 4)
    elif m not in ("glass", "lampglass"): at["_LE"] = (col(u8(enc(vE[s]))), 5121, "VEC4", 4); at["_LD"] = (col(u8(vD[s] * .5 + .5)), 5121, "VEC4", 4)
    if m == "glass": del at["COLOR_0"]
    prims.append(dict(name=f"{r['chunk']}_{m}", mat=f"{m}|{'v' if r['mode'] == 'vx' else r['atlas']}", c=ce.tolist(), h=h, n=cnt, ni=int(f.size), idx=push(f.ravel()), min=[-32767] * 3, max=[32767] * 3, at={k: dict(o=push(v[0]), t=v[1], ty=v[2], st=v[3]) for k, v in at.items()}))
(W / "raw.bin").write_bytes(b"".join(bins)); (W / "raw.json").write_text(json.dumps(prims)); subprocess.run(["node", str(HERE / "glb.mjs"), str(W / "raw.json"), str(W / "raw.bin"), str(OUT / "room.glb")], check=True)
# ---- what the runtime needs to know
MATS = dict(stone=dict(ns=1.0, spec=.035), flag=dict(ns=.8, spec=.045), oak=dict(ns=.9, spec=.045), oakrough=dict(ns=1.2, spec=.03), books=dict(ns=1.0, spec=.045), leather=dict(ns=1.0, spec=.045), rug=dict(ns=1.0, spec=.015), linen=dict(ns=1.2, spec=.02), door=dict(ns=1.1, spec=.045),
    iron=dict(map="bronze", metal=.85, tint=0x4a4a4e, rm=.9, ro=.12), bronze=dict(metal=1, ns=.7), lampmetal=dict(map="bronze", metal=1, ns=.7), gold=dict(map="smooth", metal=1, tint=0xffc062, ro=-.2, ns=.3), wax=dict(map="smooth", tint=0xe6dcc4, spec=.04, ns=.4), wax2=dict(map="smooth", tint=0x7c1d14, ro=-.1, ns=.6),
    terracotta=dict(ns=1.0, spec=.03), reed=dict(ns=1.2, spec=.03), bread=dict(ns=1.2, spec=.02), alabaster=dict(map="smooth", tint=0xe6d8bd, ro=-.15, ns=.3), resin=dict(map="smooth", tint=0xc87a35, ro=-.25, ns=.5), letter=dict(map="writing", ns=.7, spec=.03), writing=dict(ns=.7, spec=.03), parchment=dict(ns=.7), vellumedge=dict(ns=1.0))
probes = []
for q in meta["desks"]:   # the light the story books sit in, read back from the desk around them
    c = np.array(q["p"]); near = []
    for a in range(1): pass
    sel = np.zeros(len(P), bool)
    for r in recs:
        if r["mat"] == "books" and r["mode"] == "vx": sel[r["v0"]:r["v1"]] = True
    dd = np.linalg.norm(P - c, axis=1); s = sel & (dd < 1.1); amb = np.median(vE[s], axis=0); probes.append(dict(up=(amb * .55).round(4).tolist(), down=(amb * .35).round(4).tolist(), lamp=(24 if q['lamp'] >= 0 else 9) / (4 * np.pi ** 2)))
out = dict(meta, le=LE, mats=MATS, probes=probes); out["flames"] = [dict(p=[round(v, 4) for v in f["p"]], s=f["s"], k=f["k"]) for f in meta["flames"]]; (OUT / "room.json").write_text(json.dumps(out))
print("probes", probes[0], probes[4]); subprocess.run(["du", "-ch", *map(str, sorted(OUT.rglob("*.*")))])
