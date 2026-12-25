"""Speaks every line. Each character's voice is designed once from its description, then cloned for every line so it stays the same.
  tools/gpu.sh .venv/bin/python tools/make_voices.py shepherd [--design] [--only text-fragment] [--force] [--limit 40]
References: art/voices/<story>/<who>[.mood].wav (jesus and narr are shared: art/voices/<who>.wav). Lines: public/stories/<id>/v/<hash>.mp3
"""
import argparse, glob, hashlib, json, os, re, subprocess, sys, time
import numpy as np, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument("story"); ap.add_argument("--design", action="store_true"); ap.add_argument("--only", default=""); ap.add_argument("--force", action="store_true"); ap.add_argument("--limit", type=int, default=45); ap.add_argument("--redo", default="")
a = ap.parse_args()
S = [s for s in (json.load(open(p)) for p in [*sorted(glob.glob(f"{ROOT}/content/stories/*.json")), f"{ROOT}/content/frame.json"]) if s["id"] == a.story][0]; sid = S["id"]
if "scenes" in S: S["beats"] = [b for c in S["scenes"].values() for b in c["beats"]]   # the people of the library
OUT = f"{ROOT}/public/frame/v" if sid == "frame" else f"{ROOT}/public/stories/{sid}/v"
SAMPLE = "I remember that night. The wind had dropped, and nobody said a word. Then, all at once, we heard it. Can you believe that? I still think about it."
MOODS = {"shout": "shouting loudly, urgent, at the top of the voice", "whisper": "whispering very quietly, tense, breathy", "weep": "close to tears, voice breaking", "joy": "overjoyed, laughing as they speak", "far": "", "afraid": "frightened, breathless"}
SHARED = {"jesus", "narr", "mary", "joseph"}   # one voice in every story
def key(who, text, mood): return hashlib.sha1(f"{who}|{S['cast'][who]['voice']}|{text}|{mood or ''}".encode()).hexdigest()[:12]
def lines(bs):
    for b in bs:
        if b["t"] in ("say", "narr", "think"): yield ("narr" if b["t"] == "narr" else "you" if b["t"] == "think" else b["who"]), b["text"], b.get("mood")
        for o in b.get("options", []): yield from lines(o.get("beats", []))
        for s in b.get("spots", []):
            if s.get("text"): yield "you", s["text"], None
            yield from lines(s.get("beats", []))
L = list(dict.fromkeys(lines(S["beats"])))
def ref(who, mood):
    m = mood if mood and MOODS.get(mood) else ""; d = f"{ROOT}/art/voices" if who in SHARED else f"{ROOT}/art/voices/{sid}"; return f"{d}/{who}{'.' + m if m else ''}.wav"
_m = {}
def load(kind):
    if kind not in _m:
        _m.clear(); from mlx_audio.tts.utils import load_model
        _m[kind] = load_model(f"mlx-community/Qwen3-TTS-12Hz-1.7B-{kind}-8bit")
    return _m[kind]
import mlx.core as mx
def trim(x, sr):
    x = np.asarray(x, np.float32).reshape(-1); e = np.convolve(np.abs(x), np.ones(480) / 480, "same"); i = np.where(e > .006)[0]
    if not len(i): return x
    x = x[max(0, i[0] - int(.04 * sr)): i[-1] + int(.16 * sr)].copy(); n = int(.012 * sr); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); return x
def level(x, t=.085):
    v = x[np.abs(x) > .01]; r = np.sqrt((v ** 2).mean()) if len(v) else 1; return np.tanh(x * t / r * 1.0) * .98

for who, mood in dict.fromkeys((w, m if m and MOODS.get(m) else None) for w, _, m in L):
    p = ref(who, mood)
    if os.path.exists(p) and not (a.design and who not in SHARED): continue
    os.makedirs(os.path.dirname(p), exist_ok=True); t = time.time(); d = S["cast"][who]["voice"] + (f". Right now: {MOODS[mood]}" if mood else "")
    mx.random.seed(int(hashlib.sha1((who + sid + (mood or "")).encode()).hexdigest()[:6], 16))
    r = list(load("VoiceDesign").generate_voice_design(text=SAMPLE, language="English", instruct=d)); x = level(trim(np.concatenate([np.asarray(q.audio).reshape(-1) for q in r]), 24000))
    sf.write(p, x, 24000); print(f"voice {who} {mood or ''} {len(x)/24000:.1f}s in {time.time()-t:.0f}s", flush=True)

os.makedirs(OUT, exist_ok=True); made = 0
for who, text, mood in L:
    out = f"{OUT}/{key(who, text, mood)}.mp3"; redo = (a.redo and a.redo in text)
    if a.only and a.only not in text: continue
    if os.path.exists(out) and not a.force and not redo: continue
    if made >= a.limit: print("limit reached"); sys.exit(3)
    t = time.time(); words = len(text.split()); best = None
    say = re.sub(r"[“”]", '"', text).replace("’", "'").replace("‘", "'").replace("LORD", "Lord")
    for k in range(3):                                   # a take whose length makes no sense for the words is thrown away
        mx.random.seed(1000 * k + (int(time.time()) if redo else len(text)))
        r = list(load("Base").generate(text=say, ref_audio=ref(who, mood), ref_text=SAMPLE, lang_code="english", max_tokens=int(120 + words * 14)))
        x = trim(np.concatenate([np.asarray(q.audio).reshape(-1) for q in r]), 24000); wps = words / (len(x) / 24000); bad = 0 if 1.3 <= wps <= 4.6 else abs(np.log(wps / 2.5)) + (0 if words > 2 else -1)
        if best is None or bad < best[0]: best = (bad, x, wps)
        if bad <= 0: break
    x = level(best[1]); sf.write(f"{ROOT}/art/line.tmp.wav", x, 24000)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{ROOT}/art/line.tmp.wav", "-ar", "44100", "-b:a", "72k", out], check=True); made += 1
    print(f"{who:9s} {len(x)/24000:4.1f}s {best[2]:.1f}w/s {time.time()-t:.0f}s  {text[:60]}", flush=True)
print("done", made)
