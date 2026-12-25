"""Our own sound maker (numpy/scipy): choir without words, ram's horn, heartbeat, reverb, and the layered effects.

  python tools/audio/synth.py [id…]     writes RAW/{sfx,music,amb}/<id>.synth.<n>.wav
"""
import os, sys, zlib
import numpy as np, scipy.signal as sg, soundfile as sf
SR = 44100; TAU = 2 * np.pi
RAW = os.environ.get('IWT_RAW', os.path.abspath(f'{__file__}/../../../../i-was-there-tools/audio-raw'))
rng = lambda s: np.random.default_rng(zlib.crc32(str(s).encode()))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

def smooth(r, n, f):
    """slow random curve, about -1..1, moving f times a second"""
    k = max(4, int(n / SR * f) + 4); return np.interp(np.linspace(0, k - 3, n), np.arange(k), np.convolve(r.normal(size=k + 2), [.25, .5, .25], 'valid')) * 1.1
def env(n, a, d, p=1.5):
    e = np.ones(n); a = min(int(a * SR), n); d = min(int(d * SR), n); e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** p; e[n - d:] *= np.cos(np.linspace(0, np.pi / 2, d)) ** p; return e
def filt(x, kind, f, order=2): return sg.sosfilt(sg.butter(order, f, kind, fs=SR, output='sos'), x, axis=-1)
def place(buf, x, at, g=1.0):
    i = int(at * SR); n = min(x.shape[-1], buf.shape[-1] - i)
    if n > 0: buf[..., i:i + n] += x[..., :n] * g
def room(x, s=2.6, damp=5200, wet=.35, pre=.02, seed=1):
    """stereo convolution room; the tail gets darker as it falls"""
    r = rng(('room', seed)); n = int(s * SR); t = np.arange(n) / SR; ir = []
    for _ in range(2):
        w = r.normal(size=n); hi = filt(w, 'low', damp) * np.exp(-6.9 * t / (s * .55)); lo = filt(w, 'low', 1300) * np.exp(-6.9 * t / s); ir.append(hi * .6 + lo)
    ir = np.array(ir); ir = filt(ir, 'high', 90); ir *= 1 / np.sqrt((ir ** 2).sum(1, keepdims=True)); k = int(pre * SR)
    x = np.atleast_2d(x); x = np.repeat(x, 2, 0) if len(x) == 1 else x
    out = np.zeros((2, x.shape[1] + n + k)); out[:, :x.shape[1]] = x * (1 - wet)
    for c in range(2): out[c, k:k + x.shape[1] + n - 1] += sg.fftconvolve(x[c], ir[c]) * wet
    return out
FORM = {'ah': [(760, 1, 110), (1180, .55, 120), (2750, .22, 180), (3500, .12, 220)], 'oh': [(470, 1, 90), (830, .5, 100), (2700, .1, 180), (3400, .06, 220)], 'mm': [(270, 1, 80), (1000, .06, 150), (2200, .02, 200)]}
def table(f0, vowel, tilt=1.25, size=4096, r=None):
    k = np.arange(1, max(2, int(min(9000, SR * .45) / f0))); f = k * f0; a = k ** -tilt * .12
    for c, g, b in FORM[vowel]: a = a + g * k ** -.35 * np.exp(-.5 * ((f - c) / (b * 1.6)) ** 2)
    ph = (r.uniform(0, TAU, len(k)) if r is not None else np.zeros(len(k))); x = np.arange(size) / size * TAU
    w = (a[:, None] * np.sin(k[:, None] * x + ph[:, None])).sum(0); return np.append(w, w[0]) / np.sqrt((w ** 2).mean())
def voice(f0, n, vowel, r, vib=1.0, breath=.05):
    t = np.arange(n) / SR; c = r.normal(0, 7) + 9 * smooth(r, n, .5) + 6 * smooth(r, n, 3) + vib * r.uniform(9, 22) * np.sin(TAU * np.cumsum(r.uniform(4.7, 5.8) * (1 + .08 * smooth(r, n, .7))) / SR + r.uniform(0, TAU)) * np.clip(t / 1.2, 0, 1)
    f = f0 * 2 ** (c / 1200); p = (np.cumsum(f) / SR + r.uniform()) % 1; x = np.interp(p * 4096, np.arange(4097), table(f0, vowel, r=r))
    x *= 1 + .16 * smooth(r, n, 1.2); b = filt(r.normal(size=n), 'band', [500, 5200]) * breath; return x + b * (1 + x * .4)
