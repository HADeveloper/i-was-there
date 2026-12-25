import * as THREE from 'three';
import type { Beat } from '../../story/types';
import { hands as skilled, type Own1 } from '../jonah/hands';
import { flame, saucer } from '../jonah/props';
import type { LandPlus } from '../land';
import { does, doing, tick, WAYS } from '../loaves/poses';
import type { Hand, Own } from '../own';
import type { Rig } from '../people/rig';
import type { Person, Solid } from '../types';
import { crosses, stones, temple, wall } from './city';
import { garden } from './land';
import { along, clamp, DEN, HILL, lerp, LONG, O, on, type P2, type P3, PATH, PI, soft, ss, TOMB, UPPER } from './plan';
import { CLASP, HIM } from './poses';
import { dish as plate, flowers, mark, ointment } from './props';
import { den, upper } from './rooms';
import { Hours } from './sky';
import { litter, textures, tomb } from './tomb';

// "The First Day of the Week" (Luke 23:44-24:12, 24:33-43). The garden outside the wall, two rooms, the hours of three days, and Joanna's own two hands; who stands where is in content/world/joanna.json.
const V = THREE.Vector3; type Raw = { x: number; z: number; yaw: number; speed: number }; const raw = (r: Rig) => r as unknown as Raw;
/** the same shot asked for again: staged differently, or ('') nothing on the stage changes */
const AGAIN: Record<number, string> = { 24: '', 31: '', 57: '', 72: 'inside_b', 79: 'outside', 116: 'among_b', 123: 'among_c' };
/** what hands do, shot by shot; whoever is not named goes on as before */
const WAY: Record<string, Record<string, string>> = {
  far_hill: { magdalene: 'jo_clasp', maryj: 'jo_sorrow' }, tomb_dusk: { magdalene: 'jo_sorrow', maryj: 'jo_sorrow' }, grind: { magdalene: 'jo_sorrow', maryj: 'jo_lap' }, sabbath: { magdalene: '', maryj: '' }, path: { magdalene: 'jo_jar', maryj: 'jo_jar' }, tomb_open: { magdalene: 'jo_jar', maryj: 'jo_jar' }, inside: { magdalene: 'jo_jar', maryj: 'jo_jar' }, two_men: { magdalene: '', maryj: '', angel1: 'jo_shine', angel2: 'jo_shine' }, inside_b: { magdalene: 'jo_wonder', maryj: 'jo_wonder' }, outside: { magdalene: '', maryj: '' },
  room: { magdalene: '', maryj: '', follower: 'jo_calm', peter: 'jo_ready' }, peter_runs: { magdalene: 'jo_wonder', peter: '' }, supper: { follower: '', peter: '', magdalene: '', maryj: '' }, among: { jesus: 'jo_among', follower: 'jo_start', peter: 'jo_start', magdalene: 'jo_start', maryj: 'jo_start' }, among_b: { jesus: 'jo_among', follower: 'jo_wonder', peter: 'jo_wonder', magdalene: 'jo_wonder', maryj: 'jo_wonder' }, among_c: { jesus: 'jo_among', follower: 'jo_wonder', peter: 'jo_wonder', magdalene: 'jo_wonder', maryj: 'jo_wonder' },
};
/** what faces do over that: more or less of a smile, brows up or drawn */
const FACE: Record<string, Record<string, [number, number]>> = {
  far_hill: { magdalene: [-0.4, 0.18], maryj: [-0.38, 0.18] }, tomb_dusk: { magdalene: [-0.36, 0.18], maryj: [-.6, 0.18], arimathea: [-0.34, 0.18] }, grind: { magdalene: [-0.34, 0.18], maryj: [-.5, 0.18] }, sabbath: { magdalene: [-0.32, 0.18], maryj: [-.6, 0.18] }, path: { magdalene: [-0.25, 0.18], maryj: [-0.25, 0.18] }, tomb_open: { magdalene: [-0.25, 0.35], maryj: [-0.25, 0.35] }, inside: { magdalene: [-0.27, 0.35], maryj: [-0.27, 0.35] }, two_men: { angel1: [0.02, 0.1], angel2: [0.08, 0.15], magdalene: [-0.13, 0.5], maryj: [-0.13, 0.5] }, inside_b: { magdalene: [0.05, 0.5], maryj: [0.05, 0.5] }, outside: { magdalene: [0.15, 0.4], maryj: [0.12, 0.4] },
  room: { magdalene: [-0.1, 0.3], maryj: [-0.1, 0.18], follower: [-0.25, 0.18], peter: [-0.25, 0.18] }, peter_runs: { magdalene: [0.05, 0.35], peter: [-0.2, 0.3] }, supper: { magdalene: [0.08, 0.15], maryj: [0.08, 0.1], follower: [-0.05, 0.2], peter: [0.05, 0.15] }, among: { jesus: [0, 0.1], follower: [-0.23, 0.75], peter: [-0.19, 0.8], magdalene: [-0.13, 0.8], maryj: [-0.17, 0.75] }, among_b: { jesus: [0.17, 0.18], follower: [0.05, 0.55], peter: [0.15, 0.5], magdalene: [0.2, 0.5], maryj: [0.2, 0.45] }, among_c: { jesus: [0.24, 0.18], follower: [0.12, 0.3], peter: [0.2, 0.3], magdalene: [0.2, 0.3], maryj: [0.2, 0.3] },
};
type By = [body: string, x: number, z: number, to: P2, pose: string, way: string]; type Place = 'out' | 'den' | 'up';
/** people who only stand by: from this beat, until that one, where; the first few are enough on a phone */
const BY: [number, number, Place, number, By[]][] = [
  [0, 15, 'out', 2, [['woman_a_l', 26.4, -2.6, HILL, 'stand', 'jo_sorrow'], ['woman_b_l', 34.6, -1.4, HILL, 'stand', 'jo_sorrow'], ['imma_l', 25.4, -1.8, HILL, 'stand', '']]],
  [15, 26, 'out', 2, [['man_a_l', -26.3, -18, [-40, -18], 'stand', 'jo_bear'], ['man_b_l', -23.55, -18, [-40, -18], 'stand', 'jo_bear']]],
  [82, 91, 'up', 4, [['man_a_l', 1.10, -1.15, [1.95, -1.0], 'sit_ground', ''], ['traveller_a_l', -2.72, -.75, [-1.9, -.6], 'sit_ground', ''], ['man_b_l', 2.72, -.45, [1.9, -.5], 'sit_ground', ''], ['traveller_b_l', -2.05, -2.30, [-1.9, -1.2], 'sit_ground', ''], ['andrew', 2.0, -2.30, [1.9, -1.2], 'sit_ground', ''], ['philip', -3.55, 1.05, [0, 1.4], 'stand', ''], ['trader_l', 1.15, .15, [1.95, -.3], 'sit_ground', ''], ['woman_b_l', -3.4, 2.7, [0, 1.6], 'stand', ''], ['jonah_l', 3.6, -1.9, [1, 0], 'stand', '']]],
  [98, 200, 'up', 4, [['man_a_l', 1.10, -1.25, [1.95, -1.0], 'sit_ground', ''], ['traveller_a_l', -2.72, -.75, [-1.9, -.6], 'sit_ground', ''], ['man_b_l', 2.72, -.45, [1.9, -.5], 'sit_ground', ''], ['traveller_b_l', -2.05, -2.30, [-1.9, -1.2], 'sit_ground', ''], ['andrew', 2.0, -2.30, [1.9, -1.2], 'sit_ground', ''], ['philip', -1.12, -1.30, [-1.9, -1.1], 'sit_ground', ''], ['woman_b_l', -3.4, 1.25, [0, 0], 'stand', ''], ['woman_a_l', 3.3, 1.7, [0, 0], 'stand', '']]],
];
type Job = '' | 'clasp' | 'grind' | 'lamp' | 'dish';

