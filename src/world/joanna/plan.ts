import * as THREE from 'three';

// Jerusalem at Passover, about AD 30, as far as Joanna sees it: the north wall of the city, a garden below it with a new tomb, a bare rise farther off, the Kidron and the Mount of Olives to the east.
// x east, z south, metres from the anchor `jerusalem`. The rooms are far below the ground, where neither sky nor land is drawn.
export type P2 = [number, number]; export type P3 = [number, number, number];
export const O = { x: 60, z: -310 }, TOP = 25, LOW = 22, PI = Math.PI;
export const clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp, soft = (t: number) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
/** also the other way round, from more to less, which three's own does not do */
export const ss = (x: number, a: number, b: number) => soft((x - a) / (b - a));
/** the city wall's outer face runs along here, its gate at the east end */
export const WALL = { z: 9, h: 9.5, x0: -96, x1: 74, gate: 52 };
/** the rise where the crosses stand */
export const HILL: P2 = [30, -112];
/** The tomb: the rock face looks east, so the first sun comes in at the door. `x` is the face, `z` the middle of the door. */
export const TOMB = { x: -34, z: -18, floor: 21.9, door: .5, head: 1.32, in: -35.5, back: -40.7, half: 2.3, ceil: 2.12, bench: .92, sill: .46 };
/** from the gate along the wall, and down into the garden */
export const PATH: P2[] = [[52, 6.5], [44, 5.2], [32, 4.6], [20, 4.2], [10, 3.2], [2, .6], [-5, -4], [-11, -9.5], [-17, -14.6], [-23, -17.4], [-33.2, -18]];
/** the women's own room, and the room where they are all together; `y` is the floor. Nobody can walk past 470 m from the middle of the map, so they are within that. */
export const DEN = { x: 320, y: -200, z: 750, w: 5.2, d: 4.6, h: 2.65 }, UPPER = { x: 380, y: -200, z: 750, w: 10.4, d: 7.2, h: 3.35 };
/** how far a place is from a line, and how far along it */
export function along(L: P2[], x: number, z: number): [number, number] { let best = 1e9, at = 0, s = 0; for (let i = 0; i + 1 < L.length; i++) { const [ax, az] = L[i]!, [bx, bz] = L[i + 1]!, ux = bx - ax, uz = bz - az, l = Math.hypot(ux, uz), t = clamp(((x - ax) * ux + (z - az) * uz) / (l * l), 0, 1), d = Math.hypot(x - ax - ux * t, z - az - uz * t); if (d < best) { best = d; at = s + l * t; } s += l; } return [best, at]; }
export const LONG = PATH.reduce((s, p, i) => i ? s + Math.hypot(p[0] - PATH[i - 1]![0], p[1] - PATH[i - 1]![1]) : 0, 0);
/** the point so many metres along the path */
export function on(s: number): P2 { for (let i = 0; i + 1 < PATH.length; i++) { const a = PATH[i]!, b = PATH[i + 1]!, l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (s <= l) return [lerp(a[0], b[0], s / l), lerp(a[1], b[1], s / l)]; s -= l; } return [...PATH.at(-1)!]; }
export const rng = (s: number) => { let a = s * 7919 + 13; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
/** cloud noise on a grid of `n`, 0 to 1 */
export function noise(n: number, cells: number, oct: number, gain: number, seed: number) {
  const o = new Float32Array(n * n), R = rng(seed); let a = 1, t = 0; const I = new Int32Array(n), F = new Float32Array(n);
  for (let q = 0; q < oct; q++, cells *= 2, a *= gain) { const c = cells + 2, g = Float32Array.from({ length: c * c }, R); t += a; for (let x = 0; x < n; x++) { const u = x / n * cells, i = Math.floor(u), f = u - i; I[x] = i; F[x] = f * f * (3 - 2 * f); }
    for (let y = 0, k = 0; y < n; y++) { const r = I[y]! * c, s = r + c, b = F[y]!; for (let x = 0; x < n; x++, k++) { const i = I[x]!, f = F[x]!, p = g[r + i]!, u = g[s + i]!, v = p + (g[r + i + 1]! - p) * f; o[k]! += (v + (u + (g[s + i + 1]! - u) * f - v) * b) * a; } } }
  for (let i = 0; i < o.length; i++) o[i]! /= t; return o;
}
