import * as THREE from 'three';
import { rng } from './shape';

// Timber, rope and clay, shaped in code and poured into as few meshes as there are materials.
const V = THREE.Vector3, PI = Math.PI;
type P3 = [number, number, number];
export class Mold {
  private P: number[] = []; private U: number[] = []; private C: number[] = []; private I: number[] = []; private S: number[] = []; private R: () => number; tint: number[] = [1, 1, 1]; /** how far the wind moves what is added next: at its start, at its end */ sway: [number, number] = [0, 0];
  constructor(seed = 1) { this.R = rng(seed * 977 + 3); }
  private put(x: number, y: number, z: number, u: number, v: number, c: number[], s = 0) { this.P.push(x, y, z); this.U.push(u, v); this.C.push(c[0]!, c[1]!, c[2]!); this.S.push(s); return this.P.length / 3 - 1; }
  private shade(k = .16) { const q = 1 - k / 2 + this.R() * k; return this.tint.map(c => c * q); }
  /** a surface from a formula; `uv` in metres */
  grid(nu: number, nv: number, f: (u: number, v: number) => P3, uv: (u: number, v: number, p: P3) => [number, number], flip = false, tint?: (u: number, v: number, p: P3) => number) {
    const b = this.P.length / 3; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, v = j / nv, p = f(u, v), t = uv(u, v, p), k = tint?.(u, v, p) ?? 1; this.put(...p, t[0], t[1], this.tint.map(c => c * k)); if (i < nu && j < nv) { const a = b + j * (nu + 1) + i, c = a + nu + 1; if (flip) this.I.push(a, a + 1, c, a + 1, c + 1, c); else this.I.push(a, c, a + 1, a + 1, c, c + 1); } } return this;
  }
  /** a squared beam; the grain runs along its longest side */
  box(w: number, h: number, d: number, at: P3, rot: P3 = [0, 0, 0]) {
    const m = new THREE.Matrix4().compose(new V(...at), new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot, 'YXZ')), new V(1, 1, 1)), s = [w / 2, h / 2, d / 2], long = w >= h && w >= d ? 0 : h >= d ? 1 : 2, c = this.shade(), ou = this.R(), ov = this.R(), v = new V();
    for (let a = 0; a < 3; a++) for (const g of [1, -1]) { let i = (a + 1) % 3, j = (a + 2) % 3; if (i === long) [i, j] = [j, i]; const n = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([p, q]) => { const e = [0, 0, 0]; e[a] = g * s[a]!; e[i] = p! * s[i]!; e[j] = q! * s[j]!; v.set(e[0]!, e[1]!, e[2]!).applyMatrix4(m); return this.put(v.x, v.y, v.z, ou + e[i]! / 1.1, ov + e[j]! / 1.5, c); }); const odd = ((i + 1) % 3 === j ? 1 : -1) * g > 0; if (odd) this.I.push(n[0]!, n[1]!, n[2]!, n[0]!, n[2]!, n[3]!); else this.I.push(n[0]!, n[2]!, n[1]!, n[0]!, n[3]!, n[2]!); } return this;
  }
  /** a round spar, a rope, a rib: along points, thick `r0` at the start and `r1` at the end */
  tube(pts: P3[], r0: number, r1 = r0, n = 6, cap = true) {
    const p = pts.map(q => new V(...q)), c = this.shade(), b = this.P.length / 3, t = new V(), x = new V(), y = new V(), up = new V(0, 1, 0); let L = 0; const ov = this.R(), [s0, s1] = this.sway;
    p.forEach((q, i) => { t.subVectors(p[Math.min(p.length - 1, i + 1)]!, p[Math.max(0, i - 1)]!).normalize(); if (!i) { x.crossVectors(Math.abs(t.y) > .9 ? new V(1, 0, 0) : up, t).normalize(); } else { x.addScaledVector(t, -x.dot(t)).normalize(); L += q.distanceTo(p[i - 1]!); } y.crossVectors(t, x); const k = i / (p.length - 1), r = r0 + (r1 - r0) * k, sw = s0 + (s1 - s0) * k; for (let j = 0; j <= n; j++) { const a = j / n * PI * 2, e = Math.cos(a) * r, f = Math.sin(a) * r; this.put(q.x + x.x * e + y.x * f, q.y + x.y * e + y.y * f, q.z + x.z * e + y.z * f, j / n * Math.max(.12, r * 5), ov + L / 1.5, c, sw || (s0 !== s1 ? 1e-4 : 0)); if (i < p.length - 1 && j < n) { const o = b + i * (n + 1) + j, w = o + n + 1; this.I.push(o, o + 1, w, o + 1, w + 1, w); } } });
    if (cap) for (const e of [0, p.length - 1]) { const o = this.put(p[e]!.x, p[e]!.y, p[e]!.z, .5, ov, c, e ? s1 : s0), r = b + e * (n + 1); for (let j = 0; j < n; j++) if (e) this.I.push(o, r + j, r + j + 1); else this.I.push(o, r + j + 1, r + j); } return this;
  }
  /** turned on a wheel: [radius, height] from the foot up */
  lathe(prof: [number, number][], n: number, at: P3, rot: P3 = [0, 0, 0], k = 1) {
    const m = new THREE.Matrix4().compose(new V(...at), new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot, 'YXZ')), new V(k, k, k)), c = this.shade(.3), b = this.P.length / 3, v = new V(); prof.forEach(([r, y], j) => { for (let i = 0; i <= n; i++) { const a = i / n * PI * 2; v.set(Math.cos(a) * r, y, Math.sin(a) * r).applyMatrix4(m); this.put(v.x, v.y, v.z, i / n * 2, y * 2, c); if (i < n && j < prof.length - 1) { const o = b + j * (n + 1) + i, w = o + n + 1; this.I.push(o, w, o + 1, o + 1, w, w + 1); } } }); return this;
  }
  geometry() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.U, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.C, 3)); g.setAttribute('sway', new THREE.Float32BufferAttribute(this.S, 1)); g.setIndex(this.I); g.computeVertexNormals(); return g; }
  mesh(m: THREE.Material, name = '') { const o = new THREE.Mesh(this.geometry(), m); o.name = name; o.castShadow = o.receiveShadow = true; return o; }
}
/** a hanging or taut line between two points */
export const line = (a: P3, b: P3, sag = 0, n = 6): P3[] => Array.from({ length: n + 1 }, (_, i) => { const t = i / n; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t), a[2] + (b[2] - a[2]) * t]; });
/** jars of the coast: a tall body, a pointed foot, two small ears */
export const JAR: [number, number][] = [[.0, 0], [.035, .015], [.075, .09], [.125, .22], [.150, .36], [.152, .46], [.135, .55], [.098, .605], [.058, .628], [.056, .655], [.070, .672], [.050, .672], [.044, .62]];
