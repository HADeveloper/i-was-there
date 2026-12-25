import * as THREE from 'three';
import type { Beat } from '../../story/types';
import type { Field } from '../land/ground';
import type { Hand, Own } from '../own';
import { childArms } from '../people/arms';
import type { Rig } from '../people/rig';
import { does, doing, tick } from './poses';
import { flowers, green, offPath, pathAt, ROCK } from './slope';
import { boat, Cloth, cloak, fish, Heap, piece, plainBasket, rng, seat, slab } from './things';
import { loadThrong, Throng } from './throng';

// "Five Loaves" (John 6). This file keeps the green slope, the five thousand on it, the bread, and your own two hands; who stands where is in content/world/loaves.json.
const V = THREE.Vector3, PI = Math.PI, clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp, soft = (t: number) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
type P2 = [number, number];
type Raw = { x: number; z: number; y: number; yaw: number; speed: number };
const raw = (r: Rig) => r as unknown as Raw;
/** which way he looks as he sits: down the slope and a little south, so the low sun is on his face */
const F = new V(-.45, 0, .89).normalize(), SIDE = new V(-F.z, 0, F.x), on = (f: number, s = 0): P2 => [ROCK[0] + F.x * f + SIDE.x * s, ROCK[1] + F.z * f + SIDE.z * s];
/** eight people near at once are more than a phone's graphics memory holds: there, these wear their pictures at half size */
const MEAL = new Set(['baruch', 'woman_b', 'man_b', 'lad', 'traveller_b', 'philip', 'andrew']), halved = new WeakMap<THREE.Texture, Promise<void>>();
async function halve(o: THREE.Object3D) {
  if (o.userData.halved) return; o.userData.halved = true; const all: Promise<void>[] = [];
  o.traverse(n => { const m = n as THREE.Mesh; if (!m.isMesh || o.name === 'andrew' && m.name === 'face') return; for (const k of [m.material].flat()) for (const v of Object.values(k)) { const t = v as THREE.Texture, i = t?.isTexture ? t.image as ImageBitmap : null; if (!i) continue;
    if (!halved.has(t) && i.width > 600) halved.set(t, createImageBitmap(i, { resizeWidth: i.width >> 1, resizeHeight: i.height >> 1, resizeQuality: 'high', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }).then(b => { t.dispose(); t.image = b; t.needsUpdate = true; }).catch(() => {})); if (halved.has(t)) all.push(halved.get(t)!); } });
  await Promise.all(all);
}

/** where old Baruch sits, and you beside him */
export const OLD = on(8.4, 0);
/** the same shot, staged differently the second time round: by the number of the beat that asks for it */
const AGAIN: Record<number, string> = { 26: 'hill_late', 34: 'council_cut', 39: 'council_lad', 55: 'offer_kneel', 67: 'andrew_basket', 75: 'baruch_after', 81: 'groups_eat', 85: 'jesus_end', 91: 'andrew_dusk', 92: 'twelve_after' };
/** what hands do, shot by shot */
const WAY: Record<string, Record<string, string>> = {
  packing: { mother: 'serve' }, hill: { jesus: 'teach', baruch: 'hungry' }, hill_late: { jesus: 'teach', baruch: 'hungry', philip: 'there' }, council: { philip: 'count' }, council_cut: { philip: 'count' }, andrew_close: { andrew: 'stoop' }, council_lad: { philip: 'count' }, offer: { jesus: 'take' }, offer_kneel: { jesus: 'take' }, blessed: { jesus: 'bless' },
  andrew_basket: { andrew: 'basket', jesus: 'break' }, basket: { baruch: 'reach', woman: 'reach', man: 'reach', lad: 'reach', trav: 'reach', jesus: 'break' }, basket_after: { baruch: 'eat', woman: 'eat', man: 'eat', lad: 'eat', trav: 'eat', jesus: 'break' }, jesus_end: { jesus: 'teach' }, andrew_dusk: { andrew: 'stoop' }, home: { mother: 'lamp' },
};
const TAKERS = ['baruch', 'woman', 'lad', 'man', 'trav'];
type Held = 'none' | 'bundle' | 'open' | 'empty' | 'basket' | 'home';

