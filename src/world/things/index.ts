import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import layout from '../../../content/world/judea.json';
import type { Ctx, Land, Part, Solid } from '../types';
import { Beast, type Mode, type Nature } from './beast';
import { Herd } from './rig';

// Animals and hand props. Animals are drawn per kind (rig.ts) and thought about one by one (beast.ts); this file gives them company and manners.
export type Kind = 'sheep' | 'lamb' | 'goat' | 'donkey' | 'ox' | 'camel';
export interface Animal { group: THREE.Object3D; pose(p: 'lie' | 'stand' | 'graze' | 'sleep' | string): void; walkTo(path: [number, number][], speed?: number): Promise<void>; look(t: THREE.Vector3 | null): void }
export interface Flock { alert(on?: boolean, to?: THREE.Vector3): void; scatter(from?: THREE.Vector3): void; animals: Animal[] }
export interface Things extends Part { flock(at: [number, number], n: number, radius: number): Flock; animal(kind: Kind | string, at: [number, number], yaw: number): Animal; prop(kind: string): THREE.Object3D; ids: string[] }
// neck: how a bow of the head is shared between the two neck joints and the head
const N: Record<Kind, Nature & { wool: number; curl: number }> = {
  sheep: { speed: .8, run: 1.5, stride: .85, turn: 1.7, lift: .055, neck: [.95, .45, -.42], earsUp: 1, chew: 1, size: [.92, 1.06], side: 1, wool: 1, curl: 62 },
  lamb: { speed: .6, run: 1.1, stride: .8, turn: 2.6, lift: .08, neck: [.95, .45, -.42], earsUp: 1, chew: .3, size: [.96, 1.04], side: 1, wool: .8, curl: 120 },
  goat: { speed: .85, run: 1.6, stride: .85, turn: 1.9, lift: .06, neck: [.95, .45, -.42], earsUp: 1, chew: 1, size: [.93, 1.05], side: 1, wool: .4, curl: 90 },
  donkey: { speed: 1.15, run: 2.4, stride: .92, turn: 1.1, lift: .05, neck: [.85, .45, -.42], earsUp: 1.6, chew: .5, size: [1, 1], side: .6, wool: .25, curl: 160 },
  ox: { speed: .95, run: 2.2, stride: .9, turn: .8, lift: .045, neck: [.8, .45, -.3], earsUp: 1, chew: 1, size: [1, 1], side: .8, wool: .15, curl: 160 },
  camel: { speed: 1.25, run: 2.8, stride: .95, turn: .7, lift: .05, neck: [1, .75, -.35], earsUp: 1, chew: 1, size: [.96, 1.04], side: .3, wool: .3, curl: 70 },
};
const R = (a: number, b: number) => a + Math.random() * (b - a);
const inside = (s: Solid, x: number, z: number, pad: number) => { const dx = x - s.x, dz = z - s.z; if (s.r !== undefined) return Math.hypot(dx, dz) < s.r + pad; const c = Math.cos(s.yaw), n = Math.sin(s.yaw), a = dx * c - dz * n, b = dx * n + dz * c; return Math.abs(a) < s.w / 2 + pad && Math.abs(b) < s.d / 2 + pad; };
export async function createThings(ctx: Ctx, land: Land): Promise<Things> {
  const group = new THREE.Group(), high = ctx.quality !== 'low', herds = new Map<Kind, Herd>(), all: Beast[] = [], flocks: { list: Beast[]; at: [number, number]; r: number; on: number; to: THREE.Vector3; fled: boolean }[] = [], free = new Map<Kind, number[]>(), url = `${ctx.base}world/things/`;
  const props = new Map<string, THREE.Object3D>();
  await Promise.all([...(Object.keys(N) as Kind[]).map(async k => { const h = await new Herd(k).load(`${url}${k}.glb`, high ? N[k].wool : 0, N[k].curl, high, { sheep: .066, lamb: .032 }[k as string] ?? 0, ctx.quality === 'high' ? { sheep: .026, lamb: .009 }[k as string] ?? 0 : 0); herds.set(k, h); free.set(k, Array.from({ length: 64 }, (_, i) => i)); group.add(h.group); }),
    new GLTFLoader().loadAsync(`${url}props.glb`).then(g => { for (const o of [...g.scene.children]) { o.position.set(0, 0, 0); o.traverse(m => { const q = m as THREE.Mesh; if (q.isMesh) { q.castShadow = q.receiveShadow = high; const w = q.material as THREE.MeshStandardMaterial; if (w.map) w.map.anisotropy = 4; } }); props.set(o.name, o); } }).catch(e => console.warn('props missing', e))]);
  const f0 = layout.anchors.fold, y0 = f0.yaw * Math.PI / 180, ANGEL = new THREE.Vector3(f0.x + Math.sin(y0) * 21, f0.y + 8.5, f0.z + Math.cos(y0) * 21); ANGEL.y = land.height(ANGEL.x, ANGEL.z) + 8.5;
  const solids = land.solids, clear = (x: number, z: number, pad: number) => !solids.some(s => Math.abs(s.x - x) < 16 && Math.abs(s.z - z) < 16 && inside(s, x, z, pad));
  const add = (k: Kind, x: number, z: number, yaw: number) => { const h = herds.get(k)!, rows = free.get(k)!; const b = new Beast(h, N[k], land.height.bind(land)); b.row = rows.shift() ?? 63; b.group.position.set(x, land.height(x, z), z); b.group.rotation.y = yaw; const t = R(.82, 1.06); b.tint.setRGB(t, t * R(.96, 1.01), t * R(.9, 1)); all.push(b); return b; };
  const face = (b: Beast): Animal => ({ group: b.group, pose: p => b.pose(p), walkTo: (p, s) => b.walkTo(p, s), look: t => b.look(t) });
  const eye = new THREE.Vector3(), feet = new THREE.Vector3(), frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), ball = new THREE.Sphere(), W = new THREE.Matrix4(); let frame = 0;
  const flee = (b: Beast, from: THREE.Vector3, far: number, speed: number, home?: { at: [number, number]; r: number }) => { const p = b.group.position, a0 = Math.atan2(p.x - from.x, p.z - from.z); for (let i = 0; i < 9; i++) { const a = a0 + R(-1, 1) * (.35 + i * .2), x = p.x + Math.sin(a) * far, z = p.z + Math.cos(a) * far; if (!clear(x, z, .5) || home && Math.hypot(x - home.at[0], z - home.at[1]) > home.r * 1.35 + 1 || all.some(o => o !== b && Math.hypot(o.group.position.x - x, o.group.position.z - z) < .75)) continue; void b.walkTo([[x, z]], speed); return true; } return false; };
  const things: Things = {
    group, ids: [...props.keys()],
    animal(kind, at, yaw) { const k = (N[kind as Kind] ? kind : 'sheep') as Kind, b = add(k, at[0], at[1], yaw + Math.PI); b.settle('stand'); group.add(b.group); return face(b); },
    flock(at, n, radius) {
      const list: Beast[] = []; for (let i = 0; i < n; i++) {
        let x = at[0], z = at[1]; for (let t = 0; t < 60; t++) { const a = R(0, 6.28), r = radius * Math.sqrt(Math.random()) * (1 + t * .01); x = at[0] + Math.sin(a) * r; z = at[1] + Math.cos(a) * r; if (clear(x, z, .55) && !all.some(o => Math.hypot(o.group.position.x - x, o.group.position.z - z) < 1.12 - t * .006)) break; }
        const b = add('sheep', x, z, R(0, 6.28)), q = Math.random(); b.settle((q < .5 ? 'sleep' : q < .8 ? 'lie' : q < .92 ? 'stand' : 'graze') as Mode); group.add(b.group); list.push(b);
      }
      const F = { list, at, r: radius, on: 0, to: ANGEL.clone(), fled: false }; flocks.push(F);
      return { animals: list.map(face), alert(on = true, to) { F.on = on ? 1e-3 : 0; F.fled = false; if (to) F.to.copy(to); for (const b of list) { const w = R(0, .5); setTimeout(() => { b.startle(on); b.look(on ? F.to : null); }, w * 1000); if (!on) b.pose(Math.random() < .55 ? 'lie' : 'stand'); } }, scatter(from) { for (const b of list) { if (Math.random() < .55) flee(b, from ?? F.to, R(.8, 2.4), R(1, 1.9), F); } } };
    },
    prop(kind) {
      if (kind === 'lamb') { const b = add('lamb', 0, 0, 0), o = new THREE.Group(), tilt = new THREE.Group(); b.settle('held'); b.group.position.set(0, 0, 0); b.meet = false; b.indoor = true; tilt.rotation.set(.1, -Math.PI / 2 - .3, .06); tilt.position.set(.03, -.045, -.02); tilt.add(b.group); const hold = new THREE.Mesh(new THREE.BoxGeometry(.34, .2, .2)); hold.position.y = .06; hold.visible = false; o.add(tilt, hold); o.name = 'lamb'; return o; }
      const p = props.get(kind); if (p) return p.clone(); const m = new THREE.Mesh(new THREE.SphereGeometry(.12, 16, 12), new THREE.MeshStandardMaterial({ color: 0x6b5a44, roughness: 1 })); m.position.y = .12; const g = new THREE.Group(); g.add(m); return g;
    },
    update(dt, _t, cam) {
      frame++; cam.getWorldPosition(eye); feet.copy(eye); feet.y -= 1.4; frustum.setFromProjectionMatrix(pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse.copy(cam.matrixWorld).invert())); herds.forEach(h => h.begin());
      for (const F of flocks) if (F.on) { F.on += dt; if (F.on > 5.5 && !F.fled) { F.fled = true; for (const b of F.list) if (Math.random() < .4) setTimeout(() => { if (F.on) { b.pose('stand'); flee(b, F.to, R(.7, 2), R(.7, 1.6), F); } }, R(0, 5000)); } }
      for (let i = all.length - 1; i >= 0; i--) {
        const b = all[i], root = b.mode === 'held' ? (b.group.updateWorldMatrix(true, false), true) : false, p = root ? eye : b.group.position, d = p.distanceTo(eye), k = b.herd.kind as Kind;
        if (d > 170) { if (!b.walking && b.group.parent) continue; }
        const near = d < 34; ball.center.copy(p); ball.center.y += .7; ball.radius = k === 'camel' ? 2 : 1.2; const seen = root || frustum.intersectsSphere(ball);
        // manners: make room for the child who walks up to them
        if (!root && near && b.meet && !b.indoor && !b.walking) { const q = Math.hypot(p.x - eye.x, p.z - eye.z), room = k === 'sheep' || k === 'lamb' || k === 'goat' ? .95 : 1.25; if (q < room && Math.abs(p.y - feet.y) < 1.2) flee(b, feet, R(.9, 1.5), N[k].speed * 1.15); }
        if (b.walking || b.mode === 'held' || seen && (near || (frame + i) % (d < 70 ? 2 : 5) === 0) || near && (frame + i) % 3 === 0 || !b.group.userData.on) { const gap = b.group.userData.gap ?? 0; b.update(Math.min(.1, dt + gap), feetEye, near); b.group.userData.gap = 0; b.group.userData.on = true; } else b.group.userData.gap = (b.group.userData.gap ?? 0) + dt;
        if (b.dead) { all.splice(i, 1); free.get(k)!.push(b.row); continue; }
        if (!b.group.parent || !(seen || d < 26)) continue; if (!root) b.group.updateWorldMatrix(true, false); const big = k === 'camel' || k === 'ox' || k === 'donkey' ? 1.8 : 1, lod = root ? 0 : d < (high ? 5 : 2) * big ? 0 : d < (high ? 15 : 8) * big ? 1 : 2;
        W.copy(b.group.matrixWorld); b.herd.put(b.row, lod, W, b.tint); if (d < 4.6 && seen) b.herd.fluff(b.row, W, b.tint);
      }
      herds.forEach(h => h.end());
    },
  }; const feetEye = eye; return things;
}
