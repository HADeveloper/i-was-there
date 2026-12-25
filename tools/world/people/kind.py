"""The same people in a kinder hour: brows at rest, eyes warm, the start of a smile. The old portraits all scowled, and paint cannot be unfrowned at run time.
  tools/gpu.sh ~/.local/share/uv/tools/mflux/bin/python tools/world/people/kind.py joseph mattan ...   (first, with the people tools' python: kind.py --boxes joseph mattan ...)   -> art/raw/kind/<id>.png (look at it, then keep it with: tools/world/people/kind.py --keep joseph)"""
import sys, os, time, shutil
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); F, OUT, OLD = f'{R}/art/raw/figures', f'{R}/art/raw/kind', f'{R}/art/raw/stern'; [os.makedirs(d, exist_ok=True) for d in (OUT, OLD)]
ASK = "Edit image 1. Only the expression changes: the same person, the same age, face shape, skin, hair, beard, head covering and clothes, now looks warm, gentle and kind. The forehead is smooth and relaxed with no frown lines between the eyebrows, the eyebrows are relaxed and slightly raised at their inner ends, the eyes are soft and friendly with normal relaxed eyelids, the mouth is closed with a small gentle smile, the corners of the lips turned slightly up. The skin keeps exactly the same deep brown Middle Eastern colour, sun-weathered texture, wrinkles and age. The head stays perfectly upright, facing the camera straight on. The framing, light and plain grey backdrop stay exactly the same."
OLDER = ' This is a very old person of eighty: keep the deep crow\'s feet around the eyes, the thin lined cheeks, the horizontal lines on the forehead and the brown weathered skin; only the scowl is gone.'
SMOOTH = ('mary', 'elizabeth', 'tirzah', 'woman_a', 'woman_b', 'angel')
MORE = {'zechariah': OLDER, 'elizabeth': OLDER, 'ardavan': OLDER, 'woman_b': OLDER, 'mattan': ' Keep the lined, sun-browned face of a man of sixty who has lived outdoors.', 'tirzah': ' Keep the lined face of a woman of sixty.', 'angel': ' His face is calm, joyful and serene.', 'priest': ' His face is calm and dignified, with only a hint of a smile.', 'guard': ' His face is calm and neutral, not smiling.', 'susa_guard': ' His face is calm and neutral, not smiling.', 'harbonah': ' He has no beard and no moustache: his chin is clean-shaven. His face is calm and dignified, with only a hint of a smile.'}
if sys.argv[1] == '--boxes':   # where each head is (run with the people tools' python): only the head is redrawn, so the face gets all the detail
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import head, json, numpy as np; B = {}
    for i in sys.argv[2:]:
        im = Image.open(f'{OLD}/{i}_face.png' if os.path.exists(f'{OLD}/{i}_face.png') else f'{F}/{i}_face.png').convert('RGB'); P = head.landmarks(im)[:, :2]; c = (P[10] + P[152]) / 2; fh = float(np.linalg.norm(P[10] - P[152])); s = int(min(fh * 1.9, *im.size)); x, y = [int(np.clip(v - s / 2, 0, m - s)) for v, m in zip(c, im.size)]; B[i] = [x, y, s]
    p = f'{OUT}/boxes.json'; json.dump({**(json.load(open(p)) if os.path.exists(p) else {}), **B}, open(p, 'w')); print(B); sys.exit()
def put(i):
    """Sets the new head back in the old picture, with the old picture's colour of skin: the redraw makes everyone paler."""
    import json, numpy as np; from scipy.ndimage import gaussian_filter as G
    im = Image.open(f'{OLD}/{i}_face.png' if os.path.exists(f'{OLD}/{i}_face.png') else f'{F}/{i}_face.png').convert('RGB'); x, y, s = json.load(open(f'{OUT}/boxes.json'))[i]; a = np.asarray(im.crop((x, y, x + s, y + s)), float) / 255; b = np.asarray(Image.open(f'{OUT}/{i}.head.png').convert('RGB').resize((s, s), 3), float) / 255
    skin = lambda c: np.clip(((c.max(-1) - c.min(-1)) / (c.max(-1) + .01) - .22) / .12, 0, 1) * (c[..., 0] > c[..., 2] + .05) * (c.max(-1) > .28)
    yy, xx = np.mgrid[0:s, 0:s] / s; face = np.clip((1 - np.hypot((xx - .5) / .27, (yy - .47) / .34)) / .15, 0, 1); wa, wb = skin(a) * face, skin(b) * face; ma, mb = [(c ** 2.2 * w[..., None]).sum((0, 1)) / w.sum() for c, w in ((a, wa), (b, wb))]; k = (ma / mb) ** .85; print(i, 'skin gain', k.round(2))
    out = np.exp(-(np.hypot((xx - .5) / .36, (yy - .5) / .48)) ** 8); w = (G(skin(b), s * .006) * out)[..., None]; b = np.clip(b ** 2.2 * (1 + (k - 1) * w), 0, 1) ** (1 / 2.2); e = max(8, s // 14); m = np.zeros((s, s)); m[e:-e, e:-e] = 1; m = G(m, e / 2.5)[..., None]
    o = np.asarray(im, float) / 255; o[y:y + s, x:x + s] = a * (1 - m) + b * m; Image.fromarray((o * 255 + .5).astype(np.uint8)).save(f'{OUT}/{i}.png')
if sys.argv[1] == '--keep':
    for i in sys.argv[2:]:
        if not os.path.exists(f'{OLD}/{i}_face.png'): shutil.copy2(f'{F}/{i}_face.png', f'{OLD}/{i}_face.png')
        put(i); shutil.copy2(f'{OUT}/{i}.png', f'{F}/{i}_face.png'); print('kept', i)
    sys.exit()
from mflux.models.flux2.variants import Flux2KleinEdit
import mlx.core as mx
import json; from PIL import ImageFilter; BOX = json.load(open(f'{OUT}/boxes.json')); N = 640
mx.set_cache_limit(1_000_000_000); m = Flux2KleinEdit(model_path='mflux-community/flux2-klein-4b-mflux-q4')
for i in sys.argv[1:]:
    src = f'{OLD}/{i}_face.png' if os.path.exists(f'{OLD}/{i}_face.png') else f'{F}/{i}_face.png'; im = Image.open(src).convert('RGB'); x, y, s = BOX[i]; ref = f'{OUT}/{i}.ref.png'; im.crop((x, y, x + s, y + s)).resize((N, N), 3).save(ref)
    t = time.time(); r = m.generate_image(seed=int(os.environ.get('SEED', 1)), prompt=(ASK if i not in SMOOTH else ASK.replace('hair, beard,', 'hair,').replace('the same person', 'the same woman, with a smooth face,' if i != 'angel' else 'the same clean-shaven young man') + (' She has no beard and no moustache.' if i != 'angel' else '')) + MORE.get(i, ''), width=N, height=N, num_inference_steps=4, image_paths=[ref]); new = (r.image if hasattr(r, 'image') else r).convert('RGB'); new.save(f'{OUT}/{i}.head.png')
    e = max(8, s // 14); mask = Image.new('L', (s, s), 0); mask.paste(255, (e, e, s - e, s - e)); im.paste(new.resize((s, s), 3), (x, y), mask.filter(ImageFilter.GaussianBlur(e / 2.5))); im.save(f'{OUT}/{i}.png'); print(i, f'{time.time() - t:.0f}s', flush=True)