def choir(chords, secs, seed, per=7, vowel='ah', wet=.6, rt=5.5):
    """chords: [(start, end, [midi…], level, vowel?)]; each note is sung by `per` people spread over the stage"""
    r = rng(seed); N = int((secs + 8) * SR); out = np.zeros((2, N))
    for ch in chords:
        s0, s1, notes, lv = ch[:4]; vw = ch[4] if len(ch) > 4 else vowel
        for m in notes:
            for v in range(per):
                a = r.uniform(1.6, 3.6); at = max(0, s0 + r.uniform(-.4, 1.2)); n = int((s1 - at + r.uniform(.5, 2)) * SR)
                x = voice(hz(m), n, 'oh' if vw == 'ah' and m < 50 else vw, r) * env(n, a, 3.2, 1.2) * lv * (1.0 if m < 74 else .62) * 10 ** (r.normal(0, 1.5) / 20)
                p = r.uniform(.12, .88); st = np.array([np.cos(p * np.pi / 2), np.sin(p * np.pi / 2)])[:, None] * x; place(out, st, at, .05)
    return room(out, rt, 6200, wet, .035, seed)[:, :N]
def shimmer(secs, notes, seed, rate=5, lv=.02):
    """tiny glassy partials that twinkle inside the choir"""
    r = rng(seed); out = np.zeros((2, int((secs + 6) * SR)))
    for _ in range(int(secs * rate)):
        m = r.choice(notes); d = r.uniform(1.2, 3.5); n = int(d * SR); t = np.arange(n) / SR
        x = np.sin(TAU * hz(m) * t + r.uniform(0, 6)) * np.sin(np.pi * np.arange(n) / n) ** 2; p = r.uniform(0, 1); place(out, np.array([1 - p, p])[:, None] * x, r.uniform(0, secs), lv * r.uniform(.3, 1))
    return room(out, 5, 9000, .7, .02, seed)[:, :out.shape[1]]
def bass(secs, m, seed):
    r = rng(seed); n = int(secs * SR); t = np.arange(n) / SR; x = 0
    for k, a in ((1, 1), (2, .5), (3, .16), (4, .05)): x = x + a * np.sin(TAU * hz(m) * k * t + 1.5 * smooth(r, n, .3)) * (1 + .2 * smooth(r, n, .4))
    return x

# ---- D major, open and slow. midi: D2 38, A2 45, D3 50, F#3 54, A3 57, D4 62, E4 64, F#4 66, A4 69, D5 74, E5 76, F#5 78, A5 81
def m_glory(k):
    S = 74; c = [(0, 20, [38, 45, 50, 57, 62, 66], .8), (6, 22, [69, 74, 76], .75), (17, 37, [43, 50, 55, 59, 62, 69], .85), (19, 38, [74, 78], .7), (33, 53, [40, 47, 52, 59, 62, 67], .85), (35, 54, [74, 76, 81], .6), (49, 66, [45, 52, 57, 62, 64, 69], .8), (50, 66, [76, 81], .55), (62, 80, [38, 45, 50, 57, 62, 66], .8), (66, 80, [69, 74, 76], .7)]
    x = choir(c, S, ('glory', k)); y = shimmer(S, [86, 88, 90, 93, 98], ('gs', k)); n = min(x.shape[1], y.shape[1]); x = x[:, :n] + y[:, :n]
    b = bass(S, 38, k) * env(int(S * SR), 6, 4) * .05; x[:, :len(b)] += b; return x[:, :S * SR]
def m_host(k):
    S = 80; r = rng(('host', k)); ch = [[38, 45, 50, 54, 57, 62, 66, 69], [43, 50, 55, 59, 62, 67, 71, 74], [47, 54, 59, 62, 66, 69, 74, 78], [40, 47, 55, 59, 64, 67, 71, 76], [45, 52, 57, 61, 64, 69, 73, 76], [43, 50, 57, 59, 62, 69, 74, 78], [38, 45, 50, 57, 62, 66, 69, 74]]
    c = []; at = 0
    for i, n in enumerate(ch):
        d = 11.4; lv = [.55, .7, .8, .85, .9, .95, .7][i]; c.append((at, at + d + 2, n[:5], lv, 'ah')); c.append((at + r.uniform(2, 4), at + d + 3.5, [m + (12 if m < 70 and r.random() < .4 else 0) for m in n[5:]], lv * .85, 'ah')); at += d
    x = choir(c, S, ('host', k), per=8, rt=6.5, wet=.66); y = shimmer(S, [86, 90, 93, 95, 98, 102], ('hs', k), 9, .024); n = min(x.shape[1], y.shape[1]); return (x[:, :n] + y[:, :n])[:, :S * SR]
