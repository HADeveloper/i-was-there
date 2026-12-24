"""Transcribes every voice line and compares it with the script, so misread or cut-off lines are found without listening to all of them.
  tools/gpu.sh .venv/bin/python tools/check_voices.py shepherd [more stories]     Results are kept in art/voice_check.json; only new files are read."""
import glob, hashlib, json, os, re, sys, difflib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from mlx_audio.stt.utils import load_model
M = None; P = f"{ROOT}/art/voice_check.json"; seen = json.load(open(P)) if os.path.exists(P) else {}
def lines(bs):
    for b in bs:
        if b["t"] in ("say", "narr", "think"): yield ("narr" if b["t"] == "narr" else "you" if b["t"] == "think" else b["who"]), b["text"], b.get("mood")
        for o in b.get("options", []): yield from lines(o.get("beats", []))
        for s in b.get("spots", []):
            if s.get("text"): yield "you", s["text"], None
            yield from lines(s.get("beats", []))
norm = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower().replace("’", "").replace("'", "").replace("-", " ").replace("—", " ")).split()
bad = 0
for sid in sys.argv[1:]:
    S = next(j for j in (json.load(open(f)) for f in glob.glob(f"{ROOT}/content/stories/*.json")) if j["id"] == sid); n = miss = 0
    for who, text, mood in dict.fromkeys(lines(S["beats"])):
        k = hashlib.sha1(f"{who}|{S['cast'][who]['voice']}|{text}|{mood or ''}".encode()).hexdigest()[:12]; f = f"{ROOT}/public/stories/{sid}/v/{k}.mp3"
        if not os.path.exists(f): miss += 1; continue
        n += 1; tag = f"{sid}/{k}:{os.path.getsize(f)}"
        if tag not in seen: M = M or load_model("mlx-community/parakeet-tdt-0.6b-v3"); seen[tag] = M.generate(f).text.strip()
        a, b = norm(text), norm(seen[tag]); r = difflib.SequenceMatcher(None, "".join(a), "".join(b)).ratio()
        if r < .86: bad += 1; print(f"  {r:.2f} {sid} {who} {k}\n       script: {text}\n       heard:  {seen[tag]}", flush=True)
    print(f"{sid}: {n} lines heard, {miss} not made yet", flush=True); json.dump(seen, open(P, "w"))
print("suspicious lines:", bad)
