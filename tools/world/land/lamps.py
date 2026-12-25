"""Bethlehem's lamps as seen from far off: on roofs, in doors and windows of the real houses -> `lamps` in public/world/land/land.json.
Run after gen.py, and again when the town's plan moves. First those the shepherds see from the fold, then a few on the sides that face the roads."""
import json, math, pathlib, numpy as np
P = pathlib.Path(__file__).resolve().parents[3] / "public/world"; J = P / "land/land.json"; m = json.loads(J.read_text()); town = json.loads((P / "town/town.json").read_text()); R = np.random.default_rng(12)
H = [b for b in town["solids"] if b.get("w", 0) > 2.2 and b["d"] > 2.2 and b["y1"] - b["y0"] > 1.8 and math.hypot(b["x"], b["z"]) < 75]
def local(b, x, z): dx, dz = x - b["x"], z - b["z"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return dx * c - dz * s, dx * s + dz * c
def inside(b, p, e=0.): x, z = local(b, p[0], p[2]); return abs(x) < b["w"] / 2 + e and abs(z) < b["d"] / 2 + e and b["y0"] < p[1] < b["y1"] - .02
def seen(p, eye):
    d = np.subtract(eye, p); L = np.linalg.norm(d); return not any(inside(b, np.add(p, d / L * t)) for t in np.arange(.1, 60, .35) for b in H)
def pick(eye, n, roofs, apart, have):
    out = []; C = []
    for b in H:
        c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
        for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (c * sx + s * sz) * (eye[0] - b["x"]) + (-s * sx + c * sz) * (eye[2] - b["z"]) < 0: continue
            for _ in range(7):
                a = R.uniform(-.42, .42); lx, lz = (sx * (b["w"] / 2 + .25), a * b["d"]) if sx else (a * b["w"], sz * (b["d"] / 2 + .25)); roof = R.random() < .45
                if roof: lx, lz = lx * .82, lz * .82
                y = b["y1"] + .55 if roof else R.uniform(max(b["y0"] + 1.3, b["y1"] - 3.2), b["y1"] - .7); C.append(((b["x"] + lx * c + lz * s, y, b["z"] - lx * s + lz * c), roof))
    R.shuffle(C)
    def ang(p): d = np.subtract(p, eye); L = np.linalg.norm(d); return math.atan2(d[0], d[2]) * 283, d[1] / L * 283
    k = [ang(p) for p in have]
    for want, lim in ((True, roofs), (False, n)):
        for (p, roof) in C:
            if len(out) >= lim: break
            if roof != want: continue
            q = ang(p)
            if min((math.hypot(q[0] - o[0], (q[1] - o[1]) * 1.4) for o in k), default=9) < apart * R.uniform(.6, 1.8) or not seen(p, eye): continue
            k.append(q); s = R.random(); out.append([*(round(float(v), 2) for v in p), round(float(.28 + .72 * s ** 2.2), 2)])
    return out
fold = pick((222, 14.4, 177), 36, 17, 2.1, []); road = pick((-60, 40, -170), 12, 6, 4, [l[:3] for l in fold]) + pick((60, 38, 170), 8, 4, 5, [l[:3] for l in fold]); print(len(H), "houses;", len(fold), "lamps to the fold,", len(road), "to the roads")
m["lamps"] = fold + road; J.write_text(json.dumps(m, separators=(",", ":")))
