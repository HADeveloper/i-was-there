import * as THREE from 'three';

/** A rough stand-in that only the lamps see: it throws the shadow of a thing with some hundred triangles, and the camera draws nothing of it. */
export class Shade extends THREE.Mesh {
  constructor(geometry?: THREE.BufferGeometry, material?: THREE.Material | THREE.Material[]) { super(geometry, material); this.castShadow = true; }
  override onBeforeShadow = () => { this.geometry.setDrawRange(0, Infinity); };
  override onAfterShadow = () => { this.geometry.setDrawRange(0, 0); };
  override raycast() { }
}
const NONE = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
/** Gathers the points of a mesh in small cells, the finest that stay under `most` triangles, and draws each cell a little inwards so that the thing does not shade its own skin. */
function rough(g: THREE.BufferGeometry, most: number) {
  const P = g.attributes.position, N = g.attributes.normal, ix = g.index, n = ix ? ix.count : P.count; g.computeBoundingBox(); const b = g.boundingBox!, s = b.getSize(new THREE.Vector3()), big = Math.max(s.x, s.y, s.z); let best: THREE.BufferGeometry | null = null;
  for (const cells of [30, 24, 19, 15, 12, 9]) {
    const c = big / cells, id = new Map<number, number>(), of = new Uint32Array(P.count), sum: number[] = []; for (let i = 0; i < P.count; i++) { const k = Math.floor((P.getX(i) - b.min.x) / c) + 64 * (Math.floor((P.getY(i) - b.min.y) / c) + 64 * Math.floor((P.getZ(i) - b.min.z) / c)); let a = id.get(k); if (a === undefined) { id.set(k, a = id.size); sum.push(0, 0, 0, 0, 0, 0, 0); } of[i] = a; a *= 7; sum[a] += P.getX(i); sum[a + 1] += P.getY(i); sum[a + 2] += P.getZ(i); if (N) { sum[a + 3] += N.getX(i); sum[a + 4] += N.getY(i); sum[a + 5] += N.getZ(i); } sum[a + 6]++; }
    const out: number[] = [], seen = new Set<number>(); for (let i = 0; i < n; i += 3) { const t = [0, 1, 2].map(k => of[ix ? ix.getX(i + k) : i + k]); if (t[0] === t[1] || t[1] === t[2] || t[0] === t[2]) continue; const lo = Math.min(...t), hi = Math.max(...t), key = lo + 3e4 * (t[0] + t[1] + t[2] - lo - hi + 3e4 * hi); if (seen.has(key)) continue; seen.add(key); out.push(...t); }
    const p = new Float32Array(id.size * 3); for (let i = 0; i < id.size; i++) for (let k = 0; k < 3; k++) p[i * 3 + k] = (sum[i * 7 + k] - sum[i * 7 + 3 + k] * Math.min(.012, c * .35)) / sum[i * 7 + 6];
    best = new THREE.BufferGeometry(); best.setAttribute('position', new THREE.BufferAttribute(p, 3)); best.setIndex(out); if (out.length / 3 <= most) break;
  }
  best!.computeBoundingSphere(); best!.computeBoundingBox(); best!.setDrawRange(0, 0); return best!;
}
/** Takes the shadow away from the fine mesh and gives it to a rough one beside it. Clones of the thing keep it. */
export function shade(m: THREE.Mesh, most = 700) { const tris = (m.geometry.index?.count ?? m.geometry.attributes.position.count) / 3; if (tris <= most * 1.5) { m.castShadow = true; return; } m.castShadow = false; const s = new Shade(rough(m.geometry, most), NONE); s.name = m.name + '_shade'; m.add(s); }
