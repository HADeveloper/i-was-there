import * as THREE from 'three';
import { rng, tintGeo, type Rng } from './shapes';

const sm = THREE.MathUtils.smoothstep, D = .27;   // half the wall's thickness, less the swell of the stones
/** One stone while it is being laid. A wall is thousands of these, made while the player waits, so they are bare arrays and only the finished wall becomes a geometry. */
class Stone {
  n: Float64Array; c!: Float32Array;
  constructor(public p: Float64Array, public u: [number, number], public ix: ArrayLike<number>) {
    const n = this.n = new Float64Array(p.length); for (let i = 0; i < ix.length; i += 3) { const a = ix[i] * 3, b = ix[i + 1] * 3, c = ix[i + 2] * 3, x = p[c] - p[b], y = p[c + 1] - p[b + 1], z = p[c + 2] - p[b + 2], X = p[a] - p[b], Y = p[a + 1] - p[b + 1], Z = p[a + 2] - p[b + 2], q = y * Z - z * Y, r = z * X - x * Z, s = x * Y - y * X; n[a] += q; n[a + 1] += r; n[a + 2] += s; n[b] += q; n[b + 1] += r; n[b + 2] += s; n[c] += q; n[c + 1] += r; n[c + 2] += s; }
    for (let i = 0; i < n.length; i += 3) { const l = 1 / (Math.sqrt(n[i] * n[i] + n[i + 1] * n[i + 1] + n[i + 2] * n[i + 2]) || 1); n[i] *= l; n[i + 1] *= l; n[i + 2] *= l; }
  }
  /** turns the plane of axes `a` and `b` */
  private turn(a: number, b: number, w: number) { const c = Math.cos(w), s = Math.sin(w); for (const d of [this.p, this.n]) for (let i = 0; i < d.length; i += 3) { const x = d[i + a], y = d[i + b]; d[i + a] = c * x - s * y; d[i + b] = s * x + c * y; } }
  rotateX(w: number) { this.turn(1, 2, w); } rotateY(w: number) { this.turn(2, 0, w); } rotateZ(w: number) { this.turn(0, 1, w); }
  translate(x: number, y: number, z: number) { const p = this.p; for (let i = 0; i < p.length; i += 3) { p[i] += x; p[i + 1] += y; p[i + 2] += z; } }
}
function merge(l: Stone[], more?: THREE.BufferGeometry) {
  let v = 0, t = 0; for (const s of l) { v += s.p.length / 3; t += s.ix.length; } const E = more && [more.getAttribute('position'), more.getAttribute('normal'), more.getAttribute('color'), more.getAttribute('uv')].map(a => a.array), X = more?.index?.array, V = v + (E ? E[0].length / 3 : 0);
  const p = new Float32Array(V * 3), n = new Float32Array(V * 3), c = new Float32Array(V * 3), u = new Float32Array(V * 2), ix = new (V > 65535 ? Uint32Array : Uint16Array)(t + (X?.length ?? 0)); let a = 0, k = 0;
  for (const s of l) { p.set(s.p, a * 3); n.set(s.n, a * 3); c.set(s.c, a * 3); const m = s.p.length / 3; for (let i = 0; i < m; i++) { u[(a + i) * 2] = s.u[0]; u[(a + i) * 2 + 1] = s.u[1]; } for (let i = 0; i < s.ix.length; i++) ix[k++] = s.ix[i] + a; a += m; }
  if (E && X) { p.set(E[0], a * 3); n.set(E[1], a * 3); c.set(E[2], a * 3); u.set(E[3], a * 2); for (let i = 0; i < X.length; i++) ix[k++] = X[i] + a; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); g.setAttribute('normal', new THREE.BufferAttribute(n, 3)); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.setIndex(new THREE.BufferAttribute(ix, 1)); return g;
}
const seen = new Int32Array(512), pts = new Float64Array(512 * 3);
/** One weathered lump of limestone, half sizes `s`: a block with its edges and corners worn off, dented and a little crooked.
 *  `n` is how finely its sides are cut; the same draw from `R` gives the same stone at any `n`. Sides turned into the wall (-z) are left out when `open`. */
