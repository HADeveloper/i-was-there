import * as THREE from 'three';
import { childArms } from './people/arms';
import type { Sound } from '../audio';
import type { Beat, Spot, Story } from '../story/types';
import type { Animal, Flock, World } from './engine';
import { Marker, type Hud } from './hud';
import { moments, onto, people as fetchPeople, wants } from './ahead';
import { OWN, type Own } from './own';
import type { Person, Pose, Time } from './types';
import type { War } from './war';

// Tells a story inside the world. People take their places and speak; the next moment waits until you are there for it.

type At = string | (string | number)[];
type Role = { at: At; pose?: Pose; face?: At | number | 'you'; y?: number; go?: At; via?: At[]; light?: number; /** sits on this animal: how high, how far back */ ride?: [string, number, number]; /** the body to use, when the same one plays several */ as?: string; /** once here, moved only by the story's own code (own.ts) */ own?: boolean };
export type Set = {
  place?: string; time?: Time; you?: { at: At; face?: At | number; pitch?: number }; cast?: Record<string, Role | null>; animals?: Record<string, { kind: string; at: At; yaw?: number; pose?: string; go?: At } | null>;
  fires?: Record<string, number>; doors?: Record<string, number>; lamps?: Record<string, number>; carry?: string | null; host?: number; /** look up this far (radians) while nobody touches the controls */ tilt?: number; /** what your eyes drift to while nobody touches the controls */ gaze?: At; gazeY?: number; alert?: boolean; far?: number; blend?: number; veil?: boolean;
  goal?: At; r?: number; ask?: string; travel?: { goal: At; r?: number; run?: boolean; path?: string | At[]; with?: string[]; herd?: string[] }; pen?: { from: At; gate: At; through: At; to: At; last?: string }; crouch?: number; star?: At | null; fence?: { at: At; r: number } | null; crowd?: number; babe?: boolean; zoom?: number; bare?: boolean; lead?: string[]; child?: string | null; /** a soft lamp for the faces, out of sight */ warm?: { at: At; h: number; k: number; r: number } | null; prop?: Record<string, string | null>; /** a moment of Gideon's night (war/index.ts) */ war?: string;
};
export type Staging = { id: string; place: string; /** needs the host, the camp and the three hundred */ war?: boolean; fires?: Record<string, { at: At; size?: number }>; flock?: { at: At; n: number; r: number }[]; shots: Record<string, Set>; at: Record<string, At | { at: At; h?: number; r?: number; far?: boolean; each?: At[]; front?: boolean }>; };
export type Settings = { subs: boolean; motion: boolean; assist: boolean; vol: number; look?: number };
class Stop extends Error {}
const wait = Symbol();
const HINT: Record<string, [string, string]> = { hold: ['Hold E, or press and hold', 'Press and hold'], pour: ['Hold E to pour', 'Press and hold to pour'], blow: ['Hold E to blow', 'Press and hold to blow'], pull: ['Hold and pull down, or press E again and again', 'Hold and drag down, or tap'], rub: ['Hold and rub back and forth', 'Hold and rub back and forth'], strike: ['Press E', 'Tap'], steady: ['Keep looking at it', 'Keep looking at it'], give: ['Go to them and press E', 'Go to them and tap'], row: ['Hold Shift to run', 'Push the stick all the way to run'] };

const VERB: Record<string, string> = { hold: 'Hold', pour: 'Pour', blow: 'Blow', pull: 'Pull', rub: 'Rub', give: 'Give', steady: '' };

export class Director {
  private tasks: { f: (dt: number) => unknown; ok: (v: unknown) => void; no: (e: Error) => void }[] = []; private stopped = false; private shot = ''; private place: string; private marker = new Marker(); private aim = new Marker(); private speaker: Person | null = null; private journey: Promise<void> | null = null; private open = new Map<string, number>(); private halo: { remove(): void } | null = null;
  private fires = new Map<string, ReturnType<World['land']['fire']>>(); private zoo = new Map<string, Animal>(); private flocks: Flock[] = []; private skip = false; private roles = new Map<string, Role>(); private carried: THREE.Object3D | null = null; private t = 0; private many = 1; private idle = 0; private base = 1; private lean = 0; private still = 0; private turn = 0; private own: Own | null = null;
  constructor(private S: Story, private g: Staging, private w: World, private snd: Sound, private hud: Hud, private set: Settings) { this.place = g.place; w.scene.add(this.marker.sprite, this.aim.sprite); this.aim.kind = 'do'; hud.subs = set.subs; w.camera.add(hud.panel); hud.panel.position.set(0, -.18, -1.7); this.many = S.beats.length; }

