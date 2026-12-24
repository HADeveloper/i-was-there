/** The angel is light: linen that shines by itself, brightest at the edges of the folds, with a soft bloom of air round him. */
import * as THREE from 'three';
import type { Rig } from './rig';
let halo: THREE.Texture | null = null;
function haloTexture() {
  if (halo) return halo; const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d')!, r = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  for (let i = 0; i <= 24; i++) { const u = i / 24, v = Math.pow(1 - u, 2.6); r.addColorStop(u, `rgba(255,${214 - u * 50 | 0},${150 - u * 90 | 0},${v})`); } g.fillStyle = r; g.fillRect(0, 0, 256, 256); halo = new THREE.CanvasTexture(c); halo.colorSpace = THREE.SRGBColorSpace; return halo;
}
export function glow(o: THREE.Object3D, rig: () => Rig, plain = false) {
  const k = { value: 0 }; let sprite: THREE.Sprite | null = null;
  o.traverse(m => {
    if (!(m instanceof THREE.SkinnedMesh)) return; const mat = (m.material as THREE.MeshStandardMaterial).clone(), before = mat.onBeforeCompile; m.material = mat; if (plain) { mat.vertexColors = false; mat.color.set(0xe6dccb); }
    mat.onBeforeCompile = (s, r) => { before?.call(mat, s, r); s.uniforms.uShine = k; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uShine;').replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      { float lum = dot(diffuseColor.rgb, vec3(.3, .6, .1)), rim = pow(1. - abs(dot(normalize(vNormal), normalize(vViewPosition))), 2.2); totalEmissiveRadiance += uShine * (diffuseColor.rgb * vec3(1., .93, .8) * (1.1 + lum * 1.6) + rim * vec3(1., .86, .62) * 1.4); }`); };
    mat.customProgramCacheKey = () => 'angel' + (mat.map ? 'm' : '') + m.name;
  });
  return (v: number) => {
    k.value = v; if (v > 0 && !sprite) { sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: haloTexture(), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false })); sprite.position.set(0, 1.15, -.25); sprite.scale.set(5.4, 6.2, 1); sprite.renderOrder = 4; rig().model.add(sprite); }
    if (sprite) { sprite.visible = v > .01; sprite.material.opacity = Math.min(1, v) * .62; }
  };
}
