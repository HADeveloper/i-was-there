/** Moves one body: poses, balance, a walk whose feet stay where they land, hands that reach, a robe that follows both legs, a head and eyes that look. */
import * as THREE from 'three';
import type { Person, Pose } from '../types';
import { shape, type Carry, type Dims, type Hand, type Shape } from './poses';
import type { FaceDrive } from './face';

const V = THREE.Vector3, Q = THREE.Quaternion;
const X = new V(1, 0, 0), Y = new V(0, 1, 0);
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v)), lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const ease = (t: number) => { t = clamp(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10); };
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), damp = (a: number, b: number, r: number, dt: number) => a + (b - a) * (1 - Math.exp(-r * dt));
const e0 = new THREE.Euler(), m0 = new THREE.Matrix4(), q0 = new Q(), q1 = new Q(), a0 = new V(), a1 = new V(), a2 = new V(), a3 = new V();
const euler = (p: number, y: number, r: number, out = new Q()) => out.setFromEuler(e0.set(p, y, r, 'YXZ'));
const mix = (a: number[], b: number[], k: number) => a.map((v, i) => v + (b[i]! - v) * k);
const SK = 8;
/** How friendly a face is at rest. Most people are glad to see a child; Herod is not. */
const WARM: Record<string, number> = { herod: 0, guard: 0, imma: 0, captain: -.35, jonah: -.12 }, WIDE: Record<string, number> = { imma: .15 };   // a portrait that already smiles needs no more of it

/** Rotation that carries a rest direction and hinge on to new ones. */
function basis(d: THREE.Vector3, n: THREE.Vector3, out: THREE.Quaternion) {
  a2.crossVectors(d, n).normalize(); a3.crossVectors(d, a2).normalize(); m0.makeBasis(d, a2, a3); return out.setFromRotationMatrix(m0);
}
function twoBone(S: THREE.Vector3, T: THREE.Vector3, l1: number, l2: number, pole: THREE.Vector3, mid: THREE.Vector3, end: THREE.Vector3) {
  const dir = a0.subVectors(T, S); const D = clamp(dir.length(), Math.abs(l1 - l2) + .02, (l1 + l2) * .9985); dir.normalize();
  const a = (l1 * l1 - l2 * l2 + D * D) / (2 * D), h = Math.sqrt(Math.max(0, l1 * l1 - a * a));
  const p = a1.copy(pole).addScaledVector(dir, -pole.dot(dir)); if (p.lengthSq() < 1e-6) p.set(0, 0, 1).addScaledVector(dir, -dir.z); p.normalize();
  mid.copy(S).addScaledVector(dir, a).addScaledVector(p, h); end.copy(S).addScaledVector(dir, D);
}

interface Foot { x: number; z: number; yaw: number; fx: number; fz: number; fyaw: number; u: number; swing: boolean; lift: number; pitch: number }
type G = { t: number; dur: number; name: string; amp: number; side: number };
type Snap = { s: Shape; hL: THREE.Vector3; hR: THREE.Vector3 };

export class Rig implements Person {
  group = new THREE.Group(); model = new THREE.Group(); id: string;
  /** Empty nodes in the palms for things to hold. */
  hands: { L: THREE.Object3D; R: THREE.Object3D };
  /** Swaps the near body for the far one. */
  detail: (() => void) | null = null;
  mouthOpen = 0; energy = 0; lit = 0; near = 99;
  private b = new Map<string, THREE.Bone>(); private rest = new Map<string, THREE.Vector3>(); private q = new Map<string, THREE.Quaternion>(); private p = new Map<string, THREE.Vector3>(); private par = new Map<string, string>();
  readonly d: Dims; private cur: Pose = 'stand'; private snap: Snap | null = null; private k = 1; private kd = 1; private last!: Shape; private hC = { L: new V(), R: new V() };
  private foot: Record<'L' | 'R', Foot>; private yaw: number; private yawGoal: number | null = null; private yawV = 0; private x: number; private z: number; private y = 0; private fixedY: number | undefined;
  private path: THREE.Vector2[] | null = null; private done: (() => void) | null = null; private speed = 0; private goSpeed = 1.1; private phase = 0; private walkK = 0; private startWait = 0; private vx = 0; private vz = 0;
  private lookAt: THREE.Vector3 | null = null; private faceAt: THREE.Vector3 | null = null; private hy = 0; private hp = 0; private hvy = 0; private hvp = 0; private ex = 0; private ey = 0; private sac = 0; private sx = 0; private sy = 0; private away = 0; private awayT = 3; private awayY = 0; private awayP = 0;
  private g: G[] = []; private talkT = 0; private talkI = 0; private blinkT = 2; private blink = 0; private say = 0; private seed: number; private t: number; private skT: THREE.Vector3[] = []; private skip = false; private first = true; private smile = 0;

