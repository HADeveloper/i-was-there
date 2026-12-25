import * as THREE from 'three';
import { rockMaterial } from '../land/ground';

// What is held and set down in this story: the linen cloth and what is in it, broken bread, wide baskets, a boat far out.
const V = THREE.Vector3, PI = Math.PI, ss = THREE.MathUtils.smoothstep, lerp = THREE.MathUtils.lerp;
export const rng = (s: number) => () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
type Paint = (x: number, y: number, z: number) => number[];
const painted = (g: THREE.BufferGeometry, f: Paint) => { const p = g.getAttribute('position'), c = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) c.set(f(p.getX(i), p.getY(i), p.getZ(i)), i * 3); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals(); return g; };
const noise = (x: number, y: number, z: number) => Math.sin(x * 61 + 3 * Math.sin(y * 47)) * Math.cos(z * 53 + 2 * Math.sin(x * 39)) * .6 + Math.sin(x * 137 + z * 91 + y * 113) * .4;

let grain: THREE.Texture | null = null;
/** plain weave, a little uneven, as a mother's loom leaves it */
export function linen() {
  if (grain) return grain; const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d')!, R = rng(4), warp = Array.from({ length: 64 }, () => .82 + R() * .22), weft = Array.from({ length: 64 }, () => .80 + R() * .24), I = g.createImageData(256, 256);
  for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) { const i = x >> 2, j = y >> 2, over = (i + j) & 1, u = (x & 3) / 3 - .5, v = (y & 3) / 3 - .5, k = (over ? warp[i]! * (1 - u * u * 1.3) : weft[j]! * (1 - v * v * 1.3)) * (.95 + R() * .08), q = (y * 256 + x) * 4; I.data[q] = 226 * k; I.data[q + 1] = 212 * k; I.data[q + 2] = 184 * k; I.data[q + 3] = 255; } g.putImageData(I, 0, 0);
  grain = new THREE.CanvasTexture(c); grain.wrapS = grain.wrapT = THREE.RepeatWrapping; grain.colorSpace = THREE.SRGBColorSpace; grain.anisotropy = 8; grain.repeat.set(3, 3); return grain;
}

/** The cloth: flat under the food at 0, tied into a bundle at 1. `limp` is how it hangs with nothing in it. */
export class Cloth {
  mesh: THREE.Mesh; private n = 34; private k = -1; private u = 0;
  constructor(private half = .27) { const g = new THREE.PlaneGeometry(half * 2, half * 2, this.n, this.n).rotateX(-PI / 2); this.mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: linen(), roughness: .95, side: THREE.DoubleSide })); this.mesh.receiveShadow = true; this.set(0); }
  /** `tie` 0 to 1; `cup`: how far your palms under it let its edges fall */
  set(tie: number, cup = 0) {
    if (Math.abs(tie - this.k) < 1e-4 && Math.abs(cup - this.u) < 1e-4) return; this.k = tie; this.u = cup; const p = this.mesh.geometry.getAttribute('position') as THREE.BufferAttribute, uv = this.mesh.geometry.getAttribute('uv'), H = this.half, out = new V();
    const way: [number, number][] = [[0, 0], [.10, .0], [.145, .03], [.150, .07], [.105, .115], [.022, .135], [.016, .150]]; const long: number[] = [0]; for (let i = 1; i < way.length; i++) long.push(long[i - 1]! + Math.hypot(way[i]![0] - way[i - 1]![0], way[i]![1] - way[i - 1]![1])); const total = long.at(-1)!;
    for (let i = 0; i < p.count; i++) { const x = (uv.getX(i) - .5) * 2 * H, z = (.5 - uv.getY(i)) * 2 * H, r = Math.hypot(x, z), a = Math.atan2(z, x), wr = .0035 * Math.sin(x * 31 + z * 17) * Math.sin(z * 27 - x * 9) + .002 * Math.sin(x * 70 + 1) * Math.cos(z * 61);
      const drop = cup * (ss(Math.abs(x), H * .60, H) * .055 + ss(Math.abs(z), H * .55, H) * .06), flat = [x * (1 - cup * .05), .002 + Math.abs(wr) * 1.3 * ss(r, .08, .2) - drop + cup * .010 * Math.sin(x * 24) * ss(Math.abs(z), .1, H), z * (1 - cup * .05)];
      if (tie > 0) { let s = r / .97, R0 = 0, y = 0; if (s < total) { let j = 1; while (long[j]! < s) j++; const f = (s - long[j - 1]!) / (long[j]! - long[j - 1]!); R0 = lerp(way[j - 1]![0], way[j]![0], f); y = lerp(way[j - 1]![1], way[j]![1], f); } else { const f = s - total; R0 = .016 + f * .72; y = .150 + f * .46 - f * f * 2.4; } const fold = ss(s, .10, .2) * (1 - ss(s, total * .9, total)); R0 *= 1 + fold * .075 * Math.sin(a * 9 + 2 * Math.sin(a * 2)) + fold * .03 * Math.sin(a * 21); y += fold * .004 * Math.sin(a * 13 + 1);
        // past the knot the four corners stand out as four ears, two and two
        let b = a; if (s > total) { const c = Math.round((a - PI / 4) / (PI / 2)) * PI / 2 + PI / 4; b = c + (a - c) * .45; y += .012 * Math.cos((a - c) * 4); } out.set(Math.cos(b) * R0, y, Math.sin(b) * R0); const k = ss(tie, 0, 1), up = Math.sin(k * PI) * .06 * ss(r, .1, H); p.setXYZ(i, lerp(flat[0]!, out.x, k), lerp(flat[1]!, out.y, k) + up, lerp(flat[2]!, out.z, k)); } else p.setXYZ(i, flat[0]!, flat[1]!, flat[2]!); }
    p.needsUpdate = true; this.mesh.geometry.computeVertexNormals();
  }
  /** hanging from one hand, empty */
  limp() { const p = this.mesh.geometry.getAttribute('position') as THREE.BufferAttribute, uv = this.mesh.geometry.getAttribute('uv'), H = this.half; this.k = -1; for (let i = 0; i < p.count; i++) { const u = uv.getX(i) * 2 - 1, v = 1 - uv.getY(i), w = lerp(.80, .62, v), f = Math.sin(u * 7 + v * 2) * .5 + Math.sin(u * 13 + 1) * .25; p.setXYZ(i, u * H * w, -v * H * 1.5 + .02 * Math.cos(u * 6), f * .030 * (1 - .35 * v) + .03 * Math.sin(v * 3)); } p.needsUpdate = true; this.mesh.geometry.computeVertexNormals(); }
}

