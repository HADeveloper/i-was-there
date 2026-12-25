"""New people from the portraits we already made, without another picture model: the shape of the face goes part of the way to other faces, and so do its skin, eyes, nose and lips. Hair, ears and neck stay the first one's.
  blend.py id [id...]    recipes in MIX -> art/raw/figures/<id>_face.png, ready for dress.py. Runs on the processor alone."""
import sys, os, numpy as np, cv2
from PIL import Image
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
import head
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'); FIG = f'{R}/art/raw/figures'; N = 1024
# base; others: (who, how much of the shape, how much of the skin); narrow: cheeks and jaw drawn in; long: the face drawn out; warm: skin times this
MIX = {
 'jesus':  dict(base='man_b',  others=[('shimon', .42, .50), ('guard', .18, .14)], long=1.02),
 'nahum':  dict(base='joseph', others=[('man_b', .38, .46)], narrow=.075, long=1.03, tone=(.98, .985, 1.0)),
 'joel':   dict(base='mihran', others=[('man_b', .50, .52)], narrow=.02),
 'perez':  dict(base='man_a',  others=[('shimon', .36, .42), ('guard', .16, .10)]),
 'reuben': dict(base='shimon', others=[('mihran', .42, .46), ('herod', .10, 0.)], narrow=-.03),
 'scribe_a': dict(base='priest', others=[('ardavan', .30, .28), ('man_a', .22, .22)]),
 'scribe_b': dict(base='zechariah', others=[('priest', .30, .34), ('man_a', .25, .16)], narrow=.03),
}
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


def face(who):
    im = Image.open(f'{FIG}/{who}_face.png').convert('RGB').resize((N, N), Image.LANCZOS); return np.asarray(im).astype(np.float32) / 255, head.landmarks(im)[:468, :2]


def onto(P, Q):
    """P moved, turned and scaled to lie on Q."""
    a, b = P - P.mean(0), Q - Q.mean(0); U, S, Vt = np.linalg.svd(a.T @ b); d = np.sign(np.linalg.det(U @ Vt)); D = np.diag([1, d]); return a @ (U @ D @ Vt) * ((S * [1, d]).sum() / (a ** 2).sum()) + Q.mean(0)


def warp(img, src, dst, far):
    """img with its points src brought to dst; everything `far` or more from the face stays."""
    b = np.array([[x, y] for x in np.linspace(0, N, 9) for y in np.linspace(0, N, 9) if x in (0, N) or y in (0, N)]); P = np.r_[dst, b]; D = np.r_[src - dst, b * 0 if far else b * 0]
    P, i = np.unique(P.round(1), axis=0, return_index=True); f = RBFInterpolator(P, D[i], smoothing=6., kernel='thin_plate_spline', neighbors=40); g = np.stack(np.meshgrid(np.arange(0, N + 1, 8), np.arange(0, N + 1, 8)), -1).reshape(-1, 2).astype(float); d = f(g).reshape(N // 8 + 1, N // 8 + 1, 2)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32); d = np.dstack([map_coordinates(gaussian_filter(d[..., k], 1.), [y / 8, x / 8], order=1) for k in (0, 1)]).astype(np.float32); return cv2.remap(img, x + d[..., 0], y + d[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def make(id_):
    m = MIX[id_]; A, a = face(m['base']); T = a.copy(); oth = []
    for who, ks, kc in m['others']: I, p = face(who); q = onto(p, a); T += (q - a) * ks; oth.append((I, p, kc))
    c = T.mean(0); fh = np.linalg.norm(T[152] - T[10]); eye = (T[33] + T[263]) / 2; low = np.clip((T[:, 1] - eye[1]) / (T[152, 1] - eye[1]), 0, 1.1); nar = m.get('narrow', 0); side = (T[:, 0] - c[0]) / (.38 * fh)
    T[:, 0] -= side * .38 * fh * nar * np.sin(np.clip(low, 0, 1) * np.pi * .85) * np.clip(np.abs(side), 0, 1); T[:, 1] = eye[1] + (T[:, 1] - eye[1]) * np.where(T[:, 1] > eye[1], m.get('long', 1.), 1.)
    out = warp(A, a, T, True); k0 = 1 - sum(k for *_, k in oth); w = np.zeros((N, N), np.float32); cv2.fillPoly(w, [cv2.convexHull(((T[OVAL] - T[OVAL].mean(0)) * .90 + T[OVAL].mean(0)).astype(np.int32))], 1.); w[: int(T[105, 1] - fh * .13)] = 0; w = gaussian_filter(w, fh * .040)
    base = out.copy(); mean = lambda im: (im * w[..., None]).sum((0, 1)) / w.sum(); mb = mean(base); mix = base * k0; fine = [base - cv2.GaussianBlur(base, (0, 0), 5)]; ks = [k0]
    for I, p, k in oth:
        q = warp(I, p, T, False); q = q * (mb / mean(q)) ** .72; mix += q * k; fine.append(q - cv2.GaussianBlur(q, (0, 0), 5)); ks.append(k)
    # pores, hairs and lines: an average of faces is smooth like wax, so the strongest one speaks at each place
    soft = cv2.GaussianBlur(mix, (0, 0), 5); e = np.stack([gaussian_filter(np.abs(f).mean(-1), 9) * (k ** .5) for f, k in zip(fine, ks)]); e = (e / e.max(0)) ** 6; e /= e.sum(0); det = sum(f * g[..., None] for f, g in zip(fine, e)); mix = soft + det
    out = out * (1 - w[..., None]) + mix * w[..., None]; tone = np.array(m.get('tone', (1, 1, 1))); Image.fromarray((np.clip(out * tone, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{FIG}/{id_}_face.png'); print(id_)


for i in sys.argv[1:] or MIX: make(i)
