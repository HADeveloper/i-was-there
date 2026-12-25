/** The dark where a body meets the ground: under each foot, and under the seat or knees when they are down. */
import * as THREE from 'three';
import type { Rig } from './rig';
let mat: THREE.MeshBasicMaterial | null = null;
function soft() {
  if (mat) return mat; const n = 64, d = new Uint8Array(n * n * 4); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const r = Math.hypot(x + .5 - n / 2, y + .5 - n / 2) / (n / 2), a = Math.max(0, 1 - r); d[(y * n + x) * 4 + 3] = 255 * a * a * (3 - 2 * a); }
  const t = new THREE.DataTexture(d, n, n); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
  return mat = new THREE.MeshBasicMaterial({ map: t, color: 0, transparent: true, depthWrite: false, vertexColors: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8, toneMapped: false, side: THREE.DoubleSide });
}
const v = new THREE.Vector3(), w = new THREE.Vector3();
export class Ground {
  mesh: THREE.Mesh; private bones: THREE.Object3D[] = []; private pos = new Float32Array(5 * 4 * 3); private at: THREE.BufferAttribute; private skip = 0;
  constructor(private rig: Rig, o: THREE.Object3D, private height: (x: number, z: number, y: number) => number) {
    for (const n of ['footL', 'footR', 'hips', 'shinL', 'shinR']) { let b: THREE.Object3D | null = null; o.traverse(c => { if (c.name === n) b = c; }); if (b) this.bones.push(b); }
    const g = new THREE.BufferGeometry(), uv: number[] = [], ix: number[] = []; for (let i = 0; i < this.bones.length; i++) { uv.push(0, 0, 1, 0, 1, 1, 0, 1); ix.push(i * 4, i * 4 + 2, i * 4 + 1, i * 4, i * 4 + 3, i * 4 + 2); }
    g.setAttribute('position', this.at = new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix); this.mesh = new THREE.Mesh(g, soft()); this.mesh.frustumCulled = false; this.mesh.renderOrder = 1;
  }
  update() {
    const r = this.rig, on = r.near < 26 && r.group.visible && !r.group.userData.bare; this.mesh.visible = on; if (!on || (r.near > 6 && this.skip++ % 3)) return; const y0 = r.group.position.y;
    this.bones.forEach((b, i) => {
      b.getWorldPosition(v); const foot = i < 2, up = v.y - y0; let half = foot ? .15 : i === 2 ? .42 : .15; const reach = foot ? .16 : i === 2 ? .36 : .22, k = THREE.MathUtils.clamp(1 - (up - .06) / reach, 0, 1); half *= k > .02 ? .6 + .4 * k : 0;
      if (foot) { w.set(0, 0, .07).applyQuaternion(b.getWorldQuaternion(q)); v.x += w.x; v.z += w.z; }
      [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([a, c], j) => { const x = v.x + a! * half, z = v.z + c! * half; this.at.setXYZ(i * 4 + j, x, this.height(x, z, y0 + .3) + .012, z); });
    }); this.at.needsUpdate = true;
  }
  dispose() { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); }
}
const q = new THREE.Quaternion();