  /** Every frame, after the world has moved and before the controls are cleared. */
  update(dt: number) {
    this.t += dt; const c = this.w.ctl, h = this.hud; const talk = this.speaker; if (talk) talk.mouth(this.snd.mouth());
    if (h.choosing) { if (c.pick === 10 || c.pick === -10) h.move(c.pick / 10); else if (c.pick) h.confirm(c.pick - 1); else if (c.use && this.t - this.idle > .35) h.confirm(); } else if (c.use) this.skip = true;
    for (const k of [...this.tasks]) { const v = k.f(dt); if (v !== wait) { this.tasks.splice(this.tasks.indexOf(k), 1); k.ok(v); } }
    for (const [id, r] of this.roles) if (r.ride) { const b = this.zoo.get(r.ride[0]), q = this.w.cast.get(id)?.group; if (b?.seat && q) this.sit(q, b, r.ride[1], r.ride[2]); }
    this.war?.update(dt); this.own?.update(dt); this.arms?.update(dt, this.t); this.attend(dt, talk); this.skip = false; const eye = this.w.head; this.marker.update(dt, this.t, eye); this.aim.update(dt, this.t, eye); h.xr(this.w.r.xr.isPresenting); c.label(h.choosing ? '' : this.nexts ? 'Next' : h.near || this.can ? this.verb : ''); c.brisk = !!this.journey; c.thumbs.hide(this.w.r.xr.isPresenting); this.snd.listen(eye, this.w.gaze);
  }
  private lq = new THREE.Quaternion(); private le = new THREE.Euler(0, 0, 0, 'YXZ');
  /** Sits someone sideways on an animal: carried by its back, rocked by each step, a little behind its lean as a rider is. */
  private sit(who: THREE.Object3D, b: Animal, h: number, back: number) {
    if (!b.group.userData.dressed) { b.group.userData.dressed = true; b.dress?.(true); }
    b.seat!(h, back, who.position, this.lq); const [ph, go] = b.gait!(), w = ph * Math.PI * 2, y = b.group.rotation.y, e = this.le.setFromQuaternion(this.lq, 'YXZ'), side = Math.sin(w - .35) * .022 * go; who.position.x += Math.cos(y) * side; who.position.z -= Math.sin(y) * side; who.position.y -= Math.cos(w * 2 - .5) * .013 * go;
    e.set(e.x * .8 + Math.sin(w * 2 + .2) * .022 * go, y, e.z * .5 - Math.sin(w - .5) * .035 * go); who.quaternion.setFromEuler(e).multiply(this.lq.setFromAxisAngle(who.up, Math.PI / 2));
  }
  /** Leans in a little, as attention does, while you stand and look at whoever is talking. */
  private war: War | null = null; private given = new Set<string>(); private tilt = 0; private see: THREE.Vector3 | null = null; private key: { pos: THREE.Vector3; set(v: number): void; remove(): void } | null = null; private keyed = 0;
  /** As on a film set: whoever speaks in poor light gets a small soft lamp just off your shoulder, unless a fire or lamp already does it. */
  private keylight(dt: number, who: Person | null) {
    const w = this.w, level = ({ dusk: 1, dawn: .5, night: .55 } as Record<string, number>)[w.time] || 0; let want = 0;
    if (who && level && !this.roles.get([...w.cast].find(c => c[1] === who)?.[0] || '')?.light) {
      const p = who.group.position.clone(); p.y += this.tall(who); const to = w.head.clone().sub(p), far = to.length();
      if (far < 7 && !Object.values(this.g.fires || {}).some(f => w.at(f.at, this.g.place).distanceTo(p) < 4)) { to.y = 0; to.normalize(); p.addScaledVector(to, Math.min(1.25, far * .6)).add(new THREE.Vector3(to.z, 0, -to.x).multiplyScalar(.7)); p.y += .3; want = level; this.key ||= w.lights.add(p, 0xffc892, 1.5, 0, 3.4); if (this.keyed < .03) this.key.pos.copy(p); else this.key.pos.lerp(p, Math.min(1, dt * 4)); }
    }
    this.keyed += (want - this.keyed) * Math.min(1, dt * 2.5); if (this.keyed < .01 && !want) { this.key?.remove(); this.key = null; this.keyed = 0; } else this.key?.set(this.keyed);
  }
  /** A line is up, and pressing moves on. */ private nexts = false; private verb = 'Use'; private can = false;
  private attend(dt: number, who: Person | null) {
    this.keylight(dt, who);
    const w = this.w, c = w.ctl; if (c.x || c.z || this.journey) this.lean = 0;
    else if (who && this.base === 1) { const p = this.own?.face?.(who)?.clone() ?? who.group.position.clone().setY(who.group.position.y + 1.3); const d = p.sub(w.head), far = d.length(); if (far > 1.7 && d.normalize().dot(w.gaze) > .82) this.lean = 1.6; }
    const base = this.own?.zoom ?? this.base; this.lean = Math.max(0, this.lean - dt); w.zoom = this.lean > 0 ? Math.max(base, 1.32) : base;
    // Left alone for a moment, your eyes find whoever is speaking.
    const live = this.see && this.own?.see, heard = who && !(live && who.group.position.distanceTo(w.head) > 14); if (live) this.see = live;   // what draws the eye may move, and someone who calls from far off is looked at through it
    this.still = c.yaw || c.pitch || c.x || c.z ? 0 : this.still + dt; if ((this.tilt || this.see) && !this.marker.on && this.still > (this.aim.on ? 2.2 : .6) && w.motion >= .5 && !w.r.xr.isPresenting && !(this.see && heard)) { const a = this.see ?? w.cast.get('angel')?.group.position, up = this.see ? Math.atan2(this.see.y - w.head.y, Math.hypot(this.see.x - w.head.x, this.see.z - w.head.z)) : this.tilt, d = a ? Math.atan2(w.head.x - a.x, w.head.z - a.z) - w.yaw : 0, k = Math.min(1, dt * .9); w.yaw += Math.atan2(Math.sin(d), Math.cos(d)) * k; w.pitch += (up - w.pitch) * k; return; } if (!who || this.still < 1.1 || w.motion < .5 || w.r.xr.isPresenting || this.marker.on || this.aim.on) { this.turn = 0; return; }
    const at = this.own?.face?.(who), p = at ?? who.group.position, h = w.head, far = Math.hypot(p.x - h.x, p.z - h.z); if (far > 14 || far < .5) return; let dy = Math.atan2(h.x - p.x, h.z - p.z) - w.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); const dp = Math.atan2((at ? 0 : this.tall(who)) + p.y - h.y, far) - w.pitch;
    if (Math.hypot(dy, dp) < (this.turn ? .06 : .38)) { this.turn = 0; return; } this.turn = Math.min(1, this.turn + dt * 1.5); const k = this.turn * Math.min(1, dt * 1.8); w.yaw += dy * k; w.pitch += dp * k;
  }
  private tall(who: Person) { for (const [id, p] of this.w.cast) if (p === who) { const q = this.roles.get(id)?.pose || ''; return /ground|kneel|bow|lie|sleep/.test(q) ? .95 : /sit/.test(q) ? 1.2 : 1.5; } return 1.5; }
  private until<T>(f: (dt: number) => T | typeof wait): Promise<T> { if (this.stopped) return Promise.reject(new Stop()); return new Promise<T>((ok, no) => this.tasks.push({ f, ok: ok as (v: unknown) => void, no })); }
  private sleep(s: number) { return this.until(dt => (s -= dt) > 0 ? wait : undefined); }
  stop() { this.stopped = true; this.snd.stopVoice(); this.tasks.splice(0).forEach(t => t.no(new Stop())); this.clearAll(); this.marker.sprite.removeFromParent(); this.aim.sprite.removeFromParent(); this.hud.remove(); this.own?.stop(); this.own = null; this.w.fence(null); this.w.pace = 1; this.w.zoom = 1; this.w.crouch(0); }
  private clearAll() { const war = this.war; this.arms?.group.removeFromParent(); this.arms = null; this.armsAsked = false; this.key?.remove(); this.key = null; this.keyed = 0; this.halo?.remove(); this.halo = null; this.glow?.remove(); this.glow = null; this.warm?.remove(); this.warm = null; for (const p of this.w.cast.values()) this.w.people.remove(p); this.w.cast.clear(); this.roles.clear(); this.fires.forEach(f => f.remove()); this.fires.clear(); this.zoo.forEach(a => a.group.removeFromParent()); this.zoo.clear(); this.carry(null); this.w.people.host?.(0); this.crowd?.removeFromParent(); this.babe?.removeFromParent(); this.child?.removeFromParent(); this.war = null; war?.dispose(); }

  async run(from = 0, mark?: (i: number) => void): Promise<boolean> {
    try {
      const mine = OWN[this.S.id]; if (mine) { this.own = await (await mine())({ w: this.w, snd: this.snd, hud: this.hud, marker: this.marker, S: this.S, from, mine: id => !!this.roles.get(id)?.own, until: f => this.until(dt => { const v = f(dt); return v === undefined ? wait : v; }) as never }); if (this.stopped) { this.own.stop(); throw new Stop(); } }
      const all = moments(this.S, this.g, this.w.town.places, from); await this.w.need(all[0]); if (this.stopped) throw new Stop(); void this.follow(all.slice(1)); if (this.g.war) { this.war = this.S.id === 'elah' ? await (await import('./war/elah')).createElah(this.w) : this.S.id === 'jericho' ? await (await import('./war/jericho')).createJericho(this.w) as unknown as War : this.S.id === 'carmel' ? await (await import('./war/carmel')).createCarmel(this.w) as unknown as War : await (await import('./war')).createWar(this.w); if (this.stopped) { this.war.dispose(); throw new Stop(); } } this.scenery(); let k = '', mus = this.S.music || 'none';
      for (let i = 0; i < from; i++) { const b = this.S.beats[i]; if (b.to && ['shot', 'act', 'walk'].includes(b.t)) { k = b.to; if (from) this.merge(this.own?.which?.(k, b.how || '') ?? k); } if (b.t === 'music') mus = b.id!; }
      void this.curtain.then(() => { if (!this.stopped) this.snd.music(mus); }); if (k) await this.stage(k, 'jump');
      for (let i = from; i < this.S.beats.length; i++) { mark?.(i); this.hud.progress(i / this.many); void this.set0.then(() => { this.preload(i); this.coming(i); }); await this.beat(this.S.beats[i]); }
      this.hud.progress(1); await this.w.fade(1, 1.6); return true;
    } catch (e) { if (e instanceof Stop) return false; throw e; }
  }
  /** The first scene is set, lit and drawn behind this; it opens, and the sound starts, when you step inside. */ curtain: Promise<unknown> = Promise.resolve(); /** told when everyone stands there */ ready: () => void = () => {}; private shown = () => {}; private set0 = new Promise<void>(ok => { this.shown = ok; }); private risen = false;
  /** Told when all of this story is here. */ whole: () => void = () => {};
  /** Behind the first scene, the rest of the story's people, animals and houses come in the order it needs them. */
  private async follow(ns: Awaited<ReturnType<typeof moments>>) { await this.curtain; await new Promise(r => setTimeout(r, 1500)); if (!this.g.war) await this.w.town.rest?.(true); for (const n of ns) { if (this.stopped) return; await Promise.all([this.w.need(n), fetchPeople(n.people)]); } if (this.stopped) return; if (!this.g.war) await this.w.town.rest?.(); if (!this.stopped) this.whole(); }
  /** The people of the next scene are opened, and their shaders made, before the dark, not in it. */
  private coming(i: number) {
    const b = this.S.beats.slice(i + 1, i + 9).find(b => b.to && this.g.shots[b.to]); if (!b || b.to === this.opened) return; this.opened = b.to!; const c = this.g.shots[b.to!].cast || {};
    void (async () => { for (const id of Object.keys(c)) if (c[id] && !this.w.cast.has(id)) await this.w.people.ready?.(c[id]!.as ?? id); })().catch(() => {});
  }
  private opened = '';
  private preload(i: number) { let n = 0, a = 0; const eat = (bs: Beat[]) => bs.forEach(b => { if (n++ > 22) return; if (b.a) { if (a++ < 4) this.snd.ready(b.a); else this.snd.load(b.a); } b.options?.forEach(o => eat(o.beats)); b.spots?.forEach(s => eat(s.beats || [])); }); eat(this.S.beats.slice(i, i + 12)); }
  private async all(bs?: Beat[]) { for (const b of bs || []) await this.beat(b); }

  // The scene -------------------------------------------------------------------------------------------------
  private scenery() { const w = this.w; w.setTime(this.g.shots[Object.keys(this.g.shots)[0]]?.time || 'night'); for (const [k, f] of Object.entries(this.g.fires || {})) this.fires.set(k, w.land.fire(w.at(f.at, this.g.place), f.size ?? 1)); for (const f of this.g.flock || []) if (w.things) { const p = w.at(f.at, this.g.place); this.flocks.push(w.things.flock([p.x, p.z], f.n, f.r)); } }
  private past: Set = {};
  private merge(k: string) { const s = this.g.shots[k]; if (s) this.past = onto(this.past, s, this.g.place); }
  private pt(a: At) { if (typeof a === 'string' && a[0] === '#') return this.own?.point?.(a.slice(1)) ?? this.w.feet.clone(); if (typeof a === 'string' && a[0] === '@') return this.w.cast.get(a.slice(1))?.group.position.clone() ?? this.w.feet.clone(); if (typeof a === 'string' && a[0] === '~') return this.zoo.get(a.slice(1))?.group.position.clone() ?? this.w.feet.clone(); return this.w.at(a, this.place); }
  private yaw(from: THREE.Vector3, f: At | number | undefined, def = 0) { if (f === undefined) return def; if (typeof f === 'number') return this.w.placeYaw(this.place) + f * Math.PI / 180; const p = f === 'you' ? this.w.feet : this.pt(f); return Math.atan2(from.x - p.x, from.z - p.z); }
  private arms: Awaited<ReturnType<typeof childArms>> | null = null; private armsAsked = false; private kind: string | null = null;
  private carry(kind: string | null) { const bare = !!kind && kind !== 'lamb'; if (bare && !this.armsAsked) { this.armsAsked = true; childArms(import.meta.env.BASE_URL).then(a => { if (this.stopped) return; this.arms = a; this.w.held.add(a.group); a.set(this.carried && !/lamb|staff|torch/.test(this.kind!) ? 1 : 0); }).catch(e => console.warn('arms', e)); } this.kind = kind; this.arms?.set(bare && kind !== 'staff' && kind !== 'torch' ? 1 : 0); this.carried?.removeFromParent(); this.carried = this.war?.carry(kind) ?? null; if (this.carried) { this.w.held.add(this.carried); return; } if (kind && this.w.things) { this.carried = this.w.things.prop(kind); if (kind === 'staff') { this.carried.position.set(.36, -1.12, -.62); this.carried.rotation.set(-.10, 0, .07); this.w.held.add(this.carried); return; } const o = this.carried, box = new THREE.Box3().setFromObject(o), sz = box.getSize(new THREE.Vector3()), k = Math.min(1, .36 / Math.max(sz.x, sz.z, .01), .24 / Math.max(sz.y, .01)); o.scale.multiplyScalar(k); if (kind === 'cloth') { o.scale.y *= .3; box.max.y *= .3; } o.position.set(.02, (({ lamb: -.13, cloth: -.225, loaf: -.2 } as Record<string, number>)[kind] ?? -.24) - box.max.y * k, -.56); this.w.held.add(this.carried); } }

  private async stage(k: string, how: string) {
    const w = this.w; if (how === 'jump') { this.g = { ...this.g, shots: { ...this.g.shots, [k]: this.past } }; } const s = this.g.shots[how === 'jump' ? k : this.own?.which?.(k, how) ?? k] || {}; await w.need(wants(s, s.place ?? this.place, w.town.places)); if (this.stopped) throw new Stop(); const was = this.place, place = s.place ?? was, moved = place !== was || how === 'jump' || !this.shot; this.shot = k; this.place = place;
    const amb = this.S.shots[k]?.amb; if (amb) { if (this.risen) this.snd.ambience(amb); else void this.curtain.then(() => { if (!this.stopped) this.snd.ambience(amb); }); }
    const far = s.you && w.dist(w.at(s.you.at, place)) > (s.far ?? 30), cut = moved || far || !!s.veil, flash = how === 'flash';
    if (cut) await w.fade(1, how === 'jump' || !was || !this.risen ? .01 : flash ? .12 : .7, flash); if (this.stopped) throw new Stop();
    if (moved) for (const id of [...w.cast.keys()]) if (!s.cast?.[id]) this.dismiss(id);
    if (s.time) w.setTime(s.time, cut ? 0 : flash ? .25 : s.blend ?? 2.5);
    if (s.you && cut) { const p = w.at(s.you.at, place); w.feet.copy(p); const f = s.you.face; w.put(p, typeof f === 'number' || f === undefined ? this.yaw(p, f ?? 0) : Math.atan2(p.x - this.pt(f).x, p.z - this.pt(f).z), s.you.pitch || 0); }
    for (const [id, v] of Object.entries(s.fires || {})) this.fires.get(id)?.set(v); for (const [id, v] of Object.entries(s.doors || {})) this.swing(id, v); for (const [id, v] of Object.entries(s.lamps || {})) w.town.lamps[id]?.set(v);
    await Promise.all(Object.entries(s.cast || {}).map(([id, r]) => r ? this.role(id, r, cut) : this.dismiss(id)));
    for (const [id, a] of Object.entries(s.animals || {})) { const old = this.zoo.get(id); if (!a) { old?.group.removeFromParent(); this.zoo.delete(id); continue; } const p = w.at(a.at, place); if (old) { old.pose(a.pose || 'stand'); if (old.walkTo && !cut) old.walkTo([[p.x, p.z]]); else old.group.position.copy(p); } else if (w.things) { const n = w.things.animal(a.kind, [p.x, p.z], this.yaw(p, a.yaw ?? 0)); n.group.position.y = p.y; n.pose(a.pose || 'stand'); this.zoo.set(id, n); if (a.go) { const q = w.at(a.go, place); setTimeout(() => { if (this.zoo.get(id) === n) n.walkTo?.([[q.x, q.z]], .85); }, 1800); } } }
    if (s.war) this.war?.set(s.war); this.tilt = s.tilt || 0; this.see = s.gaze ? w.at(s.gaze, place).clone().add(new THREE.Vector3(0, s.gazeY ?? .9, 0)) : null; if (s.carry !== undefined) this.carry(this.given.has(k) ? null : s.carry); if (s.host !== undefined) { w.people.host?.(s.host); (w.land as unknown as { rift?(l: number, s?: number): void }).rift?.(s.host * .3, s.host ? 5 : 4); } if (s.alert !== undefined) this.flocks.forEach(f => f.alert(!!s.alert)); w.crouch(s.crouch || 0); this.base = s.zoom ?? 1; w.zoom = this.base; this.aim.hide = !!s.bare; if (s.fence !== undefined || cut) w.fence(s.fence ? (c => (x: number, z: number) => Math.hypot(x - c.x, z - c.z) < s.fence!.r)(w.at(s.fence.at, place)) : null);
    if (s.crowd !== undefined || moved) { this.crowd?.removeFromParent(); this.crowd = null; if (s.crowd && w.people.crowd) { const c = w.people.crowd(s.crowd, w); this.crowd = c.group; } }
    this.small(s, moved); if (s.warm !== undefined || moved) { this.warm?.remove(); this.warm = s.warm ? w.lights.add(w.at(s.warm.at, place).clone().add(new THREE.Vector3(0, s.warm.h, 0)), 0xffb878, s.warm.k, .05, s.warm.r) : null; }
    if (s.star !== undefined) (w.land as unknown as { star?: (p: THREE.Vector3 | null, l?: number) => void }).star?.(s.star ? w.at(s.star, place) : null, 1);
    this.own?.stage?.(how, cut); if (this.own?.see) this.see = this.own.see;
    if (!this.risen) { let n = 0; await this.until(() => ++n > 3 ? undefined : wait); this.ready(); this.shown(); await this.curtain; this.risen = true; if (this.stopped) throw new Stop(); if (s.you) { const f = s.you.face, p = w.at(s.you.at, place); w.put(p, typeof f === 'number' || f === undefined ? this.yaw(p, f ?? 0) : Math.atan2(p.x - this.pt(f).x, p.z - this.pt(f).z), s.you.pitch || 0); } }
    if (cut) await w.fade(0, flash ? 1.1 : how === 'jump' ? .3 : 1.1, flash);
  }
  private crowd: THREE.Object3D | null = null; private babe: THREE.Object3D | null = null; private glow: { remove(): void } | null = null; private warm: { remove(): void } | null = null; private child: THREE.Object3D | null = null;
  /** The sleeping newborn; the plain bundle stays only if he can't be loaded. */
  private newborn(p: THREE.Vector3) { const make = (this.w.people as unknown as { babe?(): THREE.Object3D }).babe; if (!make) return this.lay('babe', p); const o = make.call(this.w.people); o.position.copy(p); this.w.scene.add(o); const wait = () => { if (o.userData.missing) o.add(this.w.things?.prop('babe') ?? new THREE.Object3D()); else if (!o.userData.ready) setTimeout(wait, 300); }; wait(); return o; }
  private lay(kind: string, p: THREE.Vector3) { const o = this.w.things?.prop(kind) ?? new THREE.Object3D(); o.position.copy(p); this.w.scene.add(o); return o; }
  private swing(id: string, v: number) { const d = this.w.town.doors[id]; if (id.startsWith('roof_')) return d?.set(v); if (!d || this.open.get(id) === v) return; this.open.set(id, v); let o = v > .5 ? 0 : 1; const f = () => { o += Math.sign(v - o) * .04; d.set(Math.max(0, Math.min(1, o))); if (Math.abs(v - o) > .04 && !this.stopped) setTimeout(f, 25); else d.set(v); }; f(); if (v > .5) this.snd.sfx('door', .7); }
  private dismiss(id: string) { const p = this.w.cast.get(id); if (p) { if (this.roles.get(id)?.light) { this.halo?.remove(); this.halo = null; } this.w.people.remove(p); this.w.cast.delete(id); this.roles.delete(id); } }
  /** The baby in the manger, the young child with his mother. */
  private small(s: Set, moved: boolean) { const w = this.w;
    if (s.babe) { this.babe ||= this.newborn(w.at('manger')); if (!this.glow) { const q = w.at('manger').clone().add(new THREE.Vector3(.5, .95, .1)); this.glow = w.lights.add(q, 0xffb878, 1.5, .07, 4); } } else if (moved && this.babe) { this.babe.removeFromParent(); this.babe = null; this.glow?.remove(); this.glow = null; }
    if (this.S.id === 'road') (w.cast.get('mary') as (Person & { child?(k: number): void }) | undefined)?.child?.(this.babe ? 0 : 1); // great with child until he is born
    if (s.child !== undefined) { this.child?.removeFromParent(); this.child = null; const m = s.child ? w.cast.get(s.child) : null; if (m && w.things) { this.child = w.things.prop('child'); this.child.position.set(-.04, .52, -.3); this.child.rotation.y = Math.PI; m.group.add(this.child); } }
  }
  /** You are walking to the next place: doors open, and those who go ahead of you go. */
  private async ahead(s: Set) { for (const [id, v] of Object.entries(s.doors || {})) this.swing(id, v); for (const id of s.lead || []) if (s.cast?.[id]) await this.role(id, s.cast[id]!, false); if (s.lead) this.small(s, false); }
  private async role(id: string, r: Role, cut: boolean) {
    const w = this.w, p = w.at(r.at, this.place); if (r.y) p.y += r.y; let who = w.cast.get(id); const yaw = this.yaw(p, r.face ?? 'you'); this.roles.set(id, r);
    if (!who) { who = await w.people.add(r.as ?? id, [p.x, p.z], yaw, p.y); if (this.stopped) { w.people.remove(who); return; } w.cast.set(id, who); who.pose(r.pose || 'stand', 0); if (r.own) return; }
    else if (r.own) return;
    else if (cut) { const q = who as Person & { place?(at: [number, number], yaw: number, y?: number): void }; if (q.place) q.place([p.x, p.z], yaw, p.y); else who.group.position.copy(p); who.pose(r.pose || 'stand', 0); }
    else if (Math.hypot(who.group.position.x - p.x, who.group.position.z - p.z) > .5) { const me = who; this.catchUp(me, p); me.pose('stand', .6); me.walkTo([...(r.via || []).map(v => { const q = w.at(v, this.place); return [q.x, q.z] as [number, number]; }), [p.x, p.z]], 1.2).then(() => { if (this.roles.get(id) === r) { me.pose(r.pose || 'stand', .9); this.facing(id, r); } }); return; }
    else who.pose(r.pose || 'stand', .9);
    if (r.light) (w.land as unknown as { angel?: THREE.Vector3 }).angel?.copy(p).setY(p.y + 1.2); who.light(r.light || 0); if (r.light) { const open = w.time === 'glory'; this.halo?.remove(); this.halo = open ? w.lights.add(p.clone().setY(p.y + 3.6), 0xffe6c0, 95 * r.light, .02, 80) : w.lights.add(p.clone().setY(p.y + 1.7), 0xffdca8, 9 * r.light, .04, 14); } this.facing(id, r); if (r.go) { const q = w.at(r.go, this.place), me = who; me.face(null); me.look(null); setTimeout(() => { if (this.roles.get(id) === r) me.walkTo([[q.x, q.z]], .85); }, 1800); }
  }
  /** Someone who should be at your side but fell far behind, out of sight, comes up from just behind you. */
  private catchUp(who: Person, to: THREE.Vector3) {
    const w = this.w, me = who as Person & { place?(at: [number, number], yaw: number, y?: number): void }, p = who.group.position, d = p.clone().sub(w.head), far = d.length(), g = w.gaze.setY(0).normalize(); if (far < 9 || w.dist(to) > 9 || (far < 45 && d.setY(0).normalize().dot(g) > .55)) return;
    const q = w.feet.clone().addScaledVector(g, -1.7), y = w.ground.height(q.x, q.z, w.feet.y + .6); if (Math.abs(y - w.feet.y) > .8) q.copy(to); if (me.place) me.place([q.x, q.z], Math.atan2(q.x - to.x, q.z - to.z), Math.abs(y - w.feet.y) > .8 ? to.y : y); else p.copy(q);
  }
  private facing(id: string, r: Role) { const p = this.w.cast.get(id); if (!p) return; if (r.face === undefined || r.face === 'you') { p.face(null); this.toward(p, r); p.look(this.w.head); } else if (typeof r.face === 'number') p.face(this.yaw(p.group.position, r.face)); else p.face(this.pt(r.face)); }

  /** Nobody on their feet talks to you with their back turned. */
  private toward(p: Person, r?: Role) {
    if (r && (r.go || (r.face !== undefined && r.face !== 'you') || !/^(stand|hold|cradle|write)$/.test(r.pose || 'stand'))) return; const g = p.group, dx = this.w.feet.x - g.position.x, dz = this.w.feet.z - g.position.z, off = Math.atan2(dx, dz) - g.rotation.y - Math.PI; if (Math.abs(Math.atan2(Math.sin(off), Math.cos(off))) > .8) p.face(Math.atan2(-dx, -dz));
  }

  // Beats -----------------------------------------------------------------------------------------------------
  private async beat(b: Beat): Promise<void> {
    if (this.journey && !['say', 'think', 'narr', 'music', 'sfx', 'wait'].includes(b.t)) { const j = this.journey; await j; this.journey = null; }
    const first = this.own?.before?.(b); if (first) await first;
    switch (b.t) {
      case 'shot': { const s = this.g.shots[b.to!]; if (b.how === 'walk' && s) await this.ahead(s); if (b.how === 'walk' && s?.goal) await this.goto(s.goal, s.ask || 'Go on', s.r); await this.stage(b.to!, b.how || 'cut'); return this.sleep(.15); }
      case 'say': case 'narr': case 'think': if (b.shot && b.shot !== this.shot && this.g.shots[b.shot] && !this.journey) { await this.stage(b.shot, 'walk'); if (this.g.shots[b.shot].doors) await this.sleep(.9); } return this.line(b);
      case 'wait': return this.sleep(b.s || 1);
      case 'music': this.snd.music(b.id!, b.id === 'none' ? .5 : 1); return;
      case 'sfx': this.snd.sfx(b.id!); if (/fall|thunder|shout|crash|glory_hit/.test(b.id!)) this.w.jolt(.8); return;
      case 'choice': return this.choice(b);
      case 'look': return this.find(b);
      case 'walk': { const s = this.g.shots[b.to!]; if (s) await this.ahead(s); await this.goto(s?.goal ?? this.spec(b.at!).at, b.ask!, s?.r); await this.stage(b.to!, 'walk'); return; }
      case 'act': return b.kind === 'count' ? this.count(b) : this.act(b);
      case 'card': this.hud.card(b.text!, b.src); return this.sleep(.6);
    }
  }
  private spec(at: string): { at: At; h?: number; r?: number; far?: boolean; each?: At[]; front?: boolean } { const v = this.g.at[at]; if (!v) { console.warn('no place for', at); return { at: this.g.shots[this.shot]?.you?.at ?? [0, 0] as At }; } return typeof v === 'object' && !Array.isArray(v) ? v : { at: v }; }
  private point(sp: { at: At; h?: number; front?: boolean }) { if (sp.front) return this.w.head.add(this.w.gaze.multiplyScalar(.8)).add(new THREE.Vector3(0, -.15, 0)); const p = this.pt(sp.at); p.y += sp.h ?? (typeof sp.at === 'string' && sp.at[0] === '@' ? 1.35 : typeof sp.at === 'string' && sp.at[0] === '~' ? .4 : typeof sp.at !== 'string' && sp.at.length > (typeof sp.at[0] === 'string' ? 3 : 2) ? 0 : .9); return p; }

  /** Waits for you to walk somewhere. A ring of light floats over it. */
  private async goto(to: At, ask: string, r = 2.2, quiet = false) {
    if (this.w.dist(this.pt(to)) < r) return; if (!this.war?.low) this.w.crouch(0); if (!quiet) this.hud.say(ask, this.w.ctl.touch ? 'Left thumb walks, right thumb looks' : 'W A S D to walk, mouse to look, Shift to run, Space to jump'); let n = 0; this.marker.kind = 'go'; this.marker.on = true;
    await this.until(dt => { const p = this.pt(to); this.marker.pos.copy(p).y += 1.9; n += dt; if (n > 7 && !quiet) this.hud.say(ask); return this.w.dist(p) < r ? undefined : wait; }).finally(() => { this.marker.on = false; this.hud.say(); });
  }
  private async line(b: Beat) {
    const w = this.w, say = b.t === 'say', you = b.who === 'you' || b.t === 'think', who = say && !you ? w.cast.get(b.who!) : undefined, role = who && this.roles.get(b.who!);
    if (who && role && !role.own && !this.journey) this.catchUp(who, w.at(role.at, this.place));
    if (who && !role?.light && !role?.own && !this.journey && w.dist(who.group.position) > 7.5) await this.goto('@' + b.who, `Go to ${this.S.cast[b.who!].name}`, 3.6);
    if (who) { if (!this.journey && !role?.own) this.toward(who, role); this.speaker = who; const others = [...w.cast.values()].filter(p => p !== who); others.forEach(p => p.look(who.group.position.clone().setY(who.group.position.y + 1.5))); if (Math.random() < .55) who.gesture(/\?/.test(b.text!) ? 'open_hands' : /\b(Go|There|up there|Look)\b/.test(b.text!) ? 'point' : 'nod'); }
    this.hud.line({ kind: say ? 'say' : b.t as 'narr', who: say ? this.S.cast[b.who!]?.name : undefined, text: b.text!, src: b.src }); this.nexts = true; const t0 = this.t, min = .9 + b.text!.length * .048; let over = -1;
    const head = who ? () => { const p = who.group.position; return { x: p.x, y: p.y + 1.5, z: p.z }; } : undefined, big = /glory|host|tomb|great_hall|court/.test((this.S.shots[this.shot]?.amb || []).join());
    (b.a ? this.snd.voice(b.a, { from: head, space: big && !you && b.t !== 'narr' ? .5 : 0, many: b.many, far: b.mood === 'far' }) : Promise.resolve(0)).then(d => { over = d ? this.t + .28 : Math.max(this.t, t0 + min); });
    try { await this.until(() => { if (who) who.look(w.head); if (this.skip && this.t - t0 > .3) { this.snd.stopVoice(); return undefined; } return over >= 0 && this.t >= over ? undefined : wait; }); } finally { this.speaker?.mouth(0); this.speaker = null; this.nexts = false; this.hud.line(null); }
  }
  private async choice(b: Beat) {
    const locked = this.w.ctl.locked; this.w.ctl.unlock(); this.idle = this.t; let i = -1; const close = this.hud.choose(b.ask || '', b.options!.map(o => o.text), k => { i = k; }); await this.until(() => i >= 0 ? undefined : wait).finally(close); if (locked) this.w.ctl.lock(); await this.all(b.options![i].beats);
  }
  /** Find something: turn to it or go to it. A hint appears after a while, or at once with easier actions on. */
  private async find(b: Beat) {
    this.verb = 'Look';
    const left = new Set<Spot>(b.spots!), need = b.need || left.size; let done = 0;
    while (done < need) {
      this.hud.say(b.ask!, need > 1 ? `${done} of ${need}` : ''); let n = 0, hold = 0; const hint = this.set.assist ? 0 : [...left].some(q => { const sp = this.spec(q.at); return !sp.far && this.w.head.distanceTo(this.point(sp)) > 7; }) ? 2.5 : 9; this.aim.kind = 'aim'; this.aim.p = 0;
      const s = await this.until<Spot>(dt => {
        n += dt; let best: Spot | null = null, bd = 9; for (const q of left) { const sp = this.spec(q.at), p = this.point(sp), o = this.w.off(p), d = this.w.head.distanceTo(p), ok = o < (sp.far ? .1 : .3) && (sp.far || d < (sp.r ?? 3.4)); if (ok && o < bd) { bd = o; best = q; } }
        const show = best ?? (n > hint ? [...left][0] : null); this.aim.on = !!show; if (show) { const sp = this.spec(show.at); this.aim.pos.copy(this.point(sp)); this.aim.kind = !best && !sp.far && this.w.head.distanceTo(this.aim.pos) > (sp.r ?? 3.4) ? 'go' : 'aim'; if (this.aim.kind === 'go') this.aim.pos.y += .75; } this.hud.aim(true, !!best); hold = best ? hold + dt : 0; this.aim.p = Math.min(1, hold / 1.1); return best && (hold > 1.1 || this.w.ctl.use) ? best : wait;
      }).finally(() => { this.aim.on = false; this.hud.aim(false); this.hud.say(); });
      left.delete(s); done++; this.snd.sfx('ui_find', .5); if (s.text) await this.line({ t: 'think', text: s.text }); await this.all(s.beats);
    }
  }
  private travel(b: Beat, t: NonNullable<Set['travel']>): Promise<void> {
    const w = this.w, pts = (typeof t.path === 'string' ? w.road(t.path) : (t.path || []).map(p => { const q = w.at(p, this.place); return [q.x, q.z] as [number, number]; })), end = w.at(t.goal, this.g.shots[b.to!]?.place ?? this.place); w.pace = t.run ? 1.3 : 1; this.hud.say(b.ask!, t.run ? HINT.row[w.ctl.touch ? 1 : 0] : w.ctl.touch ? 'Slide your left thumb to walk' : 'W A S D to walk'); let n = 0;
    // Friends keep just ahead of you, one on each side, however fast you go.
    const crew = (t.with || []).map(id => w.cast.get(id)).filter(p => !!p) as Person[], side = [-1.35, 1.6, -2.6, 2.9]; let beatAt = 0; crew.forEach(p => { p.face(null); p.look(null); p.pose('stand', .4); });
    const keep = (dt: number) => { if ((beatAt -= dt) > 0) return; beatAt = .3; const to = this.marker.pos, dx = to.x - w.feet.x, dz = to.z - w.feet.z, L = Math.hypot(dx, dz) || 1, fx = dx / L, fz = dz / L, home = w.dist(end); const reach = Math.min(18, Math.max(1, home - 6)); crew.forEach((p, k) => { const lead = Math.min(4.2 + k * 1.5, Math.max(1.2, home - 1.5)), x = w.feet.x + fx * (lead + reach) - fz * side[k], z = w.feet.z + fz * (lead + reach) + fx * side[k], me = p as Person & { place?(at: [number, number], yaw: number, y?: number): void }, ahead = (p.group.position.x - w.feet.x) * fx + (p.group.position.z - w.feet.z) * fz; if (ahead < -5 && me.place) { const bx = w.feet.x - fx * 2 - fz * side[k], bz = w.feet.z - fz * 2 + fx * side[k]; me.place([bx, bz], Math.atan2(-fx, -fz), w.land.height(bx, bz)); (p as unknown as { speed: number }).speed = w.speed; } const v = w.speed + (lead - ahead) * .7; if (v > .5) p.walkTo([[x, z]], Math.min(7, Math.max(1, v))).catch(() => {}); }); };
    const herd = (t.herd || []).map(id => this.zoo.get(id)).filter(a => !!a); let herdAt = 0; const drive = (dt: number) => { if ((herdAt -= dt) > 0) return; herdAt = .5; const to = this.marker.pos, dx = to.x - w.feet.x, dz = to.z - w.feet.z, L = Math.hypot(dx, dz) || 1, fx = dx / L, fz = dz / L; if (w.speed > .3) herd.forEach((a, k) => { const x = w.feet.x + fx * 3.2 - fz * (2.6 + k), z = w.feet.z + fz * 3.2 + fx * (2.6 + k), d = Math.hypot(a!.group.position.x - x, a!.group.position.z - z); if (d > .8) void a!.walkTo?.([[x, z]], Math.min(3.4, w.speed * .8 + d * .35)); }); };
    this.marker.kind = 'go'; this.marker.on = true; let i = 0;
    return this.until(dt => { n += dt; keep(dt); drive(dt); if (n > 6) this.hud.say(); while (i < pts.length && (Math.hypot(pts[i][0] - w.feet.x, pts[i][1] - w.feet.z) < 9 || Math.hypot(pts[i][0] - end.x, pts[i][1] - end.z) > Math.hypot(w.feet.x - end.x, w.feet.z - end.z))) i++; const q = i < pts.length ? new THREE.Vector3(pts[i][0], w.land.height(pts[i][0], pts[i][1]), pts[i][1]) : end; this.marker.pos.copy(q).y += 2; return w.dist(end) < (t.r ?? 4) ? undefined : wait; }).finally(() => { this.marker.on = false; w.pace = 1; this.hud.say(); }).then(async () => { if (b.to) await this.stage(b.to, 'walk'); });
  }

  /** Sheep come one at a time to the gap and stop at your staff; lift it, and each goes under and is counted. */
  private async count(b: Beat) {
    this.verb = 'Lift';
    const w = this.w, pen = this.g.shots[this.shot]?.pen, n = b.n || 7, start = b.s || 0; if (!pen || !w.things) return; const P = (a: At) => { const q = w.at(a, this.place); return [q.x, q.z] as [number, number]; }, from = P(pen.from), gate = P(pen.gate), out = P(pen.through), to = P(pen.to), L = Math.hypot(gate[0] - from[0], gate[1] - from[1]) || 1, fx = (gate[0] - from[0]) / L, fz = (gate[1] - from[1]) / L;
    for (const k of [...this.zoo.keys()]) if (k.startsWith('pen')) { this.zoo.get(k)!.group.removeFromParent(); this.zoo.delete(k); }
    const herd = Array.from({ length: n }, (_, i) => { const row = Math.floor(i / 2), side = (i % 2 ? .75 : -.75) + Math.sin(i * 5.1) * .3, x = from[0] - fx * row * 1.5 - fz * side, z = from[1] - fz * row * 1.5 + fx * side, a = w.things!.animal(i === n - 1 && pen.last ? pen.last : 'sheep', [x, z], Math.atan2(-fx, -fz)); a.group.position.y = w.land.height(x, z); this.zoo.set('pen' + i, a); return a; });
    const away = (a: typeof herd[0], q: [number, number]) => Math.hypot(a.group.position.x - q[0], a.group.position.z - q[1]);
    for (let i = 0; i < n; i++) {
      const a = herd[i]; void a.walkTo?.([gate], 1.5); for (let j = i + 1; j < Math.min(n, i + 4); j++) { const d = 1.1 * (j - i) + .9; void herd[j].walkTo?.([[gate[0] - fx * d - fz * (j % 2 ? .5 : -.5), gate[1] - fz * d + fx * (j % 2 ? .5 : -.5)]], 1.1); }
      let t = 0; this.hud.say(b.ask!, i ? String(start + i) : w.ctl.touch ? 'Tap as each one comes to the gap' : 'Press E as each one comes to the gap'); this.aim.kind = 'do'; this.aim.p = 0;
      await this.until(dt => { t += dt; const here = away(a, gate) < 1.1 || t > 8; this.aim.on = here; this.aim.pos.copy(a.group.position).y += .75; this.hud.aim(true, here); return here && w.ctl.use ? undefined : wait; }).finally(() => { this.aim.on = false; this.hud.aim(false); });
      if (b.sfx) this.snd.sfx('lamb', .55, i === n - 1 && pen.last ? 1.1 : .62 + Math.random() * .16); this.hud.say(b.ask!, String(start + i + 1)); const e: [number, number] = [to[0] + Math.sin(i * 2.4) * 2.2, to[1] + Math.cos(i * 2.4) * 1.8]; void a.walkTo?.([out, e], 1.7).then(() => a.pose(i % 3 ? 'graze' : 'stand')); await this.sleep(.45);
    }
    await this.sleep(.8); this.hud.say();
  }

  // Hands -----------------------------------------------------------------------------------------------------
  private async act(b: Beat) {
    this.verb = VERB[b.kind!] ?? 'Use'; const k = b.kind!, w = this.w, c = w.ctl, st = b.to ? this.g.shots[b.to] : undefined; if (k === 'row' && st?.travel) { this.journey = this.travel(b, st.travel); this.journey.catch(() => {}); return; }
    if (k === 'row' && this.S.id === 'jonah') this.verb = 'Row'; const mine = this.own?.act?.(b); if (mine) { this.journey = mine; mine.catch(() => {}); return; }
    const one = b.at ? this.spec(b.at) : null, targets = k === 'give' && b.spots?.length ? b.spots.map(s => this.spec(s.at)) : one && 'each' in one && one.each ? one.each.map(at => ({ ...one, at })) : [b.at ? this.spec(b.at) : this.own?.hint?.(k) ? { at: '#' + k as At, far: true } : { at: this.g.shots[this.shot]?.you?.at ?? [0, 0] as At, far: true }], hint = (this.own?.hint?.(k) ?? this.war?.hint(k) ?? HINT[k])?.[c.touch ? 1 : 0] || '', n = b.n || { pull: 4, row: 8, strike: 1, give: 1 }[k as 'pull'] || 1, secs = b.s || 3.2; let count = 0, p = 0, acc = 0, last = -9, snd = -9; const sfx = (g = 1) => { if (b.sfx) this.snd.sfx(b.sfx, g, .94 + Math.random() * .12); };
    for (let g = 0; g < (k === 'give' ? Math.max(1, Math.min(n, 5)) : 1); g++) {
      const sp = targets[g % targets.length], near = sp.r ?? 2.6; if (!sp.far) await this.goto(sp.at, b.ask!, near); this.hud.say(b.ask!, hint); this.aim.kind = 'do'; this.aim.on = true; this.aim.p = 0; let hide = 0;
      const hit = () => { count++; p = count / n; last = this.t; sfx(); this.war?.hit(k, count - 1); w.jolt(k === 'strike' ? .5 : .2); navigator.vibrate?.(k === 'strike' ? 40 : 15); };
      await this.until(dt => {
        const q = this.point(sp); this.aim.pos.copy(q); const off = w.off(q), d = w.head.distanceTo(q), ok = sp.far || d < near + 1.2; hide += dt; this.can = ok; this.hud.aim(true, off < .35);
        if (k === 'steady') { const good = off < (this.set.assist ? .4 : .22); p = Math.max(0, Math.min(1, p + (good ? dt / secs : -dt / secs * .3))); w.jolt((1 - p) * .25); if (b.sfx && this.t - snd > 1) { snd = this.t; sfx(.6); } }
        else if (k === 'hold' || k === 'pour' || k === 'blow') { if (c.held && ok) { p += dt / secs; if (this.t - snd > 2.6) { snd = this.t; sfx(); } } else p = Math.max(0, p - dt / secs * .3); }
        else if (k === 'rub') { if (c.held) acc += c.stroke; if (c.use) acc += .22; if (acc > .28 && ok) { acc = 0; p += .13; if (this.t - snd > .4) { snd = this.t; sfx(.8); } } }
        else if (k === 'give') { if (c.use && ok) { p = 1; this.war?.hit(k, count); count++; sfx(); } }
        else { if (k === 'pull' && c.held) { acc += Math.max(0, c.drag); if (acc > .2 && this.t - last > .25) { acc = 0; hit(); } } if (c.use && ok && count < n && this.t - last > .16) hit(); }
        this.war?.act(k, p, c.held && ok); this.aim.p = p; this.own?.hands?.(k, p); return p >= 1 ? undefined : wait;
      }).finally(() => { this.war?.done(k); this.can = false; this.aim.on = false; this.hud.aim(false); this.hud.say(); }); if (k === 'give') p = 0;
    }
    if (k === 'give') { this.carry(null); this.given.add(this.shot); }
    if (b.to) await this.stage(b.to, 'fade'); await this.sleep(.45);
  }
}