  constructor(id: string, root: THREE.Bone, at: [number, number], yaw: number, private groundAt: (x: number, z: number, y: number) => number, y: number | undefined, public faceDrive: FaceDrive | null, private onLight: (v: number) => void, robeR: [number, number]) {
    this.id = id; this.y = y ?? 0; this.seed = [...id].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 997, 7) / 997 + Math.abs(at[0] * .37 + at[1] * .73) % 1; this.t = this.seed * 40;
    this.group.name = id; this.group.add(this.model); this.model.rotation.y = Math.PI;
    root.updateWorldMatrix(true, true);
    const walk = (o: THREE.Object3D, base: THREE.Vector3, parent: string) => { const w = base.clone().add(o.position); this.b.set(o.name, o as THREE.Bone); this.rest.set(o.name, w); this.q.set(o.name, new Q()); this.p.set(o.name, w.clone()); this.par.set(o.name, parent); for (const c of o.children) walk(c, w, o.name); };
    walk(root, new V(), '');
    const r = (n: string) => this.rest.get(n)!, len = (a: string, b: string) => r(a).distanceTo(r(b));
    this.d = { hip: r('hips').y, hipX: r('thighL').x, hipZ: r('hips').z, thigh: len('thighL', 'shinL'), shin: len('shinL', 'footL'), ankle: r('footL').y, arm: len('armL', 'foreL') + len('foreL', 'handL'), shoulder: r('armL').x, robe: robeR[1], robeHip: robeR[0], k: (r('hips').y) / .92 };
    this.x = at[0]; this.z = at[1]; this.yaw = yaw; this.fixedY = y; this.y = y ?? this.ground(at[0], at[1]);
    const f = (): Foot => ({ x: 0, z: 0, yaw: 0, fx: 0, fz: 0, fyaw: 0, u: 1, swing: false, lift: 0, pitch: 0 }); this.foot = { L: f(), R: f() };
    this.hands = { L: new THREE.Object3D(), R: new THREE.Object3D() };
    for (const s of ['L', 'R'] as const) { const k = r('fing' + s).clone().sub(r('hand' + s)); this.hands[s].position.copy(k.multiplyScalar(1.05)); this.b.get('hand' + s)!.add(this.hands[s]); }
    for (let i = 0; i < SK * 2; i++) this.skT.push(new V());
    this.last = shape('stand', this.d, this.t, this.seed, this.id); this.plant(); this.update(0, 0, null);
  }

  // ---- what the director asks for
  /** 'cradle', 'sit_cradle' and 'write' also bring what is carried, and take it away again with the next pose. */
  pose(p: Pose | Carry, seconds = 1.1) { if (p === this.cur && this.k >= 1) return; this.carry(p); this.snap = { s: this.last, hL: this.hC.L.clone(), hR: this.hC.R.clone() }; this.cur = p as Pose; this.k = seconds <= 0 ? 1 : 0; this.kd = Math.max(.01, seconds); if (seconds <= 0) { this.snap = null; this.first = true; } }
  get posing() { return this.cur; }
  /** Makes a thing to carry; given by whoever made this body. */
  bring: ((what: 'babe' | 'tablet' | 'stylus') => THREE.Object3D) | null = null; private load: THREE.Object3D[] = []; private loaded = '';
  private get cradling() { return (this.cur as string) === 'cradle' || (this.cur as string) === 'sit_cradle'; } private get seated() { return this.cur === 'sit' || (this.cur as string) === 'sit_cradle'; }
  private carry(p: string) {
    const what = p === 'cradle' || p === 'sit_cradle' ? 'babe' : p === 'write' ? 'tablet' : ''; if (what === this.loaded) return; for (const o of this.load) o.removeFromParent(); this.load = []; this.loaded = what; if (!what || !this.bring) return;
    const c = this.rest.get('chest')!, sh = this.rest.get('armL')!, a = this.d.arm, put = (o: THREE.Object3D, x: number, y: number, z: number, head: THREE.Vector3, face: THREE.Vector3) => { const Z = head.normalize().negate(), X_ = new V().crossVectors(face, Z).normalize(); o.position.set(x, sh.y - c.y + y * a, z * a); o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X_, new V().crossVectors(Z, X_), Z)); this.b.get('chest')!.add(o); this.load.push(o); };
    if (what === 'babe') { this.child(0); put(this.bring('babe'), -.005, -.52, .37, new V(1, .30, -.05), new V(-.2, 1, .34)); }
    else { put(this.bring('tablet'), .0, -.47, .60, new V(0, .55, 1), new V(0, 1, -.55)); const s = this.bring('stylus'); this.hands.R.add(s); this.load.push(s); }
  }
  walkTo(path: [number, number][], speed = 1.1) {
    this.done?.(); this.path = path.map(p => new THREE.Vector2(p[0], p[1])); this.goSpeed = speed; this.fixedY = undefined; this.faceAt = null; this.yawGoal = null;
    if (this.cur !== 'stand' && this.cur !== 'hold' && (this.cur as string) !== 'cradle') { this.startWait = this.cur === 'lie' || this.cur === 'bow' ? 1.7 : this.cur === 'awe' || this.cur === 'lean_staff' ? .4 : 1.1; this.pose('stand', this.startWait + .25); }
    return new Promise<void>(r => { this.done = r; });
  }
  face(target: THREE.Vector3 | number | null) { this.faceAt = target instanceof V ? target : null; this.yawGoal = typeof target === 'number' ? target : null; this.lookAt = this.faceAt; }
  look(target: THREE.Vector3 | null) { this.lookAt = target; }
  mouth(open: number) { this.mouthOpen = clamp(open, 0, 1); }
  gesture(name: Parameters<Person['gesture']>[0]) { const dur = { nod: 1.1, shake: 1.5, point: 2.4, beckon: 2.2, laugh: 2.4, shrug: 1.7, open_hands: 2.2 }[name]; this.g = this.g.filter(g => g.name === 'nod' || g.name === 'shake'); this.g.push({ t: 0, dur, name, amp: 1, side: -1 }); }
  light(level: number) { this.lit = level; this.onLight(level); }
  /** Puts them somewhere at once, without walking. */
  place(at: [number, number], yaw: number, y?: number) { this.x = at[0]; this.z = at[1]; this.yaw = yaw; this.fixedY = y; this.y = y ?? this.ground(at[0], at[1]); this.path = null; this.done?.(); this.done = null; this.speed = 0; this.first = true; }
  get pos() { return this.group.position; }

  private ground(x: number, z: number) { return this.groundAt(x, z, this.y); }
  /** In the air: toes down, a slow rise and fall. */
  private get aloft() { return this.id === 'angel' && this.fixedY !== undefined && this.fixedY - this.groundAt(this.x, this.z, this.fixedY) > .25; }

  // ---- frames of reference
  private toWorld(mx: number, mz: number) { const f = this.yaw + Math.PI, c = Math.cos(f), s = Math.sin(f); return [this.x + mx * c + mz * s, this.z - mx * s + mz * c] as const; }
  private toModel(wx: number, wz: number) { const f = this.yaw + Math.PI, c = Math.cos(f), s = Math.sin(f), dx = wx - this.x, dz = wz - this.z; return [dx * c - dz * s, dx * s + dz * c] as const; }
  private plant() { for (const s of ['L', 'R'] as const) { const k = this.last['foot' + s as 'footL'], [x, z] = this.toWorld(k[0]!, k[2]!); Object.assign(this.foot[s], { x, z, yaw: this.yaw + k[4]!, swing: false, u: 1, lift: 0, pitch: 0 }); } }

  private travel(dt: number) {
    let want = 0;
    if (this.path) {
      if (this.startWait > 0) this.startWait -= dt;
      else {
        const p = this.path; while (p.length > 1 && Math.hypot(p[0]!.x - this.x, p[0]!.y - this.z) < .45) p.shift();
        const dx = p[0]!.x - this.x, dz = p[0]!.y - this.z, dist = Math.hypot(dx, dz), ya = Math.atan2(-dx, -dz), off = wrap(ya - this.yaw);
        let left = dist; for (let i = 1; i < p.length; i++) left += p[i]!.distanceTo(p[i - 1]!);
        if (dist > .06) { const r = clamp(off * 4, -2.6, 2.6); this.yawV = damp(this.yawV, r, 9, dt); this.yaw += this.yawV * dt; }
        want = Math.min(this.goSpeed, Math.sqrt(2 * 1.1 * Math.max(0, left)) + .05) * clamp(1.25 - Math.abs(off) * .9, .04, 1);
        if (left < .06 || (p.length === 1 && left < .3 && Math.abs(off) > 1.2)) { this.path = null; want = 0; const d = this.done; this.done = null; d?.(); }
      }
    } else {
      if (this.faceAt) { const dx = this.faceAt.x - this.x, dz = this.faceAt.z - this.z; if (dx * dx + dz * dz > .04) { const g = Math.atan2(-dx, -dz); if (Math.abs(wrap(g - this.yaw)) > (this.yawGoal === null ? .5 : .05)) this.yawGoal = g; } }
      const off = this.yawGoal === null ? 0 : wrap(this.yawGoal - this.yaw); this.yawV = damp(this.yawV, clamp(off * 3, -2.2, 2.2), 7, dt); this.yaw += this.yawV * dt; if (this.yawGoal !== null && Math.abs(off) < .02) { if (this.faceAt) this.yawGoal = null; }
    }
    this.speed = want > this.speed ? Math.min(want, this.speed + (this.goSpeed > 2.5 ? 5 : 1.5) * dt) : Math.max(want, this.speed - 2.6 * dt); if (!this.path && this.speed < .03) this.speed = 0;
    this.vx = -Math.sin(this.yaw) * this.speed; this.vz = -Math.cos(this.yaw) * this.speed; this.x += this.vx * dt; this.z += this.vz * dt;
    this.walkK = damp(this.walkK, this.speed > .08 ? clamp(this.speed / .8, .25, 1.25) : 0, this.speed > .08 ? 6 : 5, dt);
    const g = this.fixedY ?? this.ground(this.x, this.z); this.y = this.first ? g : damp(this.y, g, 14, dt);
  }

  private feet(s: Shape, dt: number) {
    const moving = this.speed > .08, cyc = clamp(1.32 - .2 * this.speed, .72, 1.4), st = clamp(.62 - .13 * (this.speed - 1.3), .3, .62); if (moving) this.phase = (this.phase + dt / cyc) % 1;
    for (const k of ['L', 'R'] as const) {
      const f = this.foot[k], want = s['foot' + k as 'footL'], lat = k === 'L' ? 1 : -1;
      if (moving) {
        const ph = (this.phase + (k === 'L' ? 0 : .5)) % 1;
        if (ph < st) { if (f.swing || f.u < 1) { f.swing = false; f.u = 1; } f.lift = 0; f.pitch = ph < .1 ? -.24 * (1 - ph / .1) : ph > .36 ? .62 * ease((ph - .36) / (st - .36)) : 0; }
        else {
          const u = (ph - st) / (1 - st); if (!f.swing) { f.swing = true; f.fx = f.x; f.fz = f.z; f.fyaw = f.yaw; }
          const ahead = (1 - u) * (1 - st) * cyc + st * cyc * .5, r = this.toWorld(lat * this.d.hipX * .75, .02), tx = r[0] + this.vx * ahead, tz = r[1] + this.vz * ahead, e = u * u * (3 - 2 * u);
          f.x = lerp(f.fx, tx, e); f.z = lerp(f.fz, tz, e); f.yaw = f.fyaw + wrap(this.yaw + lat * .1 - f.fyaw) * e; f.lift = Math.sin(Math.PI * Math.pow(u, .8)) * .055 * clamp(this.speed, .5, 1.3); f.pitch = lerp(.62, -.24, ease(u * 1.15)); f.u = u;
        }
      } else if (s.plant) {
        const [gx, gz] = this.toWorld(want[0]!, want[2]!), gy = this.yaw + want[4]!, o = this.foot[k === 'L' ? 'R' : 'L'], far = Math.hypot(gx - f.x, gz - f.z), tw = Math.abs(wrap(gy - f.yaw));
        if (f.swing && f.u >= 1) f.swing = false;
        if (!f.swing && !(o.swing && o.u < .85) && (far > .07 || tw > .42 || (Math.abs(this.yawV) < .1 && (far > .035 || tw > .15)))) { f.swing = true; f.u = f.lift > .01 ? .5 : 0; f.fx = f.x; f.fz = f.z; f.fyaw = f.yaw; }
        if (f.swing) { f.u = Math.min(1, f.u + dt / .38); const e = ease(f.u); f.x = lerp(f.fx, gx, e); f.z = lerp(f.fz, gz, e); f.yaw = f.fyaw + wrap(gy - f.fyaw) * e; f.lift = Math.sin(Math.PI * f.u) * clamp(far * .5, .025, .06); f.pitch = damp(f.pitch, .12 * Math.sin(Math.PI * f.u), 14, dt); if (f.u >= 1) { f.swing = false; f.lift = 0; } }
        else f.pitch = damp(f.pitch, 0, 10, dt);
      } else { const [gx, gz] = this.toWorld(want[0]!, want[2]!); f.x = gx; f.z = gz; f.yaw = this.yaw + want[4]!; f.lift = 0; f.pitch = damp(f.pitch, 0, 10, dt); f.swing = false; f.u = 1; }
    }
  }

  /** The pose as it stands now; while walking the resting attitude gives way to an even, open one. */
  private still(t: number): Shape {
    const A = shape(this.cur, this.d, t, this.seed, this.id, this.womb?.value ?? 0, this.warm()), g = this.path && this.startWait <= 0 ? 1 : 0; this.go = damp(this.go, g, 5, this.dt); if (this.go < .01 || (this.cur !== 'stand' && this.cur !== 'hold' && (this.cur as string) !== 'cradle')) return A;
    const B = shape(this.cur, this.d, t, this.seed), k = this.go, o: Shape = { ...A }; for (const n of ['hips', 'hipR', 'spine', 'chest', 'head', 'clav', 'footL', 'footR', 'kneeL', 'kneeR'] as const) o[n] = mix(A[n], B[n], k);
    if (this.cur === 'stand') { const h = (a: Hand, b: Hand): Hand => ({ sp: 0, at: mix(a.at, b.at, k), pole: mix(a.pole, b.pole, k), rot: mix(a.rot, b.rot, k), curl: lerp(a.curl, b.curl, k) }); o.L = h(A.L, B.L); o.R = h(A.R, B.R); } return o;
  }
  private go = 0; private dt = 0;
  /** The nearest fire, if it is close: people turn a little to it, and watch it when nobody speaks. */
  fire: THREE.Vector3 | null = null; private hushed = 0; private toFire: number | null = null;
  private warm(): number | null { if (!this.fire) return this.toFire = null; const [x, z] = this.toModel(this.fire.x, this.fire.z), a = Math.atan2(x, z); this.toFire = this.toFire === null ? a : this.toFire + (a - this.toFire) * Math.min(1, this.dt * 2); return this.toFire; }
  private blendShape(t: number): Shape {
    const T = this.still(t), S = this.snap?.s; if (!S || this.k >= 1) return T;
    const k = ease(this.k), rise = Math.sin(Math.PI * k), o: Shape = { ...T, plant: T.plant && S.plant };
    for (const n of ['root', 'hips', 'hipR', 'spine', 'chest', 'head', 'clav', 'footL', 'footR', 'kneeL', 'kneeR', 'look'] as const) o[n] = mix(S[n], T[n], k);
    const hand = (a: Hand, b: Hand): Hand => ({ sp: b.sp, at: b.at, pole: mix(a.pole, b.pole, k), rot: mix(a.rot, b.rot, k), curl: lerp(a.curl, b.curl, k) }); o.L = hand(S.L, T.L); o.R = hand(S.R, T.R); o.talk = Math.min(S.talk, T.talk);
    const dy = Math.abs(S.hips[1]! - T.hips[1]!) + Math.abs(S.root[0]! - T.root[0]!) * .3; if (dy > .15) { o.hipR = [o.hipR[0]! + rise * .3 * Math.min(1, dy * 1.6), o.hipR[1]!, o.hipR[2]!]; o.head = [o.head[0]! - rise * .15, o.head[1]!, o.head[2]!]; }
    if (!o.plant && (S.plant || T.plant)) { o.footL = [...o.footL]; o.footR = [...o.footR]; o.footL[1]! += rise * .02; }   // a foot comes up a little as the weight moves
    return o;
  }

  private set(n: string, q: THREE.Quaternion) {
    const Qn = this.q.get(n)!; Qn.copy(q); const par = this.par.get(n)!, b = this.b.get(n)!; if (!par) { b.quaternion.copy(Qn); return; }
    const pq = this.q.get(par)!; b.quaternion.copy(q1.copy(pq).invert()).multiply(Qn);
  }
  private at(n: string) { const par = this.par.get(n)!; return this.p.get(n)!.copy(this.rest.get(n)!).sub(this.rest.get(par)!).applyQuaternion(this.q.get(par)!).add(this.p.get(par)!); }

  update(dt: number, _t: number, cam: THREE.Camera | null) {
    dt = Math.min(dt, .06); this.dt = dt; this.t += dt; const t = this.t, d = this.d; this.travel(dt);
    if (this.k < 1) { this.k = Math.min(1, this.k + dt / this.kd); if (this.k >= 1) this.snap = null; }
    const camP = cam ? cam.getWorldPosition(a0).clone() : null, dist = camP ? Math.hypot(camP.x - this.x, camP.z - this.z) : 99; this.near = dist;
    const s = this.blendShape(t); this.last = s; if (this.first) { this.plant(); }
    this.feet(s, dt); const w = this.walkK, ph = this.phase * Math.PI * 2;
    const air = this.aloft; this.group.position.set(this.x, this.y + (air ? Math.sin(t * .8) * .035 : 0), this.z); this.group.rotation.y = this.yaw; this.model.quaternion.setFromAxisAngle(Y, Math.PI); this.model.position.set(0, 0, 0); this.model.scale.setScalar(air ? 1.47 : 1);
    if (s.root[0] || s.root[1]) { this.model.quaternion.multiply(euler(s.root[0]!, 0, s.root[1]!, q0)); this.model.position.set(0, s.root[2]!, 0).add(a1.set(0, 0, d.hip * .9 * Math.min(1, Math.abs(s.root[0]!) / 1.5))); }

    // speech and gestures
    this.say = damp(this.say, this.mouthOpen, this.mouthOpen > this.say ? 28 : 16, dt); this.energy = damp(this.energy, this.mouthOpen > .04 ? 1 : 0, this.mouthOpen > .04 ? 3 : 1.1, dt);
    if (this.energy > .55 && s.talk > .2) { this.talkT -= dt; if (this.talkT <= 0) { this.talkT = 2.2 + Math.random() * 2.6; const L = ['t1', 't2', 't3', 't4', 't5']; this.talkI = (this.talkI + 1 + Math.floor(Math.random() * 3)) % L.length; if (!this.g.some(g => g.name[0] !== 't' && g.name !== 'nod')) this.g.push({ t: 0, dur: 2 + Math.random() * 1.1, name: L[this.talkI]!, amp: s.talk * (.75 + Math.random() * .4), side: Math.random() < .7 ? -1 : 1 }); } }
    const ov = this.gestures(dt, s), br = Math.sin(t * 1.55 + this.seed * 9) * (this.cur === 'lie' ? 1.4 : 1), beat = this.say * this.energy;

    // hips, spine, chest
    const H = this.p.get('hips')!, hl = this.foot.L.lift + (this.fixedY === undefined ? this.ground(this.foot.L.x, this.foot.L.z) - this.y : 0), hr = this.foot.R.lift + (this.fixedY === undefined ? this.ground(this.foot.R.x, this.foot.R.z) - this.y : 0);
    H.set(s.hips[0]! + Math.sin(ph) * .02 * w * d.k, s.hips[1]! - w * .03 * d.k + Math.cos(ph * 2 + .5) * -.014 * w, s.hips[2]! + w * .02);
    const ank = { L: new V(), R: new V() }, fq = { L: new Q(), R: new Q() };
    for (const k of ['L', 'R'] as const) {
      const f = this.foot[k], [mx, mz] = this.toModel(f.x, f.z), base = s['foot' + k as 'footL'], up = k === 'L' ? hl : hr, pit = base[3]! + f.pitch + (air ? .5 + (k === 'L' ? .14 : 0) : 0); euler(pit, wrap(f.yaw - this.yaw), 0, fq[k]);
      const y = Math.max(base[1]!, 0) + (this.fixedY === undefined || f.swing ? up : f.lift); ank[k].set(mx, y - (air && k === 'L' ? .03 : 0), mz - (air ? .03 : 0));
      if (f.pitch) { const fw = a2.set(0, -d.ankle, .115 * d.k), r = a3.copy(fw).applyQuaternion(euler(f.pitch, wrap(f.yaw - this.yaw), 0, q0)); fw.applyQuaternion(euler(0, wrap(f.yaw - this.yaw), 0, q0)); if (f.pitch > 0) ank[k].add(fw.sub(r)); else ank[k].y += -f.pitch * .03; }
    }
    if (s.plant || w > .02) for (const k of ['L', 'R'] as const) { // never stretch: the hips come down until both feet reach
      const hx = H.x + (k === 'L' ? d.hipX : -d.hipX), dx = ank[k].x - hx, dz = ank[k].z - H.z, R = (d.thigh + d.shin) * .994, m = R * R - dx * dx - dz * dz; if (m > 0) H.y = Math.min(H.y, ank[k].y + Math.sqrt(m));
    }
    const hq = euler(s.hipR[0]! + w * .035, s.hipR[1]! + Math.sin(ph + .3) * -.07 * w, s.hipR[2]! + Math.cos(ph) * .025 * w); this.set('hips', hq); this.b.get('hips')!.position.copy(H);
    this.lookStep(dt, cam ? camP : null, dist, s);
    // a look is shared: the eyes go first, then the back and breast take a quarter of the turn, the neck a third, the head the rest
    const turn = clamp(this.hy, -1.2, 1.2) * s.look[0]!;
    this.at('spine'); this.set('spine', new Q().copy(this.q.get('hips')!).multiply(euler(s.spine[0]! + br * .006, s.spine[1]! + Math.sin(ph + .3) * .06 * w + turn * .09, s.spine[2]!, q0)));
    this.at('chest'); this.set('chest', new Q().copy(this.q.get('spine')!).multiply(euler(s.chest[0]! - br * .012 + ov.chest[0]! + beat * .012, s.chest[1]! + Math.sin(ph + .3) * .075 * w + turn * .17 + ov.chest[1]!, s.chest[2]!, q0)));
    const cq = this.q.get('chest')!; this.at('neck'); this.at('head');
    // head: the pose, then the look, then speech
    const sway = Math.sin(t * .37 + this.seed * 20) * .02, ny = turn * .74, np = this.hp * s.look[0]!, talkN = this.energy * (Math.sin(t * 2.3) * .025 + Math.sin(t * 3.7 + 1) * .018), pit = s.head[0]! + np + ov.head[0]! + talkN + beat * -.03 - w * .03, yw = s.head[1]! + ny + ov.head[1]! + sway + this.energy * Math.sin(t * 1.3) * .03, rl = s.head[2]! + ov.head[2]! + this.energy * Math.sin(t * 1.1 + 2) * .025 + sway * .6;
    this.set('neck', new Q().copy(cq).multiply(euler(pit * .4, yw * .45, rl * .4, q0))); this.at('head'); this.set('head', new Q().copy(this.q.get('neck')!).multiply(euler(pit * .6, yw * .55, rl * .6, q0)));

    // legs
    for (const k of ['L', 'R'] as const) {
      const S = this.at('thigh' + k), pole = a3.fromArray(s['knee' + k as 'kneeL']).clone().applyQuaternion(euler(0, w > .05 ? wrap(this.foot[k].yaw - this.yaw) * .5 : 0, 0, q0)), M = this.p.get('shin' + k)!, E = this.p.get('foot' + k)!; twoBone(S, ank[k], d.thigh, d.shin, pole, M, E);
      this.limb('thigh' + k, 'shin' + k, 'foot' + k, S, M, E, 1); this.set('foot' + k, fq[k]);
    }
    this.robe(dt);

    // arms
    const swing = Math.sin(ph + .25) * w;
    for (const k of ['L', 'R'] as const) {
      const lat = k === 'L' ? 1 : -1, h = s[k], cl = 'clav' + k; this.at(cl); this.set(cl, new Q().copy(cq).multiply(euler(0, 0, lat * (s.clav[lat > 0 ? 0 : 1]! + ov.clav + br * .008), q0)));
      const S = this.at('arm' + k), T = new V(); this.resolve(h, k, S, cq, T);
      const c = q1.copy(cq).invert(), inC = T.sub(S).applyQuaternion(c); if (this.snap && this.k < 1) inC.lerpVectors(k === 'L' ? this.snap.hL : this.snap.hR, inC.clone(), ease(this.k));
      if (h.sp === 0 && this.cur !== 'hold' && !this.loaded) { inC.z += (lat > 0 ? -swing : swing) * .2 * d.arm; inC.y += Math.abs(swing) * .02; }
      const o = ov[k]; let rot = h.rot, curl = h.curl, pole = h.pole; if (o) { const e = o.w; inC.lerp(a2.set(o.at[0]! * lat, o.at[1]!, o.at[2]!).multiplyScalar(d.arm), e); rot = mix(rot, o.rot, e); curl = lerp(curl, o.curl, e); pole = mix(pole, [.6, -.8, -.6], e); }
      if (this.k >= 1 && !this.g.length) this.hC[k].copy(inC); else this.hC[k].copy(inC);
      T.copy(inC).applyQuaternion(cq).add(S); const P = new V(pole[0]! * lat, pole[1], pole[2]).applyQuaternion(cq), M = this.p.get('fore' + k)!, E = this.p.get('hand' + k)!; const l1 = this.rest.get('arm' + k)!.distanceTo(this.rest.get('fore' + k)!);
      twoBone(S, T, l1, d.arm - l1, P, M, E); this.limb('arm' + k, 'fore' + k, 'hand' + k, S, M, E, -1);
      this.set('hand' + k, new Q().copy(this.q.get('fore' + k)!).multiply(euler(clamp(rot[0]!, -.61, .61), clamp(rot[1]!, -.35, .35) * lat, 0, q0)).multiply(q0.setFromAxisAngle(a2.copy(this.rest.get('fing' + k)!).sub(this.rest.get('hand' + k)!).normalize(), rot[2]! * lat))); this.at('fing' + k);
      // fingers close towards the palm, which faces the body at rest
      this.set('fing' + k, new Q().copy(this.q.get('hand' + k)!).multiply(q0.setFromAxisAngle(a1.set(0, 0, 1), -lat * curl * .9)));
    }
    this.faceStep(dt, ov, br); this.first = false; this.detail?.();
  }

  /** Where a hand is asked to be, in model space. */
  private resolve(h: Hand, k: 'L' | 'R', S: THREE.Vector3, cq: THREE.Quaternion, out: THREE.Vector3) {
    const lat = k === 'L' ? 1 : -1;
    if (h.sp === 0) out.set(h.at[0]! * lat, h.at[1]!, h.at[2]!).multiplyScalar(this.d.arm).applyQuaternion(cq).add(S);
    else if (h.sp === 1) out.copy(this.p.get('shin' + k)!).add(a2.set(h.at[0]! * lat, h.at[1]! + .02, h.at[2]!));
    else out.set(h.at[0]! * lat, h.at[1]!, h.at[2]!);
    if (h.sp === 2 && this.cur === 'lean_staff' && k === 'L') out.x = -.17 + .02;
    return out;
  }

  private limb(a: string, b: string, c: string, S: THREE.Vector3, M: THREE.Vector3, E: THREE.Vector3, leg: number) {
    const r0 = new V().subVectors(this.rest.get(b)!, this.rest.get(a)!).normalize(), r1 = new V().subVectors(this.rest.get(c)!, this.rest.get(b)!).normalize(), d0 = new V().subVectors(M, S).normalize(), d1 = new V().subVectors(E, M).normalize();
    const n = new V().crossVectors(d0, d1); if (leg > 0) { if (n.lengthSq() < 1e-5) n.copy(X); n.normalize(); const q = basis(d0, n, new Q()).multiply(basis(r0, X, new Q()).invert()); this.set(a, q); this.set(b, basis(d1, n, new Q()).multiply(basis(r1, X, new Q()).invert())); return; }
    // arms: the elbow bends forward and in; the upper arm takes half of the twist so the sleeve does not wring
    const n0 = new V().crossVectors(r0, new V(0, 0, 1)).normalize(); if (n.lengthSq() < 1e-4) n.copy(n0); n.normalize();
    const full = basis(d0, n, new Q()).multiply(basis(r0, n0, new Q()).invert()), min = new Q().setFromUnitVectors(r0, d0); this.set(a, min.slerp(full, .5)); this.set(b, basis(d1, n, new Q()).multiply(basis(r1, n0, new Q()).invert()));
  }

  /** Eight strips of robe hang from the hips. Each goes with the legs, and is pushed outward by whichever leg is further out on its side. */
  private robe(dt: number) {
    const H = this.p.get('hips')!, Hr = this.rest.get('hips')!, yq = euler(0, this.last.hipR[1]!, 0, new Q()), hq = this.q.get('hips')!, k = this.first ? 1 : 1 - Math.exp(-13 * dt);
    const leg = (s: 'L' | 'R', y: number) => { // how far the leg at this height has moved from rest, seen from the hips
      const a = this.rest.get('thigh' + s)!, b = this.rest.get('shin' + s)!, c = this.rest.get('foot' + s)!, A = this.p.get('thigh' + s)!, B = this.p.get('shin' + s)!, C = this.p.get('foot' + s)!;
      const up = y > b.y, f = up ? (a.y - y) / (a.y - b.y) : (b.y - y) / (b.y - c.y); return new V().lerpVectors(up ? A : B, up ? B : C, f).sub(H).sub(new V().lerpVectors(up ? a : b, up ? b : c, f).sub(Hr));
    };
    const m = this.rest.get('sk0b')!.y, dm = [leg('L', m), leg('R', m)], hem = this.hemY, de = [leg('L', hem), leg('R', hem)], wind = Math.sin(this.t * 1.7 + this.seed * 5) * .008 + Math.sin(this.t * .83 + this.seed * 11) * .009;
    // kneeling: the cloth lies over the thighs, breaks at the knee and gathers on the ground; each strip is shortened to fit
    const kn = { L: this.p.get('shinL')!, R: this.p.get('shinR')! }, heel = { L: this.p.get('footL')!, R: this.p.get('footR')! }, down = clamp((.24 - (kn.L.y + kn.R.y) / 2) / .1, 0, 1);
    this.perch = this.first ? +(this.seated && this.hemY > .25) : damp(this.perch, +(this.seated && this.hemY > .25), 4, dt);
    this.seat = this.first ? +(this.cur === 'sit_ground') : damp(this.seat, +(this.cur === 'sit_ground'), 4, dt);
    for (let i = 0; i < SK; i++) {
      const th = i / SK * Math.PI * 2, o = new V(Math.sin(th), 0, Math.cos(th)), l = .5 + .42 * Math.sin(th), a = `sk${i}a`, b = `sk${i}b`, ra = this.rest.get(a)!, rb = this.rest.get(b)!, re = this.skEnd(i);
      const move = (D: THREE.Vector3[]) => { const v = new V().lerpVectors(D[1]!, D[0]!, l), u = v.dot(o), mx = Math.max(D[0]!.dot(o) * (l > .3 ? 1 : .6), D[1]!.dot(o) * (l < .7 ? 1 : .6)); return v.addScaledVector(o, Math.max(0, mx - u) * .85); };
      const R = this.at(a); const M = move(dm).add(rb).sub(Hr).applyQuaternion(yq).add(H), E = move(de).add(re).sub(Hr).applyQuaternion(yq).add(H); E.x += wind; if (E.y < .012) E.y = .012;
      if (down > 0) { const K = new V().lerpVectors(kn.R, kn.L, l), B = new V().lerpVectors(heel.R, heel.L, l), fw = o.z, side = o.x, hy = euler(0, this.last.hipR[1]!, 0, new Q()), at = (z: number, y: number, x: number) => new V(x, 0, 0).applyQuaternion(hy).add(new V().lerpVectors(B, K, z)).setY(y), flat = new V(0, 0, 1).applyQuaternion(hy);
        const z = .5 + .5 * fw, m1 = at(z, fw > .3 ? K.y + .068 - .085 * (1 - Math.min(1, Math.abs(side) * 1.42)) : lerp(.13, K.y + .05, z), side * .13).addScaledVector(flat, fw > .3 ? -.03 - .035 * (1 - Math.min(1, Math.abs(side) * 1.42)) : fw < -.3 ? -.10 : 0), e1 = at(z, .012, side * .20).addScaledVector(flat, fw > .3 ? .085 : fw < -.3 ? -.17 : fw * .1); if (this.hemY > .25 && fw < -.3) { m1.copy(at(.32, .17, side * .12)); e1.copy(at(.12, .10, side * .13)); } M.lerp(m1, down); E.lerp(e1, down); }
      // a short tunic on a sitting man: it lies along the thighs and its edge drops just past the knee
      if (this.perch > .01) { const K = new V().lerpVectors(kn.R, kn.L, l), fw = o.z, ow = o.clone().applyQuaternion(yq), m1 = new V().lerpVectors(H, K, fw > -.3 ? .62 : .1).addScaledVector(ow, fw > -.3 ? .055 : .16), e1 = new V(); m1.y += fw > .3 ? .085 : fw > -.3 ? .01 : -.07; if (fw > -.3) e1.copy(K).addScaledVector(ow, .045).setY(K.y + (fw > .3 ? -.035 - .05 * (1 - Math.abs(o.x)) : -.09)); else e1.copy(m1).addScaledVector(ow, .03).setY(H.y - .16); M.lerp(m1, this.perch); E.lerp(e1, this.perch); }
      // sitting on the ground with folded legs: the cloth is stretched over the knees and lies round her on the straw
      if (this.seat > .01) { const K = new V().lerpVectors(kn.R, kn.L, l), B = new V().lerpVectors(heel.R, heel.L, l), fw = o.z, w = this.seat, ow = o.clone().applyQuaternion(yq), m1 = new V(), e1 = new V();
        if (fw > .3) { m1.copy(K).addScaledVector(ow, .05); m1.y += .075 - .05 * (1 - Math.abs(o.x)); e1.copy(B).addScaledVector(ow, .27).setY(.022); if (this.hemY > .25) e1.copy(m1).lerp(B, .22).setY(K.y - .07); } else if (fw > -.3) { m1.lerpVectors(H, K, .8).addScaledVector(ow, .09).setY(K.y * .8 + .03); e1.lerpVectors(H, K, .7).addScaledVector(ow, .17).setY(this.hemY > .25 ? .07 : .02); } else { m1.copy(H).addScaledVector(ow, .17).setY(.085); e1.copy(H).addScaledVector(ow, .25).setY(.015); } M.lerp(m1, w); E.lerp(e1, w); }
      const tm = this.skT[i]!, te = this.skT[i + SK]!; tm.lerp(M, Math.min(1, k * 1.5)); te.lerp(E, k); if (this.first) { tm.copy(M); te.copy(E); }
      const du = a0.subVectors(tm, R).normalize(), r0 = a1.subVectors(rb, ra).normalize().applyQuaternion(yq), Qa = new Q().setFromUnitVectors(r0, du).multiply(yq); const fit = Math.max(down, this.seat, this.perch), la = ra.distanceTo(rb), lb = rb.distanceTo(re), sa = fit > 0 ? lerp(1, clamp(R.distanceTo(tm) / la, .4, 1.25), fit) : 1; this.set(a, Qa); this.b.get(a)!.scale.set(1, sa, 1);
      const P = this.p.get(b)!.copy(rb).sub(ra).multiplyScalar(sa).applyQuaternion(Qa).add(R), sb = fit > 0 ? lerp(1, clamp(P.distanceTo(te) / lb, .15, 1.25), fit) : 1; this.b.get(b)!.scale.set(1, sb / sa, 1); const dl = a0.subVectors(te, P); if (dl.lengthSq() < 1e-6) dl.set(0, -1, 0); dl.normalize(); const r1 = a1.subVectors(re, rb).normalize().applyQuaternion(yq); this.set(b, new Q().setFromUnitVectors(r1, dl).multiply(yq));
    }
    void hq;
  }
  /** How far along she is with child, 0 to 1: Elisabeth always, Mary when the story says so. */
  womb: { value: number } | null = null; child(v: number) { if (this.womb) this.womb.value = clamp(v, 0, 1); }
  private perch = 0; private seat = 0; hemY = .1; skR = .25; private skEnd(i: number) { const th = i / SK * Math.PI * 2; return new V(Math.sin(th) * this.skR, this.hemY, this.rest.get('hips')!.z + Math.cos(th) * this.skR); }

  private lookStep(dt: number, cam: THREE.Vector3 | null, dist: number, s: Shape) {
    const hp = this.p.get('head')!; let T = this.lookAt; this.hushed = this.energy > .08 ? 0 : this.hushed + dt;
    if (this.fire && this.seated && this.hushed > 1.4 && ((this.t * .11 + this.seed * 7) % 1) < .74) T = a2.copy(this.fire).clone().setY(this.fire.y - .15);      // the fire holds the eyes; every few seconds they come back to you
    if (!T && cam && (dist < 5 || this.energy > .4) && dist > .1 && this.path === null) T = cam;
    if (!T && this.path && cam && dist < 2.2) T = cam;
    this.awayT -= dt; if (this.awayT < 0) { this.away = this.away ? 0 : 1; this.awayT = this.away ? .8 + Math.random() * 1.8 : 1.6 + Math.random() * 2.8; this.awayY = (Math.random() - .5) * 1.1; this.awayP = (Math.random() - .35) * .35; }
    let gy = 0, gp = 0, on = 0;
    if (T) {
      const [mx, mz] = this.toModel(T.x, T.z), dy = T.y - (this.y + hp.y + .1); gy = Math.atan2(mx - hp.x, mz - hp.z) - s.hipR[1]! - s.spine[1]! - s.chest[1]!; gp = -Math.atan2(dy, Math.hypot(mx - hp.x, mz - hp.z)); gp -= (s.hipR[0]! + s.spine[0]! + s.chest[0]! + s.head[0]!) * s.look[0]!; on = 1;
      if (Math.abs(gy) > 2) { gy = 0; gp = 0; on = 0; }
    }
    if (!on || (this.away && !this.lookAt && this.energy < .2)) { gy = clamp(gy * .7 + this.awayY * s.look[1]! * (on ? .35 : 1), -1.3, 1.3); gp = gp * .8 + this.awayP * s.look[1]! * .6; }
    gy = clamp(gy, -1.25, 1.25); gp = clamp(gp, -.65, .6);
    const spring = (x: number, v: number, g: number, w: number): [number, number] => { const a = w * w * (g - x) - 2 * w * v; v += a * dt; return [x + v * dt, v]; };
    const ty = Math.sign(gy) * Math.max(0, Math.abs(gy) - .07) * .94, tp = gp * .85; [this.hy, this.hvy] = spring(this.hy, this.hvy, ty, 5.2); [this.hp, this.hvp] = spring(this.hp, this.hvp, tp, 5.2);
    this.sac -= dt; if (this.sac < 0) { this.sac = .5 + Math.random() * (on ? 1.6 : 2.6); const a = on ? .035 : .12; this.sx = (Math.random() - .5) * 2 * a; this.sy = (Math.random() - .5) * a; if (Math.random() < .18) this.blinkT = 0; }
    this.ex = damp(this.ex, clamp(gy - this.hy * s.look[0]! + this.sx, -.55, .55), 34, dt); this.ey = damp(this.ey, clamp(gp - this.hp * s.look[0]! + this.sy, -.35, .35), 34, dt);
  }

  private faceStep(dt: number, ov: ReturnType<Rig['gestures']>, br: number) {
    this.blinkT -= dt; if (this.blinkT < -.24) this.blinkT = 1.6 + Math.random() * 4.2; const b = this.blinkT < 0 ? (this.blinkT > -.08 ? -this.blinkT / .08 : Math.max(0, 1 - (-this.blinkT - .08) / .15)) : 0; this.blink = b;
    const closed = this.cur === 'lie' ? 1 : this.cur === 'shield' || this.cur === 'bow' ? .85 : 0, m = this.say, t = this.t; this.smile = damp(this.smile, ov.smile, 5, dt);
    const vary = .5 + .5 * Math.sin(t * 7.3 + Math.sin(t * 3.1) * 2), jaw = clamp(m * (.42 + .24 * vary) + ov.jaw + (this.cur === 'awe' ? .22 : 0), 0, 1), round = clamp(m * 1.3 * Math.max(0, Math.sin(t * 4.1 + Math.sin(t * 1.7) * 3)), 0, 1);
    this.b.get('jaw')!.quaternion.setFromAxisAngle(X, jaw * .2 * (this.faceDrive ? .75 : 1.2));
    this.faceDrive?.set({ jaw, round, wide: clamp(m * (1 - round) * (WIDE[this.id] ?? .55), 0, 1), blink: Math.max(b, closed), smile: this.cur === 'shield' || this.cur === 'bow' ? -.25 : Math.max(this.smile, WARM[this.id] ?? .05), brow: (this.cur === 'awe' ? .6 : 0) + this.energy * (.08 + .14 * Math.sin(t * 1.9)) + (this.cur === 'shield' ? -.8 : 0), gx: this.ex, gy: this.ey + br * .002 });
  }

  /** Named gestures and the small talk of hands, as places for the hands to be drawn to. */
  private gestures(dt: number, s: Shape) {
    const o = { L: null as null | { at: number[]; rot: number[]; curl: number; w: number }, R: null as null | { at: number[]; rot: number[]; curl: number; w: number }, head: [0, 0, 0], chest: [0, 0], clav: 0, smile: 0, jaw: 0 };
    const busy = !!this.loaded || this.cur === 'hold' || this.cur === 'bow' || this.cur === 'shield' || this.cur === 'lie';
    for (const g of this.g) {
      g.t += dt; const u = g.t / g.dur, w = ease(Math.min(1, g.t / .5)) * ease(Math.min(1, (g.dur - g.t) / .6)) * g.amp, b = Math.sin(g.t * 5.2) * .5 + this.say * .8, one = (at: number[], rot: number[], curl: number, side = g.side) => { if (!busy) o[side < 0 ? 'R' : 'L'] = { at, rot, curl, w }; };
      switch (g.name) {
        case 'nod': o.head[0]! += Math.sin(u * Math.PI * 4) * .17 * (1 - u) + Math.sin(u * Math.PI) * .06; break;
        case 'shake': o.head[1]! += Math.sin(u * Math.PI * 5) * .22 * (1 - u * .8); break;
        case 'point': one([.12, .02, .97], [-.05, 0, 0], .1); o.chest[1]! += .12 * w * -g.side; break;
        case 'beckon': one([.1, -.18, .72], [-.2 - .5 * Math.max(0, Math.sin(g.t * 7)), 0, -1.2], .15 + .7 * Math.max(0, Math.sin(g.t * 7))); o.head[0]! += .05 * w; break;
        case 'laugh': o.head[0]! -= .2 * w; o.chest[0]! += Math.sin(g.t * 21) * .018 * w; o.clav += (.04 + Math.sin(g.t * 21) * .025) * w; o.smile = w; o.jaw = (.32 + .16 * Math.sin(g.t * 21)) * w; break;
        case 'shrug': o.clav += .24 * w; one([.32, -.45, .45], [0, 0, -1.1], .1, -1); one([.32, -.45, .45], [0, 0, -1.1], .1, 1); o.head[2]! += .1 * w; break;
        case 'open_hands': one([.36, -.42, .6], [0, 0, -1], .08, -1); one([.36, -.42, .6], [0, 0, -1], .08, 1); break;
        case 't1': one([.05, -.4 + b * .05, .62], [-.1, 0, -.8], .3); break;
        case 't2': one([.24, -.52 + b * .06, .5 + b * .03], [0, 0, -1.1], .22, -1); if (!busy) o.L = { at: [.2, -.56 + b * .05, .48], rot: [0, 0, -1], curl: .22, w: w * .85 }; break;
        case 't3': one([-.05, -.34 + b * .04, .5], [-.35, 0, 0], .45); break;
        case 't4': one([.3, -.45, .55 + b * .05], [-.1, 0, -.9], .15); o.head[2]! += .05 * w * g.side; break;
        case 't5': o.head[0]! += Math.sin(u * Math.PI * 3) * .06 * w; o.chest[0]! += .05 * w; break;
      }
    }
    this.g = this.g.filter(g => g.t < g.dur); void s; return o;
  }
}
