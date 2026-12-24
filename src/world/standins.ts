import * as THREE from 'three';
import type { Ctx, Land, Person, Time, Town } from './types';

// Grey shapes that stand in for any part that isn't built yet, so a story can always be walked through.
const H = [[0, 0, 40, 150], [215, 185, 12, 90], [-150, -235, 30, 70], [-335, 150, 48, 90], [385, -300, 6, 130], [120, 290, 10, 80], [-95, 420, 14, 80]];
export async function land(ctx: Ctx): Promise<Land> {
  const height = (x: number, z: number) => { let s = 0, w = 1e-4; for (const [a, b, y, r] of H) { const d = Math.hypot(x - a, z - b) / r, k = 1 / (.05 + d ** 4); s += k * y; w += k; } return s / w; };
  const g = new THREE.Group(), geo = new THREE.PlaneGeometry(960, 960, 240, 240); geo.rotateX(-Math.PI / 2); const p = geo.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, height(p.getX(i), p.getZ(i))); geo.computeVertexNormals();
  g.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0x6d6350, roughness: 1 }))); const sun = new THREE.DirectionalLight(0x9db4e0, .9), sky = new THREE.HemisphereLight(0x31405e, 0x15120e, 1.2); sun.position.set(-60, 90, 40); g.add(sun, sky); const bg = new THREE.Scene(); void bg;
  const T: Record<Time, [number, number, number, number]> = { night: [0x9db4e0, .9, 0x31405e, 1.2], glory: [0xffeccc, 5, 0xfff0d8, 3], predawn: [0x8ea0cc, .6, 0x4a5570, 1.4], dawn: [0xffc48a, 3, 0x8b86a0, 1.5], day: [0xfff3df, 4, 0x9db8dd, 1.6], dusk: [0xffa066, 2, 0x6d6688, 1.3], dark: [0, 0, 0x202020, .5] };
  return { group: g, height, solids: [], update() {}, setTime(t) { const [a, b, c, d] = T[t]; sun.color.set(a); sun.intensity = b; sky.color.set(c); sky.intensity = d; }, fire(pos, size = 1) { const m = new THREE.Mesh(new THREE.ConeGeometry(.22 * size, .6 * size, 7), new THREE.MeshBasicMaterial({ color: 0xff9a3c })); m.position.copy(pos); m.position.y += .3 * size; g.add(m); const l = ctx.lights.add(m.position, 0xff9440, 46 * size, .3, 24); return { set(v) { l.set(v); m.scale.setScalar(Math.max(.1, v)); }, remove() { l.remove(); m.removeFromParent(); } }; } };
}
export async function town(): Promise<Town> { return { group: new THREE.Group(), update() {}, solids: [], floors: [], places: {}, doors: {}, lamps: {}, setTime() {} }; }
export function person(id: string, L: Land): Person {
  const g = new THREE.Group(), m = new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL([...id].reduce((a, c) => a + c.charCodeAt(0), 0) % 100 / 100, .25, .45), roughness: .9 }), body = new THREE.Mesh(new THREE.CylinderGeometry(.18, .32, 1.4, 12), m), head = new THREE.Mesh(new THREE.SphereGeometry(.13, 16, 12), m); body.position.y = .7; head.position.y = 1.56; const nose = new THREE.Mesh(new THREE.BoxGeometry(.05, .05, .08), m); nose.position.set(0, 1.56, .14); g.add(body, head, nose);
  let tgt: THREE.Vector3 | null = null, yaw: number | null = null, path: [number, number][] = [], sp = 1.3, done: (() => void) | null = null, low = 0;
  return { id, group: g, pose(p) { low = p === 'sit' ? .45 : p === 'sit_ground' ? .75 : p === 'kneel' || p === 'bow' ? .5 : p === 'lie' ? 1.2 : 0; body.scale.y = 1 - low / 1.5; body.position.y = .7 * body.scale.y; head.position.y = nose.position.y = 1.56 - low; },
    walkTo(p, s = 1.3) { path = p.slice(); sp = s; done?.(); return new Promise(r => { done = r; }); }, face(t) { if (typeof t === 'number') { yaw = t; tgt = null; } else { tgt = t; yaw = null; } }, look() {}, mouth(v) { nose.scale.y = 1 + v * 2; }, gesture() {}, light() {},
    update(dt) { if (path.length) { const [x, z] = path[0], dx = x - g.position.x, dz = z - g.position.z, d = Math.hypot(dx, dz); if (d < .1) { path.shift(); if (!path.length) { done?.(); done = null; } } else { const s = Math.min(d, sp * dt); g.position.x += dx / d * s; g.position.z += dz / d * s; g.position.y = L.height(g.position.x, g.position.z); g.rotation.y = Math.atan2(dx, dz); } } else if (tgt) g.rotation.y = Math.atan2(tgt.x - g.position.x, tgt.z - g.position.z); else if (yaw !== null) g.rotation.y = yaw + Math.PI; } };
}
