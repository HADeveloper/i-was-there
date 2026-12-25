import * as THREE from 'three';
import layout from '../../../content/world/judea.json';
import type { Ctx, Land, Part, Solid } from '../types';
import { soften, wear } from '../people/cloth';
import { faceDrive } from '../people/face';
import { Beast, type Mode, type Nature } from './beast';
import { thingFile, townFile } from '../ahead';
import { glb } from '../fetch';
import { loadHeld } from './held';
import { Herd, hairs, loader } from './rig';
import { Shade, shade } from './shade';

// Animals and hand props. Animals are drawn per kind (rig.ts) and thought about one by one (beast.ts); this file gives them company and manners.
export type Kind = 'sheep' | 'lamb' | 'goat' | 'donkey' | 'ox' | 'camel' | 'horse';
export interface Animal { group: THREE.Object3D; pose(p: 'lie' | 'stand' | 'graze' | 'sleep' | string): void; walkTo(path: [number, number][], speed?: number): Promise<void>; look(t: THREE.Vector3 | null): void; seat(h: number, back: number, p: THREE.Vector3, q: THREE.Quaternion): THREE.Vector3; gait(): [number, number]; /** lays a woven blanket on its back (donkey), or takes it off */ dress(on: boolean): void }
export interface Flock { alert(on?: boolean, to?: THREE.Vector3): void; scatter(from?: THREE.Vector3): void; animals: Animal[] }
export interface Things extends Part { flock(at: [number, number], n: number, radius: number): Flock; animal(kind: Kind | string, at: [number, number], yaw: number): Animal; prop(kind: string): THREE.Object3D; readonly ids: string[]; /** `animal:donkey`, `prop:loaf`: there when this resolves */ need(what: string[]): Promise<void> }
// neck: how a bow of the head is shared between the two neck joints and the head
const N: Record<Kind, Nature & { wool: number; curl: number }> = {
  sheep: { speed: .8, run: 1.55, stride: .72, turn: 1.7, lift: .055, neck: [.95, .45, -.42], earsUp: 1, chew: 1, size: [.88, 1.12], side: 1, wool: 1, curl: 3.4 },
  lamb: { speed: .6, run: 1.1, stride: .8, turn: 2.6, lift: .08, neck: [.95, .45, -.42], earsUp: 1, chew: .3, size: [.96, 1.04], side: 1, wool: .8, curl: 5.2 },
  goat: { speed: .85, run: 1.6, stride: .85, turn: 1.9, lift: .06, neck: [.95, .45, -.42], earsUp: 1, chew: 1, size: [.93, 1.05], side: 1, wool: .45, curl: 11 },
  donkey: { speed: 1.15, run: 2.4, stride: .92, turn: 1.1, lift: .05, neck: [.85, .45, -.42], earsUp: 1.6, chew: .5, size: [1, 1], side: .6, wool: .45, curl: 11 },
  ox: { speed: .95, run: 2.2, stride: .9, turn: .8, lift: .045, neck: [.8, .45, -.3], earsUp: 1, chew: 1, size: [1, 1], side: .8, wool: .4, curl: 11 },
  camel: { speed: 1.25, run: 2.8, stride: .95, turn: .7, lift: .05, neck: [1, .75, -.35], earsUp: 1, chew: 1, size: [.96, 1.04], side: .3, wool: .45, curl: 12 },
  horse: { speed: 1.5, run: 4.2, stride: 1.30, turn: 1.0, lift: .07, neck: [.85, .45, -.42], earsUp: 1.4, chew: .4, size: [1.27, 1.31], side: .5, wool: .4, curl: 11 },
};
/** The young child looks at you: his eyes first, then his head, and now and then away for a moment, as small children do. He blinks and breathes. */
function child(o: THREE.Object3D) {
  const head = o.getObjectByName('child_head'), face = o.getObjectByName('child_face') as THREE.SkinnedMesh | undefined, body = o as THREE.SkinnedMesh; if (!head || !face) return o; const v = new THREE.Vector3(), at = new THREE.Vector3(); let last = 0, yaw = 0, pitch = 0, ey = 0, ep = 0, away = 0, next = 6, wink = 2, shut = 0; const C = THREE.MathUtils.clamp, drive = faceDrive(face);
  body.onBeforeRender = (_r, _s, cam) => {
    const now = performance.now() / 1000, dt = last ? Math.min(.1, now - last) : 0; if (last && dt < .004) return; last = now; next -= dt; if (next < 0) { away = away ? 0 : (Math.random() - .5) * 1.1; next = away ? .9 + Math.random() : 5 + Math.random() * 5; }
    if ((wink -= dt) < 0) { shut = 1; wink = Math.random() < .15 ? .3 : 2.2 + Math.random() * 3.5; } shut = Math.max(0, shut - dt * 5.5);
    o.worldToLocal(at.copy(cam.getWorldPosition(v))).sub(head.position); const Y = C(Math.atan2(at.x, at.z) + away, -.5, 1.25), P = C(-Math.atan2(at.y - .075, Math.hypot(at.x, at.z)) + (away ? .16 : 0), -.5, .4), k = 1 - Math.exp(-dt * 2.4), q = 1 - Math.exp(-dt * 14);
    yaw += (Y * .74 - yaw) * k; pitch += (P * .7 - pitch) * k; ey += (C(Y - yaw, -.42, .42) - ey) * q; ep += (C(P - pitch, -.25, .3) - ep) * q; const b = Math.sin(now * 1.9); head.rotation.set(pitch + b * .006, yaw, .05 + Math.sin(now * .37) * .03, 'YXZ'); o.scale.set(1 + b * .0022, 1 + b * .0012, 1 + b * .0035); drive.set({ jaw: 0, round: 0, wide: 0, blink: Math.sin(Math.min(1, shut) * Math.PI), smile: .22 + .18 * Math.sin(now * .23), brow: away ? .25 : 0, gx: ey, gy: ep });
  };
  return o;
}
/** His clothes, skin and curls take the light the way the people's do (people/cloth.ts); colours are kept as square roots in the file. */
function childLooks(o: THREE.Object3D) {
  const seen = new Set<THREE.Material>(); o.traverse(n => { const m = n as THREE.Mesh; if (!m.isMesh) return; const w = m.material as THREE.MeshStandardMaterial; if (seen.has(w)) return; seen.add(w); if (w.name === 'child_face') return;
    if (w.name === 'child_hair') { w.alphaTest = .38; w.alphaToCoverage = true; w.transparent = false; w.depthWrite = true; w.side = THREE.DoubleSide; w.onBeforeCompile = s => { s.fragmentShader = soften(s.fragmentShader).replace('#include <common>', '#include <common>\nfloat vSoft = .5;').replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal *= faceDirection;'); }; w.customProgramCacheKey = () => 'curls1'; return; }
    wear(m as THREE.SkinnedMesh); const was = w.onBeforeCompile, key = w.customProgramCacheKey(); w.onBeforeCompile = (s, r) => { was.call(w, s, r); s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.rgb * vColor.rgb;'); }; w.customProgramCacheKey = () => key + 'child'; });
}
/** The staff comes with the child's own hand round it, which is only there while the staff hangs from the camera; in anybody else's hand it is just a stick. Foot on 0, grip .92 up. */
function staff(o: THREE.Object3D) {
  const hand = o.getObjectByName('staff_hand'); if (!hand) return o; hand.visible = false; hand.traverse(m => { m.castShadow = false; }); let first = true;
  o.traverse(m => { if (first && (m as THREE.Mesh).isMesh && !(m instanceof Shade) && !hand.getObjectById(m.id)) { first = false; m.onBeforeRender = () => { let mine = false; for (let q: THREE.Object3D | null = o; q; q = q.parent) mine ||= (q as THREE.Camera).isCamera; hand.visible = !!mine; }; } }); return o;
}
const R = (a: number, b: number) => a + Math.random() * (b - a);
const inside = (s: Solid, x: number, z: number, pad: number) => { const dx = x - s.x, dz = z - s.z; if (s.r !== undefined) return Math.hypot(dx, dz) < s.r + pad; const c = Math.cos(s.yaw), n = Math.sin(s.yaw), a = dx * c - dz * n, b = dx * n + dz * c; return Math.abs(a) < s.w / 2 + pad && Math.abs(b) < s.d / 2 + pad; };
export async function createThings(ctx: Ctx, land: Land): Promise<Things> {
  const group = new THREE.Group(), high = ctx.quality !== 'low', herds = new Map<Kind, Herd>(), all: Beast[] = [], flocks: { list: Beast[]; at: [number, number]; r: number; on: number; to: THREE.Vector3; fled: boolean }[] = [], free = new Map<Kind, number[]>(), url = `${ctx.base}world/things/`;
  const props = new Map<string, THREE.Object3D>(), dark = new Map<string, () => void>(); let held: (() => THREE.Object3D) | null = null;
  const kind = async (k: Kind) => { const h = await new Herd(k).load(`${url}${k}.glb`, high ? N[k].wool : N[k].wool >= .8 ? -1 : -2, N[k].curl, high, ctx.quality === 'high' ? { sheep: .026, lamb: .009, goat: .016, donkey: .016, ox: .012, camel: .055, horse: .010 }[k] : 0); herds.set(k, h); free.set(k, Array.from({ length: 64 }, (_, i) => i)); group.add(h.group); };
  const file = (n: string) => glb(loader, `${url}${n}.glb`).then(g => { for (const o of [...g.scene.children]) { if (n === 'props' && o.name === 'staff') continue; o.position.set(0, 0, 0); const fine: THREE.Mesh[] = []; o.traverse(m => { const q = m as THREE.Mesh; if (q.isMesh) { fine.push(q); q.castShadow = false; q.receiveShadow = high; const w = q.material as THREE.MeshStandardMaterial; if (w.map) w.map.anisotropy = 4; } }); if (o.name === 'child') childLooks(o); if (high) dark.set(o.name, () => { for (const q of fine) if (!/^staff|_face$|_hair$/.test(q.name)) shade(q, q.name === 'child' ? 1200 : 700); else if (/^staff(_cord)?$/.test(q.name)) q.castShadow = true; }); props.set(o.name, o); } }).catch(e => console.warn(n + ' missing', e));
  const got = new Map<string, Promise<unknown>>(), hair = hairs(url).catch(e => console.warn('hair missing', e)), load = (f: string) => { let p = got.get(f); if (!p) got.set(f, p = N[f as Kind] && !f.startsWith('held') ? hair.then(() => kind(f as Kind)) : f === 'held' ? loadHeld(url, high).then(h => { held = h; }).catch(e => console.warn('held lamb missing', e)) : file(f)); return p; };
  const need = async (what: string[]) => { await Promise.all(what.map(w => load(thingFile(w)))); };
  await Promise.all([hair, ctx.first ? need(ctx.first.things) : Promise.all([...Object.keys(N), 'props', 'close', 'staff', 'child', 'held'].map(load))]);
  // the rooms under a roof, and how high their floors are: an animal stands on that floor and takes the room's light, whatever the hill beneath it does
  const rooms = await townFile().then(D => Object.values(D.rooms).flatMap(([x, y, z, yaw, w, h, d]) => { const f = D.floors.filter(f => Math.hypot(f.x - x, f.z - z) < 1 && f.y < y && f.y > y - h).pop(); return f && y > 0 ? [{ x, z, yaw, w: w + .4, d: d + .4, y: f.y }] : []; })).catch(() => []);
  const roof = (x: number, z: number) => rooms.find(r => { const dx = x - r.x, dz = z - r.z, c = Math.cos(r.yaw), n = Math.sin(r.yaw); return Math.abs(dx * c - dz * n) < r.w / 2 && Math.abs(dx * n + dz * c) < r.d / 2; });
  const f0 = layout.anchors.fold, y0 = f0.yaw * Math.PI / 180, ANGEL = new THREE.Vector3(f0.x + Math.sin(y0) * 21, f0.y + 8.5, f0.z + Math.cos(y0) * 21); ANGEL.y = land.height(ANGEL.x, ANGEL.z) + 8.5;
  const solids = land.solids, clear = (x: number, z: number, pad: number) => !solids.some(s => Math.abs(s.x - x) < 16 && Math.abs(s.z - z) < 16 && inside(s, x, z, pad));
  const add = (k: Kind, x: number, z: number, yaw: number) => { const h = herds.get(k)!, rows = free.get(k)!; const b = new Beast(h, N[k], land.height.bind(land), (x, z) => roof(x, z)?.y); b.row = rows.shift() ?? 63; b.group.position.set(x, land.height(x, z), z); b.group.rotation.y = yaw; if (k === 'sheep' || k === 'goat') { const t = R(.66, 1.05), y = Math.random(); b.tint.setRGB(t, t * (1 - .07 * y), t * (1 - .24 * y)); if (k === 'sheep' && Math.random() < .1) { const d = R(.8, 1.2); b.tint.setRGB(.25 * d, .185 * d, .14 * d); } } else { const t = R(.86, 1.05); b.tint.setRGB(t, t * R(.96, 1.01), t * R(.9, 1)); } all.push(b); return b; };
  const face = (b: Beast): Animal => ({ group: b.group, pose: p => b.pose(p), walkTo: (p, s) => b.walkTo(p, s), look: t => b.look(t), seat: (h, back, p, q) => b.seat(h, back, p, q), gait: () => b.gait, dress: on => { b.dressed = on; } });
  // a soft dark patch where each body meets the ground: the lamps and the moon cast shadows, but nothing else tells the eye that they weigh something
  const PATCH = 96, cv = document.createElement('canvas'); cv.width = cv.height = 64; { const c = cv.getContext('2d')!, g = c.createRadialGradient(32, 32, 0, 32, 32, 32); for (let i = 0; i <= 8; i++) { const t = i / 8; g.addColorStop(t, `rgba(0,0,0,${.62 * (1 - t) ** 1.4})`); } c.fillStyle = g; c.fillRect(0, 0, 64, 64); }
  const patch = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cv), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6, color: 0 }), PATCH); patch.frustumCulled = false; patch.count = 0; patch.renderOrder = 1; group.add(patch);
  const pm = new THREE.Matrix4(), pq = new THREE.Quaternion(), pn = new THREE.Vector3(), ps = new THREE.Vector3(), pp = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), yq = new THREE.Quaternion();
  const ground = (b: Beast) => { if (patch.count >= PATCH - 1) return; const p = b.group.position, S = b.herd.shape.rest, len = (S[2].z - S[1].z) * b.size, wide = S[11].x * 2 * b.size, y = b.group.rotation.y, lie = b.lying, H = (x: number, z: number) => b.indoor ? p.y : land.height(x, z), e = .35; pn.set(H(p.x - e, p.z) - H(p.x + e, p.z), e * 2, H(p.x, p.z - e) - H(p.x, p.z + e)).normalize(); pq.setFromUnitVectors(up, pn).multiply(yq.setFromAxisAngle(up, y));
    for (const k of lie > .5 ? [1.9, 1.35] : [2.3]) { if (patch.count >= PATCH) return; pp.set(p.x, H(p.x, p.z) + .012, p.z); ps.set(wide * k * (1.35 + lie * .9), 1, len * k * (1.15 + lie * .1)); patch.setMatrixAt(patch.count++, pm.compose(pp, pq, ps)); } };
  const eye = new THREE.Vector3(), feet = new THREE.Vector3(), frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), ball = new THREE.Sphere(), W = new THREE.Matrix4(), lit = new THREE.Color(), LAMPLIT: Partial<Record<Kind, THREE.Color>> = { ox: new THREE.Color(.58, .66, .50), donkey: new THREE.Color(.26, .247, .192) }; let frame = 0;
  const flee = (b: Beast, from: THREE.Vector3, far: number, speed: number, home?: { at: [number, number]; r: number }) => { const p = b.group.position, a0 = Math.atan2(p.x - from.x, p.z - from.z); for (let i = 0; i < 9; i++) { const a = a0 + R(-1, 1) * (.35 + i * .2), x = p.x + Math.sin(a) * far, z = p.z + Math.cos(a) * far; if (!clear(x, z, .5) || home && Math.hypot(x - home.at[0], z - home.at[1]) > home.r * 1.35 + 1 || all.some(o => o !== b && Math.hypot(o.group.position.x - x, o.group.position.z - z) < .75)) continue; void b.walkTo([[x, z]], speed); return true; } return false; };
  // single sheep are looked at one after another, so no two in a row are alike: size, then the shade of the wool
  const LOOKS = [[1.02, .98, .93, .83], [.88, .80, .76, .69], [1.12, .90, .82, .67], [.95, .27, .20, .15], [1.07, .70, .67, .61], [.84, 1.04, 1, .93], [1, .60, .50, .39]]; let nth = 0;
  const things: Things = {
    group, need, get ids() { return [...props.keys()]; },
    animal(kind, at, yaw) { const k = (N[kind as Kind] ? kind : 'sheep') as Kind, b = add(k, at[0], at[1], yaw + Math.PI); if (k === 'sheep') { const [z, r, g, l] = LOOKS[nth++ % LOOKS.length], q = R(.96, 1.04); b.size = z * R(.98, 1.02); b.group.scale.setScalar(b.size); b.tint.setRGB(r * q, g * q, l * q); } b.settle('stand'); group.add(b.group); return face(b); },
    flock(at, n, radius) {
      const list: Beast[] = []; for (let i = 0; i < n; i++) {
        let x = at[0], z = at[1]; for (let t = 0; t < 60; t++) { const a = R(0, 6.28), r = radius * Math.sqrt(Math.random()) * (1 + t * .01); x = at[0] + Math.sin(a) * r; z = at[1] + Math.cos(a) * r; if (clear(x, z, .55) && !all.some(o => Math.hypot(o.group.position.x - x, o.group.position.z - z) < 1.12 - t * .006)) break; }
        const b = add('sheep', x, z, R(0, 6.28)), q = Math.random(); b.settle((q < .24 ? 'sleep' : q < .5 ? 'lie' : q < .74 ? 'stand' : 'graze') as Mode); group.add(b.group); list.push(b);
      }
      const F = { list, at, r: radius, on: 0, to: ANGEL.clone(), fled: false }; flocks.push(F);
      return { animals: list.map(face), alert(on = true, to) { F.on = on ? 1e-3 : 0; F.fled = false; if (to) F.to.copy(to); for (const b of list) { const w = R(0, .5); setTimeout(() => { b.startle(on); b.look(on ? F.to : null); }, w * 1000); if (!on) b.pose(Math.random() < .55 ? 'lie' : 'stand'); } }, scatter(from) { for (const b of list) { if (Math.random() < .55) flee(b, from ?? F.to, R(.8, 2.4), R(1, 1.9), F); } } };
    },
    prop(kind) {
      if (kind === 'lamb' && held) return held();
      const p = props.get(kind); if (!p) return new THREE.Object3D(); dark.get(kind)?.(); dark.delete(kind); const o = p.clone(); return kind === 'child' ? child(o) : kind === 'staff' ? staff(o) : o;
    },
    update(dt, _t, cam) {
      frame++; cam.getWorldPosition(eye); feet.copy(eye); feet.y -= 1.4; frustum.setFromProjectionMatrix(pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse.copy(cam.matrixWorld).invert())); herds.forEach(h => h.begin()); patch.count = 0;
      for (const F of flocks) if (F.on) { F.on += dt; if (F.on > 5.5 && !F.fled) { F.fled = true; for (const b of F.list) if (Math.random() < .4) setTimeout(() => { if (F.on) { b.pose('stand'); flee(b, F.to, R(.7, 2), R(.7, 1.6), F); } }, R(0, 5000)); } }
      for (let i = all.length - 1; i >= 0; i--) {
        const b = all[i], root = b.mode === 'held' ? (b.group.updateWorldMatrix(true, false), true) : false, p = root ? eye : b.group.position, d = p.distanceTo(eye), k = b.herd.kind as Kind, big = k === 'camel' || k === 'ox' || k === 'donkey' ? 1.8 : 1;
        if (d > 170) { if (!b.walking && b.group.parent) continue; }
        const near = d < 34; ball.center.copy(p); ball.center.y += .7; ball.radius = k === 'camel' ? 2 : 1.2; const seen = root || frustum.intersectsSphere(ball);
        // manners: make room for the child who walks up to them
        if (!root && near && b.meet && !b.indoor && !b.walking) { const q = Math.hypot(p.x - eye.x, p.z - eye.z), room = k === 'sheep' || k === 'lamb' || k === 'goat' ? .95 : 1.25; if (q < room && Math.abs(p.y - feet.y) < 1.2) flee(b, feet, R(.9, 1.5), N[k].speed * 1.15); }
        if (b.walking || b.mode === 'held' || seen && (near || (frame + i) % (d < 70 ? 2 : 5) === 0) || near && (frame + i) % 3 === 0 || !b.group.userData.on) { const gap = b.group.userData.gap ?? 0; b.update(Math.min(.1, dt + gap), feetEye, near); b.group.userData.gap = 0; b.group.userData.on = true; } else b.group.userData.gap = (b.group.userData.gap ?? 0) + dt;
        if (b.dead) { all.splice(i, 1); free.get(k)!.push(b.row); continue; }
        if (!b.group.parent || !(seen || d < 26)) continue; if (!root) b.group.updateWorldMatrix(true, false); const lod = root ? 0 : d < (high ? 3.4 : 2) * big ? 0 : d < (high ? 13 : 8) * big ? 1 : 2;
        W.copy(b.group.matrixWorld); const tint = b.indoor && LAMPLIT[k] ? lit.copy(b.tint).multiply(LAMPLIT[k]!) : b.tint; b.herd.put(b.row, lod, W, tint, b.indoor); if (b.dressed && d < 90) b.herd.drape(b.row, W, b.indoor); if (d < 60) b.herd.cast(b.row, W); if (d < 40) ground(b); if (seen && d < (k === 'sheep' ? 11 : 3.8 * big)) b.herd.fluff(b.row, W, tint, b.indoor, d < 1.5 * big ? 0 : d < 2.5 * big ? 1 : d < 3.8 * big ? 2 : d < 7 ? 3 : 4);
      }
      herds.forEach(h => h.end()); patch.visible = patch.count > 0; patch.instanceMatrix.needsUpdate = true;
    },
  }; const feetEye = eye; return things;
}
