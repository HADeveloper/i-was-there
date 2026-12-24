"""helpers shared by textures.py and paint.py"""
import numpy as np, cv2
R = np.random.default_rng(5)
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT)
def wb(a, s): p = int(3 * s) + 1; return cv2.GaussianBlur(np.pad(a, [(p, p)] * 2 + [(0, 0)] * (a.ndim - 2), mode="wrap"), (0, 0), s)[p:-p, p:-p]
lum = lambda a: a @ np.array([.3, .59, .11], np.float32)
def noise(h, w, s): n = blur(R.random((h, w)).astype(np.float32), s); return (n - n.min()) / np.ptp(n)
def flat(a, s=150, k=.85): b = blur(a, s); return np.clip(a * (1 - k + k * b.mean((0, 1)) / np.maximum(b, .02)), 0, 1)
def seamless(a, o=170):
    o = min(o, min(a.shape[:2]) // 5)
    for ax in (0, 1):      # cut the join along dark gaps: take whichever picture is wanted by a noisy, low-cost path
        a = np.swapaxes(a, 0, ax); n = a.shape[0] - o; A, B = a[:o], a[n:n + o]; cost = np.abs(blur(A, 2) - blur(B, 2)).sum(-1) + .02; c = cost.copy()
        for x in range(1, c.shape[1]): q = c[:, x - 1]; c[:, x] += np.minimum(q, np.minimum(np.r_[9e9, q[:-1]], np.r_[q[1:], 9e9]))
        y = int(np.argmin(c[8:-8, -1])) + 8; cut = np.zeros(c.shape[1], int)
        for x in range(c.shape[1] - 1, -1, -1): cut[x] = y; lo = max(y - 1, 0); y = lo + int(np.argmin(c[lo:y + 2, x - 1])) if x else y
        w = 1 / (1 + np.exp(-(np.arange(o)[:, None] - cut[None]) / 2.0)); w[0] = 0; w[-1] = 1; w = w[..., None].astype(np.float32); out = a[:n].copy(); out[:o] = A * w + B * (1 - w); a = np.swapaxes(out, 0, ax)
    return a
