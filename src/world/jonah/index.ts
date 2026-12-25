import * as THREE from 'three';
import type { Beat } from '../../story/types';
import type { Ground } from '../walk';
import type { Hand, Own } from '../own';
import type { Rig } from '../people/rig';
import type { Person } from '../types';
import { does, doing, tick, WAYS } from '../loaves/poses';
import { hands as sailor, type Own1 } from './hands';
import { harbour, shore, STALL } from './harbour';
import { STROKE } from './poses';
import { brazier, flame, gods, pebble, rope, saucer, silver } from './props';
import { LOOKS, Sea } from './sea';
import { DECK, deckY, FLOOR, half, HATCH, JAR_AT, MAST, QUAY, railY, STOW, wide, WL, X, Z } from './shape';
import { BENCH, hull, jars, materials, oar, pile, ropes, rudder, Sail, setJar, WET } from './ship';

// "The Hold of the Ship" (Jonah 1). The harbour, the ship, the weather and your own two hands; who stands where is in content/world/jonah.json.
// The ship never travels: the sea does. She tilts with the water and everyone aboard with her, but your own eyes stay level and your knees take up a good part of the rise and fall, so the horizon is almost as steady as on land.
const V = THREE.Vector3, PI = Math.PI, clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp, soft = (t: number) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
type P2 = [number, number]; type P3 = [number, number, number];
type Raw = { x: number; z: number; y: number; yaw: number; speed: number };
const raw = (r: Rig) => r as unknown as Raw;
type State = Record<string, number | number[]>;
interface Skies { now: State; from: State; to: State; k: number; baked: number; group: THREE.Group; setTime(t: string, s?: number): void; time: string; apply(s: State, r: number): void }

/** the same shot, staged differently later on: by the number of the beat that asks for it */
const AGAIN: Record<number, string> = { 8: 'quay_call', 33: 'captain_sail', 34: 'storm_sail', 39: 'captain_sail', 48: 'captain_lamp', 56: 'storm_deck', 64: 'captain_lots', 65: 'jonah_lots', 68: 'storm_lots', 69: 'captain_lots', 70: 'storm_mast', 73: 'jonah_mast', 74: 'jonah_mast', 76: 'captain_mast', 126: 'calm_home' };
/** what hands do, shot by shot; a shot not named keeps the last */
const WAY: Record<string, Record<string, string>> = {
  quay: { mago: 'box', jonah: 'still' }, fare: { mago: 'box', jonah: 'still' }, open_sea: { mago: 'helm', captain: '' }, storm: { captain: 'shout', paser: 'haul', mago: 'helm' }, storm_sail: { captain: 'haul', paser: 'haul', mago: 'helm' }, praying: { captain: 'brace', paser: 'cry', mago: 'clutch' }, cargo: { captain: 'shout', paser: 'lift', mago: 'clutch' }, captain_lamp: { captain: 'shout' },
  hold: { jonah: 'sleep', captain: 'deck' }, storm_deck: { captain: 'brace', paser: 'deck', mago: 'deck', jonah: 'still' }, lots: { captain: 'fist', paser: 'fist', mago: 'fist', jonah: 'fist' }, lots_open: { captain: 'palm', paser: 'palm', mago: 'palm', jonah: 'palm' }, storm_mast: { captain: 'brace', paser: 'brace', mago: 'deck', jonah: 'still' },
  rowing: { mago: 'row', paser: 'row', captain: 'brace', jonah: '' }, rail: { captain: 'lift', mago: 'lift', paser: 'deck', jonah: 'folded' }, calm: { captain: '', mago: 'clutch', paser: '' }, coals: { captain: 'vow', mago: 'vow', paser: 'vow' }, trader_close: {}, calm_home: { mago: 'helm' },
};
/** where the coals stand, by the mast */
const COALS: P2 = [.0, .25], KNEEL: Record<string, P2> = { captain: [-.95, .10], paser: [-.05, -.62], mago: [.78, -.28] };
/** your bench, and the oars: yours, old Mago's, Paser's, another's */
const OARS: [number, number][] = [BENCH[2]!, BENCH[3]!, BENCH[0]!, BENCH[1]!];
type Job = '' | 'haul' | 'silver' | 'furl' | 'heave' | 'lamp' | 'shake' | 'lot' | 'mast' | 'row' | 'cloak' | 'vow' | 'rail';