export async function joanna(h: Hand): Promise<Own> {
  const w = h.w, S = h.S, high = w.quality !== 'low', base = './', land = w.land as unknown as LandPlus, G = await garden(w), [T, X, arm] = await Promise.all([stones(base, high), textures(base, high), skilled(high)]);
  // The city, the garden, the tomb, and two rooms -----------------------------------------------------------------------------
  const root = new THREE.Group(), W = wall(T), cave = tomb(X, high, G.height), hill = crosses(G.height), house = temple(T), room = den(X, high), hall = upper(X, high), bloom = flowers(G.height, high ? 1500 : 700, G.free); root.name = 'jerusalem'; root.position.set(O.x, 0, O.z); house.position.set(96, 20, 88); root.add(W.group, cave.group, hill, house, bloom.mesh); w.scene.add(root, room.root, hall.root);
  const box = (R: typeof DEN, x: number, z: number, dx: number, dz: number, high_ = 4): Solid => ({ x: O.x + R.x + x, z: O.z + R.z + z, w: dx, d: dz, yaw: 0, y0: R.y - 1, y1: R.y + high_ }), walls = (R: typeof DEN) => [box(R, 0, -R.d / 2 - .5, R.w + 2, 1), box(R, 0, R.d / 2 + .5, R.w + 2, 1), box(R, -R.w / 2 - .5, 0, 1, R.d + 2), box(R, R.w / 2 + .5, 0, 1, R.d + 2)];
  G.solid([...W.solids, ...cave.solids, ...walls(DEN), ...walls(UPPER), box(DEN, -.30, 1.95, 1.55, .7), box(DEN, .86, -.62, 1.0, .64, .5), ...[-1, 1].map(s => box(UPPER, s * 1.95, -.75, .8, 2.05, .5))]);
  const tall = land.height, level = (x: number, z: number, far: number) => z > 425 && x > 360 ? DEN.y : x - O.x < TOMB.x - .02 && x - O.x > TOMB.back - .3 && Math.abs(z - O.z - TOMB.z) < TOMB.half + .4 ? TOMB.floor : far;
  land.height = (x, z) => level(x, z, tall.call(land, x, z)); const step = w.ground.height; w.ground.height = (x, z, f, s) => { const q = level(x, z, NaN); return Number.isNaN(q) ? step.call(w.ground, x, z, f, s) : q; };
  const sky = land.sky as unknown as { setTime(t: string, s?: number): void; time: string }, clock = sky.setTime; sky.setTime = t => { sky.time = t; }; const hours = new Hours(sky as never);
  const town = w.town.group, wasTown = town.visible, lamp0 = (w.lights as unknown as { lamps: { l: THREE.PointLight }[] }).lamps[0]?.l, lampWas = !!lamp0?.castShadow; if (lamp0) lamp0.castShadow = false;

  // Things ----------------------------------------------------------------------------------------------------------------------
  arm.group.traverse(o => { if (o.name === 'sleeve') ((o as THREE.Mesh).material as THREE.MeshStandardMaterial).color.setRGB(1.05, 1.5, 1.75); });
  const bier = litter(), jar = ointment(high), hers = [ointment(high), ointment(high)], fishes = plate(high), oil = saucer(), wick = flame(), pestle = new THREE.Mesh(new THREE.LatheGeometry([[0, 0], [.020, .002], [.026, .016], [.022, .034], [.014, .055], [.0125, .13], [.017, .165], [.013, .182], [0, .186]].map(p => new THREE.Vector2(p[0], p[1])), 18), new THREE.MeshStandardMaterial({ color: 0xb0a48f, roughness: .9 }));
  oil.add(wick); wick.position.set(0, .030, -.056); oil.scale.setScalar(1.25); bier.visible = false; root.add(bier, ...hers); room.root.add(pestle); hers.forEach(o => { o.visible = false; }); const held = new THREE.Group(); held.add(jar, oil, fishes.group); w.held.add(arm.group, held); held.traverse(o => { o.castShadow = false; o.frustumCulled = false; }); { const ring = new THREE.Mesh(new THREE.TorusGeometry(.0098, .0014, 8, 24), new THREE.MeshStandardMaterial({ color: 0xc9c6be, metalness: .9, roughness: .3 })); ring.name = 'ring'; for (const m of [arm.R]) { const f = m.group.getObjectByProperty('type', 'SkinnedMesh') as THREE.SkinnedMesh | undefined, b = f?.skeleton.bones[7]; if (b) { ring.position.set(-.0006, .0, -.018); b.add(ring); } } }
  const last = new THREE.Group(); last.name = 'last'; { const f = plate(high).group.children[1]!; f.position.set(0, 0, 0); last.add(f); } last.visible = false; w.scene.add(last);
  const L = (c: number, k: number, f: number, r: number) => { const l = w.lights.add(new V(0, -500, 0), c, k, f, r); l.set(0); return l; }, mine_ = L(0xffa552, 3.0, .12, 8), a1 = L(0xffc08a, 6.5, .08, 9), a2 = L(0xffc08a, 6.5, .08, 9), a3 = L(0xffcb9c, 6.5, .05, 10), day = L(0xffe2bc, 9, 0, 12), glory = L(0xfff2dc, 26, .02, 14), all = [mine_, a1, a2, a3, day, glory];

  // Time ---------------------------------------------------------------------------------------------------------------------------
  let t = 0, live = false, cur = -1, shot = '', coming = 'far_hill', since = 9, job: Job = '', next: Job = '', up = 0, prog = 0, folk: Record<string, string> = {}, look: Record<string, [number, number]> = {}, stopped = false, low = 0, lowAt = -.06, idle = 0, ground = 0, rub = 0, rolled = 1, rollTo = 1, rollV = .2, bright = 0, bowed = 0, lift = 0, sun = 0, left = 4, chase = 0, wind = 0, s0 = 0, eaten = 0, swallow = 0; const still = new Map<string, number>(), a = new V(), b = new V(), c = new V(), aim = new V();
  const at = (x: number, y: number, z: number) => new V(O.x + x, y, O.z + z), inDen = (x: number, y: number, z: number) => new V(O.x + DEN.x + x, DEN.y + y, O.z + DEN.z + z), inUp = (x: number, y: number, z: number) => new V(O.x + UPPER.x + x, UPPER.y + y, O.z + UPPER.z + z), from: Record<Place, P2> = { out: [O.x, O.z], den: [O.x + DEN.x, O.z + DEN.z], up: [O.x + UPPER.x, O.z + UPPER.z] };
  const rig = (id: string) => w.cast.get(id) as unknown as Rig | undefined, joint = (r: Rig, n: string) => { const m = (r.group.userData.joints ??= {}) as Record<string, THREE.Object3D>; return m[n] ??= r.group.getObjectByName(n)!; }, palm = (r: Rig, s: 'L' | 'R', o = new V()) => r.hands[s].getWorldPosition(o), head = (r: Rig, o = new V()) => joint(r, 'head').getWorldPosition(o);
  const walk = (r: Rig | undefined, p: P2[], v = 1, k: Place = 'out') => r ? r.walkTo(p.map(([x, z]) => [from[k][0] + x, from[k][1] + z] as P2), v).catch(() => {}) : Promise.resolve(), put = (r: Rig | undefined, x: number, z: number, to: P2, k: Place = 'out', pose = 'stand') => { if (!r) return; const p: P2 = [from[k][0] + x, from[k][1] + z]; r.place(p, Math.atan2(x - to[0], z - to[1]), land.height(...p)); r.pose(pose as 'stand', 0); r.face(null); };
  const beatOf = (k: string) => { for (let i = Math.max(0, live ? cur : cur + 1); i < S.beats.length; i++) { const e = S.beats[i]!; if (e.to === k || live && (e.shot === k || e.options?.some(o => o.beats.some(x => x.shot === k)))) return i; } return cur; }, beat = () => live ? cur : Math.max(cur, h.from);
  const later = (s: number, f: () => void) => { const end = t + s; void h.until(() => t >= end ? true : undefined).then(() => { if (!stopped) f(); }).catch(() => {}); };

  // People who stand by --------------------------------------------------------------------------------------------------------------
  const crew: { r: Rig; id: string; way: string }[] = []; let mating = Promise.resolve(), staged = -1;
  function mates(i: number) {
    const n = BY.findIndex(([f, e]) => i >= f && i < e); if (n === staged) return mating; staged = n; const q = BY[n], list = q ? q[4].slice(0, high ? 9 : q[3]) : [], k = q?.[2] ?? 'out';
    return mating = mating.then(async () => { if (staged !== n) return; const free = [...crew], used = new Set<Rig>(); for (const [id, x, z, to, pose, way] of list) { let m = free.find(e => e.id === id && !used.has(e.r)); if (!m) { const r = await w.people.add(id, [from[k][0] + x, from[k][1] + z], 0, land.height(from[k][0] + x, from[k][1] + z)) as unknown as Rig; if (stopped) { w.people.remove(r as unknown as Person); return; } m = { r, id, way }; crew.push(m); } used.add(m.r); m.way = way; m.r.group.visible = true; put(m.r, x, z, to, k, pose); m.r.look(null); does(m.r.d, way, true); } for (const m of crew) if (!used.has(m.r)) { m.r.place([O.x, O.z + 640], 0, -80); m.r.group.visible = false; } });
  }
  const mate = (id: string) => crew.find(m => m.id === id)?.r;
  const drives = new Map<Rig, { id: string; s: number; b: number }>();
  function moody(id: string, r: Rig) { const f = r.faceDrive as { set(v: { smile: number; brow: number; jaw: number }): void } | null; if (!f || drives.has(r)) return; const m = look[id] ?? [0, 0], o = { id, s: m[0], b: m[1] }, was = f.set.bind(f); drives.set(r, o); f.set = v => { const chew = id === 'jesus' && swallow > 0 && swallow < 4.4 ? Math.max(0, Math.sin(swallow * 6.6)) * .20 * ss(swallow, 4.4, 3.4) : 0, gape = shot === 'among' && since < 5 && id !== 'jesus' ? .16 : 0; was({ ...v, smile: v.smile + o.s, brow: v.brow + o.b, jaw: Math.max(v.jaw, chew, gape) } as typeof v); }; }

  /** what is lit, open and in your hands, and where you may go */
  function scene(k: string, fresh: boolean) {
    const i = beat(); if (k) { if (WAY[k]) folk = { ...folk, ...WAY[k]! }; if (FACE[k]) look = { ...look, ...FACE[k]! }; shot = k; since = 0; own.see = null; own.zoom = undefined; }
    const hour = i < 15 ? 'dark' : i < 26 ? 'burial' : i < 34 ? 'den_dusk' : i < 35 ? 'den_night' : i < 44 ? 'den_day' : i < 52 ? 'before' : i < 57 ? 'grey' : i < 72 ? 'rose' : i < 80 ? 'sunrise' : i < 82 ? 'morning' : i < 91 ? 'up_day' : i < 98 ? 'morning' : 'up_night'; hours.to(hour, fresh || !live ? 0 : i === 52 ? 34 : hour === 'rose' ? 26 : hour === 'sunrise' ? 7 : hour === 'den_night' ? 5 : 16);
    low = k === 'sabbath' || i >= 35 && i < 44 ? .62 : i >= 26 && i < 35 ? .06 : -.06; if (fresh) lowAt = low;
    next = i < 15 ? 'clasp' : i >= 26 && i < 34 ? 'grind' : i >= 44 && i < 62 ? 'lamp' : i >= 98 && i < 125 ? 'dish' : ''; if (fresh) { job = next; up = job ? 1 : 0; }
    hill.visible = i < 15; W.group.visible = house.visible = true; bier.visible = i >= 15 && i < 19; pestle.visible = i < 35; if (i < 32) ground = 0; else if (i > 32) ground = 1; room.ground(ground); room.work.visible = true; room.rest.visible = i >= 35; room.jars.forEach((j, n) => { j.lid.visible = i >= 33 || ground >= 1; if (i >= 34) j.group.position.set(DEN.w / 2 - .14, 1.14, -1.30 + n * .22); });
    if (i < 15) { rolled = rollTo = 1; } else if (i < 20) { rolled = rollTo = .92; } else if (i < 26 && fresh) { rolled = .42; rollTo = i > 24 ? .14 : .42; } else if (i >= 26) rolled = rollTo = 1; cave.linen.visible = i >= 44;
    left = i <= 103 ? 4 : i < 125 ? 1 : 0; HIM.show = i >= 114 ? 1 : 0; if (i < 124) { HIM.eat = HIM.give = 0; eaten = 0; }
    if (/^among/.test(k)) { const r = rig('jesus'); if (r) healed(r); } eye();
    void mates(i).then(() => { if (i >= 15 && i < 26 && !stopped) burial(i); });
  }
  const own: Own & Record<string, unknown> = {
    which(k: string) { const i = beatOf(k); if (!live) cur = i; const n = AGAIN[i]; if (n === '') { coming = ''; return ''; } return coming = n ?? k; },
    hint(k: string) { return k === 'steady' ? ['Follow the flame and keep it in the middle', 'Follow the flame and keep it in the middle'] : undefined; },
    before(e: Beat) {
      const i = S.beats.indexOf(e); if (i < 0) return; const first = !live; cur = i; live = true; prog = 0; if (first) resume(i);
      if (i === 19 && !first) return h.until(() => tomb_.out ? true : undefined).then(() => {}); if (i >= 19 && i < 26) rig('maryj')?.face(w.feet); if (i === 20) return h.until(() => tomb_.set || first ? true : undefined).then(() => { rollTo = .42; rollV = .10; }); if (i === 25) { rollTo = .14; rollV = .035; }
      if (i === 33) { hours.to('den_night', 6); room.jars.forEach(j => { j.lid.visible = true; }); next = ''; }
      if (i === 49) { s0 = along(PATH, w.feet.x - O.x, w.feet.z - O.z)[1]; wind = 0; } if (i === 52) hours.to('grey', 34); if (i === 57 || i === 58) hours.to('rose', 26); if (i === 64 || i === 65) for (const id of ['magdalene', 'maryj']) { folk[id] = ''; rig(id)?.pose('jo_bow' as 'bow', 1.4); }
      if (i === 70) for (const id of ['magdalene', 'maryj']) { rig(id)?.pose('kneel', 2); folk[id] = 'jo_lift'; } if (i === 78) { rig('magdalene')?.face(null); void walk(rig('magdalene'), [[-35.6, -18.2], [-33, -18], [-30, -17.2]], 1.9); }
      if (i === 80) { void walk(rig('magdalene'), [[-23, -18.7], [-17, -15.9], [-11, -10.8], [-5, -5.3]], 1.5); void walk(rig('maryj'), [[-23, -16.0], [-17, -13.2], [-10.2, -8.0], [-4.2, -2.6]], 1.4); } if (i === 87) { const r = rig('peter'); r?.look(inUp(5.6, 1.5, .95)); } if (i === 88) { const r = rig('peter'); if (r) { folk.peter = ''; r.face(null); r.look(null); void walk(r, [[4.6, .95], [6.4, .95]], 2.4, 'up').then(() => { r.group.visible = false; }); } }
      if (i === 104) emmaus(); if (i === 107 && !first) return midst(); if (i === 111) { const j = rig('jesus'); j?.look(w.head); } if (i === 114) HIM.show = Math.max(HIM.show, .001); if (i === 125) { last.visible = true; swallow = 0; eaten = .001; next = ''; }
    },
    stage(_how: string, cut: boolean) {
      const fresh = cut || !live, k = coming; for (const [id, p] of w.cast) moody(id, p as unknown as Rig); scene(k, fresh); if (fresh) for (const [id, p] of w.cast) { const r = p as unknown as Rig; if (r.d) { still.set(id, 1); does(r.d, folk[id] ?? '', true); } } if (fresh) lit(0);
      if (k === 'peter_runs') { const r = rig('peter'); if (r) { r.group.visible = true; runs(r); } } if (k === 'two_men') revealed(); if (k === 'inside_b') { bright = 0; void w.fade(1, .5, true).then(() => { for (const id of ['magdalene', 'maryj']) { const r = rig(id); r?.pose('stand', .1); r?.look(null); } lift = 1; bowed = 0; low = -.06; hours.to('sunrise', 7); return w.fade(0, 1.8, true); }); }
      if (k === 'inside' && !fresh) { put(rig('magdalene'), -37.05, -19.62, [-40, -18.4]); put(rig('maryj'), -36.95, -16.42, [-40, -17.6]); } if (k === 'room') { const p = rig('peter'); if (p) p.group.visible = true; }
    },
    hands(k: string, p: number) { if (k === 'rub' && p > prog) { rub += (p - prog) * 9; ground = Math.max(ground, p); room.ground(ground); } if (cur === 65 && p >= 1) bowed = Math.max(bowed, .001); if (cur === 103 && p >= 1 && prog < 1) { left = Math.max(1, left - 1); } if (cur === 124) HIM.give = Math.max(HIM.give, .001); prog = p; },
    point(n: string) {
      const r = (id: string) => { const q = rig(id); return q ? head(q) : w.feet.clone(); };
      switch (n) { case 'clasp': return clasp(new V()); case 'door': return at(TOMB.x + .1, TOMB.floor + .72, TOMB.z); case 'stone': return at(cave.stone.position.x + .1, cave.stone.position.y, cave.stone.position.z); case 'tree': return at(TOMB.x + 1.3, TOMB.floor + 2.1, TOMB.z - 2.5); case 'mortar': return inDen(-.30, .84, 1.80); case 'blade': return inDen(.62, .02, -.18); case 'lamp': return aim.clone(); case 'bench': return at(TOMB.back + .5, cave.bench + .05, TOMB.z - 1.55); case 'linen': return at(TOMB.back + .5, cave.bench + .10, TOMB.z + .25); case 'floor': return at(-38.0, TOMB.floor, TOMB.z); case 'hands': { const q = rig('jesus'); return q ? palm(q, 'R').add(palm(q, 'L', b)).multiplyScalar(.5) : w.feet.clone(); } case 'face': return r('jesus').add(new V(0, .06, 0)); case 'peter': return r('peter').add(new V(0, .05, 0)); case 'magdalene': return r('magdalene'); case 'follower': return r('follower').add(new V(0, .02, 0)); }
      return w.feet.clone();
    },
    face(who: Person) { const r = who as unknown as Rig; if (!r.group.getObjectByName) return null; const o = joint(r, 'head'); if (!o) return null; const p = o.getWorldPosition(new V()); p.y += w.camera.aspect < .8 ? -clamp(p.distanceTo(w.head) * .2, .25, .9) : -clamp(p.distanceTo(w.head) * .09, .05, .34); return p; },
    update(dt: number) {
      t += dt; since += dt; dt = Math.min(dt, .1); bloom.time.value = t * (.3 + .7 * w.motion); const deep = w.feet.y < -100, X_ = w.feet.x - O.x; town.visible = !deep && w.feet.z > -200; root.visible = !deep && w.feet.z < -150; room.root.visible = deep && X_ < 350; hall.root.visible = deep && X_ >= 350; G.update(w.head);
      hours.update(dt, w.scene); lit(dt); rolled += clamp(rollTo - rolled, -dt * rollV, dt * rollV); cave.roll(rolled);
      // how low you are: stooping at the door, sitting on the longest day, bowed before the two men
      const door = root.visible ? ss(X_, -32.3, -33.3) * ss(X_, -36.6, -35.9) * ss(Math.abs(w.feet.z - O.z - TOMB.z), 1.2, .7) : 0; if (bowed > 0 && bowed < 1) bowed = Math.min(1, bowed + dt / 1.5); if (cur >= 67 && cur < 72 && shot === 'two_men') lift = Math.min(1, lift + dt / 5); const kneel = shot === 'two_men' ? soft(bowed) : 0;
      lowAt += (low + (.60 - low) * door + kneel * .66 - lowAt) * Math.min(1, dt * (door > 0 ? 7 : 2.4)); w.crouch(lowAt); if (kneel > 0 && lift < 1 && w.motion >= .5 && !w.r.xr.isPresenting) w.pitch += (lerp(-.92 * kneel, .16, soft(lift)) - w.pitch) * Math.min(1, dt * 1.8);
      if (cur === 49) { wind += dt; const p = on(Math.min(s0 + wind * .85 * (w.motion < .5 ? .5 : 1), s0 + 13)); if (Math.hypot(p[0] + O.x - w.feet.x, p[1] + O.z - w.feet.z) < 3) { w.feet.x += (p[0] + O.x - w.feet.x) * Math.min(1, dt * 1.6); w.feet.z += (p[1] + O.z - w.feet.z) * Math.min(1, dt * 1.6); } }
      if (w.ctl.yaw || w.ctl.pitch || w.ctl.x || w.ctl.z) idle = 0; else idle += dt; eye(); if (idle > 1.1 && w.motion >= .5 && !w.r.xr.isPresenting) toward(dt); own.zoom = cur === 112 || cur === 119 ? 1.35 : cur === 96 ? 1.3 : undefined;
      people(dt); mine(dt);
    },
    dbg: { hours, cave, G, root, room, hall, HIM, CLASP, arm, crew, set: (o: { bright?: number }) => { if (o.bright !== undefined) bright = o.bright; }, get: () => ({ cur, shot, job, rolled, bowed, lift, feet: [w.feet.x - O.x, w.feet.y, w.feet.z - O.z], tomb: { ...tomb_ }, hour: hours.name }) },
    stop() {
      stopped = true; for (const m of crew) w.people.remove(m.r as unknown as Person); for (const l of all) l.remove(); arm.group.removeFromParent(); held.removeFromParent(); last.removeFromParent(); town.visible = wasTown; if (lamp0) lamp0.castShadow = lampWas; G.dispose(); land.height = tall; delete (w.ground as { height?: unknown }).height; delete (sky as { setTime?: unknown }).setTime; void clock; land.sky.setTime(w.time, 0); w.crouch(0);
      for (const o of [root, room.root, hall.root, held]) { o.removeFromParent(); o.traverse(q => { const m = q as THREE.InstancedMesh; m.geometry?.dispose(); if (m.isInstancedMesh) m.dispose(); }); } T.dispose(); X.dispose(); cave.dispose(); room.inn.dispose(); hall.inn.dispose();
    },
  };

  /** Whoever speaks is brought in from the edge, and above the words: closely on a narrow screen, loosely on a wide one. */
  function target(): THREE.Vector3 | null {
    const e = S.beats[cur], wide = w.camera.aspect >= .8; let p: THREE.Vector3 | null = null, id = e?.t === 'say' ? e.who : ''; if (cur === 5 || cur === 13) id = 'magdalene'; if (cur === 19) id = 'arimathea'; if (cur > 81 && cur < 87 && !id || cur === 85) id = 'follower'; if (cur > 90 && cur < 97 && cur !== 94) id = 'peter'; if (cur > 127) id = 'magdalene'; if (cur === 104 || cur === 105) { const r = mate(ROAD[0]![0]); if (r && r.group.visible) p = own.face!(r as unknown as Person); } if (cur === 72 || cur === 73) p = at(TOMB.back + .4, cave.bench + .5, TOMB.z); if (cur === 62 || cur === 64) p = at(-39.3, TOMB.floor + (wide ? 1.35 : 1.0), TOMB.z); if (cur === 106 || cur >= 125 && cur < 128) p = rig('jesus') ? own.face!(rig('jesus') as unknown as Person) : inUp(0, 1.2, -1.2); 
    if (!p) { const q = id && id !== 'you' ? rig(id) : null; p = q ? own.face!(q as unknown as Person) : null; } return p && Math.hypot(p.x - w.head.x, p.z - w.head.z) < (id === 'peter' ? 90 : 24) ? p : null;
  }
  function toward(dt: number) {
    const wide = w.camera.aspect >= .8, e = S.beats[cur]; if (cur > 64 && cur < 72) { const r = e?.t === 'say' ? rig(e.who!) : null; if (r) { const h_ = head(r), q = Math.atan2(w.head.x - h_.x, w.head.z - h_.z) - w.yaw, d_ = Math.atan2(Math.sin(q), Math.cos(q)); if (Math.abs(d_) > (wide ? .30 : .05)) w.yaw += d_ * Math.min(1, dt * 1.5); } return; }
    const p = target(); if (!p || own.see) return; const y = Math.atan2(w.head.x - p.x, w.head.z - p.z) - w.yaw, dy = Math.atan2(Math.sin(y), Math.cos(y)), dp = Math.atan2(p.y - w.head.y, Math.hypot(p.x - w.head.x, p.z - w.head.z)) - w.pitch, k = Math.min(1, dt * 1.5); if (Math.abs(dy) > (wide ? .30 : .06)) w.yaw += dy * k; if (Math.abs(dp) > (wide ? .10 : .06)) w.pitch += dp * k;
  }
  /** what draws the eye when nobody touches anything: whoever is meant, or else what the place is about */
  function eye() {
    const r = /^among/.test(shot) ? rig('jesus') : shot === 'peter_runs' ? rig('peter') : null, base = shot === 'far_hill' ? at(HILL[0], G.height(HILL[0], HILL[1]) + 3, HILL[1]) : shot === 'tomb_dusk' ? at(-31, 23, -18) : r ? own.face!(r as unknown as Person) : null; own.see = base ? target() ?? base : null;
  }

  /** sun, sky and lamps as they are where you stand */
  function lit(dt: number) {
    const deep = w.feet.y < -100, x = w.feet.x - O.x, i = beat(), k = !deep ? ss(x, -33.7, -35.6) * (Math.abs(w.feet.z - O.z - TOMB.z) < 3 ? 1 : 0) : 0, n = hours.now as Record<string, number & number[]>, dawn = i < 44 ? 0 : 1, risen = i >= 72; sun += ((risen ? 1 : 0) - sun) * (dt ? Math.min(1, dt * .45) : 1);
    hours.sun = 1 - .985 * k; hours.env = lerp(1, risen ? .55 : .20, k) + bright * 1.6 * k; const I = cave.inn, g = i < 44 ? .04 : 1, hor = n.hor as unknown as number[], glow_ = n.glow as unknown as number[]; I.U.uEye.value = lerp(.55, 1, k); const q = [0, 1, 2].map(e => (hor[e]! * .8 + glow_[e]! * .35) * g * lerp(3.2, 5.2, sun)); I.sky(0, q[0]!, q[1]!, q[2]!); const d = n.dir as unknown as P3, cl = n.col as unknown as P3; I.sun([d[0], Math.max(.10, d[1] * .92), d[2]], cl[0] * 25 * sun * dawn, cl[1] * 25 * sun * dawn, cl[2] * 25 * sun * dawn); I.ambient(...([.020, .022, .030].map((v, e) => v * g + bright * [2.3, 2.15, 1.9][e]! + sun * [.16, .11, .07][e]!) as P3)); cave.dust.U.uK.value = k * .5; cave.dust.mesh.visible = k > .02 && sun > .02;
    const P = cave.pane.uniforms, away = Math.max(0, w.feet.x - O.x - TOMB.x); if (k > 0) { P.uA!.value = ss(k, .3, 1) * lerp(.12, .80, sun); P.uTop!.value.set(q[0]! * .55, q[1]! * .55, q[2]! * .55); P.uLow!.value.set(q[0]! * .32, q[1]! * .28, q[2]! * .22); } else { P.uA!.value = i < 26 ? 1 : ss(away, .8, 4.5) * .96; P.uTop!.value.set(.002, .0022, .003); P.uLow!.value.copy(P.uTop!.value); }
    // the rooms
    if (deep && x < 350) { const dusk = i < 35, m = hours.name === 'den_night' || i === 33 || i === 34 ? 1 : 0, u = dusk ? [.95, .42, .17] : [1.0, .97, .92]; bright += ((m ? 1 : 0) - bright) * (dt ? Math.min(1, dt * .25) : 1); const D = room.inn; if (dusk) { const f = 1 - .93 * bright, v: P3 = [u[0]! * 2.4 * f, u[1]! * 2.3 * f + .04 * bright, u[2]! * 2.3 * f + .16 * bright]; room.sky(0, [v[0] * .7, v[1] * .8, v[2] * 1.3], v, 1.5); D.sun([0, 1, 0], 0, 0, 0); D.ambient(.052 * f + .008, .036 * f + .008, .026 * f + .010); room.shut(0); } else { room.shut(1); room.sky(0, [4.4, 4.6, 4.9], [5.2, 4.9, 4.3], 6); D.sun([-.30, .50, .81], 30, 27, 21.5); D.ambient(.118, .108, .090); } room.dust.U.uK.value = dusk ? 0 : .75; room.dust.mesh.visible = !dusk;
      a1.pos.copy(inDen(-.72, .95, 1.62)); a1.set(dusk ? .50 : 0); room.oil.flame.visible = dusk; day.pos.copy(dusk ? inDen(-.30, 1.55, 1.9) : inDen(.65, .55, -.15)); day.set(dusk ? .22 * (1 - bright) : .34); a2.set(0); a3.set(0); glory.set(0); }
    else if (deep) { const morn = i < 98, D = hall.inn; if (morn) { hall.sky(0, [3.2, 2.7, 2.0], [4.4, 3.1, 1.7], 1.25); hall.sky(1, [3.0, 2.6, 2.0], [4.2, 3.1, 1.8], .8); hall.sky(2, [1.5, 1.7, 2.1], [2.1, 2.0, 1.9], .8); D.sun([.90, .235, .30], 24, 17, 9.5); D.ambient(.15, .125, .092); } else { hall.sky(0, [.008, .014, .040], [.010, .014, .030], 1); hall.sky(1, [.008, .014, .040], [.010, .014, .030], 1); hall.sky(2, [.008, .014, .040], [.010, .014, .030], 1); D.sun([0, 1, 0], 0, 0, 0); D.ambient(.050, .035, .024); } hall.dust.U.uK.value = morn ? .30 : 0; hall.dust.mesh.visible = morn; hall.lamps.forEach(l => { l.flame.visible = !morn; });
      const f = !morn; a1.pos.copy(inUp(-1.75, .92, -.30)); a2.pos.copy(inUp(1.75, .92, -.30)); a3.pos.copy(inUp(-1.6, 1.75, 2.35)); a1.set(f ? 1.35 : 0); a2.set(f ? 1.35 : 0); a3.set(f ? 3.0 : 0); glory.set(0); mine_.pos.copy(w.head).add(c.set(-.5, .35, -.1)); mine_.set(f ? .35 : 0); day.pos.copy(inUp(4.5, 1.5, .9)); day.set(morn ? 2.2 : 0); if (f) { D.glow(0, inUp(-3.55, 1.34, -2.75), 1.05, .62, .32); D.glow(1, inUp(3.45, 1.34, -2.85), 1.05, .62, .32); } else { D.glow(0, a, 0, 0, 0); D.glow(1, a, 0, 0, 0); } }
    else { a1.set(0); a2.set(0); a3.set(0); day.pos.copy(at(-36.0, TOMB.floor + .95, TOMB.z)); day.set(k * (risen ? 1.3 : .22) * (1 - bright)); glory.pos.copy(at(-38.7, TOMB.floor + 1.7, TOMB.z)); glory.set(bright * k); }
    const small = 1 + .13 * Math.sin(t * 15) + .10 * Math.sin(t * 23); wick.scale.setScalar(small * 1.05); [...hall.lamps.map(l => l.flame), room.oil.flame].forEach((f, n_) => f.scale.setScalar(1.35 * (1 + (small - 1) * Math.sin(n_ * 2 + 1))));
  }

  /** taken up again in the middle */
  function resume(i: number) { if (i >= 104) emmaus(i > 104); if (i >= 65 && i < 72) { for (const id of ['magdalene', 'maryj']) { folk[id] = ''; rig(id)?.pose('jo_bow' as 'bow', 0); } bowed = 1; lift = i > 66 ? 1 : 0; } if (i >= 62 && i < 72) bright = 1; if (i >= 45 && i < 49) lead(true); if (i >= 125) { HIM.give = 0; left = 0; } }

  // Scenes that move by themselves ----------------------------------------------------------------------------------------------------------
  const tomb_ = { t: 0, in: 0, out: false, set: false, on: false };
  /** He is carried in, and laid down; they come out again, and roll the stone across. */
  function burial(i: number) {
    if (tomb_.on) return; tomb_.on = true; const p = mate('man_a_l'), q = mate('man_b_l'), j = rig('arimathea'); if (!p || !q) return; if (i >= 19) { bier.visible = false; tomb_.out = tomb_.set = true; put(p, -33.35, -14.2, [-33.35, -30]); put(q, -32.85, -14.6, [-33.3, -30]); for (const r of [p, q]) crew.find(m => m.r === r)!.way = i >= 20 ? 'jo_push' : ''; put(j, -32.1, -18.9, [-34, -17.4]); return; }
    put(j, -24.6, -16.9, [-40, -17]); const bear = (r: Rig, x0: number) => { void walk(r, [[-33.2, -18], [-37.2, -18]], .66); void x0; }; bear(p, 0); bear(q, 0); void walk(j, [[-31.6, -16.7]], .62).then(() => { j?.face(at(-34, 0, -18)); });
    later(17.2, () => { j?.face(null); folk.arimathea = 'jo_stoop'; void walk(j, [[-32.9, -18], [-35.6, -18]], .8); }); later(24.5, () => { put(j, -34.7, -18, [-20, -18]); folk.arimathea = 'jo_stoop'; if (j) { j.group.visible = true; does(j.d, 'jo_stoop', true); } void walk(j, [[-33.2, -18]], .7).then(() => { folk.arimathea = ''; tomb_.out = true; return walk(j, [[-32.1, -18.9]], .8); }).then(() => j?.face(at(-34, 0, -17.6))); });
    [p, q].forEach((r, n) => later(26.6 + n * 1.5, () => { const m = crew.find(e => e.r === r)!; put(r, -34.7, -18, [-20, -18]); r.group.visible = true; m.way = 'jo_stoop'; does(r.d, 'jo_stoop', true); void walk(r, [[-33.0, -17.9]], 1.0).then(() => { m.way = ''; return walk(r, n ? [[-31.9, -15.6], [-32.0, -14.3], [-32.85, -14.45]] : [[-32.2, -16.2], [-32.2, -13.7], [-33.35, -14.05]], 1.15); }).then(() => { r.face(at(n ? -33.2 : -33.35, 0, -20)); m.way = 'jo_push'; if (n) tomb_.set = true; }); }));
  }
  function burying(dt: number) {
    const p = mate('man_a_l'), q = mate('man_b_l'); if (!p || !q || beat() < 15 || beat() >= 26) return; tomb_.t += dt; if (!tomb_.out) for (const r of [p, q]) { const x = raw(r).x - O.x, m = crew.find(e => e.r === r)!; if (bier.visible) m.way = x < -32.0 ? 'jo_stoop' : 'jo_bear'; if (x < -34.75) r.group.visible = false; } const j = rig('arimathea'); if (j && raw(j).x - O.x < -34.75 && !tomb_.out) j.group.visible = false;
    if (bier.visible) { palm(p, 'L', a).add(palm(p, 'R', c)).multiplyScalar(.5); palm(q, 'L', b).add(palm(q, 'R', c)).multiplyScalar(.5); if (!p.group.visible) a.set(b.x - 2.7, b.y - .05, b.z); bier.position.set((a.x + b.x) / 2 - O.x, (a.y + b.y) / 2, (a.z + b.z) / 2 - O.z); bier.rotation.set(0, PI / 2, 0); bier.rotation.z = 0; bier.rotation.order = 'YXZ'; bier.rotation.x = Math.atan2(b.y - a.y, 2.7) * .9; if (!q.group.visible) bier.visible = false; }
    if (tomb_.set && rolled > rollTo + .01) for (const [r, x, z] of [[p, -33.35, 1.20], [q, -32.85, 1.02]] as const) { const Z = cave.stone.position.z + z; raw(r).x = O.x + x; if (Math.abs(raw(r).z - O.z - Z) > .18 && raw(r).speed < .02) void walk(r, [[x, Z - .12]], .42); }
  }
  /** The women go before you on the path, and wait. */
  function lead(now = false) { const s = along(PATH, w.feet.x - O.x, w.feet.z - O.z)[1]; for (const [id, k, side] of [['magdalene', 2.9, -.52], ['maryj', 3.7, .50]] as const) { const r = rig(id); if (!r) continue; const q = Math.min(s + k, LONG - 13.5), p = on(q), n = on(q + .6), l = Math.hypot(n[0] - p[0], n[1] - p[1]) || 1, x = p[0] - (n[1] - p[1]) / l * side, z = p[1] + (n[0] - p[0]) / l * side; if (now) { put(r, x, z, n); continue; } const d = Math.hypot(raw(r).x - O.x - x, raw(r).z - O.z - z); if (d > .7) { r.face(null); r.look(null); void walk(r, [[x, z]], clamp(.8 + (d - .5) * .7, .8, 2.8)); } } }
  function runs(r: Rig) { const p = PATH.filter(q => q[0] < 40).map(q => [...q] as P2); put(r, 41, 4.9, [20, 4.2]); void walk(r, [...p.slice(0, -1), [-31, -17.6]], 3.3); }
  /** Two men stood by them in shining garments: at once, and with no wings. */
  function revealed() { bright = 0; for (const id of ['angel1', 'angel2']) { const r = rig(id); if (r) { r.group.visible = false; } } void w.fade(1, .10, true).then(() => { bright = 1; for (const id of ['angel1', 'angel2']) { const r = rig(id); if (r) { r.group.visible = true; r.light(1); r.look(w.head); r.group.traverse(o => { if (o instanceof THREE.Sprite) o.scale.set(2.4, 3.2, 1); }); } } for (const id of ['magdalene', 'maryj']) { const r = rig(id); if (r) { folk[id] = 'jo_start'; r.look(at(-39.2, TOMB.floor + 1.6, TOMB.z)); } } job = next = ''; up = 0; return w.fade(0, 1.9, true); }); }
  /** two friends run in from the Emmaus road (24:33-35) */
  const ROAD: [string, P2, P2][] = [['trader_l', [2.95, .85], [7.4, .95]], ['jonah_l', [3.55, .45], [8.5, .95]]];
  function emmaus(now = false) { mating = mating.then(async () => { for (const [id, to, x] of ROAD) { let m = crew.find(e => e.id === id); if (!m) { const r = await w.people.add(id, [from.up[0] + x[0], from.up[1] + x[1]], 0, UPPER.y) as unknown as Rig; if (stopped) { w.people.remove(r as unknown as Person); return; } crew.push(m = { r, id, way: '' }); } const r = m.r; m.way = ''; r.group.visible = true; const there = () => { r.face(w.feet); m!.way = now ? 'jo_start' : 'jo_wonder'; }; if (now) { put(r, to[0], to[1], [0, 1.2], 'up'); there(); } else { put(r, x[0], x[1], [0, .95], 'up'); void walk(r, [[4.0, .95], to], 2.0, 'up').then(there); } } }); }
  /** He is there. Nobody opened a door. */
  async function midst() { const d = Math.hypot(w.feet.x - from.up[0], w.feet.z - from.up[1] + 1.2); if (d > 1.9 && d < 2.7 && w.feet.z - from.up[1] > .4 && Math.abs(w.feet.x - from.up[0]) < .8) return; await w.fade(1, .5); w.put(inUp(0, 0, 1.05), 0, -.04); void w.fade(0, .9); }
  const healedOnes = new WeakSet<Rig>();
  /** His hands and His feet (24:39): the wounds have healed, and can be seen. */
  function healed(r: Rig) {
    if (healedOnes.has(r)) return; const body = r.group.getObjectByName('near') as THREE.SkinnedMesh | undefined; if (!body?.isSkinnedMesh) return; healedOnes.add(r);
    for (const s of ['L', 'R'] as const) { const bone = r.hands[s].parent as THREE.Bone, F = r.hands[s].position.clone().normalize(), N = new V(s === 'L' ? -1 : 1, 0, 0); N.addScaledVector(F, -N.dot(F)).normalize(); const c0 = F.clone().multiplyScalar(.056); mark(body, bone, c0, N, F, .0095, .0125); mark(body, bone, c0, N.clone().negate(), F, .008, .011); mark(body, joint(r, 'foot' + s) as THREE.Bone, new V(0, 0, .062), new V(0, 1, .25).normalize(), new V(0, 0, 1), .0095, .013); }
  }

  // People -----------------------------------------------------------------------------------------------------------------------------------
  function people(dt: number) {
    const all_ = [...w.cast].map(([id, p]) => [id, p as unknown as Rig] as const).filter(([, r]) => r.d);
    for (const [id, r] of all_) { const go = raw(r).speed > .1; still.set(id, go ? 0 : (still.get(id) ?? .2) + dt); let way = folk[id] ?? ''; if ((go || still.get(id)! < .35) && !/jo_jar|jo_stoop|jo_bear|jo_clasp/.test(way)) way = ''; if (way && !WAYS[way]) way = ''; if (doing(r.d) !== way) does(r.d, way); }
    for (const [, o] of drives) { const g = look[o.id] ?? [0, 0], k_ = Math.min(1, dt * 1.6); o.s += (g[0] - o.s) * k_; o.b += (g[1] - o.b) * k_; }
    const him = rig('jesus'), i = beat(); for (const m of crew) { if (doing(m.r.d) !== m.way) does(m.r.d, m.way); if (staged === 2) m.r.look(w.head); else if (staged === 3) m.r.look(him ? head(him, a).clone() : null); if (staged === 3 && him && m.way === '' ) m.way = 'jo_start'; if (staged === 3 && i >= 115 && m.way === 'jo_start') m.way = 'jo_wonder'; }
    if (i >= 35 && i < 43) for (const id of ['magdalene', 'maryj']) if (S.beats[cur]?.who !== id) rig(id)?.look(a.copy(inDen(.62, .02, -.18)).clone());
    if (him) for (const id of ['follower', 'peter', 'magdalene', 'maryj']) if (S.beats[cur]?.who !== id) rig(id)?.look(id === 'magdalene' && cur > 127 ? w.head : head(him, a).clone()); if (him && S.beats[cur]?.t !== 'say') him.look(cur >= 118 && cur < 121 ? null : w.head);
    tick([...all_.map(([, r]) => r.d), ...crew.map(m => m.r.d)], dt); burying(dt);
    if (i >= 44 && i < 58 && root.visible && (chase -= dt) < 0) { chase = .35; lead(); }
    const m = rig('magdalene'); if (m && i < 15 && shot === 'far_hill') { clasp(a); const g = raw(m), y = g.yaw, dx = a.x - g.x, dz = a.z - g.z; CLASP.at[0] = dx * Math.cos(y) - dz * Math.sin(y) - .02; CLASP.at[1] = a.y - m.group.position.y - .015; CLASP.at[2] = -dx * Math.sin(y) - dz * Math.cos(y) + .02; }
    hers.forEach((o, n) => { const r = rig(n ? 'maryj' : 'magdalene'); o.visible = !!r && doing(r.d) === 'jo_jar' && root.visible; if (!o.visible) return; palm(r!, 'L', a).add(palm(r!, 'R', b)).multiplyScalar(.5); o.position.set(a.x - O.x, a.y - .10, a.z - O.z); });
    if (HIM.show > 0) HIM.show = Math.min(1, HIM.show + dt / 1.8); if (cur === 124 && HIM.give > 0) HIM.give = Math.min(1, HIM.give + dt / 1.1);
    if (cur >= 125 && him) { eaten += dt; const e = eaten, r = clamp(e - 1.6, 0, 1.5) / 1.5, d = clamp(e - 4.2, 0, 1.3) / 1.3, r2 = clamp(e - 8.2, 0, 1.4) / 1.4, d2 = clamp(e - 10.6, 0, 1.3) / 1.3; HIM.eat = Math.max(r * (1 - d), r2 * (1 - d2)); HIM.give = e < 13 ? 1 : Math.max(0, HIM.give - dt / 1.5); HIM.show = e > 1 ? Math.max(.0001, HIM.show - dt) : HIM.show; if (r >= 1) swallow += dt; if (r2 >= 1 && d2 === 0) swallow = 0; const f = last.children[0]!; f.visible = e < 11; f.scale.setScalar(1.42 * (e > 10.3 ? .45 : e > 4 ? .72 : 1)); last.visible = e < 11.2; palm(him, 'R', a); last.position.copy(a).y += .012; last.rotation.y = him.group.rotation.y + .5; }
  }
  /** where your hand and hers are, in the world */
  function clasp(o: THREE.Vector3) { return o.copy(at(29.84, 0, .66)).setY(land.height(O.x + 30, O.z + 1.2) + 1.20); }

  // What you hold, and how --------------------------------------------------------------------------------------------------------------------
  const lay = (m: Own1, p: THREE.Vector3, r: number[], k: number) => { m.set([p.x, p.y - (1 - soft(up)) * .42, p.z + (1 - soft(up)) * .10], r, k); m.group.visible = true; }, reach = (p: THREE.Vector3, far = .66) => { w.camera.worldToLocal(p); const l = p.length(); if (l > far) p.multiplyScalar(far / l); return p; };
  function mine(dt: number) {
    if (job !== next) { up = Math.max(0, up - dt * 2.6); if (up <= 0) job = next; } else up = Math.min(1, up + dt * 2.0); const R = arm.R, Lh = arm.L, phone = w.camera.aspect < .8, sway = Math.sin(t * .9) * .004, drop = (1 - soft(up)) * .42; R.group.visible = Lh.group.visible = jar.visible = oil.visible = fishes.group.visible = false; pestle.visible = beat() >= 26 && beat() < 35; if (w.feet.y > -100) mine_.set(0);
    // the flame you carry, and where the wind would have it
    const gust = cur === 49 ? Math.min(1, wind / 1.5) : 0; if (cur === 49 || cur === 61) { const y0 = cur === 49 ? Math.atan2(...((): [number, number] => { const s = along(PATH, w.feet.x - O.x, w.feet.z - O.z)[1], p = on(s), n = on(s + 2); return [p[0] - n[0], p[1] - n[1]]; })()) : PI / 2, k = cur === 49 ? .20 : .07, y = y0 + k * gust_(t * .62) * (cur === 49 ? gust : 1), p = -.20 + k * .45 * gust_(t * .81 + 5); aim.set(-Math.sin(y) * Math.cos(p), Math.sin(p), -Math.cos(y) * Math.cos(p)).multiplyScalar(.56).add(w.head); } if (!job || up < .01) { if (job !== 'grind') pestle.position.set(-.05, .765, 1.72), pestle.rotation.set(0, .4, PI / 2 - .05); return; }
    switch (job) {
      case 'clasp': { clasp(a); w.camera.worldToLocal(a); if (a.z > -.12) break; lay(Lh, a.add(c.set(.0, .012, .012)), [.42, -.62, -.95], .62); break; }
      case 'grind': { const an = rub * 2.1, turning = cur === 32 ? 1 : 0, r = .026 * turning, wob = [Math.cos(an) * r, Math.sin(an) * r]; pestle.position.set(-.30 + wob[0]!, .79 + .004 * Math.sin(an * 2), 1.80 + wob[1]!); pestle.rotation.set(-.30 - wob[1]! * 5, 0, .22 - wob[0]! * 5); pestle.updateWorldMatrix(true, false); a.set(0, .128, 0).applyMatrix4(pestle.matrixWorld); reach(a, .74); lay(R, a, [.35, .25, 1.25], .92); b.copy(inDen(-.185, .855, 1.74)); reach(b, .74); lay(Lh, b, [.05, -.75, -1.15], .48); break; }
      case 'lamp': { const free = cur === 49 || cur === 61; if (free) { a.copy(aim); w.camera.worldToLocal(a); a.y -= .055; } else a.set(phone ? .10 : .19, (phone ? -.23 : -.20) + sway, -.52); aimAt.lerp(a, dt ? Math.min(1, dt * 5) : 1); a.copy(aimAt); oil.visible = true; oil.position.set(a.x, a.y - drop + .018, a.z); oil.rotation.set(-w.pitch, .25, 0); wick.rotation.set(.0, 0, -.35 * gust * gust_(t * .62 + .3)); lay(R, b.set(a.x + .010, a.y - .012, a.z + .018), [.05 - w.pitch * .5, .25, .15], .30); jar.visible = true; const jx = phone ? -.12 : -.21; jar.position.set(jx, -.47 + sway - drop, -.40); jar.rotation.set(-w.pitch * .4 + .1, 0, -.12); lay(Lh, c.set(jx - .045, -.345 + sway, -.43), [.25, -.95, -1.35], .42); w.camera.localToWorld(b.set(a.x, a.y + .10, a.z - .05)); mine_.pos.copy(b); mine_.set(lerp(1, .8 + .2 * Math.sin(t * 9), gust) * (1 - bright)); break; }
      case 'dish': { const give = cur === 124 ? soft(HIM.give) : 0; a.set(0, (phone ? -.34 : -.29) + sway + .06 * give - (cur >= 107 && cur < 122 ? .11 : 0), -.50 - .08 * give); fishes.group.visible = true; fishes.left(left - (cur === 124 && HIM.give > .9 ? 1 : 0)); fishes.group.position.set(a.x, a.y - drop, a.z); fishes.group.rotation.set(-w.pitch * .6 + .06, 0, 0); lay(R, b.set(a.x + .135, a.y + .002, a.z + .030), [.10, .55, .55], .42); lay(Lh, c.set(a.x - .135, a.y + .002, a.z + .030), [.10, -.55, -.55], .42); break; }
    }
  }
  const aimAt = new V(.19, -.2, -.52), gust_ = (x: number) => .6 * Math.sin(x * 2.1) + .4 * Math.sin(x * 3.7 + 1.3);
  hours.to(h.from < 15 ? 'dark' : 'grey', 0); lit(0); (globalThis as Record<string, unknown>).__own = own; return own;
}
