"""Cuts the trailer together: python3 tools/trailer.py [spec] [out]. Shots come from tools/film.mjs, words and music from the game itself."""
import json, subprocess, sys, os
S = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'content/trailer.json')); out = sys.argv[2] if len(sys.argv) > 2 else 'art/film/trailer.mp4'; X = S.get('fade', .5)
secs = {s['name']: s['secs'] for s in S['shots']}; lift = {s['name']: s['gamma'] for s in S['shots'] if 'gamma' in s}; order = S['cut']; inp, vf, at, t = [], [], {}, 0
for i, n in enumerate(order):
    d = secs.get(n, S['cards'].get(n, {}).get('secs')); at[n] = t; t += d - X
    inp += ['-i', f'art/film/{n}.mp4'] if n in secs else ['-loop', '1', '-framerate', '24', '-t', str(d), '-i', f'art/film/{n}.png']; vf.append(f'[{i}:v]fps=24,scale=1920:1080,setsar=1,format=yuv420p,settb=AVTB' + (f',eq=gamma={lift[n]}' if n in lift else '') + f'[v{i}]')
total = t + X; prev, clock = 'v0', 0
for i, n in enumerate(order[1:], 1): clock = at[n]; vf.append(f'[{prev}][v{i}]xfade=transition={"fadewhite" if n in S.get("white", []) else "fade"}:duration={X}:offset={clock:.3f}[x{i}]'); prev = f'x{i}'
k = len(order)
for c in S.get('over', []): inp += ['-loop', '1', '-framerate', '24', '-t', str(c['secs']), '-i', f"art/film/{c['name']}.png"]; a = at[c['on']] + c.get('after', 0); vf.append(f"[{k}:v]format=rgba,fade=in:st=0:d=0.6:alpha=1,fade=out:st={c['secs'] - .6}:d=0.6:alpha=1,setpts=PTS+{a}/TB[o{k}]"); vf.append(f"[{prev}][o{k}]overlay=eof_action=pass[y{k}]"); prev = f'y{k}'; k += 1
vf.append(f'[{prev}]fade=in:st=0:d=1.2,fade=out:st={total - 1.2:.3f}:d=1.2,format=yuv420p[V]'); mix = []
for a in S['sound']:
    inp += ['-i', 'public/' + a['file']]; st = at[a['on']] + a.get('after', 0); L = a.get('secs'); f = f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo" + (f",atrim=start={a.get('from', 0)}:duration={L},asetpts=PTS-STARTPTS,afade=in:d={a.get('in', 1.5)},afade=out:st={L - a.get('out', 2)}:d={a.get('out', 2)}" if L else '') + (',aecho=.8:.7:60|110:.16|.10' if a.get('room') else '') + f",volume={a.get('gain', 0)}dB,adelay={int(st * 1000)}:all=1[a{k}]"; vf.append(f); mix.append(f'[a{k}]'); k += 1
vf.append(''.join(mix) + f'amix=inputs={len(mix)}:normalize=0,alimiter=limit=.89,apad,atrim=duration={total:.3f},loudnorm=I=-16:TP=-1.5[A]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inp, '-filter_complex', ';'.join(vf), '-map', '[V]', '-map', '[A]', '-t', f'{total:.3f}', '-c:v', 'libx264', '-crf', '21', '-preset', 'fast', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True); print(out, f'{total:.1f}s', {n: round(v, 1) for n, v in at.items()})
