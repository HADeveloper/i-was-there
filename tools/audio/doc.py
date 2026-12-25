"""Write docs/SOUND.md from the report that master.py leaves.   python tools/audio/doc.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ids, spec, master as M
R = json.load(open(M.RAW + '/report.json')); w = ids.walk()
WHAT = {'horn_one': 'one ram\'s horn at night, answered by the valley', 'horn_ram': 'your own ram\'s horn, close and raw', 'horn_long': 'the seven horns held in one long blast', 'horns_far': 'seven horns heard from the wall, far below', 'horns_all': 'three hundred horns, ragged, from three sides', 'great_shout': 'a whole people shouting at once', 'drums_wild': 'the prophets\' drums breaking loose', 'glory_hit': 'light arriving: a low warm note and a choir opening', 'heartbeat': 'three heartbeats, 2.6 s, so repeated plays keep the pulse', 'glory': 'a hushed hum with a shimmer above it'}
LAY = {'horns_far': '7 short blasts from 2 takes, each at its own pitch and time, darkened', 'horns_all': '14 short blasts from 2 takes, each at its own pitch, time and place', 'horn_long': '2 takes together, a little apart in pitch', 'horn_one': 'with valley echo', 'horn_ram': 'dry', 'great_shout': '4 pitch-shifted copies and a low rumble', 'drums_wild': 'cut from a longer take'}
def how(kind, i, r):
    t = r['take']
    if 'room tone' in t:
        s = [p[0].split('.')[0] for p in M.BED[i][2]]; return 'our synth: room tone' + (', lamp flutter' if M.BED[i][3] else '') + (' + ' + ', '.join(s) + (' set far back' if max(p[1] for p in M.BED[i][2]) < 0 else '') if s else '') + (', two faint creaks' if i == 'library' else '')
    m = {'medium': 'SA3 medium', 'sm-sfx': 'SA3 small sfx', 'synth': 'our synth', 'init': 'our synth choir, re-sung by SA3 medium'}[t.split('.')[1]]
    if kind == 'music' and i in M.UNDER: m += ' + our synth low strings'
    return m + (f' ({t.split(".")[0].strip("_")} take), {LAY[i]}' if i in LAY else '')
o = ['# Sound', '', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'SOUND.head.md')).read().strip(), '']
for kind, h in (('music', 'Music'), ('amb', 'Places'), ('sfx', 'Sounds')):
    o += [f'## {h} ({len(w[kind])})', '', '| id | what was asked for | made with | s | stories |', '|---|---|---|---|---|']
    for i in sorted(w[kind]):
        r = R.get(f'{kind}/{i}'); d = {'sfx': spec.SFX, 'amb': spec.AMB, 'music': spec.MUSIC}[kind].get(i)
        if not r: continue
        if i in WHAT and not (kind == 'music'): t = WHAT[i]
        elif kind == 'music': p = d['p'][0]; t = p.split('Instruments: ')[1].split('. ')[0] + ': ' + '. '.join(p.split('Instruments: ')[1].split('. ')[1:]).split('.')[0]
        else: t = d['hear'] if kind == 'sfx' else d['p'][-1].replace(spec.A, '').replace(spec.AE, '').replace(', unintelligible', '')
        st = []; [st.append(m[0]) for m in w[kind][i] if m[0] not in st]; o.append(f"| `{i}` | {t} | {how(kind, i, r)} | {r['len']:g} | {', '.join(st)} |")
    o.append('')
open(os.path.join(M.ROOT, 'docs/SOUND.md'), 'w').write('\n'.join(o)); print(len(o))
