import * as THREE from 'three';
import { HALF, SIZE, shared } from '../land/ground';

// "Now there was much grass in the place" (John 6:10), "the green grass" (Mark 6:39). For this story the slope above the lake is as it is in spring; the land gets its own colours back afterwards.
export const ROCK: [number, number] = [-352.5, -165];
/** the footpath from the shore up to where he sits */
const PATH: [number, number][] = [[-459, -262], [-455, -245], [-453, -228], [-447, -214], [-434, -202], [-418, -193], [-400, -186], [-384, -178], [-371, -170], [-362, -163.5]];
const CURVE = new THREE.CatmullRomCurve3(PATH.map(([x, z]) => new THREE.Vector3(x, 0, z)), false, 'centripetal'), LINE = CURVE.getSpacedPoints(110);
/** how far a point is from the middle of the footpath */
export const offPath = (x: number, z: number) => { let d = 1e9; for (const p of LINE) d = Math.min(d, Math.hypot(p.x - x, p.z - z)); return d; };
export const pathAt = (k: number) => CURVE.getPointAt(Math.min(1, Math.max(0, k)));
const ss = THREE.MathUtils.smoothstep;

export function green() {
  const T = shared.tS.value as THREE.DataTexture, D = T.image.data as unknown as Uint8Array, n = T.image.width, g = (v: number) => (v + HALF) / SIZE * (n - 1), x0 = Math.floor(g(-476)), x1 = Math.ceil(g(-262)), z0 = Math.floor(g(-285)), z1 = Math.ceil(g(-50)), kept = new Uint8Array((x1 - x0 + 1) * (z1 - z0 + 1) * 4);
  let k = 0; for (let j = z0; j <= z1; j++) for (let i = x0; i <= x1; i++) { const q = (j * n + i) * 4, x = i / (n - 1) * SIZE - HALF, z = j / (n - 1) * SIZE - HALF; for (let c = 0; c < 4; c++) kept[k++] = D[q + c]!; const out = ss(x, -474, -466) * (1 - ss(x, -300, -270)) * ss(z, -268, -240) * (1 - ss(z, -84, -56)); const way = 1 - ss(offPath(x, z), .55, 1.25); if (out <= 0 && way <= 0) continue;
    const v = .5 + .5 * Math.sin(x * .21 + Math.sin(z * .17) * 2) * Math.cos(z * .13 + x * .05), set = (c: number, to: number, a: number) => { D[q + c] = Math.round(D[q + c]! + (Math.min(255, Math.max(0, to * 255)) - D[q + c]!) * a); }, beach = 1 - ss(x, -463, -457);
    set(1, .86 + .14 * v, out * (1 - beach)); set(0, .02, out * (1 - beach)); set(2, .03, out * (1 - beach)); set(2, .85 + .15 * v, way); set(1, .10, way * .8); }
  T.needsUpdate = true; shared.uSpring.value.set(-372, -162, 104, 104);
  return () => { shared.uSpring.value.set(0, 0, 0, 0); let k = 0; for (let j = z0; j <= z1; j++) for (let i = x0; i <= x1; i++) { const q = (j * n + i) * 4; for (let c = 0; c < 4; c++) D[q + c] = kept[k++]!; } T.needsUpdate = true; };
}

/** Red anemones and small white and yellow daisies, thick where you are, thinner further off. Turned to the light, nodding a little. */
export function flowers(h: (x: number, z: number) => number, n: number, R: () => number, free: (x: number, z: number) => boolean) {
  const bloom = (petals: number, r: number, w: number, up: number, heart: number[], rim: number[], eye: number[], tall: number) => { const p: number[] = [], c: number[] = [], tri = (a: number[], b: number[], d: number[], ca: number[], cb = ca, cd = cb) => { p.push(...a, ...b, ...d); c.push(...ca, ...cb, ...cd); }, st = [.15, .24, .07]; tri([-.0022, 0, 0], [.0022, 0, 0], [0, tall, 0], st); tri([0, 0, -.0022], [0, 0, .0022], [0, tall, 0], st);
    for (let i = 0; i < petals; i++) { const a = i / petals * 6.283, u = [Math.cos(a), Math.sin(a)], v = [-u[1]!, u[0]!], P = (d: number, s: number, y: number) => [u[0]! * d + v[0]! * s, tall + y, u[1]! * d + v[1]! * s]; const o = P(.002, 0, 0), l = P(r * .62, w, up * .7), q = P(r * .62, -w, up * .7), t = P(r, 0, up); tri(o, q, l, heart, rim, rim); tri(l, q, t, rim); }
    for (let i = 0; i < 5; i++) { const a = i / 5 * 6.283, b = (i + 1) / 5 * 6.283, e = r * .24; tri([0, tall + .010, 0], [Math.cos(b) * e, tall + .004, Math.sin(b) * e], [Math.cos(a) * e, tall + .004, Math.sin(a) * e], eye); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(p.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); return g; };
  const T = { value: 0 }, mat = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }); mat.onBeforeCompile = s => { s.uniforms.uT = T; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uT;').replace('#include <begin_vertex>', 'vec3 transformed = position; { vec3 o = instanceMatrix[3].xyz; transformed.xz += vec2(.16, .10) * position.y * position.y * 4. * sin(uT * 1.6 + o.x * .8 + o.z * .5); }'); };
  const out = new THREE.Group(), M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), p = new THREE.Vector3(), s = new THREE.Vector3(), c = new THREE.Color(); out.name = 'flowers';
  for (const [g, share, lo, hi] of [[bloom(6, .030, .014, .010, [.42, .02, .02], [.72, .035, .025], [.015, .012, .03], .17), .5, .85, 1.35], [bloom(9, .016, .0042, .002, [.8, .8, .74], [.86, .86, .82], [.75, .5, .04], .13), .3, .8, 1.4], [bloom(7, .013, .005, .004, [.75, .52, .04], [.80, .60, .05], [.5, .3, .02], .15), .2, .8, 1.3]] as [THREE.BufferGeometry, number, number, number][]) {
    const want = Math.round(n * share), I = new THREE.InstancedMesh(g, mat, want); let k = 0; for (let t = 0; k < want && t < want * 9; t++) { const near = R() < .55, a = R() * 6.283, d = near ? 1.2 + Math.sqrt(R()) * 13 : 0, x = near ? ROCK[0] - 2 + Math.cos(a) * d : -462 + R() * 120, z = near ? ROCK[1] + 4 + Math.sin(a) * d : -262 + R() * 175, lump = Math.sin(x * .9 + Math.sin(z * .7) * 1.4) * Math.cos(z * .8 + share * 9); if (R() > .28 + lump * .8 || offPath(x, z) < 1.0 || !free(x, z)) continue;
      M.compose(p.set(x, h(x, z) - .01, z), q.setFromEuler(e.set((R() - .5) * .5 - .1, R() * 6.28, (R() - .5) * .5 + .12)), s.setScalar(lo + R() * (hi - lo))); I.setMatrixAt(k, M); const w = .8 + R() * .35; I.setColorAt(k++, c.setRGB(w, w, w)); }
    I.count = k; I.receiveShadow = true; I.computeBoundingSphere(); out.add(I); }
  return { group: out, update(t: number) { T.value = t; } };
}