function lump(R: Rng, n: number, s: [number, number, number], open: boolean, box = 5) {
  const cut = new Float64Array(32); for (let i = 0; i < 32; i += 4) { const x = R() * 2 - 1, y = (R() * 2 - 1) * .8, z = R() * 1.5 - .5, l = Math.sqrt(x * x + y * y + z * z) || 1; cut[i] = x / l; cut[i + 1] = y / l; cut[i + 2] = z / l; cut[i + 3] = (.80 + R() * .20) * 1.12; } const a = R() * 9, b = R() * 9, P = box + R() * 4, lean = (R() - .5) * .22, wedge = (R() - .5) * .26;
  const ix: number[] = [], o1 = R() * 7, o2 = R() * 7, W = n + 1, T = Array.from({ length: W }, (_, i) => Math.tan((i / n * 2 - 1) * Math.PI / 4)); let nv = 0; seen.fill(-1, 0, W * W * W);
  const at = (i: number, j: number, k: number) => { const q = i + W * (j + W * k); if (seen[q] >= 0) return seen[q]; let X = T[i], Y = T[j], Z = T[k]; const l = Math.sqrt(X * X + Y * Y + Z * Z) || 1; X /= l; Y /= l; Z /= l; let m = Math.pow(Math.pow(Math.abs(X), P) + Math.pow(Math.abs(Y), P) + Math.pow(Math.abs(Z), P), -1 / P);
    for (let c = 0; c < 32; c += 4) { const d = X * cut[c] + Y * cut[c + 1] + Z * cut[c + 2]; if (d > .1) { const e = cut[c + 3] / d - m; if (e < .7) m -= Math.log(1 + Math.exp(-26 * e)) / 26; } }   // a soft meeting of planes, no hard edge; one more than .7 off changes nothing
    m *= 1.045 + .035 * Math.sin(X * 3.1 + a) * Math.sin(Y * 3.7 + b) + .022 * Math.sin(X * 6.3 + b + Z * 2) * Math.cos(Y * 5.9 + a); const x = X * m, y = Y * m, r = nv++; pts[r * 3] = (x + lean * y) * s[0]; pts[r * 3 + 1] = y * (1 + wedge * x) * s[1]; pts[r * 3 + 2] = Z * m * s[2]; return seen[q] = r; };
  const M = n, lo = open ? 1 : 0, quad = (A: number, B: number, C: number, E: number) => ix.push(A, B, C, A, C, E);
  for (let i = 0; i < M; i += 1) for (let j = 0; j < M; j += 1) { quad(at(i, j, M), at(i + 1, j, M), at(i + 1, j + 1, M), at(i, j + 1, M)); if (!open) quad(at(i, j, 0), at(i, j + 1, 0), at(i + 1, j + 1, 0), at(i + 1, j, 0)); if (j < lo) continue;
    quad(at(M, i, j), at(M, i + 1, j), at(M, i + 1, j + 1), at(M, i, j + 1)); quad(at(0, i, j), at(0, i, j + 1), at(0, i + 1, j + 1), at(0, i + 1, j)); quad(at(i, M, j), at(i, M, j + 1), at(i + 1, M, j + 1), at(i + 1, M, j)); quad(at(i, 0, j), at(i + 1, 0, j), at(i + 1, 0, j + 1), at(i, 0, j + 1)); }
  return new Stone(pts.slice(0, nv * 3), [o1, o2], ix);
}
/** the colour of one stone: buff, cream or grey, dark where it goes back into the wall */
function hue(g: Stone, R: Rng, back: (x: number, y: number, z: number) => number) { const k = .74 + R() * .42, w = R(), c = w < .25 ? [.95, .97, 1.0] : w < .6 ? [1.03, .99, .91] : [1.08, .98, .84], p = g.p, o = g.c = new Float32Array(p.length); for (let i = 0; i < p.length; i += 3) { const q = k * back(p[i], p[i + 1], p[i + 2]); o[i] = c[0] * q; o[i + 1] = c[1] * q; o[i + 2] = c[2] * q; } return g; }
/** the cut fineness: n for stones, and for the chips wedged between them */
export interface Cut { n: number; chip: number }
/** Two metres of a drystone face looking down +z, its top at y = 0, `H` metres deep: rough courses, each stone laid on its bed, chips in the gaps. */
export function wallFace(seed: number, H: number, c: Cut) {
  const R = rng(seed), l: Stone[] = []; let y = -H, row = 0;
  const lay = (x: number, y0: number, w: number, h: number) => { const out = R() * .045, g = lump(R, c.n, [w / 2 * 1.02, h / 2 * 1.03, .13 + R() * .02], true); g.rotateZ((R() - .5) * .10); g.rotateY((R() - .5) * .20); g.rotateX(-.05 + (R() - .5) * .12); const z = D - .085 + out; g.translate(x + w / 2, y0 + h / 2 + .022 * Math.sin(Math.PI * (x + w / 2) * 2 + row), z); l.push(hue(g, R, (_, yy, zz) => (.13 + .87 * sm(zz, D - .085, D + .035)) * (.80 + .20 * sm(yy, y0, y0 + h * .7)))); };
  while (y < -.05) { let h = .11 + R() * R() * .17 + .02; if (y + h > -.09) h = -y; row++; let x = -1 - R() * .12; while (x < .97) { const w = Math.max(h * .85, .13 + R() * .29), gap = .008 + R() * .014; if (h > .17 && R() < .30) { const t = .38 + R() * .24; lay(x, y, w, h * t); lay(x, y + h * t, w * (.86 + R() * .14), h * (1 - t)); } else lay(x, y, w, h * (.86 + R() * .14));
      if (R() < .62 && x + w < .93) { const s = .022 + R() * .024, g = lump(R, c.chip, [s * (1 + R() * .8), s, .06], true, 2.6); g.rotateZ(R() * 3); const cy = y + h * (R() < .5 ? .94 : .25 + R() * .6), z = D - .02 + R() * .02; g.translate(x + w + gap / 2, cy, z); l.push(hue(g, R, (_, __, zz) => .22 + .72 * sm(zz, D - .05, D + .05))); }
      x += w + gap; } y += h; }
  return merge(l);
}
/** What lies between and on the faces: flat coping stones, and the dark inside. */
export function wallTop(seed: number, H: number, c: Cut) {
  const R = rng(seed), l: Stone[] = []; let x = -1 - R() * .05; while (x < .95) { const w = .19 + R() * .27, two = R() < .35, hh = .045 + R() * .045; for (const s of two ? [-1, 1] : [0]) { const g = lump(R, c.n, [w / 2 * 1.02, hh, two ? D * .56 : D * (.98 + R() * .18)], false, 3.2); g.rotateY((R() - .5) * .28); g.rotateX((R() - .5) * .10); g.rotateZ((R() - .5) * .12); g.translate(x + w / 2, hh * .55 + R() * .015, s * D * .54 + (R() - .5) * .03); l.push(hue(g, R, (_, yy) => .42 + .58 * sm(yy, -.03, hh))); } x += w + .01; }
  const core = tintGeo(new THREE.BoxGeometry(2.02, H, D * 1.36).translate(0, -H / 2 - .02, 0), () => [.17, .155, .135]); return merge(l, core);
}
/** The end of a wall at x = +1: long stones laid through its whole thickness, by turns with pairs. */
export function wallEnd(seed: number, H: number, c: Cut) {
  const R = rng(seed), l: Stone[] = []; let y = -H, i = 0; while (y < -.05) { let h = .13 + R() * .10; if (y + h > -.09) h = -y; const two = i++ % 2 === 1; for (const s of two ? [-1, 1] : [0]) { const dx = two ? .15 : .17 + R() * .03, g = lump(R, c.n, [dx, h / 2 * (.95 + R() * .07), two ? D * .60 : D * 1.16], false, 5); g.rotateY((R() - .5) * .14); g.rotateZ((R() - .5) * .07); g.translate(1.17 - dx + (R() - .5) * .03, y + h / 2, s * D * .60); l.push(hue(g, R, (xx, yy, zz) => (.25 + .75 * Math.max(sm(xx, 1.0, 1.10), sm(Math.abs(zz), D * .8, D * 1.08))) * (.78 + .22 * sm(yy, y, y + h * .7)))); } y += h; }
  { const g = lump(R, c.n, [.17, .06, D * 1.1], false, 3.2); g.rotateY(.1); g.translate(1.02, .03, 0); l.push(hue(g, R, (_, yy) => .5 + .5 * sm(yy, -.03, .06))); } return merge(l);
}
