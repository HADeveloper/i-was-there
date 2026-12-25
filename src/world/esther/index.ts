import * as THREE from 'three';
import type { Beat } from '../../story/types';
import type { Hand, Own } from '../own';
import type { Rig } from '../people/rig';
import type { Person } from '../types';
import type { Ground } from '../walk';
import { hands as skilled, type Own1 } from '../jonah/hands';
import { flame, saucer } from '../jonah/props';
import { does, doing, tick, WAYS } from '../loaves/poses';
import { gate } from './gate';
import { feast, hall, LAMPS } from './hall';
import { hourAt, Light } from './light';
import { FEAST, HALL, level, type Rect, type Round, solve, THRONE, X, Y, Z, type Zone, zoneOf } from './plan';
import { REACH } from './poses';
import { cover, cup, decree, type Hat, hat, jug, sceptre, spear, stream, tray } from './props';
import { clamp, LIGHT, lerp, materials, type P2, type P3 } from './stuff';

// "The Messenger" (Esther 4-8). The king's house at Shushan, its hours and your own two hands; who stands where is in content/world/esther.json.
// You are the one who walks between the queen and the man at the gate, so the same way is walked again and again, each time under another sun and other eyes.
const V = THREE.Vector3, PI = Math.PI, soft = (t: number) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
type Raw = { x: number; z: number; yaw: number; speed: number }; const raw = (r: Rig) => r as unknown as Raw;
/** the same shot, staged differently later on: by the number of the beat that asks for it */
const AGAIN: Record<number, string> = { 25: 'chamber_b', 28: 'esther_b', 31: 'gate_b', 34: 'mordecai_b', 41: 'chamber_c', 44: 'esther_c', 51: 'gate_c', 72: 'esther_throne', 93: 'banquet_b', 97: 'king_table', 99: 'esther_table', 102: 'king_table', 104: 'esther_table', 123: 'chamber_joy' };
/** what hands do, shot by shot; whoever is not named goes on as before */
const WAY: Record<string, Record<string, string>> = {
  chamber: { esther: 'su_lap', guard: 'su_spear', mordecai: 'su_ashes' }, gate: { mordecai: 'su_ashes', guard: 'su_spear' }, decree: { mordecai: 'su_ashes' }, chamber_b: { esther: 'su_lap' }, chamber_c: { esther: 'su_lap' }, chamber_night: { esther: 'su_lap', kashaya: '' }, hall: { esther: 'su_still', king: 'su_throne', guard: 'su_spear' }, sceptre: { esther: 'su_still' },
  banquet: { king: 'su_lap', esther: 'su_lap', haman: 'su_proud', mordecai: 'su_ashes' }, banquet_b: { king: 'su_lap', esther: 'su_lap', haman: 'su_lap' }, unmasked: { king: 'su_wrath', esther: 'su_still', haman: 'su_afraid', harbonah: 'su_still', guard: 'su_still' }, parade: { haman: 'su_lead', guard: 'su_spear', mordecai: 'su_lap' }, gate_joy: { guard: 'su_spear', mordecai: '', esther: 'su_lap' }, chamber_joy: { kashaya: 'su_glad', esther: '', mordecai: '' },
};
/** what faces do over that: more or less of a smile, brows up or drawn, shot by shot */
const FACE: Record<string, Record<string, [number, number]>> = {
  chamber: { esther: [-.85, -.15], kashaya: [-.30, .10], guard: [-.10, 0], mordecai: [-.55, -.25] }, chamber_b: { esther: [-1.0, -.40] }, chamber_c: { esther: [-.95, -.25] }, gate_c: { mordecai: [-.35, 0] }, chamber_night: { esther: [-.75, 0], kashaya: [-.15, .1] }, hall: { esther: [-1.0, -.45], king: [-.25, -.15] }, sceptre: { king: [.02, .10], esther: [-.75, .15] }, esther_throne: { esther: [-.60, .05] },
  banquet: { king: [.02, 0], esther: [-.75, 0], haman: [.18, .08], mordecai: [-.4, 0] }, banquet_b: { king: [-.05, 0], esther: [-.95, -.20], haman: [-.10, 0] }, unmasked: { king: [-.55, -.65], esther: [-.95, 0], haman: [-.60, -.8], harbonah: [-.65, -.1], guard: [-.15, 0] }, parade: { haman: [-.45, -.45], mordecai: [-.30, .15], guard: [-.02, .1] }, gate_joy: { mordecai: [-.02, .1], esther: [-.4, .1], kashaya: [0, .1], guard: [.05, .05] }, chamber_joy: { esther: [.05, .2], mordecai: [.02, .15], kashaya: [.08, .2] },
};
const HATS: Record<string, Hat> = { esther: 'queen', ahasuerus: 'king', haman: 'haman', susa_guard: 'guard', susa_guard_l: 'guard', harbonah: 'harbonah', harbonah_l: 'harbonah', mordecai_royal: 'great' };
/** people who only stand by: body, where, what they look at, pose, hands */
type By = [string, number, number, P2, string, string]; const H = HALL.z, F = FEAST.z;
const BY: [number, number, By[]][] = [
  [0, 25, [['susa_guard_l', 3.1, -5.9, [3.1, -30], 'stand', 'su_spear'], ['woman_b_l', -10.0, 15.2, [-11.5, 14], 'stand', ''], ['man_a_l', 16.0, 18.3, [12, 17], 'stand', ''], ['harbonah_l', -8.9, -13.2, [-6, -13.6], 'stand', 'su_still'], ['man_b_l', 7.2, 26, [6, 27.5], 'stand', '']]],
  [25, 41, [['susa_guard_l', 3.1, -5.9, [3.1, -30], 'stand', 'su_spear'], ['harbonah_l', 3.6, -13.4, [2.4, -12.6], 'stand', 'su_still'], ['kashaya_l', -4.2, -14.1, [0, -13], 'stand', ''], ['woman_a_l', -5.2, 13.4, [0, 17], 'stand', ''], ['man_a_l', 6.4, 12.6, [0, 17], 'stand', '']]],
  [41, 53, [['susa_guard_l', 3.1, -5.9, [0, -8], 'stand', 'su_spear'], ['susa_guard_l', -3.1, -5.9, [0, -8], 'stand', 'su_spear'], ['harbonah_l', -8.9, -13.2, [0, -13.6], 'stand', 'su_still'], ['woman_a_l', -4.4, 21.5, [0, 17], 'sit_ground', ''], ['man_a_l', 4.2, 22.4, [0, 17], 'sit_ground', '']]],
  [60, 74, [['susa_guard_l', 3.95, H - 15.3, [0, H - 9], 'stand', 'su_spear'], ['susa_guard_l', -3.3, H - 8, [0, H - 8], 'stand', 'su_spear'], ['susa_guard_l', 3.3, H, [0, H], 'stand', 'su_spear'], ['susa_guard_l', -3.3, H + 8, [0, H + 8], 'stand', 'su_spear'], ['susa_guard_l', 3.3, H + 16, [0, H + 16], 'stand', 'su_spear'], ['harbonah_l', -3.4, H - 14.6, [0, H - 9], 'stand', 'su_still']]],
  [87, 93, [['woman_a_l', -4.6, 15.5, [0, 14], 'stand', 'su_glad'], ['man_a_l', 5.4, 17.5, [0, 16], 'stand', ''], ['man_b_l', -5.2, 20.6, [0, 19], 'stand', 'su_glad'], ['woman_b_l', 5.6, 23, [0, 21], 'stand', ''], ['traveller_a_l', -5, 26.4, [0, 25], 'stand', ''], ['kashaya_l', 5.8, 13.6, [0, 14], 'stand', 'su_glad']]],
  [117, 200, [['woman_a_l', -3.6, 9.6, [0, 11.8], 'stand', 'su_glad'], ['man_a_l', 3.9, 10.4, [0, 11.8], 'stand', 'su_glad'], ['man_b_l', -4.9, 12.2, [0, 11.8], 'stand', 'su_glad'], ['woman_b_l', 5.0, 13.0, [0, 11.8], 'stand', 'su_glad'], ['traveller_a_l', -6.0, 9.2, [0, 11.8], 'stand', ''], ['traveller_b_l', 6.4, 10.2, [0, 11.8], 'stand', 'su_glad']]],
];
/** where she stops before the throne: a little to one side, so that you see her face */
const BY_HIM: P2 = [-.60, H - 16.37];
type Job = '' | 'read' | 'carry' | 'doors' | 'jug' | 'glow';