/** a small lake fish, dried and salted */
export function fish() {
  const g = new THREE.SphereGeometry(1, 14, 18).rotateX(PI / 2), p = g.getAttribute('position'), L = .072; for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const t = (z + 1) / 2, body = Math.pow(Math.sin(PI * Math.min(1, Math.pow(t, .72) * .93 + .03)), .75), tail = ss(z, .70, 1); const h = lerp(.0195 * body, .021, tail) * (z > .97 ? .8 : 1), w = lerp(.0085 * body, .0016, tail); x *= h / Math.max(.25, Math.sqrt(1 - Math.min(.94, z * z))); y *= w / Math.max(.25, Math.sqrt(1 - Math.min(.94, z * z))); p.setXYZ(i, x + .006 * Math.sin(z * 1.7), y + .0085, z * L + (tail > .5 ? -Math.abs(1 - Math.abs(x) / .021) * .010 : 0)); }
  return new THREE.Mesh(painted(g, (x, y, z) => { const b = ss(x, -.012, .016), n = .5 + .5 * noise(x * 3, y, z * 2), e = Math.hypot(z + .054, x - .004) < .0055 ? .1 : 1, gill = Math.abs(z + .036 + x * .3) < .0035 ? .6 : 1; const k = (.40 + 1.0 * n) * e * gill; return [lerp(.150, .034, b) * k, lerp(.128, .032, b) * k, lerp(.098, .029, b) * k]; }), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .72 }));
}

