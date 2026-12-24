"""Cuts a subject off a plain grey studio background. matte.py in.png out.png  -> RGBA. Seconds, no model.
The background is a smooth surface fitted to the picture's edge; what differs from it, and is not a soft shadow on it, is the subject."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as N
im = Image.open(sys.argv[1]).convert("RGB"); A = np.asarray(im).astype(np.float32) / 255; h, w, _ = A.shape
y, x = np.mgrid[0:h, 0:w].astype(np.float32); y = y / h * 2 - 1; x = x / w * 2 - 1; F = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y, y ** 3, x * x * y], -1)
edge = np.zeros((h, w), bool); b = int(w * .05); edge[:b] = edge[:, :b] = edge[:, -b:] = True; edge[-b // 3:] = True; m = edge.copy()
for _ in range(6):
    C = np.linalg.lstsq(F[m], A[m], rcond=None)[0]; G = np.clip(F @ C, .02, 1); d = np.abs(A - G).max(-1); m = edge & (d < max(.02, np.percentile(d[edge], 60) * 1.5))
L, Lg = A.mean(-1), G.mean(-1); k = L / Lg; chroma = np.abs(A / np.maximum(L, .02)[..., None] - G / Lg[..., None]).max(-1); noise = max(.012, float(np.std((A - G)[m])))
tex = N.gaussian_filter(np.abs(L - N.gaussian_filter(L, 2.5)), 2)                                    # cloth has texture, a shadow on the floor has none
bg = (np.abs(k - 1) < .05 + 2 * noise) & (chroma < .05); low = y > .55; bg |= low & (k < 1.02) & (k > .42) & (chroma < .075) & (tex < .006)
bg = N.binary_opening(bg, iterations=1); lab, n = N.label(bg); on = np.unique(np.concatenate([lab[0], lab[:, 0], lab[:, -1], lab[-1]])); out = np.isin(lab, on[on > 0]); size = N.sum(bg, lab, range(1, n + 1)); out |= np.isin(lab, 1 + np.nonzero(np.array(size) > h * w * .0006)[0])   # also the gaps between arm and body
fg = N.binary_opening(~out, iterations=2); lab, n = N.label(fg); s = N.sum(fg, lab, range(1, n + 1)); fg = lab == 1 + int(np.argmax(s)); fg = N.binary_closing(fg, iterations=3) | fg
a = np.clip(N.gaussian_filter(N.binary_erosion(fg, iterations=1).astype(np.float32), 1.0) * 1.15, 0, 1); inner = N.binary_erosion(fg, iterations=3); ix = N.distance_transform_edt(~inner, return_distances=False, return_indices=True)
rgb = np.where((a < .98)[..., None] & fg[..., None] | ~fg[..., None], A[ix[0], ix[1]], A)             # edge pixels take the colour just inside, so no grey fringe is baked in
Image.fromarray((np.dstack([rgb, a]) * 255).round().astype(np.uint8)).save(sys.argv[2]); print(f"matte {fg.mean():.3f} of the picture, noise {noise:.3f}")
