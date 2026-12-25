"""Write the job list for sa3_batch.py, shepherd's ids first.   python tools/audio/jobs.py > jobs.json [only ids…]"""
import json, os, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ids, spec
RAW = os.environ.get('IWT_RAW', os.path.abspath(f'{__file__}/../../../../i-was-there-tools/audio-raw'))
only = set(sys.argv[1:]) - {'+'}; w = ids.walk(); jobs = []
story = {}
for k in w:
    for i, m in w[k].items(): story[(k, i)] = '0' if m[0][0] == 'shepherd' else '1' if m[0][0] in ('hills', 'road', 'star') else '2'
def seed(i, n): return zlib.crc32(f'{i}/{n}'.encode()) % 100000 + n
def add(kind, i, sp, secs, takes):
    if only and i not in only: return
    n = 0
    for dit, cnt in takes:
        for c in range(cnt):
            p = sp['p'][c % len(sp['p'])]
            jobs.append(dict(out=f'{RAW}/{kind}/{i}.{dit}.{c}.wav', prompt=p, seconds=secs, seed=seed(i, n), dit=dit, kind=kind, id=i, c=c, o=story.get((kind, i), '2'))); n += 1
for i, sp in spec.SFX.items(): add('sfx', i, sp, sp['gen'], [('medium', sp.get('seeds', 3)), ('sm-sfx', 3)])
for i, sp in spec.AMB.items(): add('amb', i, sp, 36, [('sm-sfx', 3)] + ([('medium', 1)] if '+' in sys.argv else []))
for i, sp in spec.MUSIC.items(): add('music', i, sp, sp['sec'] + 18, [('medium', sp.get('seeds', 2))])
for i in ('glory', 'host', 'glory_hit'):          # our own choir, sung again by the model: our harmony, its realism
    kind = 'sfx' if i == 'glory_hit' else 'music'; f = f'{RAW}/{kind}/{i}.synth.0.wav'
    if (not only or i in only) and os.path.exists(f):
        for c, sg in enumerate((.55, .75)):
            p = 'TrackType: SFX, a sudden bloom of heavenly light, a wordless choir and a deep warm low note swelling at once, shimmering, cathedral reverb' if kind == 'sfx' else spec.MUSIC[i]['p'][0]
            jobs.append(dict(out=f'{RAW}/{kind}/{i}.init.{c}.wav', prompt=p, seconds=6 if kind == 'sfx' else 74 if i == 'glory' else 80, seed=seed(i, 50 + c), dit='medium', init=f, sigma=sg, kind=kind, id=i, c=c, o='0'))
for kind, d in spec.ALT.items():
    for i, p in d.items():
        for dit, cnt in (('medium', 4 if i == '_shofar' else 2 if kind == 'sfx' else 1), ('sm-sfx', 0 if i == '_shofar' else 2)):
            for c in range(cnt): jobs.append(dict(out=f'{RAW}/{kind}/{i}.{dit}.a{c}.wav', prompt=('TrackType: SFX, ' if kind == 'sfx' else 'TrackType: SFX, Ambience, ') + p, seconds=(spec.SFX if kind == 'sfx' else {i: dict(gen=36)})[i]['gen'], seed=seed(i, 70 + c), dit=dit, kind=kind, id=i, c=3 + c, o='1.5'))
jobs.sort(key=lambda j: (j['o'], j['c'], j['dit'] == 'medium', {'sfx': 0, 'music': 2, 'amb': 1}[j['kind']]))   # one take of everything first, then more
json.dump(jobs, sys.stdout, indent=0)
