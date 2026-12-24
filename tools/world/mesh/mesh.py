"""Picture on grey -> textured GLB, all on this Mac.
  mesh.py in.png out.glb [--res 1024|512] [--seed 42] [--steps 12] [--faces 30000] [--atlas 2048] [--height 1.7] [--yaw 0] [--engine pixal|trellis]
  mesh.py --batch --raw       (second Mac) stop before Blender and leave art/meshraw/<kind>/<id>.glb;  --batch --fetched --watch  (this Mac) finish those as they arrive
  mesh.py --batch [jobs.json] [--only id,id] [--watch]      does the list in order, skips finished ones, --watch waits for pictures still to come
Steps: cutout.swift (the Mac's own subject finder, 2 s; "birefnet": true in the job uses BiRefNet instead, minutes of CPU) -> Pixal3D or TRELLIS.2 (pixal3d.cpp, Metal, MIT) -> decimate + unwrap + bake (post-replay) -> clean.py in Blender -> look.py sheet.
Needs the tools folder from README.md; set IWT_MESH if it is not at ../i-was-there-tools/mesh. Every GPU step waits its turn in tools/gpu.sh."""
import argparse, json, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
T = os.environ.get("IWT_MESH", os.path.join(os.path.dirname(ROOT), "i-was-there-tools", "mesh")); B = f"{T}/pixal3d.cpp/build"
BLENDER = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"; TMP = f"{ROOT}/art/tmp/mesh"; os.makedirs(TMP, exist_ok=True)
def run(cmd, log, gpu=False, env=None):
    t = time.time(); c = (["bash", f"{ROOT}/tools/gpu.sh"] if gpu else []) + ["/usr/bin/time", "-l", "nice", "-n", "5"] + [str(x) for x in cmd]
    with open(log, "a") as f:
        f.write(f"\n$ {' '.join(map(str, cmd))}\n"); f.flush(); r = subprocess.run(c, stdout=f, stderr=f, env={**os.environ, **(env or {})})
    s = open(log).read(); m = re.findall(r"(\d+)\s+peak memory footprint", s); w = re.findall(r"([\d.]+) real", s)
    if r.returncode: raise RuntimeError(f"{os.path.basename(str(cmd[0]))} failed ({r.returncode}), see {log}\n" + s[-600:])
    return dict(s=round(float(w[-1])) if w else round(time.time() - t), gb=round(int(m[-1]) / 1e9, 1) if m else 0)
def make(src, out, o):
    n = os.path.splitext(os.path.basename(out))[0]; w = f"{TMP}/{n}"; log = f"{TMP}/{n}.log"; open(log, "w").close(); t = {}; pre = f"{ROOT}/art/meshraw/{o.get('kind')}/{n}.glb"
    cut, dump, raw = f"{w}_cutout.png", f"{w}.dump", f"{w}.raw.glb"; e = o.get("engine", "pixal")
    if o.get("fetched"): dump = raw = pre
    elif not os.path.exists(cut) or os.path.getmtime(cut) < os.path.getmtime(src):
        t["matte"] = run([f"{B}/trellis-cli", "-i", src, "-o", f"{w}.glb", "-m", f"{T}/models-t2", "--bg-only", "--birefnet"] if o.get("birefnet") else ["swift", f"{HERE}/cutout.swift", src, cut], log, bool(o.get("birefnet")))
    if not o.get("fetched") and (not os.path.exists(dump) or o.get("again")):
        env = {"IWT_STEPS": str(o["steps"])} if o.get("steps") else {}
        eng = ["--sv-image", cut, "-o", f"{w}.glb", "-m", f"{T}/models-sv", "--res", 1024] if e == "pixal" else ["-i", cut, "-o", f"{w}.glb", "-m", f"{T}/models-t2", "--res", o.get("res", 512)]
        t["mesh"] = run([f"{B}/trellis-cli", *eng, "--seed", o.get("seed", 42), "--dump-post", dump + ".part", "--require-gpu"], log, True, env); os.replace(dump + ".part", dump)
    if not o.get("fetched"): t["bake"] = run([f"{B}/post-replay", dump, raw, "--no-remesh", "--faces", int(o.get("faces", 30000) * 1.0), "--atlas", o.get("atlas", 2048)], log)
    if o.get("raw"):
        os.makedirs(os.path.dirname(pre), exist_ok=True); shutil.copy(raw, pre + ".part"); os.replace(pre + ".part", pre); os.remove(dump); print(time.strftime("%H:%M"), n, t, flush=True); return
    k = {x: o[x] for x in ("faces", "atlas", "height", "length", "yaw", "pitch", "axis", "feet", "floater", "q") if x in o}; k.setdefault("faces", 30000)
    t["clean"] = run([BLENDER, "-b", "--factory-startup", "-P", f"{HERE}/clean.py", "--", raw, out, json.dumps(k)], log)
    if not os.path.exists(out): raise RuntimeError("no GLB written, see " + log)
    run([BLENDER, "-b", "--factory-startup", "-P", f"{HERE}/look.py", "--", out, f"{ROOT}/art/tmp/mesh/{n}.jpg"], log)
    if not o.get("keep") and not o.get("fetched"): os.remove(dump)
    line = f"{time.strftime('%H:%M')} {n} {e} " + " ".join(f"{a} {b['s']}s/{b['gb']}GB" for a, b in t.items()) + " " + " ".join(re.findall(r"CLEAN .*", open(log).read())[-1:])
    print(line, flush=True); open(f"{TMP}/times.txt", "a").write(line + "\n")
if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("src", nargs="?"); p.add_argument("out", nargs="?"); p.add_argument("--batch", action="store_true"); p.add_argument("--only"); p.add_argument("--watch", action="store_true")
    for a, k in dict(res=int, seed=int, steps=int, faces=int, atlas=int, height=float, length=float, yaw=float, pitch=float, axis=str, engine=str).items(): p.add_argument("--" + a, type=k)
    p.add_argument("--one", action="store_true"); p.add_argument("--raw", action="store_true"); p.add_argument("--fetched", action="store_true"); p.add_argument("--keep", action="store_true"); p.add_argument("--again", action="store_true"); A = p.parse_args(); given = {k: v for k, v in vars(A).items() if v not in (None, False) and k not in ("src", "out", "batch", "only", "watch", "one")}
    if not A.batch: make(os.path.abspath(A.src), os.path.abspath(A.out), given); sys.exit()
    J = A.src or f"{HERE}/jobs.json"; bad = {}
    while True:
        jobs = json.load(open(J)); d = jobs["defaults"]; left = waiting = 0
        for j in jobs["jobs"]:
            if A.only and j["id"] not in A.only.split(","): continue
            src, out = f"{ROOT}/art/raw/{j['kind']}/{j['id']}.png", f"{ROOT}/art/mesh/{j['kind']}/{j['id']}.glb"
            pre = f"{ROOT}/art/meshraw/{j['kind']}/{j['id']}.glb"; src = pre if A.fetched else src
            if os.path.exists(pre if A.raw else out) or bad.get(j["id"], 0) > 1 or j.get("skip"): continue
            if not os.path.exists(src): waiting += 1; continue
            left += 1
            try: make(src, out, {**d[j["kind"]], **j, **given})
            except Exception as e: bad[j["id"]] = bad.get(j["id"], 0) + 1; print(j["id"], "FAILED", e, flush=True)
            break                                                         # back to the top: something more important may have arrived
        if A.one: break
        if not left:
            if not (A.watch and waiting): break
            time.sleep(20)