/** A torn piece of a flat round barley loaf: brown crust above and below, coarse grey-brown crumb where it was broken. */
export function pieceShape(seed: number, wide = 1.1, R0 = .102, thick = .042) {
  const R = rng(seed * 77 + 5), na = 9, nr = 4, P: number[] = [], C: number[] = [], ix: number[] = [], a0 = -wide / 2, tear = (t: number) => .007 * Math.sin(t * 9 + seed) + .0025 * Math.sin(t * 31 + seed * 2);
  const crust = [.34, .175, .068], under = [.27, .15, .065], crumb = [.55, .40, .235];
  for (const top of [1, 0]) for (let j = 0; j <= nr; j++) for (let i = 0; i <= na; i++) { const r = R0 * (.36 + .64 * j / nr) + (j === 0 ? .007 * Math.sin(i * 2.3 + seed * 3) : 0), edge = i === 0 || i === na, a = a0 + wide * i / na + (edge ? tear(r / R0) * .9 / Math.max(.25, r / R0) : 0), dome = Math.sqrt(Math.max(0, 1 - Math.pow(j / nr, 3.2))), y = top ? thick * (.22 + .78 * dome) + .0022 * Math.sin(r * 160 + a * 9 + seed) : .001, k = .78 + R() * .4; P.push(Math.cos(a) * r, y, Math.sin(a) * r); C.push(...(top ? crust : under).map(c => c * k * (j === 0 || edge ? 1.35 : 1))); }
  const W = na + 1, B = W * (nr + 1); for (let j = 0; j < nr; j++) for (let i = 0; i < na; i++) { const a = j * W + i, b = a + 1, c = a + W, d = c + 1; ix.push(a, b, d, a, d, c); ix.push(B + a, B + d, B + b, B + a, B + c, B + d); }
  // the outer rim, and the two torn sides with a rough middle line
  for (let i = 0; i < na; i++) { const a = nr * W + i, b = a + 1; ix.push(a, b, B + b, a, B + b, B + a); }
  for (const side of [0, na]) { const base = P.length / 3; for (let j = 0; j <= nr; j++) for (const [m, f] of [[1, 0], [.5, 1], [0, 0]] as const) { const t = (j * W + side) * 3, u = (B + j * W + side) * 3, q = [0, 1, 2].map(e => lerp(P[u + e]!, P[t + e]!, m)), out = f * (.003 + R() * .0035) * (side ? 1 : -1), a = side ? a0 + wide : a0; P.push(q[0]! - Math.sin(a) * out, q[1]!, q[2]! + Math.cos(a) * out); const k = .70 + R() * .45; C.push(...crumb.map(c => c * k)); } for (let j = 0; j < nr; j++) for (const e of [0, 1]) { const a = base + j * 3 + e, b = a + 1, c = a + 3, d = c + 1; if (side) ix.push(a, b, d, a, d, c); else ix.push(a, d, b, a, c, d); } }
  for (const o0 of [nr * W, 0]) { const base = P.length / 3; for (let i = 0; i <= na; i++) for (const o of [o0, B + o0]) { P.push(P[(o + i) * 3]!, P[(o + i) * 3 + 1]!, P[(o + i) * 3 + 2]!); C.push(...crumb.map(c => c * .85)); } for (let i = 0; i < na; i++) { const a = base + i * 2; ix.push(a, a + 1, a + 3, a, a + 3, a + 2); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(ix); const c = new V(R0 * .70, 0, 0); g.translate(-c.x, 0, 0); g.computeVertexNormals(); return g;
}
/** how bread looks in the light: coarse, and never shiny */
export const crumb = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .97, side: THREE.DoubleSide }); crumb.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vBp;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vBp = position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vBp; float hb(vec3 p) { p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); } float nb(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(hb(i), hb(i + vec3(1,0,0)), f.x), mix(hb(i + vec3(0,1,0)), hb(i + vec3(1,1,0)), f.x), f.y), mix(mix(hb(i + vec3(0,0,1)), hb(i + vec3(1,0,1)), f.x), mix(hb(i + vec3(0,1,1)), hb(i + vec3(1,1,1)), f.x), f.y), f.z); }').replace('#include <color_fragment>', '#include <color_fragment>\n { float far = 1. - smoothstep(1.5, 6., length(vViewPosition)), a = nb(vBp * 260.), b = nb(vBp * 620.); diffuseColor.rgb *= mix(1., (.62 + .5 * a) * (.72 + .5 * b), far); }'); }; crumb.customProgramCacheKey = () => 'crumb';
const shapes: THREE.BufferGeometry[] = []; const shapeOf = (i: number) => shapes[i % 5] ??= pieceShape(i % 5 + 1, [1.35, 1.0, 1.7, 1.15, 1.5][i % 5]);
export const piece = (i = 0, s = 1) => { const m = new THREE.Mesh(shapeOf(i), crumb); m.scale.setScalar(s); m.receiveShadow = true; return m; };