export async function esther(h: Hand): Promise<Own> {
  const w = h.w, S = h.S, high = w.quality !== 'low', base = './', land = w.land as unknown as { group: THREE.Group; sky: { group: THREE.Group; setTime(t: string, s?: number): void; time: string } & Record<string, unknown>; height(x: number, z: number): number }, sky = land.sky;
  const [M, arm] = await Promise.all([materials(base, high), skilled(high)]), root = new THREE.Group(), out = gate(M, high), great = hall(M, high), room = feast(M, high); root.name = 'shushan'; root.position.set(X, Y, Z); great.group.position.z = H; room.group.position.z = F; root.add(out.group, great.group, room.group); w.scene.add(root); great.beam.uniforms.uNoise!.value = LIGHT.uNoise.value;
  arm.group.traverse(o => { if (o.name === 'sleeve') ((o as THREE.Mesh).material as THREE.MeshStandardMaterial).color.setRGB(3.2, 2.8, 2.05); });

  // The hills of Judea are put away while this is told; their sky stays ------------------------------------------------
  const inner = sky as unknown as Record<string, THREE.Object3D>, away: [THREE.Object3D, THREE.Object3D][] = []; for (const o of [...land.group.children]) if (o !== sky.group) away.push([land.group, o]); if (inner.moab?.parent === sky.group) away.push([sky.group, inner.moab]); for (const [p, o] of away) p.remove(o);
  const town = w.town.group, wasTown = town.visible, things = w.things?.group; town.visible = false; const lamp0 = (w.lights as unknown as { lamps: { l: THREE.PointLight }[] }).lamps[0]?.l, lampWas = !!lamp0?.castShadow; if (lamp0) lamp0.castShadow = false;
  const clock = sky.setTime; sky.setTime = t => { sky.time = t; }; const light = new Light(sky as never, high);

  // What you stand on, and what stops you -----------------------------------------------------------------------------------
  const G = w.ground as Ground, tall = land.height; let shut = true; const extra: Round[] = [];
  land.height = (x, z) => Y + level(x - X, z - Z); G.height = (x, z) => Y + level(x - X, z - Z);
  G.solve = (p, _y, R = .27) => { const q = { x: p.x - X, z: p.z - Z }; solve(q, R, zoneOf(w.feet.z - Z), shut, extra); p.x = X + q.x; p.z = Z + q.z; }; G.blocked = (x, z, y, R = .3) => { const p = { x, z }; G.solve(p, y, R); return Math.hypot(p.x - x, p.z - z) > .02; };

  // Things ------------------------------------------------------------------------------------------------------------------------
  const rod = sceptre(M), pitcher = jug(M), bowl = cup(M), law = decree(M), dish = tray(M), linen = cover(M), wine = stream(), clay = saucer(), fire = flame(), oil = saucer(), wick0 = flame(); clay.add(fire); fire.position.set(0, .030, -.056); oil.add(wick0); wick0.position.set(0, .030, -.056); root.add(rod, bowl, dish, linen, oil, wine.mesh); rod.visible = false; bowl.position.set(0, .50, F - .15); dish.position.set(-1.7, .012, -30.2); linen.position.copy(dish.position); oil.position.set(1.15, .02, -30.75); oil.rotation.y = 2.2; oil.scale.setScalar(1.25);
  const flames = LAMPS.map(([x, y, z]) => { const f = flame(); f.position.set(x, y - .06, F + z); f.scale.setScalar(1.6); root.add(f); return f; }), lamps = LAMPS.map(([x, y, z], i) => { const l = w.lights.add(new V(X + x * .66, Y + y + .75, Z + F + z * .62), 0xffcf9e, i < 2 ? 7.5 : 6.5, .05, 9); l.set(0); return l; });
  const held = new THREE.Group(); held.name = 'held'; w.held.add(arm.group, held); held.add(pitcher, law.group); held.traverse(o => { o.castShadow = false; o.frustumCulled = false; }); const door = w.lights.add(new V(X + .2, Y + 2.3, Z - 27.6), 0xffe6c8, 8, 0, 10), pane = w.lights.add(new V(X + 4.3, Y + 2.7, Z - 31.7), 0xffedd6, 6, 0, 8), small_ = w.lights.add(new V(X + 1.15, Y + .32, Z - 30.75), 0xffa552, 3.4, .10, 6), torch = w.lights.add(new V(X, Y + 1.9, Z + 12), 0xffa050, 6, .10, 9); for (const l of [door, pane, small_, torch]) l.set(0);
  const spears: { r: Rig; o: THREE.Object3D }[] = [], hatted = new WeakSet<Rig>();

  // Time -------------------------------------------------------------------------------------------------------------------------------
  let t = 0, live = false, cur = -1, shot = '', coming = 'chamber', since = 9, job: Job = '', next: Job = '', up = 0, prog = 0, wasP = 0, wide = 0, unroll = 0, folk: Record<string, string> = {}, look: Record<string, [number, number]> = {}, stopped = false, low = 0, lowAt = 0, tip = 0, pour = 0, glide = 1, bent = 0, back = 1.75, stood = false, steps = 0, stepAt = 0, placed = -1, hold = false, idle = 0; const still = new Map<string, number>(), a = new V(), b = new V(), c = new V(), eye = new V(), q0 = new THREE.Quaternion(), UP = new V(0, 1, 0), q1 = new THREE.Quaternion(), E = new THREE.Euler();
  const at = (x: number, y: number, z: number) => new V(X + x, Y + y, Z + z), rig = (id: string) => w.cast.get(id) as unknown as Rig | undefined, joint = (r: Rig, n: string) => { const m = (r.group.userData.joints ??= {}) as Record<string, THREE.Object3D>; return m[n] ??= r.group.getObjectByName(n)!; }, palm = (r: Rig, s: 'L' | 'R', o = new V()) => r.hands[s].getWorldPosition(o), head = (r: Rig, o = new V()) => joint(r, 'head').getWorldPosition(o);
  const put = (id: string, x: number, z: number, to: P2, pose = 'stand', y?: number) => { const r = rig(id); if (!r) return; r.place([X + x, Z + z], Math.atan2(x - to[0], z - to[1]), Y + (y ?? level(x, z))); r.pose(pose as 'stand', 0); r.face(null); }, walk = (id: string, p: P2[], v = 1) => { const r = rig(id); return r ? r.walkTo(p.map(([x, z]) => [X + x, Z + z] as P2), v).catch(() => {}) : Promise.resolve(); };
  const beatOf = (k: string) => { for (let i = Math.max(0, live ? cur : cur + 1); i < S.beats.length; i++) { const e = S.beats[i]!; if (e.to === k || live && (e.shot === k || e.options?.some(o => o.beats.some(x => x.shot === k)))) return i; } return cur; };
  const fence = (r: Rect | null) => w.fence(r ? (x, z) => x - X > r[0] && x - X < r[1] && z - Z > r[2] && z - Z < r[3] : null);
  const zone = (z: Zone) => { out.group.visible = z === 'gate'; great.group.visible = z === 'hall'; room.group.visible = z === 'feast'; bowl.visible = z === 'feast'; flames.forEach(f => { f.visible = z === 'feast'; }); };

  /** what is open, lit and in your hands, and where you may go */
  function scene(k: string, fresh: boolean) {
    const i = live ? cur : Math.max(cur, h.from); if (WAY[k]) folk = { ...folk, ...WAY[k]! }; if (FACE[k]) look = { ...look, ...FACE[k]! }; shot = k; since = 0; light.set(hourAt(i), fresh || !live ? 0 : 14); zone(zoneOf(w.feet.z - Z)); own.see = null;
    out.robe.visible = true; dish.visible = i >= 53 && i < 57; linen.visible = false; oil.visible = i >= 53 && i < 60; law.group.visible = false; low = k === 'chamber_night' ? .55 : /^mordecai_|^decree/.test(k) ? .50 : 0; if (fresh) lowAt = low;
    next = i >= 16 && i < 22 ? 'read' : i >= 22 && i < 26 ? 'carry' : i >= 74 && i < 82 || i >= 93 && i < 116 ? 'jug' : ''; if (fresh) { job = next; up = job ? 1 : 0; } if (i < 17) unroll = 0; else if (i < 22) unroll = i === 17 ? unroll : 1;
    if (i < 60) { shut = true; wide = 0; } else if (i >= 62) { shut = false; wide = 1; } own.zoom = k === 'steps' ? 1.5 : undefined; if (k === 'throne') { const r = rig('king'); if (r) own.see = head(r).clone(); } if (k === 'hall' && placed >= 60) { const r = rig('esther'); if (r) own.see = head(r).clone(); } if (k === 'chamber_joy') { const r = rig('esther'); if (r) own.see = head(r).clone(); } if (k === 'unmasked') { const r = rig('haman'); if (r && i < 110) own.see = head(r).clone(); } REACH.out = i >= 67 && i < 74 ? 1 : 0; if (i < 68) REACH.touch = 0;
    extra.length = 0; if (i >= 52 && i < 87 || i >= 87) extra.push([0, 17, .01]); if (k === 'chamber_night') fence([-3, 2.6, -33.6, -29]); else if (i >= 74 && i < 82 || i >= 93 && i < 117) fence([-1.6, 2, F - 0, F + 3.2]); else if (k === 'parade') fence([-2, 2.2, 3, 8.6]); else if (k === 'hall' || k === 'throne' || k === 'sceptre') { const f = w.feet; if (i >= 64) fence([f.x - X - .5, f.x - X + .5, f.z - Z - .5, f.z - Z + .5]); else fence(null); } else fence(null);
    if (k === 'unmasked') { void walk('haman', [[1.35, F - .15]], .9).then(() => { const r = rig('haman'); if (r && !stopped && cur < 114) { r.pose('kneel', 1.1); r.face(at(-2.4, 0, F - 1.3)); } }); }
    mates(i);
  }
  // people who stand by ----------------------------------------------------------------------------------------------------------------------
  const crew: { r: Rig; id: string; way: string; to: P2 }[] = []; let mating = Promise.resolve(), staged = -1;
  function mates(i: number) {
    const n = BY.findIndex(([f, e]) => i >= f && i < e); if (n === staged) return; staged = n; const list = n < 0 ? [] : BY[n]![2].slice(0, high ? 9 : n === 3 ? 4 : 3);
    mating = mating.then(async () => { if (staged !== n) return; const free = [...crew], used = new Set<Rig>(); for (const [id, x, z, to, pose, way] of list) { let m = free.find(q => q.id === id && !used.has(q.r)); if (!m) { const r = await w.people.add(id, [X + x, Z + z], 0, Y) as unknown as Rig; if (stopped) { w.people.remove(r as unknown as Person); return; } m = { r, id, way, to }; crew.push(m); } used.add(m.r); m.way = way; m.to = to; wear(m.r, id); m.r.place([X + x, Z + z], Math.atan2(x - to[0], z - to[1]), Y + level(x, z)); m.r.pose(pose as 'stand', 0); m.r.look(null); does(m.r.d, way, true); } for (const m of crew) if (!used.has(m.r)) { m.r.place([X, Z + 200], 0, Y - 80); } });
  }
  const drives = new Map<Rig, { id: string; s: number; b: number }>();
  function moody(id: string, r: Rig) { const f = r.faceDrive as { set(v: { smile: number; brow: number }): void } | null; if (!f || drives.has(r)) return; const m = look[id] ?? [0, 0], o = { id, s: m[0], b: m[1] }, was = f.set.bind(f); drives.set(r, o); f.set = v => was({ ...v, smile: v.smile + o.s, brow: v.brow + o.b }); }
  function wear(r: Rig, id: string) { if (hatted.has(r)) return; hatted.add(r); const k = HATS[id]; if (k) { const o = hat(M, k), j = joint(r, 'head'); if (j) { o.name = 'hat'; o.position.set(0, (k === 'queen' ? .080 : .100) * r.d.k, .010); if (k === 'queen') o.scale.set(1.0, .85, 1.0); else if (k === 'king' || k === 'great') o.scale.set(1.02, .74, 1.02); else if (k === 'haman') o.scale.set(1, .8, 1); else if (k === 'guard') o.scale.set(.95, .72, .95); else o.rotation.y = PI; j.add(o); } } if (/guard/.test(id)) { const o = spear(M); root.add(o); spears.push({ r, o }); } }

  const own: Own = {
    which(k) { const i = beatOf(k); if (!live) cur = i; return coming = AGAIN[i] ?? k; },
    hint(k) { return k === 'row' && cur === 64 ? ['Press E with each of her steps', 'Tap with each of her steps'] : k === 'hold' && cur === 61 ? ['Hold E to push', 'Press and hold to push'] : undefined; },
    before(e) {
      const i = S.beats.indexOf(e); if (i < 0) return; const first = !live; cur = i; live = true; prog = wasP = 0; if (first) resume(i);
      if (i === 52 && !first && w.feet.z - Z < 6) return h.until(() => w.feet.z - Z > 7.5 ? true : undefined).then(rises); if (i === 52) rises(); if (i === 56) dish.visible = true; if (i === 57) { dish.visible = false; linen.visible = false; }
      if (i >= 60 && i < 64 && placed < 60) return doors(first); if (i === 62) { void walk('esther', [[0, H + 20.5]], .8); } if (i >= 64 && i < 74 && placed < 64) return aisle(first, i); if (i === 65 && !first) { const t0 = t; return h.until(() => { const r = rig('esther'); return !r || raw(r).z - Z < H - 4 || t - t0 > 16 ? true : undefined; }).then(() => {}); } if (i === 67) REACH.out = Math.max(REACH.out, .01); if (i === 68) { setTimeout(() => { if (!stopped && cur < 74) near(); }, 700); }
      if (i === 81) next = ''; if (i >= 82 && i < 87 && placed < 82) return home(first); if (i === 87) return w.fade(1, .7).then(() => { const r = w.cast.get('mordecai'); if (r) { w.people.remove(r); w.cast.delete('mordecai'); } placed = 87; });
      if (i === 105) { bowl.visible = false; w.jolt(.5); } if (i === 113) lead(); if (i === 116) { next = ''; job = ''; up = 0; stood = true; root.add(pitcher); pitcher.position.set(.34, .63, F - .28); pitcher.rotation.set(0, w.yaw, 0); } if (i === 123) { hold = true; }
    },
    stage(_how, cut) { const fresh = cut || !live; for (const [id, p] of w.cast) { wear(p as unknown as Rig, bodyOf(id)); if (!Object.hasOwn(p, 'gesture')) { const does = p.gesture.bind(p); p.gesture = n => does(!stopped && REACH.out > 0 && cur < 74 && n !== 'shake' ? 'nod' : n); } } scene(coming, fresh); for (const [id, p] of w.cast) moody(id, p as unknown as Rig); if (fresh) for (const [id, p] of w.cast) { const r = p as unknown as Rig; if (r.d) { still.set(id, 1); does(r.d, folk[id] ?? '', true); } } if (fresh) lit_(0, true); if (coming === 'parade') put('haman', .35, 19.2, [.9, 6]); if (coming === 'parade') setTimeout(() => { if (!stopped && cur < 93) void walk('haman', [[.95, 10.7]], .85); }, 1800); if (coming === "chamber_joy" && (live || h.from < 126)) meet(); },
    hands(k, p) { prog = p; if (cur === 17) unroll = Math.max(unroll, p); if (cur === 61) { wide = Math.max(wide, p); if (p >= 1) shut = false; } if (cur === 64 && p > wasP + .001) steps = Math.round(p * 6); if (cur === 81 && p > .2 && placed < 81) { placed = 81; void leave(); } if (k === 'pour') pour = p > wasP ? 1 : 0; if (cur === 96) pour = p > wasP ? .7 : 0; wasP = p; },
    point(n) {
      const r = (id: string) => { const q = rig(id); return q ? head(q) : w.feet.clone(); };
      switch (n) { case 'queen': return r('esther').add(new V(0, -.35, 0)); case 'eyes': return r('mordecai').add(new V(0, .06, 0)); case 'jug': return cur === 115 ? at(.34, .74, F - .28) : at(0, .72, F - .15); case 'scroll': return w.head.add(a.set(.04, -.20, -.62).applyQuaternion(w.camera.getWorldQuaternion(q0))); case 'lamp': return at(1.15, .12, -30.75); case 'hold': return at(0, .50, H + 23.1); case 'row': { const q = rig('esther'); return q ? q.group.position.clone().add(new V(0, .25, 0)) : w.feet.clone(); } case 'sceptre': { const q = rig('king'); return q ? palm(q, 'R').add(new V(0, .12, 0)) : at(.4, 1.4, H + THRONE); } case 'king': return r('king').add(new V(0, .06, 0)); case 'cup': return at(0, .60, F - .15); case 'haman': return r('haman'); case 'rider': return r('mordecai'); case 'put': return at(.34, .60, F - .28); }
      return w.feet.clone();
    },
    face(who) { const r = who as unknown as Rig; if (!r.group.getObjectByName) return null; const o = joint(r, 'head'); if (!o) return null; const p = o.getWorldPosition(new V()); p.y += w.camera.aspect < .8 ? -clamp(p.distanceTo(w.head) * .2, .3, .9) : -clamp(p.distanceTo(w.head) * .09, .05, .34); return p; },
    update(dt) {
      t += dt; since += dt; dt = Math.min(dt, .1); LIGHT.uTime.value = t; LIGHT.uAir.value = w.motion; great.beam.uniforms.uTime!.value = t; zone(zoneOf(w.feet.z - Z)); lit_(dt); w.camera.getWorldPosition(eye);
      const bow = cur === 81 ? soft(prog * 4) : 0; lowAt += ((cur === 25 || cur === 41 || cur === 51 ? 0 : low) + bow * .30 + (cur === 76 || cur === 96 ? .14 : 0) - lowAt) * Math.min(1, dt * 2.6); w.crouch(lowAt); if (bow > 0 && w.motion >= .5 && !w.r.xr.isPresenting) w.pitch += (-.62 * bow - w.pitch) * Math.min(1, dt * 2.5); great.open(soft(wide) * .5 + wide * .5);
      if (cur === 61 && glide < 1) { const g = soft(glide); glide = w.motion < .5 ? 1 : Math.min(1, glide + dt / 1.9); const f = (soft(glide) - g) / Math.max(.001, 1 - g); w.feet.x += (X + .42 - w.feet.x) * f; w.feet.z += (Z + H + 24.15 - w.feet.z) * f; }   // up to the doors
      if (cur === 76 || cur === 96) { if (bent < 1) back = bent ? back : w.feet.z - Z - F; bent = w.motion < .5 ? 1 : Math.min(1, bent + dt / 1.1); w.feet.z += (Z + F + .60 - w.feet.z) * Math.min(1, w.motion < .5 ? 1 : dt * 3.2); w.feet.x += (X - w.feet.x) * Math.min(1, dt * 3.2); } else if (bent > 0) { if (idle === 0) bent = 0; else { bent = w.motion < .5 ? 0 : Math.max(0, bent - dt / 2.2); w.feet.z += (Z + F + back - w.feet.z) * (bent ? Math.min(1, dt * 2.4) : w.motion < .5 ? 1 : 0); } }   // over the table with the jug, and back
      if (w.ctl.yaw || w.ctl.pitch || w.ctl.x || w.ctl.z) idle = 0; else idle += dt;
      if (idle > 1.1 && w.motion >= .5 && !w.r.xr.isPresenting) toward(dt); if (shot === 'hall' && own.see) { const e = rig('esther'); if (e) own.see = head(e).clone(); } if (shot === 'chamber_joy' && cur >= 124) { const e = rig('esther'); if (e) own.see = since < 4 ? head(e).clone() : at(0, w.camera.aspect < .8 ? .85 : 1.35, -28.45); }
      people(dt); mine(dt); objects(dt);
    },
    ...{ dbg: () => ({ tip: rod.localToWorld(new V(0, rod.userData.top ?? 1, 0)).toArray(), rod: rod.position.toArray(), hers: rig('esther') ? palm(rig('esther')!, 'R').sub(root.position).toArray() : 0, shot, cur, job, hour: light.hour, sun: light.sun, env: light.env, feet: [w.feet.x - X, w.feet.y - Y, w.feet.z - Z], cast: Object.fromEntries([...w.cast].map(([id, p]) => { const r = p as unknown as Rig; return [id, [raw(r).x - X, raw(r).z - Z, r.posing, r.d ? doing(r.d) : '']]; })) }) },
    stop() {
      stopped = true; for (const m of crew) w.people.remove(m.r as unknown as Person); for (const [p, o] of away) p.add(o); town.visible = wasTown; if (lamp0) lamp0.castShadow = lampWas; sky.setTime = clock; delete (sky as Partial<typeof sky>).setTime; sky.setTime(w.time, 0); land.height = tall; for (const k of ['height', 'solve', 'blocked'] as const) delete (G as Partial<Ground>)[k];
      for (const l of [...lamps, door, pane, small_, torch]) l.remove(); arm.group.removeFromParent(); held.removeFromParent(); root.removeFromParent(); for (const o of [root, held]) o.traverse(q => { const m = q as THREE.InstancedMesh; m.geometry?.dispose(); if (m.isInstancedMesh) m.dispose(); }); law.dispose(); out.dispose(); great.dispose(); M.dispose(); w.crouch(0);
    },
  };
  /** Whoever speaks, or is spoken to, is brought in from the edge and above the words: closely on a narrow screen, loosely on a wide one. */
  function toward(dt: number) {
    const e = S.beats[cur], id = cur === 12 || cur === 14 || cur === 34 || cur === 119 ? 'mordecai' : cur === 44 ? 'esther' : e?.t === 'say' ? e.who : '', wide_ = w.camera.aspect >= .8, q = id && id !== 'you' ? rig(id) : null, p = q ? own.face!(q as unknown as Person) : !wide_ && (cur === 68 || cur === 69) && rig('esther') && rig('king') && raw(rig('esther')!).z - Z < BY_HIM[1] + 2.2 ? own.face!(rig('esther') as unknown as Person)!.clone().lerp(own.face!(rig('king') as unknown as Person)!, .36) : null; if (!p || Math.hypot(p.x - w.head.x, p.z - w.head.z) > 14) return;
    const y = Math.atan2(w.head.x - p.x, w.head.z - p.z) - w.yaw, dy = Math.atan2(Math.sin(y), Math.cos(y)), dp = Math.atan2(p.y - w.head.y, Math.hypot(p.x - w.head.x, p.z - w.head.z)) - w.pitch, k = Math.min(1, dt * 1.5); if (Math.abs(dy) > (wide_ ? .30 : .05)) w.yaw += dy * k; if (Math.abs(dp) > (wide_ ? .07 : .05)) w.pitch += dp * k;
  }
  const bodyOf = (id: string) => ({ king: 'ahasuerus', guard: 'susa_guard', mordecai: (live ? cur : Math.max(cur, h.from)) >= 87 ? 'mordecai_royal' : 'mordecai' } as Record<string, string>)[id] ?? id; void things;

  /** sun, sky and lamps as they are where you stand */
  function lit_(dt: number, snap = false) {
    const x = w.feet.x - X, z = w.feet.z - Z; w.scene.environmentIntensity = light.update(dt, x, z, snap); const day = clamp((light.now.k as number) / 9, 0, 1.2), at_ = zoneOf(z), inRoom = at_ === 'gate' ? clamp((-z - 20) / 5, 0, 1) : 0, night = light.hour === 'night'; door.set(inRoom * day * .9); pane.set(inRoom * (night ? .12 : day * .8)); small_.set(oil.visible ? inRoom * (cur === 57 ? .7 + .3 * prog : 1) : 0); for (const l of lamps) l.set(at_ === 'feast' ? 1 : 0); torch.set(at_ === 'gate' && cur >= 82 && cur < 87 ? 1 : 0); great.beam.uniforms.uK!.value = .9 * day; great.glow.color.setRGB(1.9, 1.65, 1.3).multiplyScalar(day);
  }

  /** taken up again in the middle: you stand where you had walked to */
  function resume(i: number) {
    if (i > 113 && i < 117) for (const id of ['haman', 'guard']) put(id, 0, 90, [0, 0]);
    const spot: [number, number, P2, P2][] = [[9, 11, [0, 7.3], [.4, 20]], [11, 26, [0, 15.25], [0, 17]], [26, 32, [1.3, -31.35], [3.3, -31.5]], [32, 34, [0, 7.3], [0, 20]], [34, 42, [0, 15.25], [0, 17]], [42, 52, [1.3, -31.35], [3.3, -31.5]], [52, 53, [0, 15.1], [0, 17]], [124, 200, [1.3, -31.35], [2.2, -30.4]]], q = spot.find(e => i >= e[0] && i < e[1]); if (!q) return;
    w.put(at(q[2][0], 0, q[2][1]), Math.atan2(q[2][0] - q[3][0], q[2][1] - q[3][1]), -.04); scene(shot, true); lit_(0, true); rig('guard')?.face(w.feet); if (i < 52 && i > 10) { const e = rig('esther'); e?.look(w.head); } if (i >= 126) { put('mordecai', .35, -28.25, [-.42, -28.62]); put('esther', -.42, -28.62, [.35, -28.25]); folk.esther = folk.mordecai = 'su_meet'; since = 9; } else if (i >= 124) { put('mordecai', 0, -26.6, [.5, -29]); meet(); }
  }

  // Scenes that move by themselves ------------------------------------------------------------------------------------------------------------------
  /** He gets up out of the ashes, and goes to do as she asked. */
  function rises() { const r = rig('mordecai'); if (!r) return; does(r.d, ''); folk.mordecai = ''; r.pose('stand', 1.8); setTimeout(() => { if (!stopped && cur < 60) void walk('mordecai', [[.6, 24], [.2, 44], [0, 70]], 1.05); }, 2300); }
  /** The third day: you and the queen before the great doors. */
  async function doors(first: boolean) { if (!first) await w.fade(1, .9); placed = 60; for (const id of ['mordecai', 'kashaya']) put(id, 0, 90, [0, 0]); shut = true; wide = 0; glide = 0; w.put(at(1.15, 0, H + 28), .365, .02); put('esther', -.7, H + 24.9, [-.2, H + 23], 'stand'); folk.esther = 'su_still'; const r = rig('esther'); if (r) does(r.d, 'su_still', true); cur = Math.max(cur, 60); scene('doors', true); lit_(0, true); if (first && cur > 60) glide = 1; if (!first) await w.fade(0, 1.2); }
  /** She walks alone. You have gone round by the wall to your own place, beside the guard, and see her come. */
  async function aisle(first: boolean, i: number) { if (!first) await w.fade(1, .6); placed = 64; shut = false; wide = 1; const far = i > 64; w.put(at(2.75, 0, H - 15.2), far ? Math.atan2(2.75, 2.6) : Math.atan2(2.75, -30), .02); put('esther', 0, far ? H - 10.2 : H + 14, [0, H - 18]); put('king', 0, H + THRONE, [0, H], 'sit', .51); folk.king = 'su_throne'; folk.esther = 'su_still'; steps = far ? 6 : 0; stepAt = steps; scene(far ? 'throne' : 'steps', true); if (i > 67) { REACH.out = 1; near(true); } lit_(0, true); if (!first) await w.fade(0, .9); }
  function near(now = false) { const r = rig('esther'); if (!r) return; const done = () => { if (stopped || cur >= 74) return; folk.esther = 'su_touch'; drawn = true; }; if (now) { put('esther', BY_HIM[0], BY_HIM[1], [BY_HIM[0] + .78, BY_HIM[1] - 1]); done(); REACH.touch = 1; } else void walk('esther', [[...BY_HIM] as P2], .98).then(() => { r.face(at(BY_HIM[0] + .78, 0, BY_HIM[1] - 1)); done(); }); } let drawn = false;
  /** Haman goes out. */
  function leave() { const r = rig('haman'); if (!r) return; folk.haman = ''; r.pose('stand', .9); setTimeout(() => { if (!stopped) void walk('haman', [[2.4, F + .6], [2.9, F + 2.6], [2.9, F + 6.2]], 1.25); }, 900); }
  /** That night, from the gate: he goes home across the square, past the one man who does not stand up for him. */
  async function home(first: boolean) { if (!first) await w.fade(1, .9); placed = 82; zone('gate'); w.put(at(.7, 0, 6.9), PI + .06, -.02); put('mordecai', 0, 17, [0, 5], 'sit_ground'); folk.mordecai = 'su_ashes'; put('haman', 2.3, 9.4, [3, 30]); folk.haman = 'su_proud'; scene('home', true); lit_(0, true); torch.pos.copy(at(3.6, 2.1, 11.5)); void walk('haman', [[2.2, 11.6]], .8).then(() => { const r = rig('haman'); if (r && cur < 84) { r.face(at(.7, 0, 6.9)); } }); if (!first) await w.fade(0, 1.2); setTimeout(() => { const f = () => { if (stopped || cur >= 87) return; if (cur < 84) { setTimeout(f, 500); return; } folk.haman = ''; rig('haman')?.face(null); void walk('haman', [[2.4, 26], [.8, 44], [0, 70]], 1.2); }; f(); }, 500); }
  /** They take him out past you. */
  function lead() { const g = rig('guard'), r = rig('haman'); if (!r) return; folk.haman = ''; r.pose('stand', 1); folk.guard = 'su_take'; setTimeout(() => { if (stopped) return; void walk('haman', [[1.9, F + .9], [2.9, F + 2.8], [2.9, F + 6.4]], .8); if (g) setTimeout(() => void walk('guard', [[2.6, F + 1.4], [2.9, F + 2.6], [2.9, F + 5.6]], .8), 700); }, 1300); }
  /** The queen, who does not run. */
  function meet() { const e = rig('esther'), m = rig('mordecai'); if (e) { folk.esther = ''; e.pose('stand', .7); setTimeout(() => { if (!stopped) void walk('esther', [[2.5, -30.2], [1.0, -29.3], [-.42, -28.62]], 1.7).then(() => { e.face(at(.35, 0, -28.25)); folk.esther = 'su_meet'; }); }, 1500); } if (m) { hold = false; void walk('mordecai', [[0, -26], [.35, -28.25]], 1.5).then(() => { m.face(at(-.55, 0, -28.65)); folk.mordecai = 'su_meet'; }); } }

  // People --------------------------------------------------------------------------------------------------------------------------------------------------
  let chase = 0, heel = 0;
  function people(dt: number) {
    const all = [...w.cast].map(([id, p]) => [id, p as unknown as Rig] as const).filter(([, r]) => r.d);
    for (const [id, r] of all) { const go = raw(r).speed > .1; still.set(id, go ? 0 : (still.get(id) ?? .2) + dt); let way = folk[id] ?? ''; if ((go || still.get(id)! < .35) && !/su_still|su_lead|su_take|su_proud/.test(way)) way = ''; if (go && way === 'su_proud') way = ''; if (id === 'mordecai' && cur === 15 && r.posing === 'sit_ground') way = 'su_give'; if (way && !WAYS[way]) way = ''; if (doing(r.d) !== way) does(r.d, way); }
    for (const [r, o] of drives) { const g = look[o.id] ?? [0, 0], k_ = Math.min(1, dt * 1.6); o.s += (g[0] - o.s) * k_; o.b += (g[1] - o.b) * k_; void r; }
    for (const m of crew) { const d = Math.hypot(raw(m.r).x - w.feet.x, raw(m.r).z - w.feet.z), stare = staged > 0 && staged < 3 && d < (staged === 2 ? 14 : 8); if (stare) m.r.look(w.head); else if (staged === 3) { const e = rig('esther'); m.r.look(e && placed >= 64 ? head(e) : null); } else if (staged >= 4) { const e = rig('mordecai'); m.r.look(e ? head(e) : null); } else m.r.look(null); }
    tick([...all.map(([, r]) => r.d), ...crew.map(m => m.r.d)], dt);
    const e = rig('esther'), k = rig('king'), m = rig('mordecai'); if (steps > stepAt && cur <= 65) { stepAt = steps; void walk('esther', [[0, H + lerp(14, -10.2, steps / 6)]], 1.42); }
    if (e && placed >= 64 && cur < 70 && raw(e).speed > .1 && (heel -= dt) < 0) { heel = .60; h.snd.sfx('hall_step', clamp(5 / Math.max(3, raw(e).z - Z - H + 17), .12, .7), .97 + Math.random() * .06); }   // in all that silence, only this
    if (k && e && cur >= 60 && cur < 74) k.look(head(e, a).clone()); if (e && k && placed >= 64 && cur < 74) { e.look(head(k, b).clone()); } if (cur >= 67 && cur < 74) REACH.out = Math.min(1, REACH.out + dt / 1.9); if (drawn && cur < 74) REACH.touch = Math.min(1, REACH.touch + dt / 1.4);
    if (hold && m && (chase -= dt) < 0) { chase = .5; const d = Math.hypot(raw(m).x - w.feet.x, raw(m).z - w.feet.z); if (d > 2.6 && w.feet.z - Z < 9) void m.walkTo([[X + clamp(w.feet.x - X, -1.2, 1.2), Math.max(w.feet.z + 2.0, Z - 25)]], clamp(.9 + (d - 2.4) * .5, .9, 3.2)).catch(() => {}); }
    const hm = rig('haman'); if (hm && cur >= 89 && cur < 93 && cur !== 89 && raw(hm).speed < .05) hm.look(cur > 90 ? null : w.head);
  }
  function objects(dt: number) {
    for (const s of spears) { const p = s.r.group; s.o.visible = p.visible && p.position.y > Y - 5 && doing(s.r.d) === 'su_spear'; if (!s.o.visible) continue; palm(s.r, 'R', a); s.o.position.set(a.x - X, p.position.y - Y + 1.2, a.z - Z); s.o.rotation.set(0, raw(s.r).yaw, 0); }
    const k = rig('king'); rod.visible = !!k && great.group.visible; if (rod.visible) { palm(k!, 'R', a); rod.position.set(a.x - X, a.y - Y, a.z - Z); const o = soft(REACH.out); b.set(lerp(.16, -.10, o), lerp(1, .08, o), lerp(.14, .99, o)).normalize(); rod.quaternion.setFromUnitVectors(UP, b); }
    if (dish.visible && cur === 56) linen.visible = false; tip += ((pour > 0 ? 1 : 0) - tip) * Math.min(1, dt * 4); if (cur !== 76 && cur !== 96) pour = 0;
    const small = 1 + .13 * Math.sin(t * 15) + .10 * Math.sin(t * 23); for (const [i, f] of [...flames, wick0].entries()) f.scale.setScalar((i < 4 ? 1.6 : 1.1) * (1 + (small - 1) * Math.sin(i * 2 + 1)));
  }

  // What you hold, and how ----------------------------------------------------------------------------------------------------------------------------------------
  const lay = (m: Own1, p: THREE.Vector3, r: number[], k: number) => { m.set([p.x, p.y - (1 - soft(up)) * .42, p.z + (1 - soft(up)) * .10], r, k); m.group.visible = true; };
  function mine(dt: number) {
    const want: Job = cur === 61 || cur === 60 && placed === 60 ? prog > .01 || cur === 61 ? 'doors' : '' : cur === 57 ? 'glow' : next; if (job !== want) { up = Math.max(0, up - dt * 3.4); if (up <= 0) job = want; } else up = Math.min(1, up + dt * 2.2); const L = arm.L, R = arm.R, phone = w.camera.aspect < .8, sway = Math.sin(t * .9) * .004, drop = (1 - soft(up)) * .42; L.group.visible = R.group.visible = false; law.group.visible = wine.mesh.visible = false; pitcher.visible = stood && room.group.visible; if (!job || up < .01) return;
    switch (job) {
      case 'read': { const k = soft(unroll), x = lerp(.036, .206, k), y = -.175 + sway, z = -.47; law.group.visible = true; law.open(k); law.group.position.set(0, y - drop, z); law.group.rotation.set(-.42, 0, 0); lay(R, a.set(x + .022, y - .10, z + .042), [.62, .30, 1.15], .82); lay(L, b.set(-x - .022, y - .10, z + .042), [.62, -.30, -1.15], .82); break; }
      case 'carry': { law.group.visible = true; law.open(0); a.set(phone ? .09 : .17, -.27 + sway, -.46); law.group.position.set(a.x, a.y - drop + .045, a.z - .01); law.group.rotation.set(-.55, .25, 1.05); lay(R, a, [.30, .30, .15], .72); break; }
      case 'doors': { const y = -.10; for (const [m, s] of [[R, 1], [L, -1]] as const) { a.copy(at(s * .30 * (1 + wide * .5), 1.36, H + 23.35 - wide * 1.2)); w.camera.worldToLocal(a); const l = a.length(); if (l > .64) a.multiplyScalar(.64 / l); a.y = Math.min(a.y, y); lay(m, a, [1.25, s * -.15, PI], .10); } break; }
      case 'glow': { a.copy(at(1.15, .30, -30.75)); w.camera.worldToLocal(a); if (a.z > -.2) break; const l = a.length(); if (l > .66) a.multiplyScalar(.66 / l); lay(R, b.copy(a).add(c.set(.11, -.03, .02)), [.10, .25, 1.05], .32); lay(L, c.copy(a).add(new V(-.11, -.03, .02)), [.10, -.25, -1.05], .32); break; }
      case 'jug': {
        const shake = cur >= 95 && cur < 113 ? (cur > 100 ? .006 : .0035) * (cur === 96 ? 1 - .5 * prog : 1) : 0, sx = Math.sin(t * 31) * shake, sy = Math.sin(t * 37 + 1) * shake, k = tip, set = cur === 115 ? soft(prog) : 0; a.set(lerp(phone ? .10 : .22, .06, k), lerp(phone ? -.36 : -.335, -.165, k) + sway + sy, -.50); if (k > 0) { b.copy(at(.215, .85, F - .04)); w.camera.worldToLocal(b); const l = b.length(); if (l > .84) b.multiplyScalar(.84 / l); a.lerp(b, k); } a.x += sx; a.y += k * sy; if (set > 0) { b.copy(at(.34, .63, F - .28)); w.camera.worldToLocal(b); const l = b.length(); if (l > .85) b.multiplyScalar(.85 / l); a.lerp(b, set); }
        pitcher.visible = true; pitcher.position.set(a.x, a.y - drop, a.z); pitcher.quaternion.copy(w.camera.getWorldQuaternion(q0).invert()).multiply(q1.setFromEuler(E.set(lerp(w.pitch * lerp(.4, 0, set), -1.2, k), w.yaw * (1 - k) + .10 + 1.0 * k, 0, 'YXZ')));   // it comes over from the right, and tips towards the cup
        const grip = (x: number, y: number, z: number) => { E.setFromQuaternion(q0.copy(pitcher.quaternion).multiply(q1.setFromEuler(E.set(x, y, z, 'YXZ'))), 'YXZ'); return [E.x, E.y, E.z]; }; lay(R, b.copy(a).add(c.set(.012, -.005, .020).applyQuaternion(pitcher.quaternion)), grip(-.25, .15, 1.45), .92); if (set < .5) lay(L, b.copy(a).add(c.set(-.055, -.105 + .02 * k, -.085).applyQuaternion(pitcher.quaternion)), grip(-.10, -.35, -.55), .42);
        if (k > .75) { pitcher.updateWorldMatrix(true, false); c.set(0, .186, -.172).applyMatrix4(pitcher.matrixWorld); wine.mesh.visible = true; b.set(c.x - X, c.y - Y, c.z - Z); wine.set(b, .565); } break; }
    }
  }
  light.set(hourAt(h.from), 0); zone('gate'); lit_(0, true);
  return own;
}
export type { Beat };
