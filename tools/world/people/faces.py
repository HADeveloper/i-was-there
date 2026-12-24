"""Close pictures of one face for the talking heads: neutral, mouth open, mouth round, eyes shut, all in the same place. Through the GPU queue:
  tools/gpu.sh ~/.local/share/uv/tools/mflux/bin/python tools/world/people/faces.py mary=art/raw/figures/mary.png ...
A full figure is cropped to its head first, so the face is the one on the body. Results: art/cast/faces/<id>.{n,a,o,s}.png, 1024 square."""
import sys, os, time
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); OUT = f"{ROOT}/art/cast/faces"; os.makedirs(OUT, exist_ok=True)
ASK = {
 "n": "Edit image 1 into a sharp close-up studio photograph of the same person's head, the same face, age, hair, beard and head covering. The head is perfectly upright and symmetrical, facing the camera straight on, and fills most of the frame from the top of the head to below the chin. Neutral calm face, mouth closed, lips together, both eyes open and looking straight into the camera. Soft even light from the front with no hard shadows, plain mid-grey backdrop, natural skin texture, very sharp focus.",
 "a": "Edit image 1. Only the mouth changes: the person is saying a clear 'ah', the jaw is lowered and the mouth is open, showing the lower edge of the upper teeth and a dark mouth inside. Everything else, the head position, eyes, hair, clothes, light and framing, stays exactly the same.",
 "o": "Edit image 1. Only the mouth changes: the person is saying a clear 'oh', the lips are pushed forward and rounded with a small round opening. Everything else, the head position, eyes, hair, clothes, light and framing, stays exactly the same.",
 "s": "Edit image 1. Only the eyes change: both eyes are gently closed, the upper eyelids are fully down over the eyes. Everything else, the head position, mouth, hair, clothes, light and framing, stays exactly the same."}
if __name__ == "__main__":
    from mflux.models.flux2.variants import Flux2KleinEdit
    import mlx.core as mx
    m = None
    for arg in sys.argv[1:]:
        who, src = arg.split("="); kinds = who.split(":")[1] if ":" in who else "naos"; who = who.split(":")[0]
        for k in kinds:
            out = f"{OUT}/{who}.{k}.png"
            if os.path.exists(out): continue
            if m is None: mx.set_cache_limit(1_000_000_000); m = Flux2KleinEdit(model_path="mflux-community/flux2-klein-4b-mflux-q4")
            if k == "n":
                im = Image.open(src).convert("RGB"); w, h = im.size
                if h > w * 1.2:   # a full figure: the head is in the top fifth, in the middle
                    s = int(h * .21); im = im.crop((w // 2 - s // 2, int(h * .015), w // 2 + s - s // 2, int(h * .015) + s))
                ref = f"{OUT}/{who}.ref.png"; im.resize((1024, 1024), 3).save(ref)
            else: ref = f"{OUT}/{who}.n.png"
            t = time.time(); r = m.generate_image(seed=int(os.environ.get("SEED", 1)), prompt=ASK[k], width=1024, height=1024, num_inference_steps=4, image_paths=[ref]); (r.image if hasattr(r, "image") else r).save(out); print(who, k, f"{time.time()-t:.0f}s", flush=True)