/** A basket's worth of broken bread, one draw. `n` pieces; `set(f)` heaps it from a few in the bottom to over the brim. */
export class Heap {
  group = new THREE.Group(); private lots: THREE.InstancedMesh[] = []; private all: { m: THREE.Matrix4; lot: number; y: number }[] = [];
  constructor(n: number, r: number, private floor: number, private brim: number, high: number, seed = 1, light = false) {
    const R = rng(seed), q = new THREE.Quaternion(), e = new THREE.Euler(), p = new V(), s = new V(); for (let i = 0; i < n; i++) { const t = i / n, a = i * 2.39996 + R(), d = Math.sqrt(R()) * r * (t > .6 ? 1 - (t - .6) * 1.5 : 1), y = floor + (brim + high - floor) * t - (d / r) ** 2 * high * .9 * ss(t, .5, 1), k = .62 + R() * .32; this.all.push({ m: new THREE.Matrix4().compose(p.set(Math.cos(a) * d, y, Math.sin(a) * d), q.setFromEuler(e.set((R() - .5) * 1.5, R() * 6.28, (R() - .5) * 1.5)), s.setScalar(k)), lot: i % (light ? 2 : 5), y }); }
    for (let l = 0; l < (light ? 2 : 5); l++) { const I = new THREE.InstancedMesh(shapeOf(l), crumb, Math.ceil(n / (light ? 2 : 5)) + 1); I.receiveShadow = true; I.frustumCulled = false; this.lots.push(I); this.group.add(I); } this.set(1);
  }
  set(f: number) { const c = this.lots.map(() => 0), top = this.floor + (this.brim - this.floor + .2) * f; void top; const n = Math.round(this.all.length * f); this.all.slice(0, n).forEach(a => this.lots[a.lot]!.setMatrixAt(c[a.lot]!++, a.m)); this.lots.forEach((l, i) => { l.count = c[i]!; l.instanceMatrix.needsUpdate = true; }); }
}

/** a boulder worn flat on top, seat high */
export function seat() {
  const g = new THREE.SphereGeometry(1, 26, 18), p = g.getAttribute('position'), v = new V(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const k = 1 + .10 * Math.sin(v.x * 2.7 + 1) * Math.cos(v.z * 2.1 + 2) + .05 * Math.sin(v.y * 5 + v.x * 3) + .025 * Math.sin(v.x * 11 + v.z * 7); let y = v.y * k * .52; if (y > .40) y = .40 + (y - .40) * .22; p.setXYZ(i, v.x * k * .62, y, v.z * k * .47); } g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(p.count * 3).fill(1), 3)); g.computeVertexNormals(); return new THREE.Mesh(g, rockMaterial({ scale: 1.3 }));
}
/** the flat pale stone the first piece lies on */
export function slab() { const g = new THREE.CylinderGeometry(.30, .36, .16, 11, 3), p = g.getAttribute('position'); for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), a = Math.atan2(z, x), k = 1 + .13 * Math.sin(a * 2 + 1) + .07 * Math.sin(a * 5); p.setXYZ(i, x * k * 1.25, p.getY(i) + .012 * Math.sin(x * 9 + z * 7), z * k * .9); } g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(p.count * 3).fill(1.35), 3)); g.computeVertexNormals(); return new THREE.Mesh(g, rockMaterial({ scale: 1.8, tint: 1.25 })); }
/** somebody's cloak, folded and left */
export function cloak() { const g = new THREE.BoxGeometry(.52, .11, .36, 22, 6, 16), p = g.getAttribute('position'); for (let i = 0; i < p.count; i++) { let x = p.getX(i), y = p.getY(i), z = p.getZ(i); const u = x / .26, w = z / .18, e = Math.max(Math.abs(u), Math.abs(w)), top = y > 0 ? 1 : 0; y = y * (1 - .55 * ss(e, .72, 1)) + .055 + top * .008 * Math.sin(x * 23 + z * 9) * Math.cos(z * 31); const lay = Math.sin((y / .11) * PI * 6) * .006; x += Math.sign(x) * lay + .012 * Math.sin(z * 14); z += Math.sign(z) * lay + .012 * Math.sin(x * 11); p.setXYZ(i, x, Math.max(0, y), z); } g.computeVertexNormals(); const t = linen().clone(); t.repeat.set(2.2, 1.6); t.needsUpdate = true; return new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: t, color: new THREE.Color(.36, .27, .24), roughness: .98 })); }

