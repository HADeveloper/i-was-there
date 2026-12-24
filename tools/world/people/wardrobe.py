"""Dresses the mannequin: wardrobe.py kind [hem] -> art/tmp/people/w_<kind>.npz holding each layer. Blender does the falling."""
import sys, os, json, subprocess, numpy as np
import mannequin as M, skel
HERE = os.path.dirname(os.path.abspath(__file__)); TMP = os.path.join(HERE, '../../../art/tmp/people'); os.makedirs(TMP, exist_ok=True)
def drape(name, BV, BF, GV, GF, par):
    i, o = f'{TMP}/{name}.in.npz', f'{TMP}/{name}.out.npz'; np.savez(i, BV=BV, BF=BF, GV=GV, GF=GF, par=json.dumps(par)); r = subprocess.run(['blender', '-b', '--factory-startup', '-P', f'{HERE}/drape.py', '--', i, o], capture_output=True, text=True)
    print(name, *[l for l in r.stdout.splitlines() if l.startswith('cloth') or l.startswith('N ') or 'DRAPED' in l or 'Error' in l][:9], *(r.stderr.splitlines()[-4:] if 'DRAPED' not in r.stdout else []), flush=True); z = np.load(o); return z['V'], z['F']
def dress(name, kind='man', hem=.11, sleeve=.86, shawl=True, cloak=False, wide=1.42):
    L, BV, BF = M.body(kind); K = M.KIND[kind]; h = K['h']; L['hem'] = hem; J = {k: np.asarray(v).tolist() for k, v in skel.joints(L).items()}; belt = .625 * h; out = dict(BV=BV, BF=BF, L=json.dumps({k: np.asarray(v).tolist() for k, v in L.items()}), belt=belt, kind=kind)
    GV, GF = M.solid_tunic(L, K, hem, .05 if hem < .3 else .025, arm_to=1. if sleeve > .3 else .4); par = dict(J=J, voxel=.014, hem=hem, neck=.082, rest=[[0, wide], [.45 * h, wide], [.6 * h, 1 + (wide - 1) * .8], [.75 * h, 1.12], [.82 * h, 1.0]], sleevewide=1.3, belt=belt, beltk=.80, frames=55, pin=[.835 * h, .85 * h, .13]); par.update(dict(sleeve=sleeve) if sleeve > .3 else dict(armcut=sleeve))
    T = drape(name + '_tunic', BV, BF, GV, GF, par); out.update(TV=T[0], TF=T[1]); cv = np.vstack([BV, T[0]]); cf = np.vstack([BF, T[1] + len(BV)]); low = .70 * h
    if shawl: SV, SF = M.solid_shawl(L, K, low); S = drape(name + '_shawl', cv, cf, SV, SF, dict(J=J, voxel=.0125, hem=low, neck=.070, armcut=.62, rest=[[low, 1.32], [.80 * h, 1.22], [.86 * h, 1.10], [h, 1.05]], sleevewide=1.22, long=1.05, gap=.006, frames=50, pin=[.868 * h, .885 * h, .12])); out.update(SV=S[0], SF=S[1])
    if cloak: ch = cloak if cloak is not True else .28 * h; CV, CF = M.solid_tunic(L, K, ch, .07, .105, .15, .046); C = drape(name + '_cloak', cv, cf, CV, CF, dict(J=J, voxel=.016, hem=ch, neck=.074, armcut=1.02, one=[-.02, -.06], rest=[[0, 1.38], [.5 * h, 1.34], [.75 * h, 1.18], [.85 * h, 1.05]], sleevewide=1.25, long=1.03, gap=.007, frames=50, bend=1.2, pin=[.835 * h, .85 * h, .14])); out.update(CV=C[0], CF=C[1])
    np.savez(f'{TMP}/w_{name}.npz', **out); return out
SETS = {'man': dict(kind='man'), 'woman': dict(kind='woman', hem=.09), 'mattan': dict(kind='old', hem=.10, sleeve=.86, shawl=False, cloak=True), 'shimon': dict(kind='man', hem=.35, sleeve=.18, shawl=False, cloak=.60 * 1.72), 'youth': dict(kind='man', hem=.50, sleeve=.6), 'heavy': dict(kind='heavy', hem=.10), 'old': dict(kind='old', hem=.09), 'crone': dict(kind='woman', hem=.08, wide=1.3), 'mantle': dict(kind='man', hem=.10, shawl=False, cloak=.40 * 1.72), 'angel': dict(kind='man', hem=.06, sleeve=.95, shawl=False, wide=1.6)}
if __name__ == '__main__':
    for n in sys.argv[1:]: dress(n, **SETS[n])
