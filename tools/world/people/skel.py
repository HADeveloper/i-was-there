"""The one skeleton everybody shares, and weights that suit robes.
Model space: metres, y up, facing +z, the person's left is +x. Every bone rests with no rotation, so the game can pose anybody with the same code."""
import numpy as np

SK = 8
BONES = [('hips', None), ('spine', 'hips'), ('chest', 'spine'), ('neck', 'chest'), ('head', 'neck'), ('jaw', 'head')]
for s in 'LR': BONES += [('clav' + s, 'chest'), ('arm' + s, 'clav' + s), ('fore' + s, 'arm' + s), ('hand' + s, 'fore' + s), ('fing' + s, 'hand' + s), ('thigh' + s, 'hips'), ('shin' + s, 'thigh' + s), ('foot' + s, 'shin' + s)]
for i in range(SK): BONES += [(f'sk{i}a', 'hips'), (f'sk{i}b', f'sk{i}a')]
IDX = {b: i for i, (b, _) in enumerate(BONES)}


def joints(L):
    """L: landmarks {hip, knee, ankle, neck, head, chin, top, shoulder, elbow, wrist, knuckle, tip (left side), hem, rad}. Returns {bone: xyz}."""
    J = {}; m = np.array([-1, 1, 1.]); a = lambda k: np.array(L[k], float)
    hipy = L['hip'][1]; ny = L['neck'][1]
    J['hips'] = np.array([0, hipy, L['hip'][2]]); J['spine'] = np.array([0, hipy + .26 * (ny - hipy), L['hip'][2]])
    J['chest'] = np.array([0, hipy + .56 * (ny - hipy), (L['hip'][2] + L['neck'][2]) / 2]); J['neck'] = a('neck'); J['head'] = a('head'); J['jaw'] = a('jaw')
    for s, k in (('L', 1), ('R', -1)):
        f = lambda v: v if k == 1 else v * m
        sh = L.get('shoulder' + s); g = lambda n: np.array(L.get(n + s, None) if L.get(n + s) is not None else f(a(n)), float)
        J['clav' + s] = np.array([.03 * k, g('shoulder')[1] - .01, g('shoulder')[2]])
        J['arm' + s], J['fore' + s], J['hand' + s], J['fing' + s] = g('shoulder'), g('elbow'), g('wrist'), g('knuckle')
        J['thigh' + s], J['shin' + s], J['foot' + s] = g('hip'), g('knee'), g('ankle')
    ky, hy = L['knee'][1], max(.03, L['hem'])
    if hy > ky - .12: ky = hy + .5 * (hipy - hy)       # short tunics bend half way down instead
    for i in range(SK):
        t = 2 * np.pi * i / SK; d = np.array([np.sin(t), 0, np.cos(t)])        # 0 front, 2 left, 4 back, 6 right
        r0, r1 = L['rad']; J[f'sk{i}a'] = np.array([0, hipy, L['hip'][2]]) + d * r0 * .55; J[f'sk{i}b'] = np.array([0, ky, L['hip'][2]]) + d * (r0 * .4 + r1 * .4)
        J[f'sk{i}e'] = np.array([0, hy, L['hip'][2]]) + d * r1 * .85
    J['tipL'] = np.array(L.get('tipL', L['tip']), float); J['tipR'] = np.array(L.get('tipR', a('tip') * m), float)
    return J


sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def chain(x, cuts):
    """x rises along the chain; cuts [(value, half width)] between consecutive bones. Returns weights (n, len(cuts)+1)."""
    up = [np.ones_like(x)] + [sm(c - h, c + h, x) for c, h in cuts] + [np.zeros_like(x)]
    return np.stack([np.clip(up[i] - up[i + 1], 0, 1) for i in range(len(up) - 1)], 1)


def arm_side(V, L, s):
    """How much a point belongs to the arm: a line in the front view from the neck side over the shoulder, through the armpit and down the gap."""
    k = 1 if s == 'L' else -1; x, y = V[:, 0] * k, V[:, 1]
    P = np.array(L.get('gap' + s, L['gap']), float)     # [[x,y] shoulder top, armpit, ..., below the hand], going down
    xs = np.interp(-y, -P[:, 1], P[:, 0]); w = np.interp(-y, -P[:, 1], np.linspace(.055, .004, len(P)) if len(P) != 3 else [.06, .03, .004])
    return sm(-w, w, x - xs)


