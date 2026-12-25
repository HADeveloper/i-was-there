"""Writes public/frame/frame.json (each line with its voice file and length) and the small pictures. .venv/bin/python tools/pack_frame.py"""
import hashlib, json, os, subprocess
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = json.load(open(f"{R}/content/frame.json")); O = f"{R}/public/frame"; os.makedirs(O + "/v", exist_ok=True); miss, used = [], set()
def walk(bs):
    for b in bs:
        if b["t"] == "say":
            k = hashlib.sha1(f"{b['who']}|{S['cast'][b['who']]['voice']}|{b['text']}|{b.get('mood') or ''}".encode()).hexdigest()[:12]
            if os.path.exists(f"{O}/v/{k}.mp3"): b["v"] = k; used.add(k + ".mp3")
            else: miss.append(b["text"][:50])
        for o in b.get("options", []): walk(o.get("beats", []))
for c in S["scenes"].values(): walk(c["beats"])
for k in S["pics"]:
    p = f"{R}/art/raw/frame/{k}.png"
    if os.path.exists(p): Image.open(p).convert("RGB").resize((1280, 720), Image.LANCZOS).save(f"{O}/{k}.webp", quality=74, method=6)
    else: miss.append("picture " + k)
json.dump({"cast": {k: v["name"] for k, v in S["cast"].items()}, "scenes": S["scenes"]}, open(f"{O}/frame.json", "w"), ensure_ascii=False, separators=(",", ":"))
old = [f for f in os.listdir(O + "/v") if f not in used]; print("lines", len(used), "missing", miss, "unused voices", len(old))