export async function jonah(h: Hand): Promise<Own> {
  const w = h.w, S = h.S, high = w.quality !== 'low', base = './', land = w.land as unknown as { group: THREE.Group; sky: Skies; height(x: number, z: number): number }, sky = land.sky;
  const M = await materials(base), [har, arm] = await Promise.all([harbour(M, base, high), sailor(high), w.things?.need?.(['prop:bowl'])]);
  const root = new THREE.Group(), board = new THREE.Group(), ship = new THREE.Group(), shoreSide = har.group; root.name = 'jonah'; board.matrixAutoUpdate = false; board.add(ship); ship.position.set(X, DECK, Z); shoreSide.position.copy(ship.position); har.coast.position.set(X, DECK, Z); har.coast.rotation.y = -1.75; har.coast.scale.set(.8, 2.6, .72); root.add(board, shoreSide, har.coast); w.scene.add(root);

  // The world she sails in: the hills of Judea are put away while this is told ------------------------------------
  const inner = sky as unknown as Record<string, THREE.Object3D>, away: [THREE.Object3D, THREE.Object3D][] = []; for (const o of [...land.group.children]) if (o !== sky.group) away.push([land.group, o]); for (const n of ['dome', 'moab', 'stars', 'bright']) if (inner[n]?.parent === sky.group) away.push([sky.group, inner[n]!]); for (const [p, o] of away) p.remove(o);
  const town = w.town.group, things = w.things?.group, seen = [town.visible, things?.visible ?? true]; town.visible = false; if (things) things.visible = false;
  const lamp0 = (w.lights as unknown as { lamps: { l: THREE.PointLight }[] }).lamps[0]?.l, lampWas = !!lamp0?.castShadow; if (lamp0) lamp0.castShadow = false;
  const clock = sky.setTime; sky.setTime = t => { sky.time = t; };
  const sea = new Sea(high); root.add(sea.group); ship.add(sea.splashes); let baked = '', stirred = 1;
  function heavens(now = false) {
    const L = sea.now, b = sea.below ? 1 : 0; if (sea.changing) stirred = 1; else if (!stirred && !now) return; const st: State = { ...sky.now, zen: L.zen, mid: L.mid, hor: L.hor, glow: L.glow, dir: L.dir, col: L.sun, k: L.k * (b && !high ? .05 : 1), stars: 0, moon: 0, sun: L.glow[0]! > .01 ? 1 : 0, cloud: L.cover * .7, lit: L.lit, dark: L.dark, fog: L.hor.map((v, i) => v * .6 + L.mid[i]! * .4), dens: L.haze * .5, env: L.env * (b ? .42 : 1), glory: 0, gnd: L.gnd };
    sky.now = sky.from = sky.to = st; sky.k = 1; sky.apply(st, 1); const mark = [...L.zen, ...L.hor, L.k].map(v => v.toFixed(sea.changing ? 1 : 3)).join(); if (mark !== baked) { baked = mark; sky.baked = -1; } if (!sea.changing) stirred = 0;
  }

  // The ship ----------------------------------------------------------------------------------------------------
  const rig0 = ropes(M), sail = new Sail(M, high); ship.add(hull(M), rig0.group, sail.group); for (const s of [1, -1]) ship.add(rudder(M, s));
  const deckJars = jars(JAR_AT.length, high), stow = jars(STOW.length, high); STOW.forEach((a, i) => setJar(stow, i, a[0], a[1])); ship.add(deckJars, stow); const bed = pile(M); bed.position.set(1.02, FLOOR, -3.6); ship.add(bed);
  let left = JAR_AT.length; const stock = (n: number) => { left = n; JAR_AT.forEach((a, i) => setJar(deckJars, i, i < n ? a[0] : null, a[1])); deckJars.instanceMatrix.needsUpdate = true; }; stock(left);
  const flying = Array.from({ length: 6 }, () => { const o = jars(1, high); setJar(o, 0, [0, -.36, 0], [0, 0, 0]); o.instanceMatrix.needsUpdate = true; o.visible = false; o.frustumCulled = false; ship.add(o); return { o, t: -1, from: new V(), v: new V(), spin: new V(), wet: false }; });
  const pans = brazier(M); ship.add(pans.group); pans.group.position.set(COALS[0], 0, COALS[1]); const ember = w.lights.add(new V(), 0xff7a36, 2.4, .10, 5); ember.set(0);
  const box = gods(M); root.add(box); const bowl = w.things?.prop('bowl') ?? new THREE.Group(); ship.add(bowl); bowl.position.set(0, .02, .22);
  const sticks = OARS.map(([x], i) => { const s = Math.sign(x), g = new THREE.Group(), whole = oar(M, 1.50, 3.5), half_ = oar(M, 1.50, .9, .02); g.add(whole, half_); half_.visible = false; ship.add(g); return { g, whole, broken: half_, s, i, pivot: new V(s * (half(OARS[i]![1] + .5) - .06), railY(OARS[i]![1] + .5) + .02, OARS[i]![1] + .5), grip: new V() }; });

  // How she lies, and how you and everyone lie with her -----------------------------------------------------------
  const tilt = new THREE.Matrix4(), O = new V(X, DECK + WL, Z), a = new V(), b = new V(), c = new V(), e0 = new THREE.Euler(), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), T = new THREE.Matrix4(), crowd = w.people.group, autoWas = crowd.matrixAutoUpdate; crowd.matrixAutoUpdate = false;
  const lie = () => { e0.set(sea.pitch, 0, -sea.roll, 'XYZ'); q0.setFromEuler(e0); tilt.makeRotationFromQuaternion(q0).setPosition(O).multiply(T.makeTranslation(-O.x, -O.y, -O.z)); board.matrix.copy(tilt); board.matrixWorldNeedsUpdate = true; crowd.matrix.copy(tilt); crowd.matrixWorldNeedsUpdate = true; };
  /** a point of the ship, where it is just now */ const on = (x: number, y: number, z: number, o = new V()) => o.set(X + x, DECK + y, Z + z).applyMatrix4(tilt), flat = (x: number, y: number, z: number) => new V(X + x, DECK + y, Z + z);

  // What you stand on, and what stops you ---------------------------------------------------------------------------
  const G = w.ground as Ground, tall = land.height; let port: '' | 'joppa' | 'tyre' = 'joppa', down = false, heaps: [number, number, number][] = [];
  const stair = (z: number) => lerp(-.02, FLOOR, clamp((HATCH.z1 - z) / 2.3, 0, 1)), way_ = (x: number, z: number) => Math.abs(x) < HATCH.x && z > HATCH.z0 && z < HATCH.z1;
  const level = (x: number, z: number, y: number) => x < QUAY.x1 + .35 ? (x > QUAY.x0 || port === 'tyre' ? QUAY.y : shore(x, z)) : way_(x, z) ? stair(z) : y < -.9 ? FLOOR : deckY(z);
  land.height = (x, z) => DECK + level(x - X, z - Z, 0);
  G.height = (x, z, feet) => DECK + level(x - X, z - Z, feet - DECK);
  G.solve = (p, y, R = .27) => {
    let x = p.x - X, z = p.z - Z; const f = y - DECK, out = (cx: number, cz: number, r: number) => { const dx = x - cx, dz = z - cz, d = Math.hypot(dx, dz), m = r + R; if (d < m && d > 1e-4) { x = cx + dx / d * m; z = cz + dz / d * m; } };
    if (x < QUAY.x1 + .3) { for (const s of heaps) out(...s); x = clamp(x, -30, QUAY.x1 - .15 - R); z = clamp(z, QUAY.z0 + .5, QUAY.z1 - .5); }
    else if (f < -.9 || way_(x, z) && (f < -.12 || down)) { if (f > -1.75) z = Math.max(z, HATCH.z1 - 2.3 * clamp((.42 - f) / -FLOOR, 0, 1)); if (z > 1.7) x = clamp(x, -HATCH.x + R, HATCH.x - R); else { const m = Math.max(.3, wide(z, FLOOR + .3) - .95 - R); x = clamp(x, -m, m); z = Math.max(z, -5.2); out(0, MAST, .15); const dx = (x - 1.02) / .80, dz = (z + 3.6) / 1.22, d = Math.hypot(dx, dz), k = 1 + R; if (d < k && d > 1e-4) { x = 1.02 + dx / d * k * .80; z = -3.6 + dz / d * k * 1.22; } } if (!down) z = Math.min(z, 3.2); }
    else { const load = left > 0 && z > .8 && z < 6 ? (x > 0 ? z > 3.8 : true) ? .62 : 0 : 0, m = Math.max(.3, half(z) - .34 - R - load); x = clamp(x, -m, m); z = clamp(z, -7.4, 7.6); out(0, MAST, .30); if (pans.group.visible) out(COALS[0], COALS[1], .22); for (const [bx, bz] of BENCH) if (!rowing) out(bx, bz, .28); if (Math.abs(x) < .92 + R && z > HATCH.z0 - .1 - R && z < HATCH.z1 + .06 + (down ? 0 : R) && !(down && Math.abs(x) < .56 && z > HATCH.z1 - .5)) { const e = [x + .92 + R, .92 + R - x, z - HATCH.z0 + .1 + R, HATCH.z1 + .06 + R - z], i = e.indexOf(Math.min(...e)); if (i === 0) x = -.92 - R; else if (i === 1) x = .92 + R; else if (i === 2) z = HATCH.z0 - .1 - R; else z = HATCH.z1 + .06 + R; } }
    p.x = X + x; p.z = Z + z;
  };
  G.blocked = (x, z, y, R = .3) => { const p = { x, z }; G.solve(p, y, R); return Math.hypot(p.x - x, p.z - z) > .02; };

  // Your own hands ----------------------------------------------------------------------------------------------------
  const held = new THREE.Group(); held.name = 'held'; w.held.add(arm.group, held); const line = rope(), tail = rope(), coins = silver(), white = pebble(false), others = ['captain', 'paser', 'mago', 'jonah'].map(id => ({ id, o: pebble(id === 'jonah') })), clay = saucer(), fire = flame(); clay.add(fire); fire.position.set(0, .030, -.056); held.add(line.mesh, tail.mesh, coins, white, clay); for (const o of others) root.add(o.o); held.traverse(o => { o.castShadow = false; o.frustumCulled = false; });
  const wick = w.lights.add(new V(), 0xffb070, 5, .12, 8); wick.set(0); const below = w.lights.add(new V(), 0x8fa6c4, 1.6, 0, 7); below.set(0);
  let job: Job = '', nextJob: Job = '', up = 0, tug = 0, prog = 0, wasP = 0, beam = 0, lampAt = new V(), curl = 1;
  const local = (p: THREE.Vector3, o: THREE.Vector3, far = .70) => { o.copy(p); w.camera.worldToLocal(o); const l = o.length(); if (l > far) o.multiplyScalar(far / l); return o; };
  const lay = (m: Own1, p: THREE.Vector3, r: number[], k: number, drop = 1 - soft(up)) => { m.set([p.x, p.y - drop * .42, p.z + drop * .10], r, k); };

  // Time ----------------------------------------------------------------------------------------------------------------
  let t = 0, live = false, cur = -1, shot = '', coming = 'quay', since = 9, rowing = false, phase = 0, due = 0, fall = -1, splash: (() => void) | null = null, lineK = 0, low = 0, lowAt = 0, folk: Record<string, string> = {}, arrived = false, hail = 0; const still = new Map<string, number>(), crew: { r: Rig; at: P2; way: string }[] = [], eye = new V(); let stopped = false, idle = 0;
  const rig = (id: string) => w.cast.get(id) as unknown as Rig | undefined, joint = (r: Rig, n: string) => { const m = (r.group.userData.joints ??= {}) as Record<string, THREE.Object3D>; return m[n] ??= r.group.getObjectByName(n)!; }, palm = (r: Rig, s: 'L' | 'R', o = new V()) => r.hands[s].getWorldPosition(o);
  const beatOf = (k: string) => { for (let i = Math.max(0, live ? cur : cur + 1); i < S.beats.length; i++) { const e = S.beats[i]!; if (e.to === k || live && (e.shot === k || e.options?.some(o => o.beats.some(x => x.shot === k)))) return i; } return cur; };
  const walk = (id: string, p: P2[], v = 1) => { const r = rig(id); return r ? r.walkTo(p.map(([x, z]) => [X + x, Z + z] as P2), v).catch(() => {}) : Promise.resolve(); };
  const put = (id: string, x: number, z: number, y: number, yaw: number) => rig(id)?.place([X + x, Z + z], yaw, DECK + y);
  const fence = (f: (x: number, z: number) => boolean) => w.fence((x, z) => f(x - X, z - Z));

  /** the weather, the rigging, what is on deck, and where you may go */
  function scene(k: string, cut: boolean) {
    const i = live ? cur : Math.max(cur, h.from), was = shot, fresh = cut || !live; if (WAY[k]) folk = WAY[k]!; shot = k; since = 0;
    own.see = k === 'fare' ? flat(-8.5, 1.25, 7.5) : i === 73 ? rig('jonah')?.group.position.clone().setY(DECK + 1.35) ?? null : null; port = i < 16 ? 'joppa' : i >= 108 && i < 126 ? 'tyre' : ''; shoreSide.visible = !!port; har.joppa.visible = port === 'joppa'; har.tyre.visible = port === 'tyre'; heaps = port === 'joppa' ? [[-6.6, 1.35, .42], [-7.2, -1.6, .8], [-11.8, 9.6, .8], [-6.2, 5.3, .5], [-11.7, 5.2, .6]] : [[STALL[0] + .3, STALL[1] - 1, .5], [STALL[0] + .3, STALL[1], .5], [STALL[0] + .3, STALL[1] + 1, .5]];
    const storm = i >= 30 && i < 93; sea.below = k === 'hold'; sea.storming = storm && !sea.below; sea.ride = port ? 0 : sea.below ? .55 : 1; sea.go = i >= 16 && i < 24 ? 3.4 : i < 30 && i >= 24 ? .8 : storm ? .6 : 0; sea.wake(i >= 16 && i < 24 ? .55 : 0);
    const look = port === 'tyre' ? 'tyre' : port ? 'harbour' : i < 24 ? 'open' : i < 30 ? 'before' : storm ? 'storm' : 'calm'; if (sea.now !== LOOKS[look]) { sea.set(look, fresh ? 0 : 8); if (look === 'before') { lineK = fresh ? 1 : 0; sea.line(lineK); } } stirred = 1;
    WET.uWet.value = storm ? 1 : i >= 93 && i < 108 ? .8 : 0; WET.uGust.value = storm ? 1 : look === 'open' ? .22 : .04; rig0.loose.visible = storm;
    har.coast.visible = i >= 77 && i < 86; rowing = k === 'rowing'; sticks.forEach(o => { o.g.visible = rowing && (o.i < 3 || high); o.whole.visible = true; o.broken.visible = false; });
    if (fresh || i >= 77) stock(i < 41 ? JAR_AT.length : 0); if (fresh || i < 16) { sail.torn = storm || i >= 93 && i < 108 ? 1 : 0; sail.up = i >= 36 && i < 108 || i < 16 ? 1 : 0; sail.yard = i >= 36 && i < 108 ? 5.6 : 8.35; beam = i > 18 ? 1 : 0; } if (i >= 126) { sail.torn = 0; sail.up = 0; }
    deckJars.visible = i < 42; stow.visible = high || i < 56;   // the hold cannot be seen into later on
    box.visible = i < 16; bowl.visible = /^lots|_lots$/.test(k); others.forEach(o => { o.o.visible = false; }); pans.group.visible = i >= 101 && i < 108; if (i < 101) pans.heat.value = 0;
    down = i >= 48 && i < 56; low = /^lots|_lots$/.test(k) ? .62 : rowing ? .52 : 0; if (fresh) lowAt = low;
    if (port === 'joppa') fence((x, z) => x > -13 && z > -3.4 && z < 11); else if (port === 'tyre') fence((x, z) => x > -10.4 && z < -5.2 && z > -12.4); else if (bowl.visible || rowing) { const f = w.feet.clone(); w.fence((x, z) => Math.hypot(x - f.x, z - f.z) < .3); } else if (sea.below || down) w.fence(null); else fence((x, z) => z > -5.6 && z < 6.4 && Math.abs(x) < 3);
    if (fresh && k === 'hold' && i > 49) { if (i >= 53) { const r = rig('jonah'); r?.place([X + .86, Z - 3.25], PI / 2, undefined); r?.pose('sit_ground', 0); } } if (fresh && k === 'calm' && i > 101) { folk = WAY.coals!; for (const id of ['captain', 'paser', 'mago']) { const q = KNEEL[id]!; put(id, q[0], q[1], deckY(q[1]), Math.atan2(q[0] - COALS[0], q[1] - COALS[1])); rig(id)?.pose('kneel', 0); } }
    nextJob = k === 'fare' && i < 15 ? '' : bowl.visible ? 'lot' : k === 'hold' || k === 'captain_lamp' ? 'lamp' : rowing ? 'row' : k === 'rail' ? 'cloak' : ''; if (fresh) { job = nextJob; up = job ? 1 : 0; } if (k === 'lots') curl = 1; else if (/lots_open|_lots$/.test(k)) curl = 0;
    if (k === 'hold') { below.pos.copy(flat(0, -.4, 2.6)); below.set(.7); } else below.set(0); if (k === 'quay' && !arrived && i < 8) { const r = rig('jonah'); if (r) r.place([X - 24, Z + 7.2], -PI / 2, undefined); }
    if (port === 'joppa' && i >= 8 && !arrived) { arrived = true; rig('jonah')?.place([X - 8.5, Z + 7.5], .2, undefined); } if (/^calm/.test(k)) { const r = rig('jonah'); if (r) r.place([X + 30, Z - 6], 0, DECK - 60); } if (was !== k) for (const r of w.cast.values()) still.delete((r as unknown as Rig).id); mates(i);
  }
  /** two more hands, where the picture can afford them */
  let mating = Promise.resolve();
  function mates(i: number) { if (!high) return; const phase_: [P2, number, string, string][] = i >= 30 && i < 49 || i >= 56 && i < 77 ? [[[-1.75, -3.5], -.5, 'stand', 'haul'], [[1.35, -5.4], .4, 'stand', 'cry']] : i >= 77 && i < 86 ? [[[-1.95, -2.75], PI, 'sit', 'row'], [[-.75, 3.0 + 3], 0, 'stand', 'helm']] : i >= 86 && i < 93 ? [[[-.7, -2.1], -1.2, 'stand', 'deck'], [[.45, -3.0], -1.0, 'stand', 'deck']] : i >= 93 && i < 108 ? [[[-1.3, -2.9], -1.35, 'stand', 'still'], [[.9, -4.2], -1.2, 'kneel', 'vow']] : i >= 108 && i < 126 ? [[[-13.6, -5.6], 2.2, 'stand', ''], [[-14.1, -6.5], -.7, 'stand', 'still']] : [];
    mating = mating.then(async () => { while (crew.length < 2 && phase_.length) { const n = crew.length, r = await w.people.add(['man_b_l', 'traveller_a_l'][n]!, [X, Z], 0, DECK - 40) as unknown as Rig; if (stopped) { w.people.remove(r as unknown as Person); return; } crew.push({ r, at: [0, 0], way: '' }); } crew.forEach((m, n) => { const p = phase_[n]; if (!p) { m.r.place([X, Z], 0, DECK - 60); return; } m.r.place([X + p[0][0], Z + p[0][1]], p[1], p[0][0] < -4 ? DECK + QUAY.y : DECK + deckY(p[0][1])); m.r.pose(p[2] as 'stand', 0); m.way = p[3]; does(m.r.d, p[3], true); }); }); }

  const own: Own = {
    which(k) { const i = beatOf(k); if (!live) cur = i; return coming = AGAIN[i] ?? k; },
    hint(k) { return k === 'row' ? ['Press E with each stroke', 'Tap with each stroke'] : undefined; },
    before(e) {
      const i = S.beats.indexOf(e); if (i < 0) return; const first = !live; cur = i; live = true; if (first && i > 49 && i < 56) { w.put(flat(0, FLOOR, 1.0), .1, -.06); const r = rig('captain'); if (r) { r.place([X - .55, Z - 1.6], PI, DECK + FLOOR); r.face(flat(1, 0, -3.6)); } }
      if (i === 2 || i === 4) comes(); if (i === 8) { comes(); const r = rig('jonah'); if (r) hail = 1; }
      if (i === 10) { const r = rig('jonah'); let n = 0; if (r) return h.until(dt => (n += dt) > 14 || Math.hypot(raw(r).x - X + 8.5, raw(r).z - Z - 7.5) < 1 ? true : undefined).then(() => {}); }   // nobody pays before he has come
      if (i === 14) { const r = rig('jonah'); r?.face(flat(-60, 1, 9)); r?.look(flat(-60, 1.6, 9)); }
      if (i === 24) { sea.set('before', 9); stirred = 1; sea.go = 1.2; sea.wake(.1); } if (i === 26) sea.go = .3; if (i === 29) sea.strike(.9, true);
      if (i === 36) folk = WAY.praying!; if (i === 41) nextJob = 'heave'; if (i === 43) nextJob = ''; if (i === 72) nextJob = 'mast'; if (i === 49) return descend(); if (i === 52) nextJob = 'shake'; if (i === 53) { nextJob = 'lamp'; wake(); }
      if (i === 71) breaker(); if (i === 73) nextJob = ''; if (i === 84) snap(); if (i === 91) { const r = rig('jonah'); r?.look(null); } if (i === 92 && live) return over(); if (i === 101) return gather(); if (i === 104) nextJob = 'vow'; if (i === 107) nextJob = ''; if (i >= 128) nextJob = 'rail';
    },
    stage(_how, cut) { scene(coming, cut || !live); for (const [id, p] of w.cast) { const r = p as unknown as Rig; if (r.d && (cut || !live)) { still.set(id, 1); does(r.d, folk[id] ?? '', true); } } if (cut || !live) { lie(); heavens(true); } },
    hands(k, p) { prog = p; if (p > wasP + .001 && (k === 'pull' || k === 'strike' || k === 'row')) { tug = 1; if (cur === 3) board_(Math.round(p * 5) - 1); if (cur === 41) heave(); if (k === 'row') due += PI * 2; if (cur === 52) { const r = rig('jonah'); r?.gesture('shake'); } } wasP = p >= 1 ? 0 : p; if (cur === 3 || cur === 18) nextJob = 'haul'; if (cur === 35) nextJob = 'furl'; if (cur === 11) nextJob = 'silver'; if (p >= 1 && /^(haul|furl|heave|mast)$/.test(nextJob)) nextJob = ''; },
    point(n) {
      const r = (id: string, s: 'L' | 'R') => { const q = rig(id); return q ? palm(q, s) : w.feet.clone(); };
      switch (n) {
        case 'jars': { const j = loads.findIndex(l => l.t < 0); return flat(...(SPARE[Math.max(0, j)] as P3)).add(new V(0, .5, 0)); } case 'silver': return rig('jonah') ? w.head.add(w.gaze.multiplyScalar(.6)).setY(w.feet.y + 1.42) : w.feet.clone(); case 'sail': return on(.5, 5.4, MAST - .9); case 'torn': return on(.4, lerp(4.4, 4.6, prog), MAST - .4); case 'cloud': return flat(700, 36, -160); case 'jar': return on(2.62, 1.12, 1.5); case 'flame': return fire.getWorldPosition(new V()).add(b.set(0, .02, 0)); case 'sleeper': { const q = rig('jonah'); return q ? joint(q, 'chest').getWorldPosition(new V()) : on(.8, FLOOR + .5, -3.5); } case 'ribs': return on(-1.95, FLOOR + 1.0, -3.2); case 'shoulder': { const q = rig('jonah'); return q ? joint(q, 'armL').getWorldPosition(new V()) : on(.8, FLOOR + .5, -3.5); }
        case 'row': return on(1.55, 1.32, 5.5); case 'fist': case 'mine': return on(...MINE); case 'black': return r('jonah', 'R'); case 'mast': return on(.0, 1.30, MAST); case 'cloak': return cloakAt.lengthSq() ? cloakAt.clone() : on(2.05, 1.25, .35); case 'water': return on(9, WL, -1.5); case 'horizon': return flat(900, 6, -330); case 'coals': return on(COALS[0], .24, COALS[1]); case 'steps': return on(0, .1, 4.5);
      } return w.feet.clone();
    },
    face(who) { const r = who as unknown as Rig; if (cur >= 126 && who === w.cast.get('jonah')) return flat(12, WL, -2); if (!r.group.getObjectByName) return null; const o = joint(r, 'head'); return o ? o.getWorldPosition(new V()).add(new V(0, w.camera.aspect < .8 ? -.34 : .07, 0)) : null; },  // on an upright phone the words stand high, and the face above them
    update(dt) {
      t += dt; since += dt; dt = Math.min(dt, .1); sea.update(dt, w.motion, w.r.domElement.height * .85); lie(); heavens(); w.scene.environmentIntensity = (sky.now.env as number) * (1 + sea.flash * (sea.below ? .5 : 1.7)); if (sea.hit > .9 && sea.storming) w.jolt(.35);
      a.copy(w.feet).applyMatrix4(tilt); w.rig.position.x = a.x; const dy = a.y - w.feet.y, knees = rowing ? .03 : .15; w.rig.position.y += dy - clamp(dy * .4, -knees, knees); w.rig.position.z = a.z; w.rig.updateMatrixWorld(); w.camera.getWorldPosition(eye); lowAt += (low - lowAt) * Math.min(1, dt * 2.4); if (cur === 104) low = .62 * soft(prog * 1.6); w.crouch(lowAt);
      // he looks up at you both, and your eyes go to him unless you look elsewhere
      if (w.ctl.yaw || w.ctl.pitch || w.ctl.x || w.ctl.z) idle = 0; else idle += dt; if ((cur === 54 || cur === 55) && shot === 'hold' && idle > .5 && w.motion >= .5 && !w.r.xr.isPresenting) { const j = rig('jonah'); if (j) { joint(j, 'head').getWorldPosition(a); a.y -= w.camera.aspect < .8 ? .25 : 0; const k = Math.min(1, dt * 1.5), d = Math.atan2(eye.x - a.x, eye.z - a.z) - w.yaw; w.yaw += Math.atan2(Math.sin(d), Math.cos(d)) * k; w.pitch += (Math.atan2(a.y - eye.y, Math.hypot(a.x - eye.x, a.z - eye.z)) - w.pitch) * k; } }
      people(dt); rigging(dt); moving(dt); mine(dt);
    },
    ...{ dbg: () => ({ shot, cur, pitch: sea.pitch, roll: sea.roll, left, job, jonah: rig('jonah')?.group.position.toArray(), feet: [w.feet.x - X, w.feet.y - DECK, w.feet.z - Z] }) },
    stop() {
      stopped = true; for (const m of crew) w.people.remove(m.r as unknown as Person); for (const [p, o] of away) p.add(o); town.visible = seen[0]!; if (things) things.visible = seen[1]!; if (lamp0) lamp0.castShadow = lampWas; sky.setTime = clock; delete (sky as Partial<Skies>).setTime; sky.setTime(w.time, 0); land.height = tall; for (const k of ['height', 'solve', 'blocked'] as const) delete (G as Partial<Ground>)[k];
      crowd.matrixAutoUpdate = autoWas; crowd.matrix.identity(); crowd.matrixWorldNeedsUpdate = true; [wick, below, ember].forEach(l => l.remove()); arm.group.removeFromParent(); held.removeFromParent(); root.removeFromParent(); sea.dispose(); sail.dispose(); har.dispose(); root.traverse(o => { const m = o as THREE.InstancedMesh; m.geometry?.dispose(); if (m.isInstancedMesh) m.dispose(); }); M.dispose?.(); w.crouch(0);
    },
  };

  // People ---------------------------------------------------------------------------------------------------------------
  function people(dt: number) {
    const all = [...w.cast].map(([id, p]) => [id, p as unknown as Rig] as const).filter(([, r]) => r.d);
    for (const [id, r] of all) { const go = raw(r).speed > .1; still.set(id, go ? 0 : (still.get(id) ?? .2) + dt); let way = go || still.get(id)! < .35 ? '' : folk[id] ?? ''; if (shot === 'hold' && id === 'jonah' && cur >= 53) way = ''; if (r.posing === 'kneel' && cur > 57 && cur < 70) way = curl > .5 ? 'fist' : 'palm'; if (way && !WAYS[way]) way = ''; if (doing(r.d) !== way) does(r.d, way); if (way && way !== 'still') { const g = r as unknown as { g: { name: string }[] }; if (g.g.length) g.g = g.g.filter(x => x.name === 'nod' || x.name === 'shake'); } upright(r); }
    for (const m of crew) upright(m.r); tick([...all.map(([, r]) => r.d), ...crew.map(m => m.r.d)], dt);
    const j = rig('jonah'); if (j && cur < 8 && hail === 0 && arrived && since > 3) { j.face(null); }
    if (j && (shot === 'fare' || cur >= 8 && cur < 14) && raw(j).speed < .05) { j.face(w.feet); j.look(w.head); }
    if (j && rise >= 0 && rise < 1) { rise = Math.min(1, rise + dt / 1.7); raw(j).z = Z + lerp(-2.0, -3.25, soft(rise)); raw(j).x = X + lerp(1.02, .86, soft(rise)); }
    if (box.visible) { const m = rig('mago'); if (m) { palm(m, 'L', a); palm(m, 'R', b); box.position.addVectors(a, b).multiplyScalar(.5); box.position.y -= .045; box.rotation.y = raw(m).yaw + PI; } }
    if (bowl.visible) for (const o of others) { const r = rig(o.id); o.o.visible = !!r && curl < .5; if (o.o.visible) { palm(r!, 'R', o.o.position); a.set(-Math.sin(raw(r!).yaw), 0, -Math.cos(raw(r!).yaw)); o.o.position.addScaledVector(a, .012); o.o.position.y += .022; } }
    // held over the rail, and let go
    if (j && shot === 'rail') { const k = fall >= 0 ? 1 : cur === 90 ? soft(prog) : cur > 90 ? 1 : 0; if (k > 0) { const f = fall >= 0 ? fall : 0; a.set(lerp(2.05, 3.05, k) + f * 1.15, deckY(.35) + .62 * k + f * .35 - 4.9 * f * f, .35); b.copy(a); j.group.position.copy(flat(b.x, b.y, b.z)); j.group.quaternion.setFromEuler(e0.set(.5 * k + f * .9, raw(j).yaw, 0, 'YXZ')); if (fall >= 0) { fall += dt; if (b.y < WL - .9) { j.group.visible = false; if (splash) { const s = splash; splash = null; sea.burst(b.x, WL + .1, b.z, .6, 7.2, 0, high ? 130 : 60, 1.1, 1.0); s(); } } } } }
  }
  /** On a leaning deck people do not lean as far as she does. */
  function upright(r: Rig) { const p = r.posing as string; const y = raw(r).yaw; if (p === 'sit' || p === 'lie') { r.group.rotation.set(0, y, 0, 'YXZ'); return; } if (Math.abs(sea.pitch) + Math.abs(sea.roll) < 1e-4) { r.group.rotation.set(0, y, 0); return; } q0.setFromRotationMatrix(tilt).invert(); q1.identity().slerp(q0, p === 'stand' ? .7 : .25); r.group.quaternion.setFromAxisAngle(c.set(0, 1, 0), y).premultiply(q1); }
  /** He comes down the road and along the landing by himself. */
  function comes() { if (arrived) return; arrived = true; void walk('jonah', [[-14, 8.4], [-8.5, 7.5]], 1.3).then(() => { const r = rig('jonah'); if (r && cur < 9) r.face(w.feet); }); }
  let rise = -1;
  function wake() { const r = rig('jonah'); if (!r || r.posing !== 'lie') return; r.pose('sit_ground', 1.6); rise = 0; setTimeout(() => { if (!stopped) { r.look(w.head); } }, 900); }
  /** Down the steps, with a lamp. The captain comes after you. */
  function descend(): Promise<void> {
    down = true; w.fence(null); const m = h.marker; m.kind = 'go'; m.on = true; h.hud.say('Down into the hold', w.ctl.touch ? 'Left thumb walks, right thumb looks' : 'W A S D to walk, mouse to look'); let n = 0, leg = 0; const goal: P3[] = [[0, .1, 4.62], [0, FLOOR, 1.0]]; if (rig('captain')) void walk('captain', [[-1.45, 3.4], [-1.5, 5.6]], 1.2);
    return h.until(dt => { n += dt; if (n > 8) h.hud.say(); const fx = w.feet.x - X, fz = w.feet.z - Z; leg = way_(fx, fz) || w.feet.y < DECK - 1 || fz > 4.2 && Math.abs(fx) < .5 ? 1 : 0; const g = goal[leg]!; on(g[0], g[1] + (leg ? .9 : 1.7), g[2], m.pos); const near = Math.hypot(fx - g[0], fz - g[2]); return leg === 1 && near < .7 && w.feet.y < DECK - 1.6 ? true : undefined; }).then(() => { const r = rig('captain'); if (r) { r.place([X, Z + 4.6], 0, undefined); setTimeout(() => { if (!stopped && shot === 'hold') void walk('captain', [[0, 1.5], [-.62, -1.0], [-.55, -2.1]], 1.0).then(() => { const q = rig('jonah'); if (q) r.face(q.group.position); }); }, 2600); } }).finally(() => { m.on = false; h.hud.say(); });
  }
  /** A great wave over the side. */
  function breaker() { for (let i = 0; i < 3; i++) setTimeout(() => { if (stopped) return; sea.burst(3.0, .5, -4.6 + i * 1.3, -3.6, 5.6, 1.2, high ? 240 : 90, 1.9, 1.4); w.jolt(.5); }, 150 + i * 160); }
  function over(): Promise<void> { if (fall >= 0) return Promise.resolve(); fall = 0; nextJob = ''; return Promise.race([new Promise<void>(ok => { splash = ok; }), h.until(dt => (since += 0, (hail -= dt) < -3 ? true : undefined)).then(() => {})]); }
  /** They kneel by the coals, one after another. */
  function gather(): void { folk = WAY.coals!; pans.group.visible = true; for (const [i, id] of ['captain', 'paser', 'mago'].entries()) { const r = rig(id), k = KNEEL[id]!; if (!r) continue; setTimeout(() => { if (stopped) return; void walk(id, id === 'mago' ? [[1.35, .9], k] : [k], .8).then(() => { if (stopped || cur >= 108) return; r.pose('kneel', 1.6); r.face(flat(COALS[0], 0, COALS[1])); }); }, i * 700); } }
  function snap() { const o = sticks[2]!; o.whole.visible = false; o.broken.visible = true; sea.burst(o.pivot.x + 1, .1, o.pivot.z, 1, 4, 0, 40, .6, .6); w.jolt(.5); }

  // Loads --------------------------------------------------------------------------------------------------------------------
  const SPARE: P3[] = [[-5.9, QUAY.y - .04, 4.9], [-6.3, QUAY.y - .04, 5.15], [-5.75, QUAY.y - .04, 5.35], [-6.2, QUAY.y - .04, 5.6], [-6.65, QUAY.y - .04, 5.45]], loads = SPARE.map((p, i) => ({ i, p, t: -1 })); let pulled = 0;
  function board_(i: number) { const l = loads[clamp(i, 0, 4)]!; if (l.t < 0) { l.t = 0; pulled = l.i; } }
  function heave() { const n = Math.max(0, left - 3), f = flying.find(q => q.t < 0) ?? flying[0]!; f.t = 0; f.wet = false; f.from.set(2.62, 1.12, 1.5); f.v.set(2.6, 1.5, .2); f.spin.set(.6, .4, -3.4); const g = flying.find(q => q.t < 0); if (g) { g.t = -.0; g.wet = false; g.from.set(-half(-.6) + .1, 1.2, -.6); g.v.set(-2.4, 1.9, -.3); g.spin.set(.5, .2, 3.1); g.t = 0; } stock(n); w.jolt(.3); }
  function moving(dt: number) {
    if (port === 'joppa') { let any = false; for (const l of loads) { if (l.t < 0 || l.t > 1.2) { if (l.t > 1.2) setJar(har.spare, l.i, null); continue; } any = true; l.t += dt / 2.1; const A = har.PLANK.a, B = har.PLANK.b, k = l.t, u = soft(k / .35), v = clamp((k - .32) / .75, 0, 1), over_ = new V(A[0] - .30, A[1] + .10, A[2]), top = new V(B[0] + .5, B[1] + .16, B[2]); a.set(...l.p).lerp(over_, u).lerp(top, soft(v)); a.y += .08 * Math.sin(k * 22) * (k < 1 ? .4 : 0); setJar(har.spare, l.i, k > 1.1 ? null : [a.x, a.y, a.z], [0, 0, -1.25 * u + .0]); } if (any || loads[pulled]!.t > 1.1) har.spare.instanceMatrix.needsUpdate = true; }
    for (const f of flying) { if (f.t < 0) { f.o.visible = false; continue; } f.t += dt; f.o.visible = true; f.o.position.copy(f.from).addScaledVector(f.v, f.t); f.o.position.y -= 4.9 * f.t * f.t; f.o.rotation.set(f.spin.x * f.t, f.spin.y * f.t, f.spin.z * f.t); if (!f.wet && f.o.position.y < WL) { f.wet = true; sea.burst(f.o.position.x, WL, f.o.position.z, 0, 5.4, 0, high ? 54 : 26, .7, .8); } if (f.o.position.y < WL - 2) f.t = -1; }
    if (shot === 'cargo' && cur === 41 && prog < 1) { const f = flying.find(q => q.t < 0); if (f && since > .3) { f.o.visible = true; const s = soft(clamp((t - lastHeave) / .7, 0, 1)); f.o.position.set(2.62 - .5 * (1 - s), lerp(.5, 1.12, s), 1.5); f.o.rotation.set(0, .4, .10 * Math.sin(t * 2.1) - tug * .2); } if (tug > .98) lastHeave = t; }
    if (pans.group.visible) { pans.heat.value = Math.min(1, pans.heat.value + dt * .5); ember.set(pans.heat.value); on(COALS[0], .55, COALS[1], ember.pos); } else ember.set(0);
  }
  let lastHeave = -9;

  // Sail, oars -----------------------------------------------------------------------------------------------------------------
  function rigging(dt: number) {
    const s = sea.now, near = (v: number, to: number, r: number) => v + (to - v) * Math.min(1, dt * r), i = cur; tug = Math.max(0, tug - dt * 2.6);
    let belly = .10, flap = .05, up_ = sail.up, yard = sail.yard; if (port) { belly = .10; flap = .04; } else if (i < 18) { belly = .35; flap = .62; } else if (i === 18) { beam = Math.max(beam, prog); belly = lerp(.35, 1.05, beam); flap = lerp(.62, .07, beam); } else if (i < 24) { belly = 1.05 + .06 * Math.sin(t * .8); flap = .07; } else if (i < 30) { belly = .06; flap = .05; } else if (i < 35) { belly = .9; flap = 1; } else if (i === 35) { belly = .7 * (1 - prog); flap = 1 - .5 * prog; up_ = prog; yard = lerp(8.35, 5.6, prog); } else if (i < 93) { belly = .1; flap = .45; up_ = 1; yard = 5.6; } else if (i < 108) { belly = 0; flap = .02; up_ = 1; yard = 5.6; } else { belly = .35; flap = .05; up_ = 0; yard = 8.35; }
    sail.belly = near(sail.belly, belly, 1.6); sail.flap = near(sail.flap, flap, 1.8); sail.up = near(sail.up, up_, 2.5); sail.yard = near(sail.yard, yard, 2.5); sail.update(dt, back.setRGB(s.sun[0]!, s.sun[1]!, s.sun[2]!).multiplyScalar(s.k * .045));
    if (i === 27 || i === 28 || i === 29 || i > 24 && i < 27) { lineK = Math.min(1.25, lineK + dt * (i > 26 ? .09 : .13)); if (sea.now.line !== lineK) sea.line(lineK); }
    if (rowing) { const talk = i >= 80 && i <= 82; if (talk && phase >= due - .05) due += PI * 2; if (phase < due) phase = Math.min(due, phase + dt * (talk ? 2.6 : 5.0)); const c_ = Math.cos(phase), v = Math.sin(phase); STROKE.reach = c_; const wasIn = dip; dip = v > .1 ? 1 : 0;
      for (const o of sticks) { if (!o.g.visible) continue; const lag = o.i * .05, r = Math.cos(phase - lag), y = Math.sin(phase - lag), gx = o.pivot.x - o.s * 1.44, g = o.grip.set(gx, o.pivot.y - .16 + (y > 0 ? .10 * y : .13 * y), o.pivot.z + .06 + .40 * r); o.g.position.copy(o.pivot); a.copy(o.pivot).sub(g).normalize(); o.g.quaternion.setFromUnitVectors(c.set(0, 0, 1), a); if (dip && !wasIn && !(o.i === 2 && o.broken.visible)) sea.burst(o.pivot.x + o.s * 2.7, WL + .1, o.pivot.z - .7, o.s * .6, 2.0, 1.4, high ? 14 : 6, .5, .5); } }
  }
  const back = new THREE.Color(); let dip = 0;

  // What you hold, and how ------------------------------------------------------------------------------------------------------
  /** where your own fist is held out, over the lots */
  const MINE: P3 = [.10, .60, .70];
  function mine(dt: number) {
    if (job !== nextJob) { up = Math.max(0, up - dt * 3.4); if (up <= 0) { job = nextJob; } } else up = Math.min(1, up + dt * 2.2); const L = arm.L, R = arm.R, on_ = job !== '' && up > .01, tall_ = w.camera.aspect < .8, sway = Math.sin(t * .9) * .004; L.group.visible = R.group.visible = false; line.mesh.visible = tail.mesh.visible = coins.visible = white.visible = false; clay.visible = job === 'lamp' || job === 'shake'; arm.shade(clay.visible ? .42 : 1); wick.set(0); if (job === 'lot') { const to = shot === 'lots' ? cur === 61 ? 1 - prog : 1 : 0; curl += (to - curl) * Math.min(1, dt * 5); } if (!on_) { clay.visible = false; return; }
    const both = (y: number) => { L.group.visible = R.group.visible = y > 0; };
    switch (job) {
      case 'haul': case 'furl': {
        if (job === 'furl') on(.55, sail.yard - .3, MAST - .3, a); else if (cur === 3) { a.copy(flat(-3.2, 1.3, .75)); } else on(3.6, 5.6, MAST + 1.2, a); w.camera.worldToLocal(a); const d = c.copy(a).sub(b.set(.07, -.26, -.50)).normalize(), slide = soft(tug) * .16; if (d.z > -.15) d.set(d.x, Math.max(.3, d.y), -.35).normalize();
        a.set(.07, -.27, -.50).addScaledVector(d, .06 - slide); lay(R, a, GRIP_R, 1); const top = a.clone(); b.copy(a).addScaledVector(d, -.19); b.x -= .035; lay(L, b, GRIP_L, 1); const bottom = b.clone(); both(1); line.mesh.visible = tail.mesh.visible = true; const drop = (1 - soft(up)) * .42; top.y -= drop; bottom.y -= drop; line.set(bottom, top.clone().addScaledVector(d, 7)); tail.set(bottom, bottom.clone().add(c.set(-.06, -.7, .10))); break; }
      case 'silver': { const y = -.185 + .010 * Math.sin(t * 2.2) - .012 * soft(prog); a.set(tall_ ? .02 : .045, y, -.46); lay(R, a, [.28, .18, .10], .22); lay(L, b.set(tall_ ? -.07 : -.055, y - .03, -.43), [.25, -.35, -.10], .30); both(1); coins.visible = true; coins.position.copy(R.group.position); coins.position.y += .014; coins.rotation.set(.28, .2, .05); break; }
      case 'heave': { const f = flying.find(q => q.t < 0)?.o; if (!f) break; f.getWorldPosition(c); const push = soft(tug) * .14; local(a.copy(c).add(b.set(0, .02, 0)), a, .62); lay(R, b.set(a.x + .13, a.y - .03, a.z - push), [.95, .15, 1.25], .30); lay(L, c.set(a.x - .13, a.y - .03, a.z - push), [.95, -.15, -1.25], .30); both(1); break; }
      case 'lamp': case 'shake': {
        // it hangs in the air before you and does not quite follow your eyes, so there is something to watch
        const steady = cur === 50; if (steady && !hold0) { hold0 = true; yaw0 = w.yaw; } if (!steady) hold0 = false; const y = steady ? yaw0 + .16 * Math.sin(t * .62) + .07 * Math.sin(t * 1.31) : w.yaw - (tall_ ? .20 : .42), up1 = steady ? -.14 : -.27; c.set(-Math.sin(y), 0, -Math.cos(y)).multiplyScalar(.56).add(eye); c.y += up1 + .012 * Math.sin(t * 1.7); if (!steady) { a.set(tall_ ? .12 : .20, -.24, -.52); w.camera.localToWorld(a); c.copy(a); } lampAt.lerp(c, live ? Math.min(1, dt * (steady ? 5 : 14)) : 1); if (lampAt.distanceTo(eye) > 1.2) lampAt.copy(c); local(lampAt, a, 2); lay(R, a, [-.06, .25, .05], .24); R.group.visible = true; clay.position.copy(R.group.position); clay.position.y += .013; clay.position.z -= .022; clay.rotation.set(0, .35, 0); const f = steady ? .45 + .55 * prog : 1, gust = 1 + .18 * Math.sin(t * 17) + .12 * Math.sin(t * 29); fire.scale.set(1, f * gust, 1); fire.rotation.z = steady ? (1 - prog) * .5 * Math.sin(t * 5.3) : .06 * Math.sin(t * 7); wick.set(.55 + .45 * f); fire.getWorldPosition(wick.pos); c.subVectors(wick.pos, eye).setY(0).normalize(); wick.pos.addScaledVector(c, .12).y += .22;
        if (job === 'shake') { const q = rig('jonah'); if (q) { joint(q, 'armL').getWorldPosition(c); c.y += .06; if (c.distanceTo(eye) > 1.5) break; local(c, b, .74); b.z -= .05 * Math.sin(tug * PI * 3) * tug; lay(L, b, [-.45, -.25, PI], .35); L.group.visible = true; } } break; }
      case 'lot': { on(...MINE, a); a.x += sway; w.camera.worldToLocal(a); lay(R, a, [-w.pitch * .75 + .15, .22, .05], .12 + .88 * soft(curl)); R.group.visible = true; white.visible = curl < .75; white.position.copy(R.group.position); white.position.y += .014; break; }
      case 'mast': { for (const [m, s] of [[R, 1], [L, -1]] as const) { on(s * .17, 1.24 + (s > 0 ? .12 : -.08), MAST - .02, a); local(a, b, .60); lay(m, b, s > 0 ? [.15, .5, 1.45] : [.15, -.5, -1.45], .45 + .15 * prog); } both(1); break; }
      case 'row': { const o = sticks[0]!; for (const [m, d] of [[R, -.13], [L, .13]] as const) { a.copy(o.pivot).sub(o.grip).normalize(); b.copy(o.grip).addScaledVector(a, .22 + d * (OARS[0]![0] > 0 ? 1 : -1)); on(b.x, b.y, b.z, c); local(c, a, .82); a.y -= .012; lay(m, a, [.10, m === R ? .1 : -.1, PI], .72); } both(1); break; }
      case 'cloak': { const q = rig('jonah'); if (!q || fall >= 0) break; q.group.updateWorldMatrix(true, false); joint(q, 'chest').updateWorldMatrix(true, false); joint(q, 'chest').getWorldPosition(c); cloakAt.copy(c); a.subVectors(eye, c).setY(0).normalize(); c.addScaledVector(a, .17); b.set(-a.z, 0, a.x); for (const [m, s] of [[R, 1], [L, -1]] as const) { a.copy(c).addScaledVector(b, -s * .13); a.y -= s > 0 ? .10 : .02; local(a, a, .72); lay(m, a, s > 0 ? [.25, .25, 1.0] : [.25, -.25, -1.0], .80); } both(1); break; }
      case 'vow': { lay(R, a.set(tall_ ? .07 : .10, -.25 + sway, -.45), [.35, .22, .22], .22); lay(L, b.set(tall_ ? -.07 : -.10, -.25 - sway, -.45), [.35, -.22, -.22], .22); both(soft(prog * 2 + (cur > 104 ? 1 : 0)) > .3 ? 1 : 0); break; }
      case 'rail': { const z = clamp(w.feet.z - Z, -4, 5); for (const [m, s] of [[R, 1], [L, -1]] as const) { on(half(z + s * .2) - .03, railY(z) + .035, z + s * .24, a); w.camera.worldToLocal(a); if (a.z > -.15 || a.length() > 1.0) continue; lay(m, a, [-w.pitch * .5, s * .1, PI], .30); m.group.visible = true; } break; }
    }
  }
  const GRIP_R = [.55, .25, 1.35], GRIP_L = [.55, -.25, -1.35]; const cloakAt = new V(); let hold0 = false, yaw0 = 0;
  heavens(true); lie();
  return own;
}
export type { Beat };