def a_glory(k):
    S = 40; c = [(0, 20, [38, 50, 57, 62], .5, 'mm'), (0, 24, [69, 74], .3, 'oh'), (14, 44, [38, 50, 57, 62], .5, 'mm'), (17, 44, [69, 74], .3, 'oh')]
    x = choir(c, S, ('ag', k), per=6, wet=.75, rt=6); y = shimmer(S, [86, 90, 93, 98, 102, 105], ('ags', k), 14, .03); n = min(x.shape[1], y.shape[1]); x = x[:, :n] + y[:, :n]
    r = rng(('air', k)); air = np.array([filt(r.normal(size=n), 'band', [1800, 9000]) * (1 + .3 * smooth(r, n, .3)) for _ in range(2)]) * .0035; return (x + air)[:, 3 * SR:S * SR]
def s_glory_hit(k):
    # light arriving: an instant soft bloom, not a movie boom. Struck low string and air, the choir opening behind it
    S = 6.0; n = int(S * SR); r = rng(('gh', k)); t = np.arange(n) / SR; out = np.zeros((2, n + SR))
    for m, a in ((26, .5), (38, .7), (45, .4), (50, .4), (57, .3), (62, .26), (66, .2), (69, .18), (74, .14), (81, .08)):
        for d in (-4, 3): out[:, :n] += a * np.sin(TAU * hz(m) * 2 ** (d / 1200) * t + r.uniform(0, 6)) * np.exp(-t * (.45 + m / 90)) * np.minimum(1, t / .012) * .22
    w = np.array([filt(r.normal(size=n), 'band', [400, 7000]) for _ in range(2)]) * (np.minimum(1, t / .02) * np.exp(-t * 2.2)) * .10; out[:, :n] += w
    c = choir([(0, 4.2, [50, 57, 62, 66, 69, 74, 78], 1.0)], 6, ('ghc', k), per=5, wet=.6, rt=4)[:, int(.9 * SR):]; m = min(c.shape[1], out.shape[1]); out[:, :m] += c[:, :m] * 1.5
    y = shimmer(5, [86, 90, 93, 98, 102], ('ghs', k), 20, .035); m = min(y.shape[1], out.shape[1]); out[:, :m] += y[:, :m]; o = room(out, 3.5, 7000, .3, .01, k)[:, :n]; return o * env(n, .004, 2.2)
def shofar(secs, k, f0=None, jump=None, rough=1.0):
    """A ram's horn: buzzing lips on a short crooked cone. Few strong partials, a scoop in, split pitch, wind noise."""
    r = rng(('sh', k)); f0 = f0 or r.uniform(300, 390); n = int(secs * SR); t = np.arange(n) / SR
    c = -260 * np.exp(-t / .05) + 14 * smooth(r, n, 1.5) + 11 * rough * smooth(r, n, 22) + 30 * np.sin(np.pi * np.clip(t / secs, 0, 1)) - 60 * np.clip((t - secs + .25) / .25, 0, 1)
    if jump: c += 702 * 1 / (1 + np.exp(-(t - jump) / .018))
    f = f0 * 2 ** (c / 1200); ph = TAU * np.cumsum(f) / SR; amp = env(n, .035, .14, 1) * (.82 + .18 * np.clip(t / (secs * .8), 0, 1)) * (1 + .10 * rough * smooth(r, n, 30))
    # lip buzz: partials brighten with loudness
    x = np.zeros(n); drive = np.clip(amp, 0, 1.3)
    for h in range(1, 26):
        if h * f0 * 1.6 > 11000: break
        fh = f0 * h; body = sum(g * np.exp(-.5 * ((fh - c0) / w) ** 2) for c0, g, w in ((720, 1, 260), (1500, .75, 380), (2600, .35, 520), (4200, .12, 900))) + .06
        x += body * drive ** (1 + h * .13) * np.sin(h * ph + r.uniform(0, 6) + .25 * smooth(r, n, 14))
    # rattle: sidebands at half the pitch come and go
    x *= 1 + .16 * rough * np.clip(smooth(r, n, 2.5), 0, 1) * np.sin(ph / 2); w = filt(r.normal(size=n), 'band', [600, 5200]) * (.12 + .3 * np.exp(-t / .06)) * amp
    x = np.tanh((x + w * 1.2) * .9); return filt(filt(x, 'high', 180), 'low', 6500) * env(n, .004, .06, 1)
def heartbeat(k):
    n = int(2.75 * SR); o = np.zeros(n)                    # three beats in 2.6 s: the game plays it again every 2.6 s, so the pulse goes on
    for b in range(3):
        for at, f, a, d in ((.03, 58, 1, .11), (.34, 72, .62, .085)):
            m = int(.4 * SR); t = np.arange(m) / SR; p = TAU * (f * t + 30 * .03 * (1 - np.exp(-t / .03))); x = (np.sin(p) + .45 * np.sin(2 * p) + .14 * np.sin(3 * p)) * np.minimum(1, t / .006) * np.exp(-t / d) * a
            x += filt(rng((k, b, at)).normal(size=m), 'low', 240) * np.exp(-t / .03) * .5 * a; place(o, x, b * 2.6 / 3 + at, [1, .95, .98][b])
    return np.tanh(filt(o, 'low', 520) * 1.1)
