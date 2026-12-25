"""The pictures of the library's own scenes. tools/gpu.sh ~/.local/share/uv/tools/mflux/bin/python tools/make_frame_art.py [only,these]   -> art/raw/frame/<pic>.png; tools/pack_frame.py makes them small."""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = json.load(open(f"{ROOT}/content/frame.json"))["pics"]; only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else None
STYLE = "Photorealistic film still, 35mm vintage cinema lens, warm lamplight against dusk blue, deep but readable shadows, quiet and homely, a small-town American library in no particular year. Nobody in the picture. No readable words. Fine film grain."
from mflux.models.flux2.variants import Flux2KleinEdit
from mflux.models.flux2.variants.txt2img.flux2_klein import Flux2Klein
import mlx.core as mx
mx.set_cache_limit(1_000_000_000); m = None; os.makedirs(f"{ROOT}/art/raw/frame", exist_ok=True); SEED = json.load(open(f"{ROOT}/art/seeds.json")) if os.path.exists(f"{ROOT}/art/seeds.json") else {}
for k, v in P.items():
    out = f"{ROOT}/art/raw/frame/{k}.png"
    if only and k not in only or not only and os.path.exists(out): continue
    if m is None: m = Flux2KleinEdit(model_path="mflux-community/flux2-klein-4b-mflux-q4"); m.__class__ = Flux2Klein
    t = time.time(); i = m.generate_image(seed=SEED.get("frame/" + k, 1), prompt=f"{v}. {STYLE}", width=1280, height=720, num_inference_steps=4); (i.image if hasattr(i, "image") else i).save(out); print(k, f"{time.time() - t:.0f}s", flush=True)
