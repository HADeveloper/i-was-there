/** Your own arms, as you see them: a child's hands palms up in rough wool sleeves, at the edge of your sight. Add `group` to the head; `set(1)` raises them, `set(0)` lowers them away. */
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { glb } from '../fetch';
import { soften } from './cloth';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
function weave() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d')!; g.fillStyle = '#888'; g.fillRect(0, 0, 128, 128);
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const w = (x + y) % 2, v = 105 + Math.random() * 90 | 0; g.fillStyle = `rgb(${v},${v},${v})`; g.beginPath(); g.ellipse(x * 8 + 4, y * 8 + 4, w ? 5 : 2.8, w ? 2.8 : 5, (Math.random() - .5) * .3, 0, 7); g.fill(); } for (let i = 0; i < 260; i++) { g.strokeStyle = `rgba(${Math.random() < .5 ? '40,40,40' : '230,230,230'},.35)`; g.beginPath(); const x = Math.random() * 128, y = Math.random() * 128; g.moveTo(x, y); g.lineTo(x + (Math.random() - .5) * 14, y + (Math.random() - .5) * 14); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}
/** The same skin as everyone else's: light that wraps and reddens at the edge, pores, small lines, blood nearer the surface at the fingertips. */
function skin(a: THREE.MeshStandardMaterial) {
  a.color.setRGB(1.02, 1.42, 1.74); a.roughness = .66; a.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vP = position;');
    s.fragmentShader = soften(s.fragmentShader).replace('#include <common>', `#include <common>\nvarying vec3 vP; float vSoft; float hq(vec3 p) { p = fract(p * .3183099 + vec3(.1, .2, .3)); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      float nq(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(hq(i), hq(i + vec3(1,0,0)), f.x), mix(hq(i + vec3(0,1,0)), hq(i + vec3(1,1,0)), f.x), f.y), mix(mix(hq(i + vec3(0,0,1)), hq(i + vec3(1,0,1)), f.x), mix(hq(i + vec3(0,1,1)), hq(i + vec3(1,1,1)), f.x), f.y), f.z); }`)
      .replace('#include <map_fragment>', `#include <map_fragment>\n vSoft = 1.; float big = nq(vP * 55.) - .5, mid = nq(vP * 210.) - .5, line = abs(nq(vP * vec3(160., 160., 420.)) - .5), relief = nq(vP * 900.) * .35 + smoothstep(.0, .16, line) * .3 + mid * .5; diffuseColor.rgb *= (1. + .16 * big + .10 * mid) * mix(.95, 1., smoothstep(.0, .12, line)); diffuseColor.rgb *= 1. + (nq(vP * 38. + 7.) - .5) * vec3(.10, -.10, -.12);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n { vec3 dx = dFdx(-vViewPosition), dy = dFdy(-vViewPosition); float hx = dFdx(relief) * .00009, hy = dFdy(relief) * .00009; vec3 r1 = cross(dy, normal), r2 = cross(normal, dx); float dt = dot(dx, r1) * faceDirection; normal = normalize(abs(dt) * normal - sign(dt) * (hx * r1 + hy * r2)); }`);
  }; a.customProgramCacheKey = () => 'palm2';
}
export async function childArms(base: string) {
  const o = (await glb(new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), base.replace(/\/?$/, '/') + 'world/people/arms.glb')).scene, group = new THREE.Group(), t = weave(); group.name = 'arms'; group.add(o); group.visible = false; let want = 0, now = 0;
  o.traverse(m => { if (m instanceof THREE.Mesh) { const a = m.material as THREE.MeshStandardMaterial; m.castShadow = false; m.receiveShadow = true; m.frustumCulled = false; if (m.name.includes('wool')) { a.map = t; a.color.setScalar(1.7); a.bumpMap = t; a.bumpScale = 3; } else skin(a); a.needsUpdate = true; } });
  return { group, set(v: number) { want = v; }, update(dt: number, t: number) { now += (want - now) * (1 - Math.exp(-dt * 5)); group.visible = now > .02; group.position.set(Math.sin(t * .9) * .003, (now - 1) * .42 + Math.sin(t * 1.6) * .004, (1 - now) * .1); group.rotation.x = (now - 1) * .5; } };
}
