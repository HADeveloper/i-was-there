import * as THREE from 'three';
import type { Beat } from '../../story/types';
import type { Hand, Own } from '../own';
import { MORE, type Dims, type Shape } from '../people/poses';
import type { Rig } from '../people/rig';
import { LONG, Mat, Ropes, roller, WIDE } from './mat';

// "Through the Roof": four carry a fifth on his mat, you hold one corner. This file moves the mat and whoever has hold of it; everyone else is staged by content/world/roof.json.
const V = THREE.Vector3, PI = Math.PI, clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v)), lerp = (a: number, b: number, k: number) => a + (b - a) * k, wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), soft = (t: number) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const fwd = (y: number, o = new V()) => o.set(-Math.sin(y), 0, -Math.cos(y)), side = (y: number, o = new V()) => o.set(Math.cos(y), 0, -Math.sin(y));
type P2 = [number, number];

/** A way to go, by the metre. */
class Way {
  private c: THREE.CatmullRomCurve3; readonly long: number;
  constructor(pts: P2[]) { this.c = new THREE.CatmullRomCurve3(pts.map(p => new V(p[0], 0, p[1])), false, 'centripetal'); this.c.arcLengthDivisions = 400; this.long = this.c.getLength(); }
  at(s: number, o = new V()) { if (s < 0) return this.c.getPointAt(0, o).addScaledVector(this.c.getTangentAt(0), s); if (s > this.long) return this.c.getPointAt(1, o).addScaledVector(this.c.getTangentAt(1), s - this.long); return this.c.getPointAt(s / this.long, o); }
  yaw(s: number) { const a = this.at(s - .8, new V()), b = this.at(s + .8, new V()); return Math.atan2(a.x - b.x, a.z - b.z); }
  near(x: number, z: number) { let b = 0, d = 1e9; for (let s = 0; s <= this.long; s += .1) { const p = this.at(s), e = Math.hypot(p.x - x, p.z - z); if (e < d) { d = e; b = s; } } return b; }
}
const LANE = new Way([[-443.1, -284.6], [-443.1, -294], [-443.15, -304], [-443.45, -314], [-443.5, -319.2], [-443.0, -321.2], [-441.4, -322.2], [-439.9, -322.9], [-439.3, -324.0]]), GATE = LANE.near(-443.5, -316.8), DOOR = LANE.long;
const COURT = new Way([[-439.3, -324.0], [-438.2, -324.2], [-436.6, -324.7], [-435.6, -325.2]]), STAIR = new Way([[-432.5, -327.9], [-436.05, -327.9]]);

/** How someone holds what he holds, by his body: 'hold' looks here first, so these can walk. */
const GRIP = new WeakMap<Dims, (s: Shape, d: Dims, t: number, q: number) => void>();
{ const was = MORE.hold; MORE.hold = (s, d, t, q) => { was?.(s, d, t, q); GRIP.get(d)?.(s, d, t, q); };
  // on his back, his shoulders on a rolled cloak; nothing below his neck moves
  MORE.mat = (s, d, t) => { const b = Math.sin(t * 1.3) * .010; s.plant = false; s.root = [-1.55, 0, .115]; s.hips = [0, d.hip - .01, d.hipZ]; s.hipR = [.07, 0, 0]; s.spine = [.10 + b, 0, .02]; s.chest = [.22 + b, 0, .01]; s.head = [.22, 0, 0]; s.footL = [d.hipX + .035, d.ankle, .05, .52, .34]; s.footR = [-d.hipX - .02, d.ankle + .015, .02, .60, -.46]; s.kneeL = [.35, 0, 1]; s.kneeR = [-.5, 0, 1]; s.look = [1, .5]; s.talk = 0;
    s.L = { sp: 0, at: [-.05, -.96, .04], pole: [.3, -.1, -1], rot: [0, 0, .2], curl: .4 }; s.R = { sp: 0, at: [-.05, -.96, .04], pole: [.3, -.1, -1], rot: [0, 0, .2], curl: .4 }; }; }
/** the lying body is built this far behind the point it stands on */
const LIE = 1.64;
type Raw = { x: number; z: number; y: number; yaw: number; yawGoal: number | null; faceAt: unknown; lookAt: THREE.Vector3 | null; speed: number; path: unknown; fixedY: number | undefined; g: unknown[]; energy: number };
const raw = (r: Rig) => r as unknown as Raw;
const upright = (s: Shape, d: Dims) => { s.hips = [0, d.hip - .02 * d.k, d.hipZ]; s.hipR = [0, 0, 0]; s.spine = [.05, 0, 0]; s.chest = [.03, 0, 0]; s.head = [0, 0, 0]; s.clav = [0, 0]; s.footL = [d.hipX * 1.1, d.ankle, .03, 0, .15]; s.footR = [-d.hipX * 1.1, d.ankle, -.01, 0, -.15]; s.kneeL = [.18, 0, 1]; s.kneeR = [-.18, 0, 1]; s.look = [1, .7]; s.talk = 0; };
const CREW = ['perez', 'reuben', 'joel'] as const; // the corners at his head, right and left, and the one by his right foot; the last corner is yours
type Mode = 'carry' | 'laid' | 'ropes' | 'down' | 'risen' | 'off';

