"""Batch runner for Stable Audio 3 (MLX): many prompts in one process, one model load each.

  tools/gpu.sh <sa3>/optimized/mlx/.venv/bin/python tools/audio/sa3_batch.py jobs.json [--budget 270]

jobs.json: [{"out","prompt","seconds","seed","dit"?="medium","steps"?=8,"init"?,"sigma"?}]
Finished outs are skipped, so an interrupted or over-budget run just gets run again. Exit 3 = work remains.
"""
import json, os, sys, time, math, pathlib, contextlib, io
SA3 = os.environ.get('SA3', os.path.abspath(f'{__file__}/../../../../i-was-there-tools/stable-audio-3/optimized/mlx'))
sys.path[:0] = [SA3 + '/scripts', SA3]
import numpy as np, mlx.core as mx
import sa3_mlx as S
g = S.main.__globals__

def run(jobs, dit, budget, t0):
    dec_name = S.DIT_CHOICES[dit]['default_decoder']; dt = mx.float16
    enc = g['T5Gemma'].from_npz(str(g['ensure_local'](S.T5GEMMA_NPZ_REL)))
    pad, secs = g['load_conditioner_from_npz'](str(g['ensure_local'](S.DIT_CHOICES[dit]['ckpt'])), prefix='cond.')
    cond = []
    for j in jobs:
        e, m = enc.encode([j['prompt']], max_len=256); s = secs(j['seconds']).astype(dt)
        x = mx.concatenate([g['apply_prompt_padding'](e.astype(dt), m, pad.astype(dt)), s], axis=1); mx.eval(x, s); cond.append((x, s[:, 0, :]))
    del enc; S._free_to_pool()
    init = {}
    if any(j.get('init') for j in jobs):
        em, mod = S.load_encoder(dec_name, mx.float32)
        for i, j in enumerate(jobs):
            if not j.get('init'): continue
            T = math.ceil(j['seconds'] * 44100 / 4096); Te = math.ceil(T * 16 / mod) * mod // 16; n = Te * 4096
            a = S.read_wav(j['init'])[:, :n]; a = np.pad(a, ((0, 0), (0, n - a.shape[1])))
            l = em(mx.array(S.patch_audio(a[None], patch_size=256)))[..., :T]; mx.eval(l); init[i] = l.astype(dt)
        del em; S._free_to_pool()
    model, _ = S.load_dit(dit, T_lat=323, dtype=dt); lat = []; done = 0
    for i, j in enumerate(jobs):
        # leave room to decode what has been sampled
        el = time.time() - t0
        if i and el > budget * .72: break
        T = math.ceil(j['seconds'] * 44100 / 4096); sg = float(j.get('sigma', 1)); x, gc = cond[i]
        n = mx.random.normal((1, 256, T), dtype=dt, key=mx.random.key(j['seed']))
        if i in init: n = init[i] * (1 - sg) + n * sg
        sig = g['build_pingpong_schedule'](j.get('steps', 8), sigma_max=sg, use_logsnr_shift=True)
        l = g['sample_flow_pingpong'](lambda a, t: model(a, t, x, gc, local_add_cond=None), n, sig, seed=j['seed'] + 1)
        mx.eval(l); lat.append(l); print(f"  {os.path.basename(j['out'])} {time.time()-t0:.0f}s", flush=True)
    del model; S._free_to_pool()
    dec, chunkf, (ch, ov) = S.load_decoder(dec_name, mx.float32)
    for j, l in zip(jobs, lat):
        l = l.astype(mx.float32); T = l.shape[-1]
        if T > ch + 2 * ov: p = chunkf(dec, l, ch, ov)
        elif T % 2 == 0: p = dec(l)
        elif T > 6: p = chunkf(dec, l, 2, 2)
        else: p = dec(mx.concatenate([l, l[..., -1:]], axis=-1))[..., :T * 16]
        a = g['patched_decode'](p, patch_size=256, channels=2); mx.eval(a)
        a = np.array(a.astype(mx.float32))[0][:, :int(j['seconds'] * 44100)]
        os.makedirs(os.path.dirname(j['out']), exist_ok=True)
        import soundfile as sf
        tmp = j['out'] + '.part'; sf.write(tmp, np.clip(a.T, -4, 4), 44100, format='WAV', subtype='FLOAT'); os.replace(tmp, j['out']); done += 1
    del dec; S._free_to_pool(); return done

def main():
    budget = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 270
    jobs = [j for j in json.load(open(sys.argv[1])) if not os.path.exists(j['out'])]; t0 = time.time(); tot = len(jobs); n = 0
    while jobs and time.time() - t0 < budget * .8:         # the front of the list decides; the small model is quick, so give it a long run
        dit = jobs[0].get('dit', 'medium'); js = [j for j in jobs[:140] if j.get('dit', 'medium') == dit][:14 if dit == 'medium' else 60]
        k = run(js, dit, budget, t0); n += k; jobs = [j for j in jobs if not os.path.exists(j['out'])]
        print(f'{dit}: {n}/{tot} {time.time()-t0:.0f}s', flush=True)
    sys.exit(0 if n >= tot else 3)
main()