export async function loaves(h: Hand): Promise<Own> {
  const w = h.w, S = h.S, high = w.quality !== 'low', field = (w.land as unknown as { field: Field }).field, H = (x: number, z: number) => w.land.height(x, z), base = './';
  const [file, arms] = await Promise.all([loadThrong(base), childArms(base), w.things?.need?.(['prop:loaf', 'prop:basket', 'prop:table', 'prop:lamp', 'prop:jar', 'prop:bowl'])]);
  const root = new THREE.Group(), hill = new THREE.Group(), house = new THREE.Group(), R = rng(11); root.name = 'loaves'; root.add(hill, house); w.scene.add(root);
  const at = (x: number, z: number, y = 0) => new V(x, H(x, z) + y, z), prop = (n: string) => w.things?.prop(n) ?? new THREE.Group(), lay = (o: THREE.Object3D, x: number, z: number, yaw = 0, y = 0, to = hill) => { o.position.copy(at(x, z, y)); o.rotation.y = yaw; to.add(o); return o; };
  // by day no lamp throws a shadow: one that did would draw everybody six times over
  const lamp = (w.lights as unknown as { lamps: { l: THREE.PointLight }[] }).lamps[0]?.l, lampWas = !!lamp?.castShadow; if (lamp) lamp.castShadow = false;

  // The slope -------------------------------------------------------------------------------------------------
  const brown = green(), near = w.land.solids.filter(s => s.x > -480 && s.x < -290 && s.z > -290 && s.z < -60);
  const reserved: [number, number, number][] = [[...ROCK, 5.6], [...on(4), 5.4], [...on(6), 5.4], [...OLD, 5.6]];
  /** how much room there is round a point for people to sit in */
  const free = (x: number, z: number) => { let d = Math.min(offPath(x, z) - .9, (H(x, z) - 39.3) * 3, x + 464, -262 - z > 0 ? 0 : 99); for (const [a, b, r] of reserved) d = Math.min(d, Math.hypot(a - x, b - z) - r); for (const s of near) d = Math.min(d, Math.hypot(s.x - x, s.z - z) - (s.r ?? Math.max(s.w ?? 1, s.d ?? 1) / 2)); return d; };
  const throng = new Throng(w.r, file, field, high); throng.plan(5400, [-462, -318, -256, -78], free, ROCK, rng(77)); root.add(throng.group);
  const bloom = flowers(H, high ? 5200 : 900, rng(5), (x, z) => near.every(s => Math.hypot(s.x - x, s.z - z) > (s.r ?? 1) + .1)); hill.add(bloom.group);
  const rock = seat(); { const q = on(-.10); lay(rock, q[0], q[1], Math.atan2(-F.x, -F.z), .06); rock.castShadow = high; }
  const sail = boat(), lake = 38; sail.position.set(-545, lake + .1, -205); root.add(sail);

  // Bread -----------------------------------------------------------------------------------------------------
  // before anyone is first drawn, so the full pictures never reach the graphics chip
  const cook = w.people.cook; if (!high) { void halve(prop('loaf')); w.people.cook = async o => { if (MEAL.has(o.name)) await halve(o); await cook?.(o); }; }
  const loaf = (i = 0) => { const o = prop('loaf'); o.rotation.y = i * 1.7; return o; };
  /** what lies on a cloth: five loaves and two fish, each with a place when it is open and one when it is tied */
  const meal = () => { const g = new THREE.Group(), cloth = new Cloth(), bread = Array.from({ length: 5 }, (_, i) => loaf(i)), fishes = [fish(), fish()], open: number[][] = [[-.115, .006, -.095, .02], [.095, .006, -.105, 0], [-.012, .028, -.035, .12], [-.120, .012, .085, 0], [.075, .010, .078, .05], [.045, .006, .205, 0], [-.055, .006, .192, 0]]; g.add(cloth.mesh, ...bread, ...fishes);
    return { g, cloth, bread, fishes, set(tie: number, cup = 0) { cloth.set(tie, cup); const k = soft(tie * 1.6); [...bread, ...fishes].forEach((o, i) => { const p = open[i]!, f = i > 4; o.position.set(lerp(p[0]!, f ? (i - 5.5) * .05 : .006 * Math.sin(i * 3), k), lerp(p[1]!, .008 + (f ? .118 : i * .024), k), lerp(p[2]!, 0, k)); o.rotation.set(0, f ? lerp(i === 5 ? 1.35 : 1.75, .2, k) : i * 1.7, f ? 0 : lerp(p[3]!, 0, k)); o.scale.setScalar(lerp(1, f ? .9 : .92, k)); if (tie > .8) o.visible = false; else if (tie > 0) o.visible = true; }); } }; };
  const wide = (heap?: Heap, off = false) => { const g = new THREE.Group(), b = off && !high ? plainBasket() : prop('basket'); if (!(off && !high)) b.scale.set(1.24, 1.05, 1.24); g.add(b); if (heap) g.add(heap.group); return g; };
  /** set down in the grass beside him, filled as he breaks */
  const beside = [0, 1, 2].map(i => { const heap = new Heap(high ? 54 : 26, .20, .07, .19, .12, i + 3, !high), g = wide(heap, true), q = on([.78, 1.28, .80][i]!, [-.84, -1.12, .86][i]!); lay(g, q[0], q[1], i); return { g, heap, f: 0 }; });
  const knees = (() => { const heap = new Heap(high ? 40 : 24, .15, .05, .15, .08, 9, !high), g = new THREE.Group(), b = prop('basket'); b.scale.set(.92, .74, .92); g.add(b, heap.group); hill.add(g); return { g, heap, uncut: [loaf(1), loaf(2), loaf(3), loaf(4)], fish: [fish(), fish()] }; })(); knees.uncut.forEach((o, i) => { o.position.set(.035 * Math.sin(i * 2.4), .10 + i * .026, .035 * Math.cos(i * 2.4)); knees.g.add(o); }); knees.fish.forEach((o, i) => { o.position.set(-.02 + i * .05, .205, 0); o.rotation.y = .5 + i * .3; knees.g.add(o); });
  const his = { group: new THREE.Group(), pile: Array.from({ length: 5 }, (_, i) => loaf(i)), fish: [fish(), fish()], whole: loaf(0), halves: [piece(0, 1), piece(2, 1)] }; his.pile.forEach((o, i) => { o.position.set(.012 * Math.sin(i * 2), .012 + i * .0245, .012 * Math.cos(i * 2)); his.group.add(o); }); his.fish.forEach((o, i) => { o.position.set(-.025 + i * .05, .014 + 5 * .0245, 0); his.group.add(o); }); hill.add(his.group, his.whole, ...his.halves);
  // the twelve, in a row along the slope, and the last pieces
  const row = new THREE.Group(); { const n = high ? 40 : 18; for (let i = 0; i < 12; i++) { const c = i % 6, x = -357.0 - Math.floor(i / 6) * .74 - Math.abs(c - 2.5) * .13, z = -161.7 - c * .76 - Math.floor(i / 6) * .3, near_ = i < 6, g = wide(new Heap(near_ ? n : Math.ceil(n * .6), .20, near_ ? .04 : .12, .19, .15, 20 + i, !near_ || !high), true); lay(g, x, z, i * 1.1, 0, row); } hill.add(row); }
  const LAST: P2[] = [[-355.75, -161.55], [-356.35, -163.35], [-355.15, -165.95]], last = LAST.map(([x, z], i) => lay(piece([0, 1, 4][i]!, 1), x, z, i * 2.1, [.105, .075, .115][i]!, row)); lay(slab(), LAST[0]![0], LAST[0]![1], .7, .02, row); lay(cloak(), LAST[2]![0], LAST[2]![1], .5, 0, row); last[1]!.rotation.z = .3;
  // Andrew's basket, and what they have in their hands
  const his2 = wide(new Heap(high ? 46 : 26, .195, .06, .19, .10, 15, !high)); hill.add(his2); const got = new Map<string, THREE.Mesh>(TAKERS.map((id, i) => { const p = piece(i, .60); hill.add(p); return [id, p]; })), taken = new Set<string>();

  // The house: the table, and the lamp at the door --------------------------------------------------------------
  const inside: THREE.Object3D[] = [], TABLE = new V(-438.05, 43.6, -330.75), lunch = meal(), board = prop('table'); board.scale.set(1.0, 1.25, .92); { const t = new THREE.Group(); lunch.g.position.y = .3885; t.add(board, lunch.g); t.position.copy(TABLE); t.rotation.y = 1.0; house.add(t); inside.push(t); for (const [n, x, z, s] of [['jar', -440.7, -333.6, 1.1], ['jar', -440.2, -334.05, .8], ['bowl', -440.35, -333.3, 1]] as [string, number, number, number][]) { const o = prop(n); o.position.set(x, 43.6, z); o.scale.multiplyScalar(s); house.add(o); inside.push(o); } }
  const day = w.lights.add(new V(-438.6, 44.3, -329.3), 0xffe6c6, 9, 0, 6), glow = w.lights.add(new V(-438.3, 45.1, -331.6), 0xffeedd, 4, 0, 5), flame = w.lights.add(new V(-439.2, 45, -327.4), 0xffc692, 4.6, .10, 7); day.set(0); glow.set(0); flame.set(0); const clay = prop('lamp'); house.add(clay); const spark = new THREE.Mesh(new THREE.SphereGeometry(.011, 8, 8).scale(1, 2.1, 1), new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 2.6, .8) })); clay.add(spark); spark.position.set(0, .043, .072);

  // Your own hands ----------------------------------------------------------------------------------------------
  const held = new THREE.Group(), mine = meal(), limp = new Cloth(.24), load = new Heap(high ? 64 : 54, .20, .11, .19, .13, 31, !high), basket = wide(load), scraps = [piece(0, 1), piece(2, 1), piece(3, 1), piece(4, .9)]; held.name = 'held'; limp.limp(); held.add(mine.g, limp.mesh, basket); scraps.forEach((o, i) => { o.position.set([-.075, .07, -.03, .045][i]!, .008 + (i > 2 ? .03 : 0), [-.06, -.075, .055, .035][i]!); o.rotation.y = i * 1.9; mine.g.add(o); }); w.held.add(arms.group, held); held.traverse(o => { o.castShadow = false; o.frustumCulled = false; });
  let hold: Held | null = null, shown = 0, tie = 1, fill = .5, fillTo = .5, given = 0, flying: { o: THREE.Object3D; from: THREE.Vector3; to: () => THREE.Vector3; t: number; then: () => void }[] = [];
  const take = (k: Held) => { if (hold === k) return; hold = k; shown = 0; mine.g.visible = k === 'bundle' || k === 'open' || k === 'home'; limp.mesh.visible = k === 'empty'; basket.visible = k === 'basket'; scraps.forEach(o => { o.visible = k === 'home'; }); [...mine.bread, ...mine.fishes].forEach(o => { o.visible = k === 'open' || k === 'bundle'; }); tie = k === 'open' ? 0 : 1; arms.set(k === 'none' || k === 'basket' ? 0 : 1); };

  // Time ----------------------------------------------------------------------------------------------------------
  const standing = (id: string) => ['andrew', 'philip', 'mother'].includes(id) && !/^(packing|mother_close)/.test(shot);
  let t = 0, live = false, cur = -1, shot = '', coming = 'packing', low = .2, lowAt = .2, wasGive = 0, breaking = 0, since = 9, still = new Map<string, number>(); const eye = new V(), a = new V(), b = new V();
  const rig = (id: string) => w.cast.get(id) as unknown as Rig | undefined, joint = (r: Rig, n: string) => { const c = (r.group.userData.joints ??= {}) as Record<string, THREE.Object3D>; return c[n] ??= r.group.getObjectByName(n)!; }, palms = (r: Rig, o = a) => { r.hands.L.getWorldPosition(o); r.hands.R.getWorldPosition(b); return o.add(b).multiplyScalar(.5); };
  const beatOf = (k: string) => { for (let i = Math.max(0, live ? cur : cur + 1); i < S.beats.length; i++) { const e = S.beats[i]!; if (e.to === k || live && (e.shot === k || e.options?.some(o => o.beats.some(x => x.shot === k)))) return i; } return cur; };
  /** the fence, the crowd, what stands out and what you hold, for a shot */
  function scene(k: string) {
    shot = k; since = 0; const inHouse = k === 'packing' || k === 'mother_close', home = k === 'home', out = !inHouse && !home; hill.visible = out; throng.group.visible = out; house.visible = !out; clay.visible = home; day.set(inHouse ? 1 : 0); glow.set(inHouse ? 1 : 0); flame.set(home ? 1 : 0); sail.visible = k === 'shore' || out && w.time !== 'dusk';
    const late = /^(twelve|andrew_dusk)/.test(k), fed = /^(andrew_basket|basket|baruch_after|groups_eat|jesus_end)/.test(k); row.visible = late; his2.visible = k === 'andrew_basket'; his.group.visible = k === 'offer_kneel'; his.whole.visible = k === 'blessed'; const cut_ = /^(andrew_basket|basket|baruch_after)/.test(k); his.halves.forEach(o => { o.visible = cut_; }); knees.g.visible = k === 'blessed' || cut_; if (k === 'blessed') { knees.heap.set(0); knees.uncut.forEach(o => { o.visible = true; }); breaking = 0; } beside.forEach((o, i) => { o.g.visible = (high || i < 2) && (cut_ || k === 'blessed' || k === 'jesus_end' || k === 'groups_eat'); if (k === 'jesus_end' || k === 'groups_eat') o.heap.set(o.f = 1); else if (k === 'blessed') o.heap.set(o.f = 0); });
    if (k === 'shore' || k === 'hill' || k === 'hill_late' || k.startsWith('council') || k === 'andrew_close' || k === 'offer') { if (throng.phase !== 'loose') throng.set('loose'); } else if (k === 'groups') throng.set('seat', 3.5); else if (k === 'offer_kneel' || k === 'blessed') { if (throng.phase !== 'seat') throng.set('seat', 60); } else if (fed) { if (throng.phase !== 'eat') { throng.set('eat'); throng.fed = 0; } if (k === 'groups_eat' || k === 'jesus_end') throng.fed = 1; } else if (late && throng.phase !== 'leave') throng.set('leave', 26);
    if (throng.running !== (k === 'shore')) flock(k === 'shore');
    low = /^(hill|baruch_close)/.test(k) ? .56 : k === 'packing' || k === 'mother_close' ? .30 : .22;
    const tied = inHouse && cur >= 12; lunch.g.visible = !tied; inside.forEach(o => { o.visible = high || !home; });
    take(k === 'shore' || tied || /^(hill|baruch_close|council|andrew_close|offer$|groups$|jesus_close)/.test(k) ? k === 'offer' || k === 'groups' ? 'open' : 'bundle' : k === 'offer_kneel' ? 'open' : k === 'blessed' ? 'empty' : k === 'basket' || k === 'basket_after' || k === 'baruch_after' ? 'basket' : k === 'andrew_dusk' || k === 'twelve_after' || k === 'home' ? 'home' : 'none');
    if (k === 'offer_kneel') { given = 0; his.pile.forEach(o => { o.visible = false; }); his.fish.forEach(o => { o.visible = false; }); mine.bread.forEach(o => { o.visible = true; }); }
    if (k === 'basket') { fill = fillTo = .74; taken.clear(); } if (k === 'basket_after' || k === 'baruch_after') { TAKERS.forEach(id => taken.add(id)); fillTo = 1; if (!live) fill = 1; } last.forEach(o => { o.visible = true; });
    const room = (r: number, ...p: P2[]) => w.fence((x, z) => p.some((c, i) => { const d = p[i + 1]; if (!d) return Math.hypot(x - c[0], z - c[1]) < r; const L = (d[0] - c[0]) ** 2 + (d[1] - c[1]) ** 2, u = clamp(((x - c[0]) * (d[0] - c[0]) + (z - c[1]) * (d[1] - c[1])) / L, 0, 1); return Math.hypot(x - c[0] - (d[0] - c[0]) * u, z - c[1] - (d[1] - c[1]) * u) < r; }));
    if (/^hill/.test(k)) room(2.4, [OLD[0] - 1.05, OLD[1] - .25], on(1.6)); else if (/^(twelve|andrew_dusk)/.test(k)) room(3.2, [-353.6, -163.2], [-357, -163.5], [-364, -166], HOME); else if (/^groups/.test(k)) room(1.6, [w.feet.x, w.feet.z]); else if (k === 'basket_after') room(3, [OLD[0], OLD[1]], NEXT); else if (k === 'packing') w.fence((x, z) => x > -441.2 && x < -434.4 && z > -334.6 && z < -329 || Math.abs(x + 439.2) < 1.5 && z <= -323.5 && z > -331); else if (k === 'home') room(2.4, [-439.25, -325.4]);
  }
  const NEXT: P2 = on(9.4, 6.4), HOME: P2 = (() => { const p = pathAt(.93); return [p.x, p.z]; })(); throng.round = [-353.6, -163.2, ...HOME, 8.5];
  const own: Own = {
    which(k) { const i = beatOf(k); if (!live) cur = i; return coming = AGAIN[i] ?? k; },
    before(e) { const i = S.beats.indexOf(e); if (i < 0) return; cur = i; live = true; },
    stage() { scene(coming); still.clear(); for (const [id, p] of w.cast) { const r = p as unknown as Rig; if (r.d) does(r.d, WAY[shot]?.[id] ?? ''); } },
    act(e) { return e.kind === 'row' ? run() : e.kind === 'steady' ? carry() : undefined; },
    hands(k, p) {
      if (k === 'pull') { if (shot === 'home') { tie = 1 - p; return; } lunch.set(p); if (p >= 1) { lunch.g.visible = false; take('bundle'); } return; }
      if (k === 'give' && p >= 1 && wasGive < 1) { if (shot === 'offer_kneel') give(); else if (shot === 'basket') hand(); } wasGive = p;
    },
    point(n) { if (n === 'boat') return sail.position.clone().setY(lake + 3); if (n === 'hands') { const r = rig('jesus'); return r ? palms(r, new V()) : at(...on(.5), .8); } if (n[0] === 't') { const r = rig(TAKERS[+n[1]!]!); return r ? r.hands.R.getWorldPosition(new V()) : at(...OLD, .6); } if (n === 'next') return at(...NEXT, .5); if (n === 'path') { return at(...HOME, .1); } if (n.startsWith('last')) return last[+n[4]!]!.getWorldPosition(new V()); return w.feet.clone(); },
    face(who) { const r = who as unknown as Rig; if (!r.group.getObjectByName) return null; const o = joint(r, 'head'); return o ? o.getWorldPosition(new V()).add(new V(0, .07, 0)) : null; },
    update(dt) {
      if (!high) for (const p of w.cast.values()) if (MEAL.has(p.group.name)) void halve(p.group);
      t += dt; w.camera.getWorldPosition(eye); since += dt; if (shot === 'blessed' && since < 1.6 && live) w.pitch += (-.07 - w.pitch) * Math.min(1, dt * 3); lowAt += (low - lowAt) * Math.min(1, dt * 3); w.crouch(lowAt);
      // hands are given their work once their owner has stopped walking
      const all = [...w.cast].map(([id, p]) => [id, p as unknown as Rig] as const).filter(([, r]) => r.d); for (const [id, r] of all) { const moving = raw(r).speed > .12; still.set(id, moving ? 0 : (still.get(id) ?? .3) + dt); let way = moving || still.get(id)! < (r.d && standing(id) ? 1.1 : .15) ? '' : WAY[shot]?.[id] ?? ''; if (way === 'bless' && cur >= 61) way = 'break'; if (way === 'reach' && taken.has(id)) way = 'eat'; if (way === 'stoop' && w.dist(r.group.position) > 2.2) way = ''; if (doing(r.d) !== way) does(r.d, way, moving); if (/^(basket|bless|break|take|serve|lamp|reach|eat|hungry)$/.test(way)) { const g = r as unknown as { g: { name: string }[] }; if (g.g.length) g.g = g.g.filter(x => x.name === 'nod' || x.name === 'shake'); } } tick(all.map(([, r]) => r.d), dt);
      if (hill.visible) outside(dt); hands(dt); arms.update(dt, t); if (hold !== 'none') arms.group.position.y -= .075; if (house.visible) { indoors(); if (/^(packing|mother_close)/.test(shot)) passing(dt); }
      flying = flying.filter(f => { f.t += dt / .55; const k = soft(f.t); f.o.position.lerpVectors(f.from, f.to(), k); f.o.position.y += Math.sin(k * PI) * .10; if (f.t < 1) return true; f.o.removeFromParent(); f.then(); return false; });
    },
    ...{ dbg: () => ({ souls: throng.souls.length, companies: throng.companies.length, shot }) },
    stop() { w.people.cook = cook; brown(); throng.dispose(); [day, glow, flame].forEach(l => l.remove()); arms.group.removeFromParent(); held.removeFromParent(); root.removeFromParent(); root.traverse(o => { const m = o as THREE.InstancedMesh; if (m.isInstancedMesh) m.dispose(); }); if (lamp) lamp.castShadow = lampWas; },
  };
  function outside(dt: number) {
    throng.update(dt, t, w.camera, eye, w.time === 'dusk' ? .12 : w.time === 'gold' ? .46 : .38); bloom.update(t); if (throng.phase === 'eat' && throng.fed < 1) throng.fed = Math.min(1, throng.fed + dt / 40);
    sail.position.x = -548 + t * .12; sail.position.z = -212 + t * .25; sail.position.y = lake + .08 + .06 * Math.sin(t * .9); sail.rotation.set(.02 * Math.sin(t * .8), -2.5, .05 + .03 * Math.sin(t * .63));
    const j = rig('jesus'); if (j) { const y = raw(j).yaw, f = new V(-Math.sin(y), 0, -Math.cos(y)); if (his.group.visible) { palms(j, his.group.position); his.group.position.y += .012; his.group.rotation.y = y; } if (his.whole.visible) { palms(j, his.whole.position); his.whole.position.addScaledVector(f, .035); his.whole.position.y += .01; his.whole.rotation.set(.75, y, 0, 'YXZ'); }
      his.halves.forEach((o, i) => { const L = i ? j.hands.R : j.hands.L; L.getWorldPosition(o.position); o.position.addScaledVector(f, .03); o.rotation.set(.35, y + (i ? 0 : PI), 0, 'YXZ'); }); knees.g.position.copy(j.group.position).addScaledVector(f, .37); knees.g.position.y = j.group.position.y + .565; knees.g.rotation.y = y; }
    // he goes on breaking, and there goes on being bread
    if (/^(blessed|andrew_basket|basket)/.test(shot)) { if (cur >= 61) { breaking += dt; if (breaking > .1 && knees.uncut[0]!.visible) knees.uncut.forEach((o, i) => { o.visible = i < (high ? 3 : 1); }); const f = clamp(breaking / 9, 0, 1); knees.heap.set(f); beside.forEach((o, i) => { const k = clamp((breaking - 4 - i * 5) / 9, 0, 1); if (Math.abs(k - o.f) > .02 || k === 1 && o.f < 1) o.heap.set(o.f = k); }); if (his.whole.visible) { his.whole.visible = false; his.halves.forEach(o => { o.visible = true; }); } } }
    const an = rig('andrew'); if (an && his2.visible) { palms(an, his2.position); his2.position.y -= .14; his2.rotation.y = raw(an).yaw; }
    for (const id of TAKERS) { const o = got.get(id)!, r = rig(id); o.visible = !!r && taken.has(id) && /^(basket|baruch_after)/.test(shot); if (o.visible) { r!.hands.R.getWorldPosition(o.position); o.position.y -= .01; o.rotation.set(.3, raw(r!).yaw + .6, 0, 'YXZ'); } }
  }
  /** people going by the door, all one way: down to the shore */
  const by = ['p1', 'p2', 'p3', 'p4'].map((id, i) => ({ id, wait: i * .7, on: false }));
  function passing(dt: number) { by.forEach((p, i) => { const r = rig(p.id); if (!r || p.on || (p.wait -= dt) > 0) return; const z = 4.3 + (i % 2) * .8, a_ = w.at(['cap_threshold', -6.5, z]), b_ = w.at(['cap_threshold', 6.5, z + .3]); p.on = true; raw(r).x = a_.x; raw(r).z = a_.z; void r.walkTo([[b_.x, b_.z]], 1.75 + (i * 7 % 4) * .1).catch(() => {}).then(() => { p.on = false; p.wait = .6 + (i * 5 % 3) * .8; }); }); }
  function indoors() { const m = rig('mother'); if (m && clay.visible) { m.hands.R.getWorldPosition(clay.position); clay.position.y += .012; clay.rotation.y = raw(m).yaw; spark.scale.y = 1 + .12 * Math.sin(t * 17) + .08 * Math.sin(t * 29); flame.pos.copy(clay.position).y += .16; } }
  /** what you hold, low in your sight, and how it moves with you */
  function hands(dt: number) {
    shown = Math.min(1, shown + dt * 1.6); const tall = w.camera.aspect < .8, k = 1 - soft(shown), sway = Math.sin(t * .9) * .003, z = Math.max(1, w.zoom) - 1; held.position.set(sway, -.02 - k * .4 + Math.sin(t * 1.6) * .004 - z * .10, -.02 - z * .06);
    if (hold === 'bundle' || hold === 'open' || hold === 'home') { mine.set(tie, 1); const o = hold === 'open' ? 1 : hold === 'home' ? soft(1 - tie) : 0; mine.g.position.set(0, lerp(-.35, -.30, o), lerp(tall ? -.60 : -.57, -.64, o)); mine.g.rotation.set(lerp(.2, .62, o), 0, 0); mine.g.scale.setScalar(lerp(tall ? .66 : .74, tall ? .56 : .66, o)); if (hold === 'home') [...mine.bread, ...mine.fishes].forEach(e => { e.visible = false; }); if (hold === 'open') mine.bread.forEach((o, i) => { if (i >= 5 - given) o.visible = false; }); if (hold === 'open') mine.fishes.forEach(o => { o.visible = given < 5; }); }
    else if (hold === 'empty') { limp.mesh.position.set(0, -.255, -.56); limp.mesh.rotation.set(-.5, 0, 0); }
    else if (hold === 'basket') { fill += (fillTo - fill) * Math.min(1, dt * .9); load.set(fill); basket.position.set(tall ? 0 : -.05, tall ? -.56 : -.47, tall ? -.66 : -.57); basket.rotation.set(.22, 0, 0); }
  }
  /** One loaf goes from your cloth into his hands. */
  function give() { if (given >= 5) return; const i = given++, o = loaf(i), src = mine.bread[4 - i]!, r = rig('jesus'); src.getWorldPosition(a); o.position.copy(a); hill.add(o); const end = () => (r ? palms(r, new V()) : at(...on(.5), .8)).add(new V(0, .012 + i * .0245, 0)); flying.push({ o, from: a.clone(), to: end, t: 0, then: () => { his.pile[i]!.visible = true; if (i === 4) his.fish.forEach(f => { f.visible = true; }); } }); }
  /** A piece to whoever is nearest to where you look; the basket is no emptier for it. */
  function hand() { const left = TAKERS.filter(i => !taken.has(i) && rig(i)); if (!left.length) return; const id = left.map(i => [w.off(rig(i)!.hands.R.getWorldPosition(new V())), i] as const).sort((x, y) => x[0] - y[0])[0]![1], r = rig(id)!, o = piece(TAKERS.indexOf(id), .92); basket.getWorldPosition(a); a.y += .20; o.position.copy(a); hill.add(o); fillTo = Math.min(.98, fillTo + .05); flying.push({ o, from: a.clone(), to: () => r.hands.R.getWorldPosition(new V()).add(new V(0, .02, 0)), t: 0, then: () => { taken.add(id); r.gesture('nod'); } }); }

  /** Round the lake on foot, with everybody. They are of the crowd: bodies a few steps off, pictures further on. */
  const SHORE: P2[] = [[-461.5, -284], [-458, -272], [-457.5, -262], [-455, -245], [-453, -228], [-449, -216]], line = (p: P2[]) => new THREE.CatmullRomCurve3(p.map(q => new V(q[0], 0, q[1])), false, 'centripetal'), way = line([...SHORE, [-434, -202], [-418, -193], [-400, -186], [-384, -178]]), LONG = way.getLength();
  const crew = Array.from({ length: high ? 26 : 16 }, (_, i) => ({ s: throng.souls[i * 197 + 40]!, lead: 7.5 + i * (high ? 1.25 : 1.9) + (i % 3) * .5, side: [-1.1, 1.2, -2.3, .2, 2.1, -.5, 1.6][i % 7]!, u: 0, v: 0 }));
  function flock(on: boolean) { throng.running = on; for (const c of crew) { if (!on) { c.s.run = undefined; continue; } c.u = c.lead; c.v = 0; c.s.run = { x: 0, z: 0, yaw: 0, p: c.s.seed, go: false }; trot(c, 0); } throng.set(throng.phase, throng.clock); }
  function trot(c: typeof crew[number], dt: number) { c.u = Math.min(LONG, c.u + c.v * dt); const k = c.u / LONG, p = way.getPointAt(k), d = way.getTangentAt(k), r = c.s.run!; r.x = p.x - d.z * c.side; r.z = p.z + d.x * c.side; r.yaw = Math.atan2(-d.x, -d.z); r.go = c.v > .3; r.p += dt * clamp(.5 + c.v * .26, .6, 1.75); }
  function run(): Promise<void> {
    const c = line(SHORE), L = c.getLength(); let n = 0; const m = h.marker; m.kind = 'go'; m.on = true; const word = S.beats[15]?.ask ?? 'Run'; h.hud.say(word, w.ctl.touch ? 'Push the stick all the way to run' : 'Hold Shift to run');
    const where = () => { let k = 0, d = 1e9; for (let i = 0; i <= 90; i++) { const p = c.getPointAt(i / 90), e = Math.hypot(p.x - w.feet.x, p.z - w.feet.z); if (e < d) { d = e; k = i / 90; } } return k * L; };
    return h.until(dt => { n += dt; if (n > 6) h.hud.say(); const s = where(), g = c.getPointAt(Math.min(1, (s + 11) / L)); m.pos.set(g.x, H(g.x, g.z) + 2, g.z); for (const p of crew) { const to = clamp(Math.max(1.6, w.speed) + (p.lead - (p.u - s)) * .6, 1.2, 8); p.v += clamp(to - p.v, -6 * dt, 6 * dt); trot(p, dt); } return s > L - 5 ? true : undefined; }).then(() => {}).finally(() => { m.on = false; h.hud.say(); });
  }
  /** To the next company with a heaped basket: slowly, or it spills. */
  function carry(): Promise<void> {
    const m = h.marker, e = S.beats[80]!, goal = at(...NEXT); m.kind = 'go'; m.on = true; w.pace = .62; h.hud.say(e.ask!, w.ctl.touch ? 'Slide your left thumb gently' : 'W A S D to walk'); let n = 0, foot = 0;
    return h.until(dt => { n += dt; if (n > 8) h.hud.say(); m.pos.copy(goal).y += 1.7; foot += w.speed * dt; if (foot > .7) { foot = 0; h.snd.sfx('footstep', .4); } return w.dist(goal) < 2.0 && n > 2 ? true : undefined; }).then(() => {}).finally(() => { m.on = false; w.pace = 1; h.hud.say(); });
  }
  take('none'); lunch.set(0); arms.group.visible = false; return own;
}
