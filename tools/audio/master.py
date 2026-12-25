"""From raw takes to the game: pick the best take, cut it, level it, encode it.

  python tools/audio/master.py [id…] [--no-encode]    writes public/audio/** and RAW/picks.json, RAW/report.json
Overrides (a take I chose after looking at it) are in OVERRIDE.
"""
import glob, json, os, subprocess, sys, warnings
import numpy as np, scipy.signal as sg, soundfile as sf, pyloudnorm as pyln
warnings.filterwarnings('ignore'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ids, spec, synth
from synth import SR, RAW, rng, filt, room, place, env
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); OUT = os.path.join(ROOT, 'public/audio'); M = pyln.Meter(SR)
OVERRIDE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'overrides.json'))) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'overrides.json')) else {}
db = lambda x: 20 * np.log10(max(float(x), 1e-9))
def load(f):
    x, sr = sf.read(f, always_2d=True); assert sr == SR; return np.nan_to_num(x.T)
def lufs(x):
    y = x.T if x.ndim > 1 else x
    if len(y) < SR * .45: y = np.pad(y, ((0, SR // 2 - len(y) % 1),) + ((0, 0),) * (y.ndim - 1))
    return M.integrated_loudness(y)
def rms(x, w=.02, h=.005):
    x = x if x.ndim == 1 else np.sqrt((x ** 2).mean(0)); W, H = int(w * SR), int(h * SR); c = np.cumsum(np.append(0, x ** 2)); i = np.arange(0, max(1, len(x) - W), H); return np.sqrt((c[np.minimum(i + W, len(x))] - c[i]) / W + 1e-14)
def short(x, w=1.0): return 20 * np.log10(rms(x, w, .25))

# ---- effects
def cut_sfx(x, L, mode, first=14):
    """mono; start just before the attack, one event or the whole gesture, with a natural tail"""
    x = x.mean(0) if x.ndim > 1 else x; x = filt(x, 'high', 45); H = .005; e = 20 * np.log10(rms(x, .012, H)); pk = e.max(); flo = np.percentile(e, 8)
    if mode == 'one':
        # candidate events: rises of 10 dB to within 9 dB of the loudest; take the one with the cleanest space around it
        th = pk - 9; on = [i for i in range(1, len(e)) if e[i] >= th and e[max(0, i - 24):i].max(initial=-200) < th]
        def clean(i):
            j = min(len(e), i + int(L / H)); aft = e[i + int(.12 / H):j]; return e[i:i + 20].max() - pk - .25 * (e[max(0, i - 30):max(1, i - 4)].mean() - flo) / 6 - (3 if (j - i) * H < L * .6 else 0) - (2 if len(aft) and aft.max() > e[i:i + 20].max() - 4 else 0)
        i = max(on, key=clean) if on else int(e.argmax())
    else: i = next((k for k in range(len(e)) if e[k] >= pk - first), 0)
    lo = max(flo + 4, pk - 34); s = i                                       # walk back to where the sound begins, at most 25 ms
    while s > 0 and e[s - 1] > lo and i - s < 5: s -= 1
    a = max(0, int(s * H * SR)); n = int(L * SR); y = x[a:a + n].copy()
    if mode == 'one':                                                       # stop before a second event
        ee = e[s:s + int(L / H)]; k = int(.18 / H); top = ee[:k].max() if len(ee) > k else 0
        for j in range(k, len(ee)):
            if ee[j] > top - 12 and ee[j] > ee[max(0, j - 12):j].min() + 9: y = y[:max(int((j * H - .012) * SR), int(.18 * SR))]; break
    e2 = 20 * np.log10(rms(y, .03, H) + 1e-12); on = np.where(e2 > e2.max() - 45)[0]
    if len(on): y = y[:min(len(y), int((on[-1] * H + .12) * SR))]
    e3 = 20 * np.log10(rms(y, .03, H) + 1e-12) > e2.max() - 38; q = len(e3) - 1  # a scrap of the next sound right at the end: drop it
    while q > 0 and not e3[q]: q -= 1
    z = q
    while z > 0 and e3[max(0, z - 20):z].any(): z -= 1
    if mode == 'all' and e2[len(e3) - 6:].max() > e2[z:].max() - 14 and z > 20 and (q - z) * H < .3 and (len(y) / SR - q * H) < .25 and not e3[max(0, z - 60):z].any(): y = y[:int((z * H - .02) * SR)]; e4 = np.where(e3[:z])[0]; y = y[:min(len(y), int((e4[-1] * H + .15) * SR))]
    f = min(int(max(.03, len(y) / SR * .22) * SR), len(y) // 2); y[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 1.5; k = int(.0015 * SR); y[:k] *= np.linspace(0, 1, k); return y
def peak_to(y, dbfs): return y / (np.abs(y).max() + 1e-9) * 10 ** (dbfs / 20)
def soft(y, drive):
    """gentle limiting so short sounds feel solid without a hot peak"""
    y = y / (np.abs(y).max() + 1e-9); return np.tanh(y * drive) / np.tanh(drive)
def attack_ms(y):
    e = np.abs(y); w = int(.004 * SR); r = np.sqrt(np.convolve(e ** 2, np.ones(w) / w, 'full')[:len(e)]); return float(np.argmax(r > r.max() * 10 ** (-20 / 20)) / SR * 1000)

# ---- beds
def spectrum(x):
    f, p = sg.welch(x.mean(0), SR, nperseg=4096); b = np.geomspace(60, 16000, 25); return np.array([10 * np.log10(p[(f >= b[i]) & (f < b[i + 1])].mean() + 1e-16) for i in range(24)])
def even(x, w=.8, hold=.75, lim=6):
    """ride the fader so nothing sticks out, up or down"""
    e = 20 * np.log10(rms(x, w, .05)); g = np.clip((np.median(e) - e) * hold, -lim, lim); t = (np.arange(len(e)) * .05 + w / 2) * SR; g = np.interp(np.arange(x.shape[1]), t, sg.savgol_filter(g, 9, 2) if len(g) > 9 else g); return x * 10 ** (g / 20)
def tame(x, over=11):
    """duck lone transients that would give a loop away"""
    e = 20 * np.log10(rms(x, .03, .01)); med = sg.medfilt(e, 151); g = -np.clip(e - med - over, 0, 18); g = np.minimum.reduce([np.roll(g, k) for k in range(-3, 4)]); g = np.convolve(g, np.ones(5) / 5, 'same'); return x * 10 ** (np.interp(np.arange(x.shape[1]), (np.arange(len(g)) * .01 + .015) * SR, g) / 20)
def cut_amb(x, L=26.0):
    x = filt(x, 'high', 55); best = None; n = int(L * SR)
    if x.shape[1] < n + SR: n = x.shape[1] - int(.5 * SR)
    for a in range(int(.4 * SR), x.shape[1] - n + 1, SR):
        s = x[:, a:a + n]; e = short(s); d = np.abs(spectrum(s[:, :3 * SR]) - spectrum(s[:, -3 * SR:])).mean(); c = (e.max() - np.median(e)) + (np.median(e) - e.min()) * .6 + d * .5
        if best is None or c < best[0]: best = (c, a)
    s = x[:, best[1]:best[1] + n]; s = tame(even(s), 11); return widen(s)
def widen(x):
    if np.corrcoef(x)[0, 1] > .985:                                         # nearly mono: decorrelate the top with short all-pass reflections
        m = x.mean(0); r = rng('w'); h = [np.zeros(1800) for _ in range(2)]
        for c in range(2): h[c][0] = 1; k = r.integers(120, 1800, 14); h[c][k] = r.normal(0, .16, 14)
        x = np.array([sg.fftconvolve(m, hh)[:len(m)] for hh in h])
    return x
def fit_loud(x, target, ceil=-1.5):
    x = x * 10 ** ((target - lufs(x)) / 20); p = np.abs(x).max(); c = 10 ** (ceil / 20)
    if p > c:                                                               # smooth look-ahead limiter
        k = int(.005 * SR); e = np.abs(x).max(0); from scipy.ndimage import maximum_filter1d, uniform_filter1d
        g = np.minimum(1, c / maximum_filter1d(e, 2 * k + 1)); g = uniform_filter1d(g, k); x = np.clip(x * g, -c, c)
    return x

# ---- music
def cut_music(x, sec):
    """keep a stretch whose end can cross into its start, with the model's own fade-out left off"""
    x = filt(x, 'high', 30); e = short(x, 1.0); med = np.median(e); on = np.where(e > med - 16)[0]; a = max(0, int((on[0] * .25 - .05) * SR)) if len(on) else 0
    last = (np.where(e > med - 9)[0][-1] * .25 + 1.0) * SR; end = int(min(last, x.shape[1])); hi = min(end, a + int((sec + 8) * SR)); lo = min(hi, a + int(max(46, sec - 8) * SR)); st = spectrum(x[:, a:a + 3 * SR]); best = (1e9, hi)
    es = db(np.sqrt((x[:, a:a + 3 * SR] ** 2).mean()))
    for z in range(lo, hi + 1, SR // 2):
        t = x[:, z - 3 * SR:z]; c = np.abs(spectrum(t) - st).mean() * .5 + abs(db(np.sqrt((t ** 2).mean())) - es) * .5
        if c < best[0]: best = (c, z)
    y = x[:, a:best[1]].copy(); k = int(.03 * SR); y[:, :k] *= np.linspace(0, 1, k); return y

# ---- choosing
S = json.load(open(RAW + '/scores.json')) if os.path.exists(RAW + '/scores.json') else {}
def worth(kind, f):
    s = S.get(f)
    if not s: return -9
    v = s['clap'] * 3 - .04 * min(s['rank'] - 1, 8); b = s['bad']; i = os.path.basename(f).split('.')[0]; crowd = any(w in str((spec.SFX if kind == 'sfx' else spec.AMB).get(i, {}).get('p', '')) for w in ('voice', 'crowd', 'people', 'men ', 'murmur', 'shout')) if kind != 'music' else False
    if kind != 'music': v -= 1.2 * b.get('Music', 0) + 1.0 * b.get('Singing', 0) + (0 if crowd else 1.0) * b.get('Speech', 0) + 1.2 * max(b.get('Vehicle', 0), b.get('Engine', 0))
    else: v -= (0 if i in ('glory', 'host', 'fire_glory', 'awe') else 2) * b.get('Singing', 0) + 2.5 * b.get('Speech', 0)
    x = load(f); p = np.abs(x).max()
    if p > 1.6: v -= .15 * (p - 1.6)
    if kind == 'amb': e = short(x[:, SR // 2:]); v -= .035 * (np.percentile(e, 98) - np.percentile(e, 10))
    if kind == 'music': e = short(x[:, :int(x.shape[1] * .8)]); v -= .012 * max(0, np.percentile(e, 98) - np.percentile(e, 5) - 14) + .3 * (e < np.median(e) - 26).mean()
    return v
def choose(kind, i):
    o = OVERRIDE.get(f'{kind}/{i}')
    if o and os.path.exists(f'{RAW}/{kind}/{o}'): return f'{RAW}/{kind}/{o}', 9
    fs = glob.glob(f'{RAW}/{kind}/{i}.*.wav'); 
    if not fs: return None, 0
    w = {f: worth(kind, f) for f in fs}; b = max(w, key=w.get); return b, w[b]

# low strings we play ourselves under takes that came out as drums alone. id: (notes, dB against the take, brightness)
UNDER = {'waiting': ([(45, .8), (50, .4), (69, .14)], -10, 1500)}
def under(i, y):
    if i not in UNDER: return y
    nt, g, br = UNDER[i]; d = synth.drone(y.shape[1] / SR, nt, i, br); return y * 10 ** ((-20 - lufs(y)) / 20) + d * 10 ** ((-20 + g - lufs(d)) / 20)
# horns together: how many, spread over (s), pitch (semitones), length of each (s), lowpass, hall
HORNS = {'horns_far': (7, 3.4, (-1, 3), (.7, 1.6), 5000, (1.4, 4200, .12)), 'horns_all': (14, 3.6, (-1, 4), (.6, 1.6), 9000, (1.2, 5500, .08)), 'horn_long': (2, .13, (-3, 3), (4.5, 5), 7000, (1.6, 4200, .12))}
def layered(i, pick):
    """effects built from other takes"""
    r = rng(('lay', i)); sh = lambda n=None: load(pick('_shofar')[0] if n is None else n).mean(0)
    if i in ('horn_one', 'horn_ram'):
        base = cut_sfx(sh(), 3.2 if i == 'horn_one' else 2.8, 'all'); return base if i == 'horn_ram' else room(base, 2.2, 3200, .32, .06, 5).mean(0)
    if i in HORNS:                                                          # separate short blasts at their own pitches: many long ones together turn into an air-raid siren
        N, span, semi, lens, lp, hall = HORNS[i]; r = rng(('h', 2)); b = [cut_sfx(load(f'{RAW}/sfx/_shofar.medium.{t}.wav'), 5, 'all') for t in ('a0', 'a3')]; o = np.zeros((2, int(6 * SR)))
        for k in range(N):
            x = sg.resample(b[k % 2], int(len(b[k % 2]) / 2 ** (r.uniform(*semi) / 12))); x = x[:min(len(x), int(r.uniform(*lens) * SR))].copy(); f = int(.12 * SR); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)); x /= np.abs(x).max()
            p = r.uniform(.05, .95); g = 1 if k == 0 else r.uniform(.3, .9); at = 0 if k == 0 else r.uniform(min(.12, span / 2), span); x = filt(x, 'low', lp * r.uniform(.7, 1.2)); place(o, np.array([np.cos(p * np.pi / 2), np.sin(p * np.pi / 2)])[:, None] * x, at, g)
        return room(o, *hall, .04, 7).mean(0)
    if i == 'great_shout':
        b = cut_sfx(load(pick('_roar')[0]), 6, 'all'); o = np.zeros((1, int(6 * SR)))
        for k in range(4): x = synth.vary(b, r, 2.5); place(o, x, 0 if k == 0 else .03 + .06 * k, 1 if k == 0 else .55)
        n = o.shape[1]; w = filt(r.normal(size=n), 'low', 160) * np.exp(-np.arange(n) / SR / 2.2) * .05; o[0] = o[0] / np.abs(o).max() + w; return room(o, 2.2, 3800, .25, .04, 8).mean(0)
    if i == 'drums_wild': return load(pick('_drums')[0]).mean(0)
# quiet beds: our own room tone with generated takes set far back in it. id: (loudness, room-tone settings, [(take id, dB under the tone, lowpass, hall seconds)])
ROOM, HALL = {}, dict(res=((48, 6, 1.0), (86, 6, .8), (141, 7, .5), (233, 8, .25)), tilt=1.5, air=.8)
BED = {
 'sheep': (-31, dict(tilt=.8), [('sheep.sm-sfx.2', 3, 6500, .5), ('night', -7, 7000, .5)], 0),
 'library': (-31, dict(res=((55, 7, .9), (104, 7, .6), (176, 8, .4)), tilt=1.2), [('fire_small', -1, 2600, 1.2)], 0),
 'room_night': (-33, ROOM, [('night', -9, 5200, .5)], -13),
 'stable': (-30, dict(tilt=1.1), [('stable.sm-sfx.2', -2, 5200, .8), ('stable.medium.8', -10, 1500, 1.4)], 0),
 'lamp_quiet': (-34, dict(tilt=.8), [], -5),
 'room_quiet': (-33, dict(tilt=1.2, air=.8), [('room_quiet', -7, 2600, .6)], 0),
 'tomb': (-33, dict(res=((58, 16, 1.6), (91, 14, 1.0), (147, 14, .5)), tilt=.5, air=.25), [], 0),
 'great_hall': (-31, HALL, [('crowd_far', -9, 1300, 5)], 0),
 'after_fall': (-28, dict(tilt=.8), [('after_fall.medium.a0', 3, 9000, .5)], 0),
 'ship_groan': (-28, dict(tilt=1.3), [('hold_storm', 3, 5000, .5), ('ship_groan.sm-sfx.a0', 3, 6000, .5)], 0),
 'palace_night': (-32, dict(tilt=1.1), [('night', -6, 6000, 1.5), ('palace_room', -5, 5000, 2)], 0),
}
def bed(i):
    lv, tn, parts, fl = BED[i]; S = 26.0; x = synth.tone(S, i, **tn); x = x * 10 ** ((-30 - lufs(x)) / 20)
    for src, g, lp, h in parts:
        f = f'{RAW}/amb/{src}.wav' if '.' in src else choose('amb', src)[0]
        if not f: return None
        y = filt(cut_amb(load(f)[:, :-int(.7 * SR)], S), 'low', lp); y = room(y, h, lp, .55, .01, 3)[:, :int(S * SR)] if h > .55 else y; n = min(y.shape[1], x.shape[1]); x = x[:, :n]; y = y[:, :n]; x = x + y * 10 ** ((-30 + g - lufs(y)) / 20)
    if i == 'library':                                                      # old wood settling, far off, twice in a loop and never the same
        c = cut_sfx(load(choose('sfx', 'door_creak')[0]), 1.3, 'all'); r = rng('creak')
        for at, g, p, st, n in ((8.6, .10, .25, .85, 1.1), (18.9, .06, .8, .7, .6)):
            y = c[:int(n * SR)] * np.hanning(int(n * SR) * 2)[-len(c[:int(n * SR)]):]; y = sg.resample(y, int(len(y) / st)); y = filt(peak_to(y, 0), 'low', 1800); place(x, room(np.array([np.cos(p * np.pi / 2), np.sin(p * np.pi / 2)])[:, None] * y, 1.4, 2200, .6, .02, 4), at, g * .8)
    if fl: y = synth.flutter(S, i)[:, :x.shape[1]]; x = x + y * 10 ** ((-30 + fl - lufs(y)) / 20)
    return x, lv
LOUD = {'hill_quiet': -31, 'sea_still': -32, 'drips': -31, 'palace_room': -31, 'village_night': -30, 'sheep': -31, 'stable': -30}
LAYER = {'horn_one': ('_shofar', 3.6, 0), 'horn_ram': ('_shofar', 2.8, 0), 'horn_long': ('_shofar', 6, 0), 'horns_far': ('_shofar', 5.8, 0), 'horns_all': ('_shofar', 5.8, 0), 'great_shout': ('_roar', 5.5, 0), 'drums_wild': ('_drums', 5.8, 0)}
def encode(y, f, rate):
    os.makedirs(os.path.dirname(f), exist_ok=True); y = np.atleast_2d(y); t = f'/tmp/iwt_{os.getpid()}.wav'; sf.write(t, y.T, SR, subtype='PCM_24')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', t, '-map_metadata', '-1', '-c:a', 'libmp3lame', '-b:a', rate, '-ar', '44100', '-id3v2_version', '0', f], check=True); os.remove(t)
def main():
    only = [a for a in sys.argv[1:] if not a.startswith('--')]; w = ids.walk(); P = {}; R = json.load(open(RAW + '/report.json')) if os.path.exists(RAW + '/report.json') else {}
    pick = lambda i: choose('sfx', i)
    for kind in ('sfx', 'amb', 'music'):
        for i in w[kind]:
            if only and i not in only: continue
            f, v = choose(kind, i)
            if kind == 'amb' and i in BED:
                b = bed(i)
                if b is None: continue
                y = fit_loud(b[0], b[1], -8); encode(y, f'{OUT}/amb/{i}.mp3', '96k'); e = short(y); R[f'amb/{i}'] = dict(take='our room tone + ' + ', '.join(p[0] if '.' in p[0] else os.path.basename(choose('amb', p[0])[0]) for p in BED[i][2]), len=round(y.shape[1] / SR, 2), lufs=round(lufs(y), 1), swing=round(float(e.max() - e.min()), 1)); print(kind, i, R[f'amb/{i}'], flush=True); continue
            if kind == 'sfx':
                sp = spec.SFX.get(i)
                if i in LAYER:
                    f = pick(LAYER[i][0])[0]
                    if not f: continue
                    y = cut_sfx(np.atleast_2d(layered(i, pick)), LAYER[i][1], 'all'); g = -3
                elif f and sp: y = cut_sfx(load(f), sp['len'], sp['cut'], sp.get('first', 14)); g = -3 + (sp.get('gain') or 0) / 2; y = soft(y, 1.35)
                elif f: x = load(f).mean(0); y = x if i == 'heartbeat' else cut_sfx(x, 6, 'all') if attack_ms(x) > 30 else x; g = -3
                else: continue
                y = peak_to(y, g); encode(y, f'{OUT}/sfx/{i}.mp3', '96k'); info = dict(len=round(len(y) / SR, 2), attack=round(attack_ms(y), 1), peak=round(db(np.abs(y).max()), 1))
            elif not f: continue
            elif kind == 'amb': y = fit_loud(cut_amb(load(f)[:, :-int(.7 * SR)]), LOUD.get(i, -28), -4); encode(y, f'{OUT}/amb/{i}.mp3', '96k'); e = short(y); info = dict(len=round(y.shape[1] / SR, 2), lufs=round(lufs(y), 1), swing=round(float(e.max() - e.min()), 1))
            else: y = fit_loud(under(i, cut_music(load(f), spec.MUSIC[i]['sec'])), -20, -1.5); encode(y, f'{OUT}/music/{i}.mp3', '128k'); e = short(y); info = dict(len=round(y.shape[1] / SR, 2), lufs=round(lufs(y), 1), swing=round(float(np.percentile(e, 98) - np.percentile(e, 5)), 1), quiet=round(float((e < np.median(e) - 24).mean()), 2))
            s = S.get(f, {}); R[f'{kind}/{i}'] = dict(take=os.path.basename(f), worth=round(v, 2), **info, clap=s.get('clap'), rank=s.get('rank'), like=s.get('like'), tags=dict(list(s.get('tags', {}).items())[:4])); print(kind, i, R[f'{kind}/{i}'], flush=True)
    json.dump(R, open(RAW + '/report.json', 'w'), indent=0)
if __name__ == '__main__': main()
