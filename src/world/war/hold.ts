import * as THREE from 'three';

// Where a man has what he carries. Read from his hands and his mouth, in the space of his own group (he looks along -z), so that pots stay upright and a horn meets the lips whatever the wrists do.
export type Kind = 'torch' | 'horn' | 'jar' | 'spear' | 'shield' | 'crest';
const v = new THREE.Vector3(), q = new THREE.Quaternion(), e = new THREE.Euler(0, 0, 0, 'YXZ'), one = new THREE.Vector3(1, 1, 1), m = new THREE.Matrix4(), q2 = new THREE.Quaternion(), TURN = new THREE.Quaternion(0, 1, 0, 0);
const joint = (g: THREE.Object3D, n: string) => { const c = (g.userData.joints ??= {}) as Record<string, THREE.Object3D>; return c[n] ??= g.getObjectByName(n)!; };
const at = (g: THREE.Object3D, n: string, out: THREE.Vector3) => g.worldToLocal(joint(g, n).getWorldPosition(out));
/** `blow`: the horn is at his mouth. `g` is his group, with its matrices up to date. */
export function hold(kind: Kind, g: THREE.Object3D, blow: boolean, out = m) {
  const L = (n: string) => at(g, n, v), rot = (p: number, y: number, r: number) => q.setFromEuler(e.set(p, y, r));
  if (kind === 'torch') { L('fingL'); rot(-.16, 0, .10); v.y -= .17; return out.compose(v, q, one); }
  if (kind === 'jar') { L('fingL'); rot(0, .4, .05); v.x += .02; v.y -= .02; v.z -= .05; return out.compose(v, q, one); }
  if (kind === 'spear') { L('fingR'); rot(-.03, 0, -.03); v.y -= 1.12; v.x += .02; return out.compose(v, q, one); }
  if (kind === 'shield') { L('fingL'); v.z -= .07; v.y += .02; rot(0, .18, 0); return out.compose(v, q, one); }
  if (kind === 'crest') { const h = joint(g, 'head'); h.getWorldQuaternion(q).premultiply(g.getWorldQuaternion(q2).invert()).multiply(TURN); return out.compose(at(g, 'head', v), q, one); }
  if (blow) { L('jaw'); v.y -= .012; v.z -= .105; rot(.20, 0, 0); return out.compose(v, q, one); }
  L('fingR'); rot(-1.15, .1, 0); v.y += .13; v.z += .05; return out.compose(v, q, one);
}
