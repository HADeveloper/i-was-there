/** Your own arms, as you see them: a child's hands palms up in rough wool sleeves, at the edge of your sight. Add `group` to the head; `set(1)` raises them, `set(0)` lowers them away. */
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
function weave() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d')!; g.fillStyle = '#888'; g.fillRect(0, 0, 128, 128);
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const w = (x + y) % 2, v = 105 + Math.random() * 90 | 0; g.fillStyle = `rgb(${v},${v},${v})`; g.beginPath(); g.ellipse(x * 8 + 4, y * 8 + 4, w ? 5 : 2.8, w ? 2.8 : 5, (Math.random() - .5) * .3, 0, 7); g.fill(); } for (let i = 0; i < 260; i++) { g.strokeStyle = `rgba(${Math.random() < .5 ? '40,40,40' : '230,230,230'},.35)`; g.beginPath(); const x = Math.random() * 128, y = Math.random() * 128; g.moveTo(x, y); g.lineTo(x + (Math.random() - .5) * 14, y + (Math.random() - .5) * 14); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}
export async function childArms(base: string) {
  const o = (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(base.replace(/\/?$/, '/') + 'world/people/arms.glb')).scene, group = new THREE.Group(), t = weave(); group.name = 'arms'; group.add(o); group.visible = false; let want = 0, now = 0;
  o.traverse(m => { if (m instanceof THREE.Mesh) { const a = m.material as THREE.MeshStandardMaterial; m.castShadow = false; m.receiveShadow = true; m.frustumCulled = false; if (m.name.includes('wool')) { a.map = t; a.color.setScalar(1.7); a.bumpMap = t; a.bumpScale = 3; } a.needsUpdate = true; } });
  return { group, set(v: number) { want = v; }, update(dt: number, t: number) { now += (want - now) * (1 - Math.exp(-dt * 5)); group.visible = now > .02; group.position.set(Math.sin(t * .9) * .003, (now - 1) * .42 + Math.sin(t * 1.6) * .004, (1 - now) * .1); group.rotation.x = (now - 1) * .5; } };
}
