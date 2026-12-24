"""Ears by proxy. Scores every raw take on the CPU and caches the result in RAW/scores.json.

clap : how well the take matches its plain description (LAION CLAP), and its rank against every other description of that kind
tags : AudioSet tags from an AST classifier; speech/singing/music where there should be none is a fault
  python tools/audio/score.py [--dir DIR --out FILE]
"""
import glob, json, os, sys
import numpy as np, soundfile as sf, librosa, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import spec, synth
from transformers import ClapModel, ClapProcessor, AutoFeatureExtractor, ASTForAudioClassification
torch.set_num_threads(4); RAW = synth.RAW
EXTRA = {'glory_hit': 'a heavenly choir chord blooming with light', 'heartbeat': 'a heartbeat', 'glory': 'heavenly shimmering choir ambience', 'horn_long': "a shofar, ram's horn blowing a long note", 'horn_one': "a shofar, ram's horn blowing", 'horn_ram': "a shofar, ram's horn blowing", 'horns_all': 'many horns blowing together', 'horns_far': 'horns blowing in the distance', 'great_shout': 'a huge crowd shouting', 'drums_wild': 'wild tribal drumming'}
def hear(kind, i):
    d = {'sfx': spec.SFX, 'amb': spec.AMB, 'music': spec.MUSIC}[kind].get(i); return d['hear'] if d else EXTRA[i]
arg = lambda f, d: sys.argv[sys.argv.index(f) + 1] if f in sys.argv else d
def main():
    D = arg('--dir', RAW); out = arg('--out', RAW + '/scores.json'); S = json.load(open(out)) if os.path.exists(out) else {}
    ext = 'mp3' if '--dir' in sys.argv else 'wav'
    fs = [f for k in ('sfx', 'music', 'amb') for f in sorted(glob.glob(f'{D}/{k}/*.{ext}')) if f not in S or S[f]['m'] < os.path.getmtime(f)]
    if not fs: return
    cm = ClapModel.from_pretrained('laion/larger_clap_general').eval(); cp = ClapProcessor.from_pretrained('laion/larger_clap_general')
    A = 'MIT/ast-finetuned-audioset-10-10-0.4593'; am = ASTForAudioClassification.from_pretrained(A).eval(); af = AutoFeatureExtractor.from_pretrained(A)
    names = {k: [i for i in list(d) + [e for e in EXTRA if (e == 'glory') == (k == 'amb') and k != 'music'] if not i.startswith('_') or k == 'sfx'] for k, d in (('sfx', spec.SFX), ('amb', spec.AMB), ('music', spec.MUSIC))}
    def feat(o): return o if torch.is_tensor(o) else o.pooler_output
    with torch.no_grad():
        te = {}
        for k, ns in names.items():
            t = feat(cm.get_text_features(**cp(text=[hear(k, i) for i in ns], return_tensors='pt', padding=True))); te[k] = t / t.norm(dim=-1, keepdim=True)
        for q, f in enumerate(fs):
            k = f.split('/')[-2]; i = os.path.basename(f).split('.')[0]
            try: x, sr = librosa.load(f, sr=48000, mono=True)
            except Exception as e: print('bad', f, e); continue
            x = x / (np.abs(x).max() + 1e-9) * .5; segs = [x] if len(x) <= 480000 else [x[a:a + 480000] for a in np.linspace(0, len(x) - 480000, 3).astype(int)]
            ae = 0; tags = 0
            for s in segs:
                try: inp = cp(audio=s, sampling_rate=48000, return_tensors='pt')
                except Exception: inp = cp(audios=s, sampling_rate=48000, return_tensors='pt')
                e = feat(cm.get_audio_features(**{a: b for a, b in inp.items() if a in ('input_features', 'is_longer')})); ae = ae + e / e.norm(dim=-1, keepdim=True)
                y = librosa.resample(s, orig_sr=48000, target_sr=16000); tags = tags + torch.sigmoid(am(**af(y, sampling_rate=16000, return_tensors='pt')).logits[0])
            ae = ae / ae.norm(); sim = (te[k] @ ae[0]).numpy(); me = names[k].index(i) if i in names[k] else 0; tags = (tags / len(segs)).numpy()
            top = np.argsort(-tags)[:8]
            S[f] = dict(m=os.path.getmtime(f), clap=round(float(sim[me]), 3), rank=int((sim > sim[me]).sum()) + 1, like=names[k][int(sim.argmax())], tags={am.config.id2label[int(a)]: round(float(tags[a]), 2) for a in top if tags[a] > .03}, bad={l: round(float(tags[am.config.label2id[l]]), 2) for l in ('Speech', 'Singing', 'Music', 'Vehicle', 'Engine') if tags[am.config.label2id[l]] > .05})
            if q % 20 == 0: json.dump(S, open(out, 'w')); print(q, len(fs), flush=True)
    json.dump(S, open(out, 'w'))
if __name__ == '__main__': main()