/** a small fishing boat with one square sail, patched */
export function boat() {
  const out = new THREE.Group(), L = 7.4, n = 18, m = 7, P: number[] = [], ix: number[] = []; for (let i = 0; i <= n; i++) { const t = i / n * 2 - 1, w = 1.05 * Math.pow(1 - t * t * .98, .55), keel = -.55 + .75 * t ** 4, top = .55 + .55 * t * t; for (let j = 0; j <= m; j++) { const a = j / m * 2 - 1, k = Math.pow(Math.abs(a), .72); P.push(Math.sign(a) * w * k, lerp(keel, top, Math.pow(Math.abs(a), 2.6)), t * L / 2); if (i < n && j < m) { const q = i * (m + 1) + j; ix.push(q, q + 1, q + m + 1, q + 1, q + m + 2, q + m + 1); } } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(ix); g.computeVertexNormals(); const wood = new THREE.MeshStandardMaterial({ color: new THREE.Color(.115, .070, .038), roughness: .9, side: THREE.DoubleSide }), hull = new THREE.Mesh(g, wood); const mast = new THREE.Mesh(new THREE.CylinderGeometry(.055, .085, 5.8, 6).translate(0, 2.8, 0), wood), yard = new THREE.Mesh(new THREE.CylinderGeometry(.045, .045, 4.4, 5).rotateZ(PI / 2).translate(0, 5.35, .1), wood);
  const c = document.createElement('canvas'); c.width = 256; c.height = 256; const x = c.getContext('2d')!, R = rng(8); x.fillStyle = '#c9b893'; x.fillRect(0, 0, 256, 256); for (let i = 0; i < 9; i++) { x.fillStyle = `rgba(110,90,60,${.10 + R() * .12})`; x.fillRect(i * 29 + 1, 0, 1.5, 256); } for (let i = 0; i < 160; i++) { x.fillStyle = `rgba(${R() < .5 ? '90,72,46' : '236,222,190'},.06)`; x.fillRect(R() * 256, R() * 256, 20 + R() * 50, 8 + R() * 40); } x.fillStyle = '#8d6b48'; x.save(); x.translate(168, 150); x.rotate(.12); x.fillRect(-34, -30, 66, 58); x.restore(); x.fillStyle = '#a99a7c'; x.fillRect(34, 60, 40, 46);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const s = new THREE.PlaneGeometry(4.2, 3.7, 10, 10), p = s.getAttribute('position'); for (let i = 0; i < p.count; i++) { const u = p.getX(i) / 2.1, v = p.getY(i) / 1.85; p.setXYZ(i, p.getX(i) * (1 - .08 * (1 - v)), p.getY(i) + 3.45, .1 + .75 * (1 - u * u) * (1 - v * v * .8)); } s.computeVertexNormals(); const sail = new THREE.Mesh(s, new THREE.MeshStandardMaterial({ map: t, roughness: 1, side: THREE.DoubleSide, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: .12 }));
  const man = (z: number, h: number) => { const o = new THREE.Mesh(new THREE.CapsuleGeometry(.2, h, 3, 7).translate(0, .3 + h / 2, z), new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(.08 + R() * .05, .25, .18 + R() * .2), roughness: 1 })); o.position.x = (R() - .5) * .7; return o; }; out.add(hull, mast, yard, sail, ...[-2.6, -1.7, -.9, .9, 1.6, 2.4].map((z, i) => man(z, i % 3 ? .55 : .75))); out.name = 'boat'; return out;
}

let weave: THREE.Texture | null = null;
/** the wide basket again, for a phone and from a few steps off: a turned shape with its weave painted on */
export function plainBasket() {
  if (!weave) { const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d')!, R = rng(12); g.fillStyle = '#5c4a30'; g.fillRect(0, 0, 256, 128); for (let j = 0; j < 12; j++) for (let i = 0; i < 16; i++) { const v = 176 + R() * 50, x = i * 16 + (j & 1) * 8, y = j * 128 / 12, G = g.createLinearGradient(x, 0, x + 16, 0); G.addColorStop(0, `rgb(${v * .55},${v * .46},${v * .32})`); G.addColorStop(.5, `rgb(${v},${v * .87},${v * .64})`); G.addColorStop(1, `rgb(${v * .55},${v * .46},${v * .32})`); g.fillStyle = G; g.fillRect(x, y + .8, 15.4, 9); if (x + 16 > 256) g.fillRect(x - 256, y + .8, 15.4, 9); } weave = new THREE.CanvasTexture(c); weave.colorSpace = THREE.SRGBColorSpace; weave.wrapS = THREE.RepeatWrapping; weave.repeat.set(3, 1); }
  const p = [[0, .004], [.15, .004], [.205, .04], [.232, .11], [.236, .175], [.232, .188], [.216, .188], [.212, .11], [.185, .045], [0, .03]].map(q => new THREE.Vector2(q[0], q[1])); const m = new THREE.Mesh(new THREE.LatheGeometry(p, 22), new THREE.MeshStandardMaterial({ map: weave, roughness: .95, side: THREE.DoubleSide })); m.receiveShadow = true; return m;
}
