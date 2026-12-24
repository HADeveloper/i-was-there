"""Builds public/stories/<id>/story.json (positions and voice files filled in), covers and public/stories/index.json."""
import glob, hashlib, json, os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); idx = []
COVER = json.load(open(f"{ROOT}/art/covers.json")) if os.path.exists(f"{ROOT}/art/covers.json") else {}
def rd(p): return json.load(open(p)) if os.path.exists(p) else {}
for f in sorted(glob.glob(f"{ROOT}/content/stories/*.json")):
    S = json.load(open(f)); sid = S["id"]; out = f"{ROOT}/public/stories/{sid}"; os.makedirs(out, exist_ok=True)
    auto, hand = rd(f"{ROOT}/art/spots/{sid}.auto.json"), rd(f"{ROOT}/art/spots/{sid}.json"); miss = {"spot": 0, "voice": 0, "shot": 0}
    def place(b, shot):
        h = hand.get(shot, {}).get(b["at"]) or auto.get(shot, {}).get(b["at"], {}).get("xy")
        if h: b["xy"] = [min(.95, max(.05, h[0])), min(.93, max(.06, h[1]))]
        else: miss["spot"] += 1
    def voice(b, who):
        k = hashlib.sha1(f"{who}|{S['cast'][who]['voice']}|{b['text']}|{b.get('mood') or ''}".encode()).hexdigest()[:12]; p = f"stories/{sid}/v/{k}.mp3"
        if os.path.exists(f"{ROOT}/public/{p}"): b["a"] = p
        else: miss["voice"] += 1
    def walk(bs, cur):
        for b in bs:
            if b["t"] == "shot": cur = b["to"]
            if b["t"] in ("say", "narr", "think"): voice(b, "narr" if b["t"] == "narr" else "you" if b["t"] == "think" else b["who"])
            if b.get("at"): place(b, cur)
            for s in b.get("spots", []):
                place(s, cur)
                walk(s.get("beats", []), cur)
            for o in b.get("options", []): walk(o.get("beats", []), cur)
            if b["t"] in ("walk", "act") and b.get("to"): cur = b["to"]
        return cur
    walk(S["beats"], None)
    for c in S["cast"].values(): c.pop("voice", None); c.pop("look", None)
    mouths = rd(f"{ROOT}/art/mouths/{sid}.json")
    for k, s in S["shots"].items():
        s.pop("prompt", None); s.pop("edit", None); s.pop("cast", None)
        if k in mouths: s["mouth"] = mouths[k]
        if not os.path.exists(f"{out}/{k}.m.png"): miss["shot"] += 1
    json.dump(S, open(f"{out}/story.json", "w"), ensure_ascii=False, separators=(",", ":"))
    ck = COVER.get(sid) or next((k for k in S["shots"] if os.path.exists(f"{out}/{k}.jpg")), None)
    key = f"{ROOT}/art/keys/{sid}.jpg"  # a picture taken inside the 3D story wins
    if os.path.exists(key): Image.open(key).convert("RGB").resize((960, 540), Image.LANCZOS).save(f"{out}/cover.jpg", quality=85)
    elif ck and os.path.exists(f"{out}/{ck}.jpg"): Image.open(f"{out}/{ck}.jpg").resize((960, 540), Image.LANCZOS).save(f"{out}/cover.jpg", quality=84)
    world = os.path.exists(f"{ROOT}/content/world/{sid}.json"); ready = miss["voice"] == 0 if world else miss["shot"] == 0; idx.append({"id": sid, "order": S["order"], "title": S["title"], "ref": S["ref"], "roleLine": S["role"]["line"], "blurb": S["blurb"], "cover": f"stories/{sid}/cover.jpg", "ready": ready})
    print(f"{sid:9s} missing: {miss['shot']} pictures, {miss['voice']} voices, {miss['spot']} positions")
# A book made of several chapters takes its chapters' place on the shelf; only finished chapters are offered.
for bid, B in rd(f"{ROOT}/content/books.json").items():
    ch = [next((x for x in idx if x["id"] == p), None) for p in B["parts"]]; idx = [x for x in idx if x["id"] not in B["parts"]]
    parts = [{k: c[k] for k in ("id", "title", "ref", "roleLine", "ready")} for c in ch if c]; cs, ck = B["cover"].split("/"); src = next((k for k in (f"{ROOT}/art/keys/{cs}.jpg", f"{ROOT}/public/stories/{cs}/{ck}.jpg") if os.path.exists(k)), "")
    if os.path.exists(src): Image.open(src).resize((960, 540), Image.LANCZOS).save(f"{ROOT}/public/stories/{bid}.jpg", quality=84)
    idx.append({"id": bid, **{k: B[k] for k in ("order", "title", "ref", "read", "roleLine", "blurb")}, "cover": f"stories/{bid}.jpg", "ready": any(c["ready"] for c in parts), "parts": parts})
json.dump(sorted(idx, key=lambda x: x["order"]), open(f"{ROOT}/public/stories/index.json", "w"), ensure_ascii=False, indent=1)
