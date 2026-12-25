"""The fall of the wall of Jericho: one short take of a building coming down, played slow and deep and again and again
from nearer and nearer, over a rumble in the ground, till the last stones run out.   .venv/bin/python tools/audio/wall_long.py"""
import subprocess, os, numpy as np, scipy.signal as sg
SR = 44100; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); rng = np.random.default_rng(6)
def read(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, 'f4').astype(float)
take = read(f'{ROOT}/tools/audio/takes/wall_fall.mp3'); pebbles = read(f'{ROOT}/public/audio/sfx/pebbles.mp3'); N = int(15.5 * SR); out = np.zeros(N); T = np.arange(N) / SR
def slow(x, k): return np.interp(np.arange(0, len(x) - 1, k), np.arange(len(x)), x)          # slower and deeper together, as a tape
def cut(x, lo=None, hi=None): return sg.sosfiltfilt(sg.butter(2, [lo, hi] if lo and hi else lo or hi, 'low' if not lo else 'high' if not hi else 'band', fs=SR, output='sos'), x)
def lay(x, at, g, fin=.05, fout=.6):
    global out
    x = x.copy(); a, b = int(fin * SR), int(fout * SR); x[:a] *= np.linspace(0, 1, a); x[-b:] *= np.linspace(1, 0, b) ** 1.5; i = int(at * SR); n = min(len(x), N - i); out[i:i + n] += g * x[:n]
def env(p): return np.interp(T, [a for a, _ in p], [b for _, b in p])
lay(cut(slow(take, .30), hi=420), 0, 1.5, .3, 2.5)                                             # the ground groans first
crack = rng.normal(0, 1, int(.5 * SR)) * np.exp(-np.arange(int(.5 * SR)) / SR * 16); [lay(cut(crack, 90, 1800 * k), a, .5 * k, .002, .1) for a, k in ((.35, .7), (1.0, 1.), (1.25, .6), (2.1, 1.))]
lay(slow(take, .55), 1.0, 1.0, .5, 2.); lay(slow(take, .72), 2.4, 1.25, .1, 1.5); lay(slow(take, .50), 3.6, 1.3, .2, 2.); lay(slow(take, .85), 4.6, 1.2); lay(slow(take, 1.0), 6.3, .95); lay(slow(take, .62), 6.8, 1.0, .2, 3.); lay(take, 9.6, .28, .4, 2.5)
rum = cut(rng.normal(0, 1, N), 26, 95); rum /= abs(rum).max(); wob = 1 + .5 * cut(rng.normal(0, 1, N), hi=5) / .012 * .25; out += .95 * rum * np.clip(wob, .3, 1.8) * env([(0, 0), (.6, .35), (2.5, .7), (5, 1), (8, .85), (11, .35), (14.5, 0), (15.5, 0)])
for a, k, g in ((8.6, .8, .35), (10.2, 1., .30), (11.4, .9, .24), (12.6, 1.1, .16), (13.5, 1., .10)): lay(slow(pebbles, k), a, g, .02, .3)
out *= env([(0, 1), (12, 1), (15.4, 0), (15.5, 0)]); out = np.tanh(out / np.percentile(abs(out), 99.2) * .95); out -= out.mean(); out *= .84 / abs(out).max()
print('seconds', len(out) / SR, 'by half seconds', [round(float(np.sqrt(np.mean(out[i:i + SR // 2] ** 2))), 2) for i in range(0, N, SR // 2)])
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-map_metadata', '-1', '-c:a', 'libmp3lame', '-b:a', '96k', f'{ROOT}/public/audio/sfx/wall_fall.mp3'], input=out.astype('f4').tobytes(), check=True)