def best(i, kind='sfx'):
    import json; P = os.path.join(RAW, 'picks.json'); p = json.load(open(P)) if os.path.exists(P) else {}
    f = p.get(f'{kind}/{i}'); x, _ = sf.read(f); return x.mean(1) if x.ndim > 1 else x
def vary(x, r, semis=2.0, stretch=1.0):
    n = int(len(x) / 2 ** (r.uniform(-semis, semis) / 12)); return sg.resample(x, n)
def tone(secs, seed, tilt=1.0, res=((62, 9, 1.0), (118, 7, .6), (205, 8, .35)), air=.5, move=.25):
    """the sound of a room with nobody talking: soft dark noise, a few body resonances, a little air"""
    n = int(secs * SR); out = []
    for c in range(2):
        r = rng(('tone', seed, c)); w = r.normal(size=n + SR); x = filt(w, 'low', 220) * 1.0 + filt(w, 'low', 900) * .28 * tilt + filt(r.normal(size=n + SR), 'band', [900, 5200]) * .035 * air
        for f, q, a in res: b, aa = sg.iirpeak(f, q, fs=SR); x += sg.lfilter(b, aa, r.normal(size=n + SR)) * a * 1.6
        x = filt(x[SR:], 'high', 48); out.append(x * (1 + move * .5 * smooth(r, n, .25)))
    m = (out[0] + out[1]) * .35; return np.array([out[0] * .8 + m, out[1] * .8 + m]) * .1
def flutter(secs, seed):
    """a lamp flame: soft irregular puffs of low noise and now and then a tiny tick"""
    n = int(secs * SR); r = rng(('fl', seed)); g = np.clip(smooth(r, n, 9), 0, 1) ** 1.5 * (.5 + .5 * np.clip(smooth(r, n, .8) + .3, 0, 1)); x = filt(r.normal(size=n), 'band', [90, 700]) * g
    for _ in range(int(secs * 1.4)): m = int(.006 * SR); place(x, r.normal(size=m) * np.exp(-np.arange(m) / 60) * .25, r.uniform(0, secs - .1), r.uniform(.1, 1))
    p = np.array([x * .8, np.roll(x, 90)]); return p * .12
def drone(secs, notes, seed, bright=900, bow=.05):
    """low strings held with an uneven bow: a few players a hair apart on each note"""
    n = int(secs * SR); out = np.zeros((2, n)); r = rng(('drone', seed))
    for m, a in notes:
        for v in range(4):
            c = r.normal(0, 5) + 5 * smooth(r, n, .3) + 3 * smooth(r, n, 5); p = (np.cumsum(hz(m) * 2 ** (c / 1200)) / SR + r.uniform()) % 1; k = np.arange(1, 40); k = k[k * hz(m) < 5000]; x0 = np.arange(4096) / 4096 * TAU
            w = (((1 / k) * (1 + .5 * np.sin(k * 1.7)))[:, None] * np.sin(k[:, None] * x0)).sum(0); x = np.interp(p * 4096, np.arange(4097), np.append(w, w[0])) * (.65 + .35 * smooth(r, n, .16)) * (1 + .12 * smooth(r, n, 6))
            x = filt(x, 'low', bright) + filt(r.normal(size=n), 'band', [250, 1800]) * bow * np.clip(.5 + .5 * smooth(r, n, .4), 0, 1); q = r.uniform(.2, .8); out += np.array([1 - q, q])[:, None] * x * a
    return room(out, 2.8, 2600, .35, .03, 9)[:, :n]
MAKERS = {('music', 'glory'): (m_glory, 1), ('music', 'host'): (m_host, 1), ('amb', 'glory'): (a_glory, 2), ('sfx', 'glory_hit'): (s_glory_hit, 2), ('sfx', 'heartbeat'): (heartbeat, 1), ('sfx', '_shofar'): (lambda k: shofar(4.2, k, jump=[None, 3.6, 3.3][k]), 3)}
if __name__ == '__main__':
    want = sys.argv[1:]
    for (kind, i), (fn, n) in MAKERS.items():
        if want and i not in want: continue
        for k in range(n):
            x = np.atleast_2d(fn(k)); x = x / np.abs(x).max() * .7; f = f'{RAW}/{kind}/{i}.synth.{k}.wav'; os.makedirs(os.path.dirname(f), exist_ok=True); sf.write(f, x.T, SR, subtype='FLOAT'); print(f, x.shape[1] / SR)
