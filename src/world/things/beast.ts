import * as THREE from 'three';
import { BONES, NB, PARENT, type Herd } from './rig';

// One animal: what it is doing, where its feet are, and the bones that follow from that. Feet are planted in the world; the body goes where they carry it.
export interface Nature { speed: number; run: number; stride: number; turn: number; lift: number; neck: [number, number, number]; earsUp: number; chew: number; size: [number, number]; side: number; }
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1), ID = Object.fromEntries(BONES.map((b, i) => [b, i])) as Record<string, number>;
const cl = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v)), sm = (v: number, a: number, b: number) => { const t = cl((v - a) / (b - a)); return t * t * (3 - 2 * t); }, mix = (a: number, b: number, t: number) => a + (b - a) * t, R = (a: number, b: number) => a + Math.random() * (b - a), ang = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const LEGS = [{ n: 'h', s: 'L', at: 0 }, { n: 'f', s: 'L', at: .25 }, { n: 'h', s: 'R', at: .5 }, { n: 'f', s: 'R', at: .75 }] as const;   // the order a walking animal lifts its feet
interface Leg { a: number; b: number; c: number; d: number; L1: number; L2: number; L3: number; d1: THREE.Vector3; d2: THREE.Vector3; d3: THREE.Vector3; home: THREE.Vector3; foot: THREE.Vector3; from: THREE.Vector3; to: THREE.Vector3; swing: number; dur: number; lift: number; front: boolean; at: number; flex: number; fold: THREE.Vector3 }
export type Mode = 'lie' | 'stand' | 'graze' | 'sleep' | 'held';
const t1 = V(), t2 = V(), t3 = V(), t4 = V(), q1 = Q(), q2 = Q(), pole = V(), M = new THREE.Matrix4();
class Ease { v = 0; u = 0; constructor(public to = 0, public k = 4) { this.v = to; } step(dt: number) { const a = this.k * this.k * (this.to - this.v) - 2 * this.k * this.u; this.u += a * dt; this.v += this.u * dt; return this.v; } }   // critically damped
export class Beast {
  group = new THREE.Group(); mode: Mode = 'stand'; row = 0; tint = new THREE.Color(1, 1, 1); size = 1; dead = false; dressed = false; indoor = false; private hadParent = false; private legs: Leg[] = []; private qs = Array.from({ length: NB }, Q); private ps = Array.from({ length: NB }, V); private scl = 1;
  private pos = V(); private yaw = 0; private last = V(); private lastYaw = 0; private v = 0; private w = 0; private phase = 0; private down = 0; private path: [number, number][] = []; private want = 0; private done: (() => void) | null = null;
  private graze = new Ease(0, 2.6); private gy = new Ease(0, 3); private gp = new Ease(0, 3); private curl = new Ease(0, 1.6); private bend = new Ease(0, 3); private roll = new Ease(0, 2); private pitch = new Ease(0, 5); private alertK = new Ease(0, 5);
  private target: THREE.Vector3 | null = null; private gaze = { yaw: 0, pitch: 0 }; private next = { look: R(0, 4), earL: R(0, 5), earR: R(0, 5), tail: R(0, 6), chew: R(0, 9), shift: R(2, 8), step: R(3, 9) }; private ear = [0, 0]; private tail = 0; private chewing = 0; private t = Math.random() * 100; private side = Math.random() < .5 ? 1 : -1; private g1 = 1; private gs = .6; private len = 1; private hurry = 1;
  still = 0; meet = true; private bow = 0; private stroll = 0; private t2 = 0;                                                  // still: 1 stops every small movement; meet: may look at and step aside from the player
  constructor(public herd: Herd, public nat: Nature, public height: (x: number, z: number) => number, public floor: (x: number, z: number) => number | undefined = () => undefined) {
    const S = herd.shape, r = S.rest; this.size = R(...nat.size); this.len = r[ID.chest].z - r[ID.hips].z; this.group.scale.setScalar(this.size);
    for (const l of LEGS) { const i = (k: number) => ID[l.n + k + l.s], a = i(1), b = i(2), c = i(3), d = i(4), e = t1.subVectors(r[b], r[a]).clone(), f = t1.subVectors(r[c], r[b]).clone(), g = t1.subVectors(r[d], r[c]).clone(), front = l.n === 'f', L2 = f.length(), L3 = g.length(), home = r[d].clone();
      const k = front ? V().set(r[a].x * .95, .04 * L2 + r[d].y * .35, r[a].z + L2 * .55) : V().set(r[a].x * 1.35, r[d].y * .45, r[a].z - L2 * .28);
      this.legs.push({ a, b, c, d, L1: e.length(), L2, L3, d1: e.normalize(), d2: f.normalize(), d3: g.normalize(), home, foot: V(), from: V(), to: V(), swing: 1, dur: .4, lift: 0, front, at: l.at, flex: 0, fold: k.add(t1.set(0, 0, front ? -L3 : L3)) }); }
    this.g1 = this.reach(0); this.gs = this.reach(1); this.plant();
  }
  /** How far the neck must bend for the muzzle to come to the ground, standing or lying. */
  private reach(lie: number) { const S = this.herd.shape, r = S.rest, dy = lie ? -(S.belly - .02) : 0, goal = (lie ? .07 : .02) * S.tips.top.y; let best = 1e9, at = 0; for (let g = 0; g < 2.4; g += .04) { this.qs[ID.chest].identity(); this.ps[ID.chest].copy(r[ID.chest]); this.ps[ID.chest].y += dy; this.neckChain(g, 0, 0, 0, 0); const y = t1.copy(S.tips.nose).sub(r[ID.head]).applyQuaternion(this.qs[ID.head]).add(this.ps[ID.head]).y; if (y < best - .003) { best = y; at = g; } if (y <= goal) break; } if (!lie) this.bow = cl(best - goal, 0, .2 * S.tips.top.y); return at; }
  private child(i: number, q: THREE.Quaternion) { const p = PARENT[i], r = this.herd.shape.rest; this.ps[i].subVectors(r[i], r[p]).applyQuaternion(this.qs[p]).add(this.ps[p]); this.qs[i].copy(this.qs[p]).multiply(q); }
  private neckChain(g: number, yaw: number, pitch: number, tilt: number, head: number) { const n = this.nat.neck, e = q1; for (let k = 0; k < 3; k++) { e.setFromAxisAngle(Y, yaw * [.34, .34, .32][k]); e.multiply(q2.setFromAxisAngle(X, g * n[k] + pitch * [.12, .28, .6][k] + (k === 2 ? head : 0))); if (k === 2) e.multiply(q2.setFromAxisAngle(Z, tilt)); this.child(ID.neck1 + k, e); } }
  private plant() { this.pos.copy(this.group.position); this.yaw = this.group.rotation.y; for (const l of this.legs) { this.home(l, 0, l.foot); l.swing = 1; l.flex = l.lift = 0; } this.last.copy(this.group.position); this.lastYaw = this.yaw; this.v = this.w = 0; }
  private gnd(x: number, z: number) { return this.indoor ? this.pos.y : this.height(x, z); }
  /** Where a foot belongs under the body, `ahead` seconds from now, in the world. */
  private home(l: Leg, ahead: number, out: THREE.Vector3) { const y = this.yaw + this.w * ahead, a = this.yaw + this.w * ahead * .5, s = Math.sin(y), c = Math.cos(y), k = this.size, x = this.pos.x + Math.sin(a) * this.v * ahead + (l.home.x * c + l.home.z * s) * k, z = this.pos.z + Math.cos(a) * this.v * ahead + (-l.home.x * s + l.home.z * c) * k; return out.set(x, this.gnd(x, z), z); }
  pose(p: string) { const m = (['lie', 'graze', 'sleep', 'held'].includes(p) ? p : 'stand') as Mode; if (this.last.lengthSq() === 0 && !this.hadParent) { this.down = m === 'lie' || m === 'sleep' || m === 'held' ? 1 : 0; this.curl.v = m === 'sleep' ? 1 : 0; } this.mode = m; }
  settle(p: Mode) { this.mode = p; this.down = p === 'lie' || p === 'sleep' || p === 'held' ? 1 : 0; this.curl.v = this.curl.to = p === 'sleep' ? 1 : 0; this.graze.v = p === 'graze' ? 1 : 0; }
  /** Where a rider's feet-level origin is, `h` up and `back` along the spine, carried by the moving back. Fills the world place and lean. */
  seat(h: number, back: number, p: THREE.Vector3, q: THREE.Quaternion) { const r = this.herd.shape.rest[0], g = this.group; q.copy(g.quaternion).multiply(this.qs[0]); return p.set(0, h / this.size, back / this.size).sub(r).applyQuaternion(this.qs[0]).add(this.ps[0]).multiplyScalar(this.size).applyQuaternion(g.quaternion).add(g.position); }
  /** The swing of the walk, 0 to 1 round one stride, and how fully it walks. */
  get gait(): [number, number] { return [this.phase, cl(this.v / this.nat.speed)]; }
  look(t: THREE.Vector3 | null) { this.target = t ? t.clone() : null; }
  get lying() { return this.down; }
  get walking() { return this.path.length > 0; }
  walkTo(p: [number, number][], speed?: number) { this.done?.(); this.path = p.map(q => [...q] as [number, number]); this.want = speed ?? this.nat.speed; if (this.mode !== 'stand') this.mode = 'stand'; return new Promise<void>(r => { this.done = r; }); }
  halt() { this.path = []; this.done?.(); this.done = null; }
  /** A start: head up, ears forward, everything else stops. */
  startle(on: boolean) { this.alertK.to = on ? 1 : 0; if (on) { this.next.look = R(3, 6); this.chewing = 0; } }
  update(dt: number, player: THREE.Vector3 | null, near: boolean) {
    this.t += dt; const g = this.group, S = this.herd.shape, r = S.rest, nat = this.nat; let top: THREE.Object3D = g; while (top.parent) top = top.parent; if ((top as THREE.Scene).isScene) this.hadParent = true; else if (this.hadParent) { this.dead = true; return; }
    if (g.position.distanceToSquared(this.last) > 1e-6 || Math.abs(ang(g.rotation.y - this.lastYaw)) > 1e-4) { const y = this.floor(g.position.x, g.position.z); if (y !== undefined && Math.abs(g.position.y - y) < .6) g.position.y = y; this.indoor = y !== undefined || Math.abs(g.position.y - this.height(g.position.x, g.position.z)) > .12; this.plant(); }
    const held = this.mode === 'held', still = Math.max(this.still, this.alertK.v), down = this.mode === 'lie' || this.mode === 'sleep' || held;
    // --- getting down and up, then going along the path
    this.down = cl(this.down + (down ? dt / 2.6 : -dt / (this.alertK.to ? 1.2 : 1.9))); const lf = sm(this.down, 0, .5), lh = sm(this.down, .42, 1);
    let sp = 0, turn = 0;
    if (this.path.length && this.down < .02 && this.graze.v < .5) {
      const [x, z] = this.path[0], dx = x - this.pos.x, dz = z - this.pos.z, d = Math.hypot(dx, dz), lastP = this.path.length === 1;
      if (d < (lastP ? .12 : .6) * Math.max(1, this.len)) { this.path.shift(); if (!this.path.length) { this.done?.(); this.done = null; } } else { const e = ang(Math.atan2(dx, dz) - this.yaw); turn = cl(e * 2.4, -nat.turn, nat.turn); sp = this.want * cl(1.15 - Math.abs(e) * .75, .12, 1); if (lastP) sp = Math.min(sp, .15 + d * 1.6); }
    }
    this.v += cl(sp - this.v, -dt * 2.6, dt * (this.want > nat.run ? 4 : 1.5)); this.w += (turn * cl(this.v / .25 + .15) - this.w) * (1 - Math.exp(-dt * 6)); if (!sp && this.v < .02) this.v = 0;
    const L = S.tips.top.y * this.size, run = this.v > nat.run, T = this.v > .02 ? cl(nat.stride * L * (run ? .8 : mix(.7, 1, sm(this.v / nat.speed, .3, 1.3))) / Math.max(this.v, .2), .34, 2.4) : 1.2, duty = run ? .46 : mix(.68, .58, sm(this.v / nat.speed, .6, 1.8)), move = this.v > .03;
    if (move) { this.yaw += this.w * dt; this.pos.x += Math.sin(this.yaw) * this.v * dt; this.pos.z += Math.cos(this.yaw) * this.v * dt; this.phase = (this.phase + dt / T) % 1; }
    if (!this.indoor && !held) { let y = 0; for (const [a, b] of [[0, 0], [.5, 0], [-.5, 0]]) y += this.height(this.pos.x + Math.sin(this.yaw) * a * this.len, this.pos.z + Math.cos(this.yaw) * a * this.len) + b; this.pos.y += (y / 3 - this.pos.y) * (near && this.t > 0 ? 1 - Math.exp(-dt * 10) : 1); if (Math.abs(this.pos.y - y / 3) > .5) this.pos.y = y / 3; }
    if (!held) { g.position.copy(this.pos); g.rotation.y = this.yaw; } this.last.copy(g.position); this.lastYaw = g.rotation.y;
    // --- feet
    const idle = this.legs.every(l => l.swing >= 1); let worst: Leg | null = null, bad = .09 * L;
    for (const l of this.legs) {
      const at = run ? (l.front ? (l.a === ID.f1L ? .5 : 0) : (l.a === ID.h1L ? 0 : .5)) : l.at, ph = (this.phase + 1 - at) % 1;
      if (move && this.down < .1) { if (ph >= duty && l.swing >= 1) { l.from.copy(l.foot); l.swing = 0; l.dur = (1 - duty) * T; } if (l.swing < 1) this.home(l, (1 - l.swing) * l.dur + duty * T * (run ? .46 : l.front ? .47 : .60), l.to); }
      else if (l.swing >= 1 && this.down < .5) { const e = this.home(l, 0, t1).distanceTo(l.foot); if (e > bad) { bad = e; worst = l; } }
      else if (this.down >= .5) { this.home(l, 0, l.foot); l.swing = 1; }
      if (l.swing < 1) { l.swing = Math.min(1, l.swing + dt / l.dur); const s = l.swing, e = s * s * (3 - 2 * s); l.foot.lerpVectors(l.from, l.to, e); l.foot.y = this.gnd(l.foot.x, l.foot.z); l.lift = Math.sin(Math.PI * Math.pow(s, .8)) * nat.lift * L * (run ? 1.5 : 1) * cl(.35 + this.v); l.flex = Math.sin(Math.PI * Math.pow(s, .75)) * cl(.3 + this.v * .9, 0, run ? 1.35 : 1); } else l.lift = l.flex = 0;
    }
    if (idle && worst) { worst.from.copy(worst.foot); this.home(worst, 0, worst.to); worst.swing = 0; worst.dur = .42; }
    if (!near && !move) { /* far and standing: bones are refreshed by the caller only now and then */ }
    // --- small habits
    const n = this.next, tk = (k: keyof typeof n, a: number, b: number) => { if ((n[k] -= dt) > 0) return false; n[k] = R(a, b); return true; }, asleep = this.mode === 'sleep' && this.alertK.v < .3;
    if (tk('look', 2.5, asleep ? 20 : 9)) this.gaze = asleep ? { yaw: 0, pitch: 0 } : { yaw: R(-1, 1) * (this.graze.to ? .35 : .95), pitch: R(-.22, .16) }; if (tk('earL', .8, asleep ? 14 : 6)) this.ear[0] = 1; if (tk('earR', .8, asleep ? 14 : 6)) this.ear[1] = 1; if (tk('tail', 2, 11)) this.tail = 1;
    if (tk('chew', 14, 34) && !asleep) this.chewing = R(8, 20); this.chewing -= dt; this.ear[0] *= Math.exp(-dt * 5.5); this.ear[1] *= Math.exp(-dt * 5.5); this.tail *= Math.exp(-dt * 1.7);
    if (tk('shift', 5, 14)) this.roll.to = R(-.02, .02);
    if (this.mode === 'graze' && !this.path.length && !this.indoor && tk('step', 4, 11) && this.graze.v > .8) { this.w = R(-.3, .3); this.stroll = R(.5, 1.1); } if (this.stroll > 0) { this.stroll -= dt; this.v = Math.max(this.v, Math.min(.16, this.v + dt * .5)); }
    this.graze.to = this.mode === 'graze' && !this.path.length && this.alertK.to < .5 ? 1 : 0; this.curl.to = asleep ? 1 : 0;
    let ty = this.gaze.yaw, tp = this.gaze.pitch; const aim = this.target ?? (this.meet && player && !asleep && this.graze.to < .5 && g.position.distanceTo(player) < 3.2 ? player : null);
    if (aim && !held) { t1.copy(aim).sub(g.position); const d = Math.hypot(t1.x, t1.z); ty = cl(ang(Math.atan2(t1.x, t1.z) - this.yaw), -1.7, 1.7); tp = cl(-Math.atan2(t1.y - r[ID.head].y * this.size * (down ? .6 : 1), d), -.7, .6); } else if (held) { ty = this.gaze.yaw * .6; tp = this.gaze.pitch * .5; } else if (this.path.length) { ty *= .35; tp = .05; }
    this.gy.k = still > .4 ? 7 : 3; this.gp.k = this.gy.k; this.gy.to = ty * (1 - this.curl.v); this.gp.to = tp * (1 - this.curl.v); const gr = this.graze.step(dt), cu = this.curl.step(dt), al = this.alertK.step(dt), ya = this.gy.step(dt), pi = this.gp.step(dt), ro = this.roll.step(dt); this.bend.to = cl(this.w * .28 + (still < .5 ? ya * .06 : 0), -.35, .35); const be = this.bend.step(dt);
    // --- body
    let ro2 = 0; const wave = this.phase * Math.PI * 2, go = cl(this.v / nat.speed, 0, 1.4), drop = (S.belly - .035 * S.tips.top.y * .5) * 1, breath = Math.sin(this.t * (asleep ? 1.25 : 1.9)) * .5 + .5; let slope = 0; if (!this.indoor && !held) { const s = Math.sin(this.yaw) * this.len * .5, c = Math.cos(this.yaw) * this.len * .5; slope = Math.atan2(this.height(this.pos.x - s, this.pos.z - c) - this.height(this.pos.x + s, this.pos.z + c), this.len); } this.pitch.to = slope; const sl = near ? this.pitch.step(dt) : (this.pitch.v = slope);
    if (held) { const sh = Math.max(0, 1 - this.t2 / 14) * .0022 * (Math.sin(this.t * 1.3) > -.2 ? 1 : .2); this.t2 += dt; ro2 = Math.sin(this.t * 58) * sh * 9; } const yc = -drop * lf - this.bow * gr * (1 - lf), yh = -drop * lh, bob = (run ? Math.abs(Math.sin(wave)) * .03 - .015 : Math.cos(wave * 2) * .009) * go * S.tips.top.y - (run ? .012 : .020) * go * S.tips.top.y; const B0 = this.ps[0].copy(r[0]); B0.y += (yc + yh) / 2 + bob + breath * .004 * lf * S.tips.top.y; B0.x += Math.sin(wave) * .012 * go * S.tips.top.y + ro * .3 * (1 - lh);
    this.qs[0].setFromAxisAngle(X, sl + Math.atan2(yh - yc, this.len * 1.25) + Math.sin(wave * 2 + .7) * .012 * go).multiply(q1.setFromAxisAngle(Z, ro + ro2 + Math.sin(wave) * .022 * go + this.side * .10 * lh * nat.side));
    this.child(ID.hips, q1.setFromAxisAngle(Y, -be * .6 + Math.sin(wave) * .03 * go - this.side * .16 * lh * nat.side)); this.child(ID.chest, q1.setFromAxisAngle(Y, be * .6 - Math.sin(wave) * .02 * go));
    const c2 = cu * this.side, nib = gr * Math.sin(this.t * 7.5) * .035 * (Math.sin(this.t * .9) > -.3 ? 1 : 0), nod = Math.sin(wave * 2 + .4) * (run ? .03 : .055) * go, reachOut = (run ? .05 : .10) * go + nod * .8;
    this.neckChain(gr * this.g1 + cu * this.gs * 1.02 - al * .10 + (held ? .12 : 0) + reachOut * (1 - gr), ya + c2 * 1.75, pi + nod, ya * .10 + c2 * .18, nib - al * .06 + cu * .1);
    const ch = this.chewing > 0 && still < .3 && !asleep || gr > .8 && Math.sin(this.t * .9) > -.3 ? nat.chew : 0, cp = this.t * 8; this.child(ID.jaw, q1.setFromAxisAngle(X, Math.max(0, Math.sin(cp)) * .11 * ch).multiply(q2.setFromAxisAngle(Y, Math.cos(cp) * .06 * ch)));
    for (const [i, s] of [[ID.earL, 1], [ID.earR, -1]] as const) { const f = this.ear[s > 0 ? 0 : 1], fl = f > .02 ? Math.sin(f * 21) * f : 0; this.child(i, q1.setFromAxisAngle(Y, s * (-.35 * al - .5 * fl)).multiply(q2.setFromAxisAngle(Z, s * (fl * .45 + al * .16 * nat.earsUp - cu * .25 + Math.sin(this.t * .7 + s) * .04)))); }
    const tw = Math.sin(this.t * 9) * this.tail; this.child(ID.tail1, q1.setFromAxisAngle(Y, tw * .35 + Math.sin(wave) * .08 * go).multiply(q2.setFromAxisAngle(X, -this.tail * .15 - lh * .35))); this.child(ID.tail2, q1.setFromAxisAngle(Y, tw * .6 + Math.sin(wave - .8) * .12 * go).multiply(q2.setFromAxisAngle(X, lh * .2)));
    // --- legs: where the foot is fixes the cannon bone, and the two bones above it are solved from there
    const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw), k = 1 / this.size;
    for (const l of this.legs) {
      const H = this.ps[l.a], par = this.qs[PARENT[l.a]]; this.ps[l.a].subVectors(r[l.a], r[PARENT[l.a]]).applyQuaternion(par).add(this.ps[PARENT[l.a]]); const f = l.front ? lf : lh, F = t1;
      if (held) F.copy(l.home); else { const dx = l.foot.x - g.position.x, dz = l.foot.z - g.position.z; F.set((dx * cy - dz * sy) * k, (l.foot.y - g.position.y + l.lift) * k + l.home.y, (dx * sy + dz * cy) * k); }
      const th = Math.atan2(F.z - H.z, H.y - F.y) - Math.atan2(l.home.z - r[l.a].z, r[l.a].y - l.home.y), rest = Math.atan2(l.d3.z, -l.d3.y), foldA = l.front ? 1.5 + rest : -1.42 + rest; F.x = mix(F.x, l.fold.x, f); F.y = mix(F.y, l.fold.y, f) + Math.sin(f * Math.PI) * .06 * S.tips.top.y; F.z = mix(F.z, l.fold.z + (l.front ? 0 : this.side * (l.a === ID.h1L ? 1 : -1) * .05 * S.tips.top.y), f);
      let al2 = mix(-th * (l.front ? 1 : .62) + l.flex * (l.front ? .78 : .5), foldA, f); const c = t2, K = t3, D = t4, m = (l.L1 + l.L2) * .997, soft = m * .955, bend = (a: number) => { c.copy(l.d3).applyQuaternion(q1.setFromAxisAngle(X, a)); K.copy(F).addScaledVector(c, -l.L3); return D.subVectors(K, H).length(); }; let d = bend(al2);
      if (d > soft && f < .02 && !held) {                                        // a foot at the end of its step: first the cannon bone falls into line with the leg, then the shoulder (or the hip) glides after it
        let a0 = al2, a1 = rest - Math.atan2(F.z - H.z, H.y - F.y); if (bend(a1) < soft) { for (let i = 0; i < 6; i++) { const a = (a0 + a1) / 2; if (bend(a) > soft) a0 = a; else a1 = a; } } al2 = a1; d = bend(al2);
        if (d > m) { const g = Math.min(d - m, (l.front ? .062 : .035) * S.tips.top.y); H.addScaledVector(D, g / d); d = bend(al2); }
      }
      const lo = Math.abs(l.L1 - l.L2) * 1.04; if (d > m) { D.multiplyScalar(m / d); d = m; } else if (d < lo) { D.multiplyScalar(lo / Math.max(d, 1e-5)); d = lo; } D.divideScalar(d);
      pole.set(l.a % 2 ? .02 : -.02, 0, l.front ? -1 : 1).addScaledVector(D, -D.z * (l.front ? -1 : 1)).normalize(); const ca = cl((l.L1 * l.L1 + d * d - l.L2 * l.L2) / (2 * l.L1 * d), -1, 1), sa = Math.sqrt(1 - ca * ca); const e = t1.copy(D).multiplyScalar(ca).addScaledVector(pole, sa); this.qs[l.a].setFromUnitVectors(l.d1, e);
      this.ps[l.b].copy(H).addScaledVector(e, l.L1); const kn = t3.copy(H).addScaledVector(D, d); e.subVectors(kn, this.ps[l.b]).normalize(); this.qs[l.b].setFromUnitVectors(l.d2, e); this.ps[l.c].copy(kn); this.qs[l.c].setFromUnitVectors(l.d3, c); this.ps[l.d].copy(kn).addScaledVector(c, l.L3); this.qs[l.d].setFromAxisAngle(X, mix(sl * .8 + l.flex * (l.front ? 1.1 : .9), l.front ? 1.9 : -.3, f));
    }
    // --- into the texture: rotation about each joint, with the ribs swelling a little
    const o = this.row * NB * 12, data = this.herd.data; for (let i = 0; i < NB; i++) { const w = i === 0 || i === 2 ? 1 + breath * .016 : 1; M.makeRotationFromQuaternion(this.qs[i]); const m = M.elements, p = this.ps[i], b = r[i], j = o + i * 12; for (let q = 0; q < 3; q++) { const a0 = m[q] * w, a1 = m[q + 4] * w, a2 = m[q + 8]; data[j + q * 4] = a0; data[j + q * 4 + 1] = a1; data[j + q * 4 + 2] = a2; data[j + q * 4 + 3] = (q === 0 ? p.x : q === 1 ? p.y : p.z) - a0 * b.x - a1 * b.y - a2 * b.z; } }
  }
}
