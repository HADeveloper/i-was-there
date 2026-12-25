import json,sys,re,difflib
from mlx_audio.stt.utils import load_model
s=sys.argv[1]; S=json.load(open(f'public/stories/{s}/story.json')); m=load_model('mlx-community/parakeet-tdt-0.6b-v3'); n=lambda t: re.sub(r"[^a-z' ]",' ',t.lower().replace('’',"'")).split(); L=[]
def f(o):
    if isinstance(o,dict):
        a=o.get('a')
        if a and o.get('text'): L.append((a,o['text'],o.get('who','')))
        for v in o.values(): f(v)
    elif isinstance(o,list):
        for v in o: f(v)
f(S); print(len(L),L[:1])
import glob,os
for a,t,w in L:
    p=[x for x in (f'public/stories/{s}/v/{a}.mp3',f'public/stories/{s}/{a}',f'public/{a}') if os.path.exists(x)]
    if not p: print('MISSING',a,t[:40]); continue
    h=m.generate(p[0]).text; r=difflib.SequenceMatcher(None,n(t),n(h)).ratio()
    if r<.93: print(f'{r:.2f} {w} | {t} || {h.strip()}')
