"""Makes the pictures. Run with the mflux tool's Python, through the GPU queue:
  tools/gpu.sh ~/.local/share/uv/tools/mflux/bin/python tools/make_art.py shepherd [--only hill,fold] [--force] [--seed 7] [--limit 6]
Portraits go to art/cast/<story>/<who>.png (jesus is shared: art/cast/jesus.png), shots to art/raw/<story>/<shot>.png.
A picture is remade only when its prompt, seed or parents change. art/seeds.json holds chosen seeds: {"shepherd/hill": 12}.
"""
import argparse, glob, hashlib, json, os, re, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE = ("Photorealistic documentary-style film photograph, 35mm vintage cinema lens, natural light from one real source, "
  "deep but readable shadows, muted earth palette. The ancient Near East: everyone wears plain rectangular tunics and wrapped cloaks of coarse handwoven wool or linen, "
  "sleeveless or loose, belted with cord, with loosely wrapped cloth on the head; long uncombed dark hair; weathered Levantine faces with natural skin texture; "
  "bare arms, sandals, dust. Everything is handmade from stone, clay, wood, leather and cloth. Unposed, fine film grain.")
# The clothing rule is for people only: given to a picture of sheep, it put headcloths on the sheep.
PLACE = ("Photorealistic documentary-style film photograph, 35mm vintage cinema lens, natural light from one real source, deep but readable shadows, muted earth palette. "
  "The ancient Near East; everything is handmade from stone, clay, wood, leather and cloth. No people. Unposed, fine film grain.")
ACTOR = ("Photorealistic full-length reference photograph for a film's visual effects team: the whole subject from top to toe inside the frame with a little space all round, "
  "seamless plain mid-grey studio backdrop and floor, soft even light from the front, no hard shadows, sharp natural detail, camera at chest height.")
PEOPLE = re.compile(r"\b(m[ae]n|wom[ae]n|boys?|girls?|child(ren)?|baby|people|crowd|soldiers?|villagers?|shepherds?|figures?|hands?|forearms?|faces?|priests?|guests?|servants?|kings?|queen|sailors?|friends?|guards?|attendants?|fam(ily|ilies)|travell?ers?|portrait|army|riders?|disciples?)\b", re.I)
W, H = 1280, 720

ap = argparse.ArgumentParser()
ap.add_argument("story"); ap.add_argument("--only", default=""); ap.add_argument("--force", action="store_true")
ap.add_argument("--seed", type=int); ap.add_argument("--limit", type=int, default=99); ap.add_argument("--variants", type=int, default=0)
a = ap.parse_args()
f = [p for p in glob.glob(f"{ROOT}/content/stories/*.json") + glob.glob(f"{ROOT}/content/actors/*.json") if json.load(open(p))["id"] == a.story][0]
S = json.load(open(f)); sid = S["id"]
seeds_p = f"{ROOT}/art/seeds.json"; seeds = json.load(open(seeds_p)) if os.path.exists(seeds_p) else {}
only = set(filter(None, a.only.split(",")))
hash_ = lambda *x: hashlib.sha1("|".join(map(str, x)).encode()).hexdigest()[:12]
fhash = lambda p: hashlib.sha1(open(p, "rb").read()).hexdigest()[:12]
def cast_path(w): return f"{ROOT}/art/cast/jesus.png" if w == "jesus" else f"{ROOT}/art/cast/{sid}/{w}.png"

_m = None
def model():
    global _m
    if _m is None:
        from mflux.models.flux2.variants import Flux2KleinEdit
        import mlx.core as mx
        mx.set_cache_limit(1_000_000_000)
        _m = Flux2KleinEdit(model_path="mflux-community/flux2-klein-4b-mflux-q4")
    return _m

made = 0
def make(key, out, prompt, refs, w, h):
    global made
    seed = a.seed if a.seed is not None else seeds.get(key, 1)
    sig = hash_(prompt, seed, w, h, *[fhash(r) for r in refs]); side = out + ".sig"
    if not a.force and not a.variants and os.path.exists(out) and os.path.exists(side) and open(side).read() == sig: return
    if made >= a.limit: print("limit reached; run again for the rest"); sys.exit(3)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for i in range(max(1, a.variants)):
        s = seed + i; t = time.time()
        o = out if not a.variants else out.replace(".png", f".s{s}.png").replace("/art/", "/art/tmp/")
        os.makedirs(os.path.dirname(o), exist_ok=True)
        from mflux.models.flux2.variants import Flux2KleinEdit
        from mflux.models.flux2.variants.txt2img.flux2_klein import Flux2Klein
        m = model(); m.__class__ = Flux2KleinEdit if refs else Flux2Klein  # same weights, two pipelines
        img = m.generate_image(seed=s, prompt=prompt, width=w, height=h, num_inference_steps=4, **({"image_paths": refs} if refs else {}))
        (img.image if hasattr(img, "image") else img).save(o)
        if not a.variants: open(side, "w").write(sig)
        made += 1; print(f"{key} seed {s} {time.time()-t:.0f}s -> {o}", flush=True)

for w, c in S["cast"].items():
    if c.get("look") and any(w in s.get("cast", []) for k, s in S["shots"].items() if not only or k in only or f"cast:{w}" in only) and (not only or f"cast:{w}" in only or not os.path.exists(cast_path(w))):
        make("jesus" if w == "jesus" else f"{sid}/cast/{w}", cast_path(w),
             f"Head and shoulders portrait photograph of {c['look']}. Facing the camera, relaxed calm face, soft overcast daylight, plain mud-plaster wall behind. {STYLE}", [], 512, 512)

done = set()
def shot(k):
    if k in done: return
    done.add(k); s = S["shots"][k]; refs = []; parts = []
    if s.get("from"):
        shot(s["from"]); refs.append(f"{ROOT}/art/raw/{sid}/{s['from']}.png")
        parts.append("Edit image 1. " + s["edit"] + " Keep the same camera position, framing and place as image 1.")
    else: parts.append(s["prompt"][0].upper() + s["prompt"][1:] + ".")
    for w in s.get("cast", []):
        if S["cast"][w].get("look"):
            refs.append(cast_path(w)); parts.append(f"The person in image {len(refs)} appears in the scene with the same face: {S['cast'][w]['look']}.")
    if s.get("plain"): pass  # textures and other pictures that bring their whole prompt
    else: parts.append(ACTOR if s.get("actor") else STYLE if s.get("cast") or s.get("from") or PEOPLE.search(s.get("prompt", "")) else PLACE)
    if only and k not in only: return
    make(f"{sid}/{k}", f"{ROOT}/art/raw/{sid}/{k}.png", " ".join(parts), refs, *s.get("size", (W, H)))
for k in S["shots"]: shot(k)
print("done", made)