def weights(V, F, L, smooth=3, arm=None):
    J = joints(L); n = len(V); W = np.zeros((n, len(BONES))); x, y, z = V.T; put = lambda b, w: np.add.at(W, (slice(None), IDX[b]), w)
    arm = arm or {s: arm_side(V, L, s) for s in 'LR'}; body = 1 - np.clip(arm['L'] + arm['R'], 0, 1)
    for s in 'LR':
        S, E, H, K = J['arm' + s], J['fore' + s], J['hand' + s], J['fing' + s]
        d1 = (E - S) / np.linalg.norm(E - S); d2 = (H - E) / np.linalg.norm(H - E); l1 = np.linalg.norm(E - S); l2 = np.linalg.norm(H - E); l3 = np.linalg.norm(K - H)
        dm = d1 + d2; dm /= np.linalg.norm(dm); t = (V - E) @ dm                      # 0 at the elbow
        c = chain(t, [(0, .055), (l2 * (d2 @ dm), .03), ((K - E) @ dm, .02)])
        for b, i in (('arm', 0), ('fore', 1), ('hand', 2), ('fing', 3)): put(b + s, arm[s] * c[:, i])
    hipy = J['hips'][1]
    # beards and head cloths in front of the chest follow the head less and less
    lowf = L.get('beard', 0); front = sm(J['neck'][2], J['neck'][2] + .06, z) * (1 - sm(.09, .14, np.abs(x))); ny, hy = J['neck'][1], J['head'][1]
    chin = L['chin'][1]; hw = np.where(front > 0, 0, 0) + 0.
    ax = chain(y, [(J['spine'][1], .09), (J['chest'][1], .09), (ny, .05), ((ny + hy) / 2 + .02, .035)])     # hips, spine, chest, neck, head
    if True:
        lo = chin - max(.01, lowf); fh = sm(lo, chin + .005, y) * front; ax = ax * (1 - fh)[:, None]; ax[:, 4] += fh
    clav = sm(.05, .13, np.abs(x)) * sm(J['chest'][1], J['armL'][1], y) * (1 - sm(ny - .02, ny + .05, y)) * .6
    sk = 1 - sm(hipy - .16, hipy + .05, y); hem = L['hem']; leg = (1 - sm(hem - .012, hem + .012, y)) if hem > .05 else (1 - sm(.0, .06, y)) * 0
    fm = L.get('footmask')
    if fm is not None: leg = np.maximum(leg, fm(V))
    for b, i in (('hips', 0), ('spine', 1), ('chest', 2), ('neck', 3), ('head', 4)): put(b, body * ax[:, i] * (1 - sk) * (1 - (clav if b == 'chest' else 0)))
    for s, k in (('L', 1), ('R', -1)): put('clav' + s, body * ax[:, 2] * (1 - sk) * clav * (x * k > 0))
    # legs that show under the hem
    for s, k in (('L', 1), ('R', -1)):
        side = sm(-.012, .012, x * k); a = J['foot' + s]; c = chain(-y, [(-J['shin' + s][1], .06), (-(a[1] + .01), .03)])
        c2 = c.copy(); toe = sm(a[2] + .03, a[2] + .07, z) * (y < a[1] + .06); c2 = c * (1 - toe)[:, None]; c2[:, 2] += toe
        for b, i in (('thigh', 0), ('shin', 1), ('foot', 2)): put(b + s, body * sk * leg * side * c2[:, i])
    az = np.arctan2(x, z - J['hips'][2]) / (2 * np.pi) * SK % SK; i0 = np.floor(az).astype(int) % SK; f = az - np.floor(az); f = sm(0, 1, f)
    r = np.hypot(x, z - J['hips'][2]); cen = np.clip(1 - r / .05, 0, 1)
    ky = J['sk0b'][1]; lowb = 1 - sm(ky - .09, ky + .09, y); hipb = sm(hipy - .16, hipy + .05, y)
    for q, wq in ((i0, 1 - f), ((i0 + 1) % SK, f)):
        for lv, wl in (('a', 1 - lowb), ('b', lowb)):
            col = np.array([IDX[f'sk{i}{lv}'] for i in range(SK)])[q]; W[np.arange(n), col] += body * sk * (1 - leg) * wq * wl
    # even it out over the surface
    if smooth and F is not None:
        import scipy.sparse as sp
        e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]]); A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); A.data[:] = 1
        D = sp.diags(1 / np.maximum(1, np.asarray(A.sum(1)).ravel()))
        for _ in range(smooth): W = .5 * W + .5 * (D @ (A @ W))
    return W


def pack(W, k=4):
    o = np.argsort(-W, 1)[:, :k]; w = np.take_along_axis(W, o, 1); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    q = np.floor(w * 255).astype(int); q[:, 0] += 255 - q.sum(1); o[q == 0] = 0
    return o.astype('uint8'), q.astype('uint8')


def add_skeleton(g, J):
    ids = {}
    for b, p in BONES:
        t = J[b] - (J[p] if p else 0); ids[b] = g.node(name=b, translation=[float(v) for v in t])
        if p: g.j['nodes'][ids[p]].setdefault('children', []).append(ids[b])
    ib = np.tile(np.eye(4), (len(BONES), 1, 1))
    for i, (b, _) in enumerate(BONES): ib[i, :3, 3] = -J[b]
    a = g.acc(ib.transpose(0, 2, 1).reshape(-1, 16).astype('float32'), target=None)
    g.j['skins'].append({'joints': [ids[b] for b, _ in BONES], 'inverseBindMatrices': a, 'skeleton': ids['hips']}); return ids['hips'], len(g.j['skins']) - 1
