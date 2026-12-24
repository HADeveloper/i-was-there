"""Merges the kit's parts by chunk and material, bakes sky light, lamp shadows and bounced light per vertex (embree, on the CPU), writes town.bin + town.json."""
import json, time
import numpy as np, kit
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
OUT = kit.HERE.parents[2] / "public/world/town"; INDMAX = 1.2
def fib(n, rng=None):
    i = np.arange(n) + .5; r = np.sqrt(i / n); a = i * 2.399963; return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / n)], 1).astype(np.float32)     # cosine-weighted
def basis(N): s = np.where(np.abs(N[:, 1:2]) < .9, np.array([[0, 1., 0]]), np.array([[1., 0, 0]])); T = kit.unit(np.cross(s, N)); return T.astype(np.float32), np.cross(N, T).astype(np.float32)
def run(fast):
    t0 = time.time(); ch = []; 
    for (c, m), ps in sorted(kit.BAG.items()):
        n = 0; P, N, U, T, F, X = [], [], [], [], [], []
        for p, nn, uv, t, f, w in ps: P.append(p); N.append(nn); U.append(uv - np.floor(uv.min(0))); T.append(t); F.append(f + n); X.append(w); n += len(p)
        ch.append(dict(c=c, m=m, P=np.concatenate(P), N=np.concatenate(N), U=np.concatenate(U), T=np.concatenate(T), F=np.concatenate(F), X=np.concatenate(X)))
    P = np.concatenate([c["P"] for c in ch]).astype(np.float32); N = kit.unit(np.concatenate([c["N"] for c in ch])).astype(np.float32); off = np.cumsum([0] + [len(c["P"]) for c in ch]); thin = {"straw"}
    F = np.concatenate([c["F"] + o for c, o in zip(ch, off) if c["c"][:2] != "d_" and c["m"] not in ("glow",)]); albedo = np.concatenate([np.full(len(c["P"]), dict(basalt=.12, planks=.16, straw=.42, strawfloor=.28, dark=.02, bronze=.2).get(c["m"], .42), np.float32) for c in ch])
    P0 = np.float32(0); scene = rs.EmbreeScene(); TriangleMesh(scene, P[F].astype(np.float32)); nr = 32 if fast else 96; D = fib(nr); T, B = basis(N); O = P + N * .025; print("verts", len(P), "tris", sum(len(c["F"]) for c in ch), "scene", round(time.time() - t0, 1)); far = np.full(len(P), 14, np.float32)
    ao = np.zeros(len(P), np.float32); rng = np.random.default_rng(1)
    for d in D:
        w = T * d[0] + B * d[1] + N * d[2]; hit = scene.run(O, w.astype(np.float32), dists=far) >= 0; up = w[:, 1] > -.05; ao += np.where(hit, 0, np.where(up, 1, .45))
    ao /= nr; print("sky", round(time.time() - t0, 1))
    L = {k: v for k, v in kit.LAMPS.items() if "pos" in v}; names = list(L); vis = {}
    ball = kit.unit(np.random.default_rng(3).normal(size=(6 if fast else 16, 3))) * .035
    for k in names:
        p = np.array(L[k]["pos"]); idx = np.where(((P - p) ** 2).sum(1) < (L[k]["range"] + 1) ** 2)[0]; v = np.zeros(len(idx), np.float32)
        for b in ball: q = (p + b).astype(np.float32); d = q - O[idx]; l = np.linalg.norm(d, axis=1); h = scene.run(O[idx], (d / l[:, None]).astype(np.float32), dists=(l - .02).astype(np.float32)) if len(idx) else np.zeros(0); v += h < 0
        vis[k] = (idx, v / len(ball))
    print("lamps", round(time.time() - t0, 1))
    # bounced light, two bounces, for rooms (from their lamps) and streets (from lit windows)
    ind = np.zeros(len(P), np.float32); cid = np.concatenate([np.full(len(c["P"]), i) for i, c in enumerate(ch)]); isroom = np.array([c["c"][:2] == "r_" for c in ch])[cid]; E = np.zeros(len(P), np.float32); wmax = {}
    for k in names:
        idx, v = vis[k]; p = np.array(L[k]["pos"]); d = p - P[idx]; l2 = (d ** 2).sum(1) + .02; cos = np.clip((d * N[idx]).sum(1) / np.sqrt(l2), 0, 1); r = isroom[idx]; mx = max(x["watts"] for n2, x in L.items() if n2.rstrip("0123456789") == k.rstrip("0123456789")); mx = L["manger"]["watts"] if k == "guest" and "manger" in L else mx; E[idx] += np.where(r, v * cos / l2 * L[k]["watts"] / mx, 0)
    for w in kit.WINDOWS:       # small glowing openings on the streets
        p = np.array(w["p"]) + np.array(w["n"]) * .06; idx = np.where((((P - p) ** 2).sum(1) < 36) & ~isroom)[0]; d = p - O[idx]; l = np.linalg.norm(d, axis=1); cw = np.clip(-(d @ np.array(w["n"])) / l, 0, 1); cs = np.clip((d * N[idx]).sum(1) / l, 0, 1); ok = np.where(cw * cs > .004)[0]
        if len(ok): h = scene.run(O[idx][ok], (d[ok] / l[ok, None]).astype(np.float32), dists=(l[ok] - .05).astype(np.float32)); ind[idx[ok]] += (h < 0) * cw[ok] * cs[ok] / (l[ok] ** 2 + .1) * w["a"] * 2.2
    room = np.where(isroom)[0]; nb = 24 if fast else 128; D2 = fib(nb); src = E.copy(); tri = F; E0 = E.copy()
    for bounce in range(3):
        g = np.zeros(len(room), np.float32); val = (src * albedo)[tri].mean(1)
        for d in D2: w = T[room] * d[0] + B[room] * d[1] + N[room] * d[2]; h = scene.run(O[room], w.astype(np.float32), dists=np.full(len(room), 30, np.float32)); g += np.where(h >= 0, val[np.maximum(h, 0)], 0)
        src = np.zeros_like(src); src[room] = g / nb; ind[room] += g / nb
    # warm light that spills out of open doors and rakes over the ground and jambs outside
    for dn, d in kit.DOORS.items():
        o = np.array(d["pos"]); s2 = np.where((((P - o) ** 2).sum(1) < 49) & ~isroom)[0]; val = ((E0 + ind) * albedo * isroom)[tri].mean(1); g = np.zeros(len(s2), np.float32); q = np.random.default_rng(5); W_, H_ = d["solid"]["w"], d["solid"]["y1"] - d["solid"]["y0"]; c, z = np.cos(d["yaw"]), np.sin(d["yaw"]); ns = 40 if fast else 160
        for k in range(ns):     # aim at the opening, weight by its solid angle
            u, v = q.uniform(-.5, .5) * W_, q.uniform(-.5, .5) * H_; t = o + [u * c, v, -u * z]; w = t - O[s2]; l = np.linalg.norm(w, axis=1); w /= l[:, None]; cs = np.clip((w * N[s2]).sum(1), 0, 1); cd = np.abs(w @ np.array([z, 0, c])); h = scene.run(O[s2], w.astype(np.float32), dists=np.full(len(s2), 14, np.float32)); g += np.where(h >= 0, val[np.maximum(h, 0)], 0) * np.minimum(cs * cd / np.pi / np.maximum(l * l, .15) * W_ * H_, 1)
        ind[s2] += g / ns * 1.6
    print("bounce", round(time.time() - t0, 1), "ind p50/p99", np.percentile(ind[room], [50, 99]).round(4))
    # soot: a black tongue on the wall over every lamp
    wear = np.concatenate([c["X"] for c in ch])
    wallv = np.concatenate([np.full(len(c["P"]), c["m"] in ("rubble", "plaster", "fresco")) for c in ch]) & isroom
    for k in names:
        p = np.array(L[k]["pos"]); d = P - p; h = np.hypot(d[:, 0], d[:, 2]); up = d[:, 1]; w = wallv & (up > .1) & (up < 1.2) & (h < 1); gap = float(h[w].min()) if w.any() else 9.      # how far the flame stands from its wall
        if gap > .8: continue
        u = np.clip(up, 0, 3); t = np.sqrt(np.maximum(h * h - gap * gap, 0)) * (1 + .22 * np.sin(up * 7.3 + p[0] * 5)); wide = .10 + .35 * gap + .13 * np.sqrt(u) + .10 * u      # across the wall, not from the lamp
        wear[:, 2] = np.maximum(wear[:, 2], isroom * (h < gap + 1.2) * np.clip(1.25 * np.exp(-(t / wide) ** 2) * np.clip((up - .02) / .22, 0, 1) * np.exp(-np.maximum(u - .5, 0) / 1.1), 0, 1))
    # ---- drop what nobody can see: buried faces, undersides of stones
    seen = (ao > .004) | (ind > .0004) | isroom
    for k in names: seen[vis[k][0]] |= vis[k][1] > .02
    for i, c in enumerate(ch):
        if c["c"][:2] in ("r_", "d_") or c["m"] in ("glow", "dark"): continue
        f = c["F"]; long = (np.linalg.norm(c["P"][f] - c["P"][f[:, [1, 2, 0]]], axis=2).max(1) > .2) & (c["m"] == "planks")      # poles whose two ends are both buried still show in the middle
        c["F"] = f[seen[off[i]:off[i + 1]][f].any(1) | long]
    ch2 = [c for c in ch if len(c["F"])]; keepi = [i for i, c in enumerate(ch) if len(c["F"])]
    # ---- pack
    buf = []; rec = []; pos = 0
    def put(a): nonlocal pos; b = a.tobytes(); b += b"\0" * (-len(b) % 4); buf.append(b); o = pos; pos += len(b); return o
    for i in keepi:
        c = ch[i]; a, b = off[i], off[i + 1]; p = P[a:b]; door = c["c"][:2] == "d_"; org = np.array(kit.DOORS[c["c"][2:]]["hinge"]) if door else (p.min(0) + p.max(0)) / 2; q = c["P"] - org; sc = float(np.abs(q).max()) + 1e-6
        near = sorted(names, key=lambda k: -vis[k][1][(vis[k][0] >= a) & (vis[k][0] < b)].sum()); near = [k for k in near if vis[k][1][(vis[k][0] >= a) & (vis[k][0] < b)].sum() > (2 if c['c'][:2] == 'r_' else 14)][:3 if c["c"] != "r_hall" else 3]; lv = np.zeros((b - a, 4), np.float32)
        near.sort(key=lambda k: k != "manger")      # the key lamp first: the bounced light follows it
        for j, k in enumerate(near): idx, v = vis[k]; m = (idx >= a) & (idx < b); lv[idx[m] - a, j] = v[m]
        lv[:, 3] = np.sqrt(np.clip(ind[a:b] / INDMAX, 0, 1)); A = np.sqrt(np.clip(ao[a:b], 0, 1)) if not door else np.full(b - a, .8)
        if door: lv[:, :3] = 0; near = []
        us = float(np.abs(c["U"]).max()) + 1e-6; col = np.concatenate([np.clip(c["T"] / 1.6, 0, 1), A[:, None]], 1); f = c["F"]; g = b - a > 65535; pq = np.zeros((b - a, 4), np.int16); pq[:, :3] = np.round(q / sc * (4095 if c['c'][:2] != 'r_' else 8191)) * (8 if c['c'][:2] != 'r_' else 4); nq = np.zeros((b - a, 4), np.int8); nq[:, :3] = np.round(N[a:b] * 31) * 4
        rec.append(dict(chunk=c["c"], mat=c["m"], n=int(b - a), i=int(f.size), big=bool(g), org=[round(float(x), 5) for x in org], scale=sc, uv=us, lamps=near, box=[[round(float(x), 2) for x in p.min(0)], [round(float(x), 2) for x in p.max(0)]],
            o=[put(pq), put(nq), put((np.round(c["U"] / us * (16383 if c['c'][:2] == 'r_' else 8190)) * (4 if c['c'][:2] == 'r_' else 8)).astype(np.uint16)), put((np.round(col * 63) * 4).astype(np.uint8)), put(np.minimum(np.round(lv * 85) * 3, 255).astype(np.uint8)), put((np.round(np.clip(wear[a:b], 0, 1) * 63) * 4).astype(np.uint8)), put(f.astype(np.uint32 if g else np.uint16))]))
    (kit.WORK / "town.raw.bin").write_bytes(b"".join(buf)); R = lambda o: round(o, 4) if isinstance(o, float) else {k: R(v) for k, v in o.items()} if isinstance(o, dict) else [R(v) for v in o] if isinstance(o, (list, tuple)) else (R(float(o)) if isinstance(o, np.floating) else o)
    (kit.WORK / "town.raw.json").write_text(json.dumps(R(dict(indmax=INDMAX, parts=rec, solids=kit.SOLIDS, floors=kit.FLOORS, places=kit.PLACES, doors=kit.DOORS, lamps=kit.LAMPS, rooms=kit.ROOMS)), separators=(",", ":")))
    print("wrote", round(pos / 1e6, 2), "MB", len(rec), "parts; tris by chunk:", {k: sum(len(c["F"]) for c in ch if c["c"] == k) // 1000 for k in sorted({c["c"] for c in ch})}, "solids", len(kit.SOLIDS), "floors", len(kit.FLOORS), round(time.time() - t0, 1), "s")
    import subprocess; q = subprocess.run(["node", str(kit.HERE / "pack.mjs")], capture_output=True, text=True); print(q.stdout, q.stderr[-800:])
