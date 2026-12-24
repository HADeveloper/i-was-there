"""Measure the finished files as the game will hear them (decoded mp3).   python tools/audio/check.py"""
import os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ids, master as M
SR = M.SR; bad = 0; tot = 0; miss = []
def dec(f, ch=2):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', str(ch), '-ar', '44100', '-'], capture_output=True, check=True).stdout; return np.frombuffer(b, np.float32).reshape(-1, ch).T.astype(float)
w = ids.walk(); quiet_ok = set(M.LOUD) | set(M.BED)
for kind in ('sfx', 'amb', 'music'):
    n = 0; size = 0
    for i in w[kind]:
        f = f'{M.OUT}/{kind}/{i}.mp3'
        if not os.path.exists(f): miss.append(f'{kind}/{i}'); continue
        n += 1; size += os.path.getsize(f); x = dec(f, 1 if kind == 'sfx' else 2); d = x.shape[1] / SR; pk = np.abs(x).max(); P = []
        if pk >= .999: P.append('clips')
        if kind == 'sfx':
            y = x.mean(0); e = M.rms(y, .01, .002); s = np.argmax(e > e.max() * .03) * .002
            if s > .04: P.append(f'late start {s*1000:.0f} ms')
            if not .15 <= d <= 6.2: P.append(f'length {d:.2f}')
            if M.db(pk) < -11 or M.db(pk) > -1.5: P.append(f'peak {M.db(pk):.1f}')
            if abs(y[-20:]).max() > .02: P.append('ends hard')
        else:
            l = M.lufs(x); e = M.short(x, .5); t = {'amb': -28, 'music': -20}[kind]; k = int(3 * SR); hole = max((len(r) for r in ''.join('q' if v < np.median(e) - 30 or v < -70 else '.' for v in e).split('.')), default=0) * .25
            if abs(l - t) > (6.5 if i in quiet_ok else 1.6): P.append(f'loudness {l:.1f}')
            if not (19 <= d <= 31 if kind == 'amb' else 44 <= d <= 91): P.append(f'length {d:.1f}')
            if hole > 2.5: P.append(f'silence {hole:.1f} s')
            # play the seam the way the engine does and look for a step in level or a click
            u = np.linspace(0, 1, k); a = x[:, -k:] * (1 - u) + x[:, :k] * u; seam = np.concatenate([x[:, -2 * k:-k], a, x[:, k:2 * k]], 1); es = 20 * np.log10(M.rms(seam, .4, .1)); mid = es[25:65]; ref = np.r_[es[:20], es[-20:]]
            if kind == 'amb' and (mid.min() < np.median(ref) - 7 or mid.max() > np.median(ref) + 7): P.append(f'seam {mid.min()-np.median(ref):.0f}/{mid.max()-np.median(ref):+.0f} dB')
            h = np.abs(np.diff(seam, axis=1)).max(0); j = [q for q in (k, 2 * k) if h[q - 3:q + 3].max() > 6 * np.percentile(h[q - 4000:q + 4000], 99) + .01]
            if j: P.append('click at seam')
            if kind == 'amb' and M.S and np.allclose(x[0], x[1]): P.append('mono')
        if P: bad += 1; print(f'{kind}/{i}: ' + ', '.join(P))
    tot += size; print(f'{kind}: {n}/{len(w[kind])} files, {size/1e6:.1f} MB')
print(f'total {tot/1e6:.1f} MB, {bad} to look at; missing {len(miss)}: {" ".join(miss)}')
