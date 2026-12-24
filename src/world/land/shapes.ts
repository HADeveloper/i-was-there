import * as THREE from 'three';
import { ConvexGeometry } from 'three/examples/jsm/geometries/ConvexGeometry.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
export type Rng = () => number;
export const rng = (s: number): Rng => { s = s * 2654435761 | 0; return () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
/** a rough broken stone, about 2 units across, flat faces */
export function hull(R: Rng, n = 14, square = .7) { const p: THREE.Vector3[] = []; for (let i = 0; i < n; i++) { const v = new THREE.Vector3(R() * 2 - 1, R() * 2 - 1, R() * 2 - 1).normalize(), m = Math.max(Math.abs(v.x), Math.abs(v.y), Math.abs(v.z)); p.push(v.multiplyScalar((1 - square + square / m) * (.82 + R() * .2))); } const g = new ConvexGeometry(p); g.deleteAttribute('uv'); return g; }
export function merge(l: THREE.BufferGeometry[]) { const has = l.every(g => g.getAttribute('color')), idx = l.every(g => g.index); return mergeGeometries(l.map(g => { const q = idx ? g : g.index ? g.toNonIndexed() : g; if (!has) q.deleteAttribute('color'); return q; }))!; }
export function tintGeo(g: THREE.BufferGeometry, f: (x: number, y: number, z: number) => [number, number, number]) { const p = g.getAttribute('position'), c = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) c.set(f(p.getX(i), p.getY(i), p.getZ(i)), i * 3); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); return g; }