export function roof(h: Hand): Own {
  const w = h.w, S = h.S, mat = new Mat(), ropes = new Ropes(), stone = roller(), all = new THREE.Group(); all.add(mat.group, ropes.mesh, stone); all.visible = false; w.scene.add(all);
  // by day no lamp throws a shadow: one that did would draw the whole room six times over
  const lamp = (w.lights as unknown as { lamps: { l: THREE.PointLight }[] }).lamps[0]?.l, lampWas = !!lamp?.castShadow; if (lamp) lamp.castShadow = false;
  const rig = (id: string) => w.cast.get(id) as unknown as Rig | undefined, mark = (id: string, dx = 0, dz = 0, y = 0) => w.at([id, dx, dz, y]), ground = (x: number, z: number, y: number) => w.ground.height(x, z, y, .5);
  let now = '', mode: Mode = 'off', way = LANE, s = 0, to = 0, v = 0, turn = 0, turnFrom = 0, tight = 0, tip = 0, tipTo = 0, t = 0, low = 0, lowTo = 0, pullAt = 0, slack = 0, coil = 0, rowTo = 0, rowAt = 0, walking = false, climbing = false, level = 0, pace = 0, risen = false, gone = false, prev = 0, turned = false, faith = false;
  const seen = new Map<string, number>(), you = new V(), slot = new V(), base = { p: new V(), yaw: 0, tilt: 0, fall: 0 }, feet = new Map<string, V3>(), HOLE = () => mark('cap_hole'); type V3 = THREE.Vector3;
  // light thrown back by the sunlit floor on the faces round it, and by the court wall on the stair
  const bounce = w.lights.add(mark('cap_floor', -.35, .55, .75), 0xffe2bd, 13, 0, 6.5), soft_ = w.lights.add(mark('cap_floor', -1.5, .7, 2.0), 0xffe9d2, 5, 0, 5), fill = w.lights.add(mark('cap_stair'), 0xf4f0ff, 34, 0, 8); bounce.set(0); soft_.set(0); fill.set(0);
  const H46 = () => HOLE().y; let steps = false;
  let wantY = 0, lieK = 0; const face = new V(), eye = new V();

  // the mat -------------------------------------------------------------------------------------------------
  /** Where the four stand: along the way, and beside it (left is minus). Shoulder to shoulder where it is narrow. */
  const place = (k: number): [number, number] => { const front = k < 2, left = k % 2 === 0; return [(front ? 1 : -1) * lerp(front ? .99 : k === 3 ? 1.0 : .84, front ? 1.22 : 1.30, tight), (left ? -1 : 1) * lerp(front ? .62 : .70, .235, tight)]; };
  const local = (long: number, lat: number, yaw = base.yaw, o = new V()) => o.copy(base.p).addScaledVector(fwd(yaw), long).addScaledVector(side(yaw), lat);
  function heading() { const y = way.yaw(s); return turn < 1 ? turnFrom + wrap(y - turnFrom) * soft(turn) : y; }
  const slope = (x: number) => clamp(43.6 + (-432.2 - x) * .58, 43.6, 46.4);
  function setBase() { way.at(s, base.p); base.yaw = heading(); if (way === STAIR) { const a = local(.95, 0), b = local(-.95, 0), ya = slope(a.x), yb = slope(b.x); base.p.y = wantY = (ya + yb) / 2; base.tilt = Math.atan2(ya - yb, 1.9) * .82; return; } const f = local(.9, 0), b = local(-.9, 0), y0 = base.p.y = wantY || ground(base.p.x, base.p.z, w.feet.y + 1); const yf = ground(f.x, f.z, y0 + .7), yb = ground(b.x, b.z, y0); base.p.y = wantY = (yf + yb) / 2; base.tilt = Math.atan2(yf - yb, 1.8) * .82; }
  /** Puts the party on a way at once. */
  function put(W: Way, at: number, narrow = 0) { way = W; s = to = at; v = 0; turn = 1; tight = narrow; wantY = 0; feet.clear(); const p = W.at(at); wantY = W === STAIR ? 44.3 : ground(p.x, p.z, 44.2); setBase(); }
  function you0(pitch = -.27) { const [l, q] = place(3), p = local(l, q); p.y = ground(p.x, p.z, base.p.y + .5); w.put(p, base.yaw, pitch); w.feet.copy(p); }
  /** On from where you are now to a point further on; done when the mat is there. */
  function go(W: Way, end: number, ask: string, hint = true) {
    if (W !== way) { turnFrom = base.yaw; turn = 0; way = W; s = 0; } to = end; walking = true; let n = 0, still = 0; const m = h.marker; m.kind = 'go'; m.on = true;
    h.hud.say(ask, hint ? w.ctl.touch ? 'Slide your left thumb to walk' : 'W A S D to walk, mouse to look' : '');
    return h.until(dt => { n += dt; still = v < .1 ? still + dt : 0; if (n > 6 && still < 3) h.hud.say(); else if (still > 5) h.hud.say(ask); const e = way.at(Math.min(end + 1.2, s + 7)); m.pos.set(e.x, wantY + 2.1, e.z); return s >= end - .04 ? true : undefined; }).then(() => {}).finally(() => { m.on = false; walking = false; w.pace = 1; h.hud.say(); });
  }
  function carry(dt: number) {
    const [l, q] = place(3), f = fwd(base.yaw), lead = w.feet.clone().sub(local(l, q)).dot(f); let want = 0;
    if (climbing) { const goal = lerp(0, STAIR.long, level); want = clamp((goal - s) * 1.6, 0, 1.0); }
    else if (walking) want = Math.min(clamp((lead - .02) * 4, 0, 1.3), Math.sqrt(Math.max(0, to - s) * 1.6) + .03);
    v += (want - v) * Math.min(1, dt * 5); const was = base.yaw; s = climbing ? s + v * dt : Math.min(to, s + v * dt); if (turn < 1) turn = Math.min(1, turn + v * dt / 2.3);
    const gate = way === LANE ? soft((s - GATE + 2.2) / 1.6) * (1 - soft((s - GATE - 4.0) / 1.2)) : way === STAIR ? 1 : 0; tight += clamp(gate - tight, -dt * .8, dt * .8); setBase();
    // you: held to your corner, steered round the bends, free to look about
    const at = local(...place(3)); at.y = climbing ? slope(at.x) : ground(at.x, at.z, w.feet.y); const dyaw = wrap(base.yaw - was); if (Math.abs(dyaw) < .2 && w.motion >= .5 && !w.r.xr.isPresenting) w.yaw += dyaw;
    if (climbing) { w.free = false; const k = Math.min(1, dt * 10); w.feet.x += (at.x - w.feet.x) * k; w.feet.z += (at.z - w.feet.z) * k; w.feet.y += (at.y - w.feet.y) * Math.min(1, dt * 8); pace += v * dt; if (pace > .42) { pace = 0; w.onStep?.(false); } }
    else { const run = w.ctl.run ? 5.2 : w.ctl.touch ? 3.4 : 2.7; w.pace = (walking ? 1.32 : .9) / run; const d = w.feet.clone().sub(at), across = d.dot(side(base.yaw)), along = d.dot(f), k = Math.min(1, dt * 3.5); w.feet.addScaledVector(side(base.yaw), -across * k); if (along < -.2) w.feet.addScaledVector(f, (-.2 - along) * k); if (along > .55) w.feet.addScaledVector(f, (.55 - along) * k); }
    slot.copy(at);
    // his bed swings a little with every step
    const go = Math.min(1, v), a = t * 5.1; tip += (tipTo - tip) * Math.min(1, dt * 2.5); const roll = Math.sin(a * .5) * .012 * go + tip, wide = lerp(WIDE, .30, tight), m = base.p; mat.sag = lerp(.15, .19, tight);
    for (let i = 0; i < 4; i++) { const front = i < 2, left = i % 2 === 0, c = local((front ? 1 : -1) * LONG * .985, (left ? -1 : 1) * wide, base.yaw, mat.corners[i]); c.y = m.y + .81 + (front ? 1 : -1) * LONG * Math.tan(base.tilt) + (left ? 1 : -1) * roll + Math.sin(a + i * 1.9) * .008 * go + (i === 3 ? -.03 : 0); }
    if (way === STAIR) for (let i = 0; i < 4; i++) { const [a, b] = place(i); mat.corners[i].y = slope(local(a, b).x) + (i < 2 ? .74 : .84) + (i % 2 ? -1 : 1) * roll; }
    CREW.forEach((id, k) => { const r = rig(id); if (!r || !h.mine(id)) return; const p = local(...place(k)); bear(r, id, p, base.yaw, dt, k); });
  }
  /** One of the four at his corner: he goes where the mat goes, on his own feet, with the near hand on it. */
  function bear(r: Rig, id: string, p: V3, yaw: number, dt: number, k: number) {
    const R = raw(r), old = feet.get(id), step = old ? p.clone().sub(old).setY(0).length() / Math.max(dt, .004) : 0; feet.set(id, p); if (r.posing !== 'hold') r.pose('hold', .5);
    if (!old || Math.hypot(R.x - p.x, R.z - p.z) > 1.5) r.place([p.x, p.z], yaw, way === STAIR ? slope(p.x) + .1 : ground(p.x, p.z, base.p.y + .4)); R.fixedY = undefined; R.path = null; R.faceAt = null; R.yawGoal = null; R.x = p.x; R.z = p.z; R.yaw += wrap(yaw - R.yaw) * Math.min(1, dt * 6); const sp = step > .09 && step < 4 ? step : 0; R.speed += ((sp ? sp + 2.6 * dt : 0) - R.speed) * Math.min(1, dt * 10);
    const c = mat.corners[k], left = k % 2 === 0, y = p.y; void y;
    GRIP.set(r.d, (s, d, tt, q) => {
      upright(s, d); const [mx, mz] = model(R, c), my = c.y - R.y, near = left ? 'R' : 'L', off = left ? 'L' : 'R', lat = left ? -1 : 1, front = k < 2; // left man: the mat is on his right
      s[near] = { sp: 2, at: [clamp(mx * (left ? -1 : 1), .19, .34), my + .075, Math.max(mz, -.12)], pole: [.35, -.2, -1], rot: [.05, 0, left ? .1 : .1], curl: 1.15 }; const drop = clamp(d.hip * 1.52 - d.arm * .985 - my, 0, .22);
      s.chest = [.05 + drop * .4, 0, lat * -.02]; s.spine = [.06 + drop * .5, 0, lat * (.05 + drop * .35)]; s.hips[1]! -= drop * .25; s.head = [-.05 - drop * .5, 0, lat * -.05]; s.clav = left ? [.05, -.10] : [-.10, .05]; s.look = [1, .8];
      const sw = Math.sin(tt * 5.1 + q * 9) * .10 * Math.min(1, R.speed); s[off] = { sp: 0, at: [.17, -.92, .13 + sw + (front ? 0 : .03)], pole: [.45, -.15, -1], rot: [.08, 0, .1], curl: .5 };
    });
    // they talk over their shoulders: as far round as a neck goes
    if (R.energy > .25 || w.dist(r.group.position) < 1.5) { const h0 = w.head, a = wrap(Math.atan2(R.x - h0.x, R.z - h0.z) - R.yaw), g = R.yaw + clamp(a, -1.12, 1.12); R.lookAt = fwd(g).multiplyScalar(2).add(new V(R.x, h0.y + .1, R.z)); } else R.lookAt = null;
  }
  const model = (R: Raw, q: V3): [number, number] => { const f = R.yaw + PI, c = Math.cos(f), n = Math.sin(f), dx = q.x - R.x, dz = q.z - R.z; return [dx * c - dz * n, dx * n + dz * c]; };
  /** Flat on the ground, his feet towards `yaw`. */
  const flat = (p: V3, yaw: number, up = .012) => { mat.sag = 0; for (let i = 0; i < 4; i++) { const c = mat.corners[i].copy(p).addScaledVector(fwd(yaw), (i < 2 ? -1 : 1) * LONG).addScaledVector(side(yaw), (i % 2 ? -1 : 1) * WIDE); c.y = p.y + up; } };
  /** He lies on it, wherever it goes. */
  let along = 0, above = 0; // what it takes to keep his hips at one spot of the mat, however steep it is
  const settle = (r: Rig) => { const o = r.model.getObjectByName('hips'); if (!o || risen) return; const c = mat.corners, a = c[0].clone().add(c[1]).multiplyScalar(.5), d = c[2].clone().add(c[3]).multiplyScalar(.5).sub(a), L = d.length(), q = o.getWorldPosition(new V()), k = q.clone().sub(a).dot(d) / L / L; along = clamp(along + (.44 - k) * L, -.4, .4); above = clamp(above + .150 - (q.y - a.y - d.y * k + mat.sag), -.15, .15); };
  const lie = () => {
    mat.shape(); mat.push = 1 - (risen ? lieK : 1); mat.drape(); const c = mat.corners, head = c[0].clone().add(c[1]).multiplyScalar(.5), foot = c[2].clone().add(c[3]).multiplyScalar(.5), d = foot.clone().sub(head), yaw = Math.atan2(-d.x, -d.z), tilt = Math.atan2(d.y, Math.hypot(d.x, d.z)), across = side(yaw), rollA = Math.atan2(c[0].y - c[1].y, WIDE * 2), m = mat.middle(), r = rig('nahum');
    const up = m.clone(); up.y += .055; mat.pillow.position.copy(up).addScaledVector(d.clone().normalize(), -.70); mat.pillow.position.y += .035; mat.pillow.rotation.set(tilt, yaw, rollA, 'YXZ'); void across;
    if (!r || risen) return; const R = raw(r); if ((r.posing as string) !== 'mat') r.pose('mat' as never, 0); const q = m; q.addScaledVector(d.clone().normalize(), along); q.y += above; R.x = q.x; R.z = q.z; R.yaw = yaw; R.fixedY = R.y = q.y + .012; R.path = null; R.faceAt = null; R.yawGoal = null; R.speed = 0; R.g = []; r.group.rotation.order = 'YXZ'; r.group.rotation.x = tilt; r.group.rotation.z = rollA; r.group.position.set(q.x, R.y, q.z); r.group.rotation.y = yaw; lieK = 1; r.group.userData.bare = true;
  };
  /** Eyes and neck are all he has: they work in the frame of a man standing, so what he looks at is turned into it. */
  const gaze = (target: V3) => { const r = rig('nahum'); if (!r) return; r.model.updateWorldMatrix(true, false); const q = r.model.worldToLocal(target.clone()), R = raw(r), f = R.yaw + PI, c = Math.cos(f), n = Math.sin(f); R.lookAt = new V(R.x + q.x * c + q.z * n, R.y + q.y, R.z - q.x * n + q.z * c); };

  // the ropes -----------------------------------------------------------------------------------------------
  const RIM: P2[] = [[.17, 1.08], [-.63, .42], [.63, -.32], [-.63, -.72]], MEN: Record<string, [string, number, number, number]> = { perez: ['cap_hole', -1.22, .50, 1], joel: ['cap_hole', 1.22, -.22, 2], reuben: ['cap_hole', -1.22, -.86, 3] }, tmp = new V();
  const palm = (r: Rig, a: 'L' | 'R') => r.hands[a].getWorldPosition(new V());
  function lines(dt: number) {
    const H = HOLE(), y = H.y + .015; pullAt += (low - pullAt) * Math.min(1, dt * 4); const work = clamp(Math.abs(lowTo - low) * 6, 0, 1);
    for (const id of CREW) { const r = rig(id), [m, dx, dz, k] = MEN[id]; if (!r || !h.mine(id)) continue; if (loose.has(id)) { const q = mark(m, dx, dz), e = new V(H.x + RIM[k][0], y + .02, H.z + RIM[k][1]); ropes.set(k - 1, [q.clone().setY(y), q.lerp(e, .5).setY(y), e, mat.corners[k]], .01); continue; } const R = raw(r), p = mark(m, dx, dz), rim = new V(H.x + RIM[k][0], y + .05, H.z + RIM[k][1]), yaw = Math.atan2(p.x - rim.x, p.z - rim.z);
      if (r.posing !== 'hold') r.pose('hold', .6); if (Math.hypot(R.x - p.x, R.z - p.z) > .1) r.place([p.x, p.z], yaw, H.y); R.yaw = yaw; R.fixedY = H.y; R.faceAt = null; R.yawGoal = null; const ph = low * 34 + k * 2.1, hold = 1 - slack;
      GRIP.set(r.d, (s, d, tt, q) => { upright(s, d); const a = Math.sin(ph) * .10 * work, br = Math.sin(tt * 1.4 + q * 9) * .006; s.hips = [0, d.hip - .07 * d.k * hold, d.hipZ - .10 * hold]; s.hipR = [-.02, 0, 0]; s.spine = [.10 - .16 * hold + br, 0, 0]; s.chest = [.10, 0, 0]; s.head = [.22, 0, 0]; s.footL = [.15, d.ankle, .16, 0, .2]; s.footR = [-.15, d.ankle, -.16, 0, -.4];
        s.L = { sp: 2, at: [.02, 1.08 * d.k + a, .44 - a * .5], pole: [.8, -.7, -.4], rot: [-.1, 0, .9], curl: 1.2 }; s.R = { sp: 2, at: [.03, .95 * d.k - a, .30 + a * .5], pole: [.8, -.6, -.5], rot: [-.1, 0, .6], curl: 1.2 }; s.look = [.8, .5]; });
      const A = palm(r, 'L'), B = palm(r, 'R'), tail = p.clone().addScaledVector(side(yaw), .34).setY(y); ropes.set(k - 1, [tail, B.clone().lerp(tail, .55).setY(y + .3), B, A, rim, mat.corners[k]], slack * .16 + .01); if (R.energy < .1) R.lookAt = mat.middle().setY(H.y - 1.5); }
    const c = w.camera, a = Math.sin(low * 34) * .05 * work, hand = c.localToWorld(tmp.set(.04, -.30 + a, -.50)).clone(), rim = new V(H.x + RIM[0][0], y, H.z + RIM[0][1]); if (/room|below/.test(now)) ropes.set(3, [rim, rim, rim]); else ropes.set(3, [w.feet.clone().add(new V(.42, .02, .15)), c.localToWorld(new V(.10, -.62, -.26)), hand, rim, mat.corners[0]], slack * .14 + .008);
  }
  function hang(dt: number) {
    low += clamp(lowTo - low, -dt * .5, dt * .22); const H = HOLE(), y = lerp(H.y + .34, H.y - 2.785, low), free = soft(low * 5) * (1 - soft(low * 1.6 - .6)), p = new V(H.x + .02 + Math.sin(t * .9) * .035 * free, y, H.z + .02 + Math.sin(t * .67 + 1) * .04 * free), yaw = Math.sin(t * .5) * .05 * free, ground = low > .985;
    flat(p, yaw, 0); if (!ground) { mat.sag = .10; mat.corners.forEach((c, i) => { c.y += .10 + Math.sin(t * 1.1 + i * 1.7) * .02 * (.4 + free); }); } if (ground && mode === 'ropes') mode = 'down';
    slack += ((ground ? 1 : 0) - slack) * Math.min(1, dt * 2); lines(dt);
  }

  // he gets up ----------------------------------------------------------------------------------------------
  async function rise() {
    const r = rig('nahum'); if (!r) return; const R = raw(r), wait = (n: number) => h.until(dt => (n -= dt) > 0 ? undefined : true), H = HOLE(), fl = H.y - 2.8; await wait(.2); risen = true; r.group.userData.bare = false; r.group.rotation.x = r.group.rotation.z = 0; R.fixedY = fl; R.y = fl;
    const k0 = r as unknown as { k: number }; r.pose('sit_ground', 1.5); await h.until(() => { const k = k0.k; lieK = 1 - k * k * k * (k * (6 * k - 15) + 10); return k >= 1 ? true : undefined; }); lieK = 0; await wait(.1); r.look(mark('cap_floor', 0, .4, .3)); await wait(.3); R.fixedY = fl; r.pose('stand', 1.4); await wait(1.5); r.look(mark('cap_jesus', 0, 0, 1.55)); await wait(1.0); 
    r.face(mark('cap_floor', 0, 1.2)); await wait(.5); r.pose('work', .8); await wait(.8); mat.flat = false; mat.roll.visible = true; coil = .001; await wait(.9); coil = 1; under(r); r.pose('hold', .7); await wait(.5); out = true; void greet().catch(() => {});
    const path: P2[] = [[-437.9, -330.9], [-439.1, -329.6], [-439.25, -327.6], [-438.7, -326.2], [-435.6, -325.8], [-432.6, -326.6], [-431.7, -327.6], [-432.6, -327.95], [-433.6, -327.9], [-436.5, -327.9], [-436.9, -328.6], [-436.45, -329.0]];
    R.fixedY = undefined; await r.walkTo(path, 2.7); risenUp = true; R.fixedY = undefined; r.place([R.x, R.z], R.yaw, H.y); R.fixedY = H.y; r.pose('stand', .5); GRIP.delete(r.d); coil = 2; r.face(w.feet.clone());
  }
  let out = false, risenUp = false, hid = false, stepped = 0; const loose = new Set<string>(), JOEL: P2 = [-434.75, -329.15], last = new V();
  /** He has gone from under the hole and comes up by the stair: Joel lets go of his rope and runs to look over the edge, the others turn, and you hear him before you see him. */
  async function greet() {
    const n = rig('nahum'), j = rig('joel'), H = HOLE(), edge = new V(-434.3, H.y + .6, -327.9), wait = (k: number) => h.until(dt => (k -= dt) > 0 ? undefined : true); if (!n || !j) return;
    await h.until(() => raw(n).z > H.z + 1.0 ? true : undefined); hid = true; const free = (r: Rig) => { r.pose('stand', .5); GRIP.delete(r.d); raw(r).fixedY = H.y; r.model.traverse(o => { if (o.name === 'lining') o.visible = false; }); }; loose.add('joel'); free(j); await wait(.3); await j.walkTo([[-435.6, -331.1], [-435.5, -329.9], JOEL], 2.1); raw(j).fixedY = H.y; j.face(edge);
    for (const id of ['perez', 'reuben']) { const r = rig(id); if (!r) continue; loose.add(id); free(r); r.face(edge); await wait(.35); }
    await h.until(() => risenUp || face.y > H.y + .5 ? true : undefined); hid = false; j.gesture('open_hands'); await wait(.5); rig('reuben')?.pose('awe', .7); await h.until(() => risenUp ? true : undefined); await wait(1.2); rig('reuben')?.pose('stand', .8); j.face(n.group.position.clone());
  }
  /** the roll under his left arm */
  const under = (r: Rig) => GRIP.set(r.d, (s, d, tt) => { upright(s, d); s.L = { sp: 2, at: [.27, d.hip * 1.06, .16], pole: [1, -.2, -.6], rot: [0, 0, .9], curl: .7 }; const sp = raw(r).speed, sw = Math.sin(tt * 5.3) * .16 * Math.min(1, sp); s.R = { sp: 0, at: [.12, -.93, .14 + sw], pole: [.3, -.1, -1], rot: [.05, 0, 0], curl: .5 }; s.clav = [.08, 0]; s.look = [1, .7]; });
  function rolled() {
    const r = rig('nahum'), o = mat.roll; if (coil === 1 && r) { const f = fwd(raw(r).yaw), l = side(raw(r).yaw), q = r.group.position; o.position.copy(q).addScaledVector(l, -.27).addScaledVector(f, .03); o.position.y = q.y + r.d.hip * 1.24; o.rotation.set(PI / 2 - .16, 0, 0); o.rotation.order = 'YXZ'; o.rotation.y = raw(r).yaw; }
    else if (coil > 0 && coil < 1) { coil = Math.min(.99, coil + .02); const f = mark('cap_floor'); const p = HOLE(); o.rotation.order = 'YXZ'; o.rotation.set(0, 0, PI / 2); o.position.set(p.x + .02, f.y + .1, lerp(p.z - .7, p.z + .35, coil)); }
    else if (coil === 2) { const p = mark('cap_hole', 2.95, .45); o.rotation.order = 'YXZ'; o.rotation.set(-.2, 0, .06); o.position.set(p.x, p.y + .41, p.z); }
  }
  /** Nobody below keeps his eyes to himself. */
  /** The men on the bench are only ever seen from the roof or across the room: the light body will do. */
  const small = w.quality === 'low', plain = new WeakSet<object>(), /** no shadows are drawn on phones, so neither are the bodies that only cast them */ bodies = new WeakSet<object>(), lighten = () => { for (const [id, p] of w.cast) { const r = p as unknown as Rig; if (small && !bodies.has(r)) { bodies.add(r); r.group.traverse(o => { if (o.name === 'ghost') o.layers.disableAll(); }); } const friend = /^(perez|joel|reuben)$/.test(id), him = id === 'jesus', he = id === 'nahum'; if (!friend && !him && !(he && small) && !/^(scribe|bystander)/.test(id) || plain.has(r) || !r.detail) continue; plain.add(r); const was = r.detail; r.detail = () => { const n = r.near; r.near = n + ((he ? /^(lowered|lowered_back|standing)$/.test(now) && r.group.position.y < H46() - 1.2 : him ? small && /^(dig|open|down)/.test(now) : !friend || /^(lowered_room|nahum_below)$/.test(now) || small && (/^(perez|reuben)$/.test(id) && mode === 'carry' || id === 'reuben' && now === 'roof' || (id !== 'joel' || now === 'standing' && !loose.has(id)) && /^(lowered|standing)/.test(now) || /^(dig|open|down)/.test(now))) ? 9 : 0); was(); r.near = n; }; } };
  // a lining: where an arm lifts the mantle off the tunic you look at cloth, not through the man
  const lined = new WeakSet<object>(), DYE: Record<string, number> = { perez: 0x2b3a4c, reuben: 0x4e3226, joel: 0x5e4028, nahum: 0x3d4b50 }, shell = new THREE.SphereGeometry(1, 14, 10), dye: THREE.Material[] = [];
  const line = () => { for (const id of Object.keys(DYE)) { const r = rig(id); if (!r || lined.has(r)) continue; lined.add(r); const m = new THREE.MeshStandardMaterial({ color: DYE[id], roughness: .95, emissive: DYE[id], emissiveIntensity: .35 }); dye.push(m); for (const [b, y, z, a, h, c, x = 0] of [['chest', .02, -.01, .165, .15, .098], ['spine', .05, 0, .145, .20, .098], ...(id === 'reuben' ? [['chest', -.05, -.025, .075, .19, .088, .135], ['chest', -.05, -.025, .075, .19, .088, -.135]] : [])] as [string, number, number, number, number, number, number?][]) { const o = r.model.getObjectByName(b); if (!o) continue; const s = new THREE.Mesh(shell, m); const slim = id === 'joel' ? .78 : 1; s.scale.set(a * slim, h, c * slim); s.position.set(x, y, z); s.name = 'lining'; s.receiveShadow = true; o.add(s); } } };
  // what lies under the blanket is not drawn: a robe has a will of its own and would come through it
  type Skin = { g: THREE.BufferGeometry; all: THREE.BufferAttribute; top: THREE.BufferAttribute }; let bed: { r: Rig; under: boolean; l: Skin[] } | null = null;
  const tuck = (on: boolean) => {
    const r = rig('nahum'); if (!r) return; if (bed?.r !== r) { const l: Skin[] = []; r.model.traverse(o => { const m = o as THREE.SkinnedMesh; if (!m.isSkinnedMesh || !/near|far/.test(m.name) || !m.geometry.index) return; const g = m.geometry = m.geometry.clone(), ix = g.index!, p = g.attributes.position, y = r.d.hip * 1.155, keep: number[] = []; for (let i = 0; i < ix.count; i += 3) { const a = ix.getX(i), b = ix.getX(i + 1), c = ix.getX(i + 2); if (Math.max(p.getY(a), p.getY(b), p.getY(c)) > y) keep.push(a, b, c); } l.push({ g, all: ix, top: new THREE.BufferAttribute(ix.array instanceof Uint32Array ? new Uint32Array(keep) : new Uint16Array(keep), 1) }); }); if (!l.length) return; bed = { r, under: false, l }; }
    if (bed.under !== on) { bed.under = on; for (const s of bed.l) s.g.setIndex(on ? s.top : s.all); }
  };
  // a crowd behind walls costs as much as one in front of you: nobody is drawn before he can be seen
  const unseen = () => { const lane = way === LANE && s < GATE - 5 && now === 'carry', shut = now === 'roof' || now === 'dig' || now === 'stair_up'; for (const [id, p] of w.cast) { const court = /^(d\d|i\d|bystander)$/.test(id), room = /^(r\d|scribe_\w|jesus)$/.test(id); if (court) p.group.visible = !(lane || shut); else if (room) p.group.visible = !shut; } };
  const watch = () => { const n = rig('nahum'), up = w.head; if (!n) return; const at = n.group.position.clone(); at.y += risen ? 1.5 : .45; for (const [id, p] of w.cast) { if (!/^(r\d|scribe|jesus)/.test(id)) continue; const R = raw(p as unknown as Rig); if (id === 'jesus') R.lookAt = now === 'down' || faith ? up : turned ? mark('cap_floor', -1.6, -2.2, 1.15) : at; else if (now === 'down') R.lookAt = up; else if (now !== 'dig' && now !== 'open' && !out) R.lookAt = at; } };

  // the story asks ------------------------------------------------------------------------------------------
  const TWICE: Record<string, string[]> = { carry: ['carry', ''], door: ['door', ''], stair: ['stair', 'stair_up'], down: ['down', 'down_ropes'], lowered: ['lowered', 'lowered_room', 'lowered_back'], mend: ['mend', 'mend_shore'] };
  let beat = h.from;
  const own: Own = {
    which(k) { if (/_close$/.test(k)) return k === 'jesus_close' && now !== 'nahum_below' ? k : ''; const n = seen.get(k) ?? 0, L = TWICE[k]; seen.set(k, n + 1); const r = L ? L[Math.min(n, L.length - 1)] : k; if (r) now = r; return r; },
    stage(how, cut) {
      own.see = now === 'standing' ? eye.copy(face) : null; all.visible = true; const jump = how === 'jump', H = HOLE();
      if (!cut) { if (now === 'standing' && !gone) { gone = true; void rise().catch(() => {}); } if (now === 'down') { mode = 'laid'; } return; }
      w.free = true; w.pace = 1; climbing = walking = false; ropes.mesh.visible = false; mat.flat = true; mat.roll.visible = false; tipTo = 0;
      if (now === 'carry') { mode = 'carry'; put(LANE, jump && h.from > 15 ? GATE : 0); you0(); }
      else if (now === 'door') { mode = 'carry'; put(LANE, DOOR); you0(-.02); }
      else if (now === 'stair') { mode = 'carry'; put(COURT, COURT.long); you0(-.02); }
      else if (now === 'stair_up') { mode = 'carry'; put(STAIR, 0, 1); level = 0; climbing = true; you0(.02); }
      else if (/^(roof|dig|open|down)$/.test(now)) { mode = 'laid'; flat(mark('cap_hole', 1.78, -.5), PI / 2); }
      else if (now === 'down_ropes') { mode = 'ropes'; low = lowTo = 0; slack = 0; ropes.mesh.visible = true; }
      else if (/^(lowered|lowered_back|lowered_room|nahum_below|standing)$/.test(now)) { mode = 'down'; low = lowTo = 1; slack = 1; ropes.mesh.visible = true; if (now === 'standing') { gone = risen = out = risenUp = true; coil = 2; mode = 'risen'; mat.flat = false; const r = rig('nahum'), p = mark('cap_hole', 1.15, 1.7); r?.pose('stand', 0); r?.place([p.x, p.z], 0, p.y); for (const id of CREW) loose.add(id); const j = rig('joel'); j?.pose('stand', 0); j?.place(JOEL, 0, H.y); } }
      else if (/^mend/.test(now)) { mode = 'off'; loose.clear(); mat.flat = false; mat.roll.visible = true; coil = 2; risen = true; const r = rig('nahum'); if (r) { r.group.rotation.x = r.group.rotation.z = 0; r.group.userData.bare = false; GRIP.delete(r.d); } }
      if (jump) { const n = ['open', 'down', 'down_ropes', 'lowered', 'nahum_below', 'lowered_room', 'lowered_back', 'standing'].indexOf(now); w.town.doors.roof_mud?.set(n < 0 ? 0 : .98); w.town.doors.roof_sticks?.set(n < 1 ? 0 : .92); }
      stone.position.copy(mark('cap_hole', 2.01, 1.85)); stone.position.y = H.y + .145; stone.rotation.y = PI / 2; if (/^mend/.test(now)) { stone.rotation.y = 0; rowAt = rowTo = 0; } rowed();
    },
    before(b) {
      beat = S.beats.indexOf(b); own.zoom = beat > 106 ? 1 : undefined; if (beat > 106) own.see = null; faith = beat === 65 || beat === 66; const j = rig('jesus'), was = turned; turned = beat > 76 && beat < 81; if (j && was !== turned) j.face(turned ? mark('cap_floor', -1.6, -2.2, 1.15) : mark('cap_floor', 0, .9, .4));
      if (b.t === 'shot' && b.how === 'walk') { if (b.to === 'door') return go(LANE, DOOR, 'Carry him to the door'); if (b.to === 'stair') return go(COURT, COURT.long, 'Carry him round to the stair'); }
      if (b.t === 'say' && b.who === 'nahum' && now === 'standing' && !risenUp) { let n = 0; return h.until(dt => (n += dt) > 14 || risenUp || (rig('nahum') && raw(rig('nahum')!).y > 46.2) ? true : undefined).then(() => {}); }
      if (b.t === 'say' && b.who === 'crowd' && now === 'standing' && !out) { let n = 0; return h.until(dt => (n += dt) > 8 || out ? true : undefined).then(() => {}); }      // they say it when he walks out past them
      if (b.t === 'act' && b.to === 'open') w.crouch(.62);
    },
    act(b) { if (b.kind === 'row' && now === 'carry') return go(LANE, GATE, b.ask!); return undefined; },
    hands(k, p) {
      if (k === 'steady' && climbing) { if (p > level) level = p; tipTo = p < prev - 1e-4 ? .16 : 0; prev = p; }
      else if (k === 'rub' && now === 'dig') { w.town.doors.roof_mud?.set(soft(p) * .98); if (p > 0) w.crouch(.62); } else if (k === 'strike' && now === 'open') { w.crouch(.5); w.town.doors.roof_sticks?.set(p * .92); }
      else if (k === 'pull' && mode === 'ropes') lowTo = p; else if (k === 'row' && now === 'mend') rowTo = p * 6;
    },
    face(who) { return who === (rig('nahum') as unknown) && !risen ? face : null; },
    point(n) { const r = rig('nahum'), H = HOLE(); if (n === 'face' && r) return face.clone(); if (n === 'mat') return mat.middle(); if (n === 'rope') return new V(H.x + RIM[0][0], H.y + .03, H.z + RIM[0][1]).lerp(mat.corners[0], .3); if (n === 'roller') return stone.position.clone(); return H; },
    update(dt) {
      t += dt; if (mode === 'off') { lighten(); tuck(false); rowed(); rolled(); return; }
      if (mode === 'carry') carry(dt); else if (mode === 'ropes' || mode === 'down') { if (gone && risen) { slack = 1; lines(dt); mat.group.visible = true; } else hang(dt); if (coil) rolled(); }
      else if (mode === 'laid') flat(mark('cap_hole', 1.78, -.5), PI / 2); else if (mode === 'risen') rolled();
      if (!mat.roll.visible) lie();
      const r = rig('nahum'); if (r && lieK > 0) r.model.position.z -= LIE * lieK; if (r && !risen) { const R = raw(r), talk = R.energy > .15, j = rig('joel'); gaze(mode === 'laid' && !talk && Math.sin(t * .35) > -.2 ? mark('cap_shore').add(new V(-30, 9, -20)) : mode === 'down' && now !== 'down' ? mark('cap_jesus', 0, 0, 1.6) : !talk && j && Math.sin(t * .5) > .55 ? j.group.position.clone().add(new V(0, 1.55, 0)) : w.head); }
      if (r && out && !risenUp) { const R = raw(r); if (R.x > -432.35 && R.z < -326.3) steps = true; if (steps && last.distanceTo(r.group.position) > .5) { last.copy(r.group.position); void h.snd.sfx('climb_step', .16 + .4 * clamp((R.y - 43.6) / 2.8, 0, 1), .94 + .06 * (stepped++ % 2)); } if (steps) R.fixedY = R.z < -328.55 || R.x < -437 ? H46() : ground(R.x, R.z, slope(R.x) + .15); }
      if (own.see) { if (hid) eye.set(JOEL[0], H46() + 1.25, JOEL[1]); else eye.copy(face); } if (hid || steps && !risenUp) for (const id of CREW) { const q = rig(id); if (q && loose.has(id)) raw(q).lookAt = face.clone(); }
      bounce.set(/^(lowered|nahum_below|standing|down)/.test(now) ? 1 : 0); soft_.set(/room|below/.test(now) ? 1 : 0); fill.set(climbing ? 1 : 0); if (climbing) fill.pos.copy(w.feet).add(new V(1.1, 2.1, 1.5));
      watch(); unseen(); lighten(); line(); tuck(!risen); rowed(dt); if (r) { const q = r.model.getObjectByName('head'); if (q) { r.model.updateWorldMatrix(true, true); q.getWorldPosition(face); face.y += .05; } settle(r); }
    },
    stop() { shell.dispose(); dye.forEach(m => m.dispose()); bounce.remove(); soft_.remove(); fill.remove(); if (lamp) lamp.castShadow = lampWas; all.removeFromParent(); w.free = true; all.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh) { m.geometry.dispose(); for (const x of [m.material].flat()) { (x as THREE.MeshStandardMaterial).map?.dispose(); x.dispose(); } } }); },
  };
  function rowed(dt = 0) { if (!/^mend/.test(now)) return; rowAt += clamp(rowTo - rowAt, -dt * 1.2, dt * 1.2); const H = HOLE(), k = .5 - .5 * Math.cos(rowAt * PI), z = lerp(1.0, -.9, k); stone.position.set(H.x, H.y + .15, H.z + z); stone.children[0].rotation.x = -k * 1.9 / .14; }
  void you; void slot;
  return own;
}
