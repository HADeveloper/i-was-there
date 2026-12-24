/** The angel is light itself: warm white linen that shines from inside, brightest at the chest, its folds still to be read; a thin bright edge, a soft air round him, and motes that drift away. */
import * as THREE from 'three';
import type { Rig } from './rig';
let halo: THREE.Texture | null = null;
function haloTexture() {
  if (halo) return halo; const n = 128, d = new Float32Array(n * n * 4); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const u = Math.min(1, Math.hypot(x + .5 - n / 2, y + .5 - n / 2) / (n / 2)), v = Math.pow(.5 + .5 * Math.cos(u * Math.PI), 5), i = (y * n + x) * 4; d[i] = 1; d[i + 1] = .73 - u * .1; d[i + 2] = .40 - u * .12; d[i + 3] = v; }
  halo = new THREE.DataTexture(d, n, n, THREE.RGBAFormat, THREE.FloatType); halo.magFilter = halo.minFilter = THREE.LinearFilter; halo.needsUpdate = true; return halo;
}
const SHINE = `if (all(lessThan(abs(normal), vec3(1.01)))) { vec3 key = normalize((viewMatrix * vec4(.35, .9, .0, 0.)).xyz + vec3(-.25, .1, .7)); float form = smoothstep(.12, 1., .5 + .5 * dot(normal, key)); float rim = pow(1. - abs(dot(normal, normalize(vViewPosition))), 3.);
  float chest = exp(-pow((vAy - 1.32) / .62, 2.)); vec3 base = diffuseColor.rgb; float lum = dot(base, vec3(.3, .6, .1)); float cl = IS_CLOTH; vec3 lin = mix(base, vec3(.78) * smoothstep(.0, .5, lum), .6);
  totalEmissiveRadiance += uShine * mix(base * vec3(1.05, .96, .84) * mix(.25, 1.5, form), lin * vec3(1.10, .95, .72) * (gl_FrontFacing ? mix(.10, 2.2, form * form * form) * mix(.42, 1.1, chest) : .55) + vec3(1., .88, .62) * uAir * .55 * smoothstep(.55, .12, vAy) + rim * vec3(1., .80, .48) * .75, cl) + uShine * (1. - cl) * vec3(1., .86, .62) * smoothstep(.12, .5, lum) * (1.5 * rim + .55 * pow(1. - abs(dot(normal, normalize(vViewPosition))), 1.4)); }`;
export interface Shine { set(v: number): void; tick(t: number): void }
export function glow(o: THREE.Object3D, rig: () => Rig, plain = false): Shine {
  const k = { value: 0 }, time = { value: 0 }, air_ = { value: 0 }; let sprite: THREE.Sprite | null = null, motes: THREE.Points | null = null;
  o.traverse(m => {
    if (!(m instanceof THREE.SkinnedMesh)) return; const src = m.material as THREE.MeshStandardMaterial, before = src.onBeforeCompile, face = m.name === 'face', body = !!m.geometry.attributes._k && !face, mat = face ? src : src.clone(), key = src.customProgramCacheKey(); m.material = mat; if (plain) { mat.vertexColors = false; mat.color.set(0xe6dccb); }
    mat.shadowSide = THREE.BackSide; if (!face) mat.transparent = true;
    mat.onBeforeCompile = (s, r) => {
      before?.call(mat, s, r); s.uniforms.uShine = k; s.uniforms.uTime = time; s.uniforms.uAir = air_;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vAy; uniform float uTime, uAir;').replace('#include <begin_vertex>', `#include <begin_vertex>\n vAy = position.y; ${face ? '' : `{ float w = smoothstep(1.02, .05, position.y) ${body ? '* step(.6, _k) * step(_k, 1.4)' : ''}; w *= w; float a = atan(position.x, position.z); transformed += vec3(sin(position.y * 3.4 + uTime * .55), 0., sin(position.y * 2.7 + uTime * .43 + 1.)) * .055 * w + vec3(position.x, 0., position.z) / max(.05, length(position.xz)) * .016 * w * sin(a * 5. + position.y * 5. - uTime * .8); transformed.y -= uAir * w * (.085 + .02 * sin(a * 3. + uTime * .5)); transformed.xz *= 1. + uAir * w * .30; transformed.z += uAir * w * .05; }`}`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uShine, uAir; varying float vAy;').replace('#include <opaque_fragment>', `#include <opaque_fragment>\n${face ? '' : `gl_FragColor.a = ${body ? 'vK > .6 && vK < 1.4' : 'true'} ? mix(1., smoothstep(.11, .56, vAy), uAir) : 1.; if (gl_FragColor.a < .03) discard;`}`).replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse *= 1. - .93 * min(1., uShine); reflectedLight.directSpecular *= 1. - .95 * min(1., uShine);').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + SHINE.replace('IS_CLOTH', face ? '0.' : body ? 'step(.6, vK) * step(vK, 1.4)' : 'smoothstep(.06, .16, lum) * smoothstep(.50, .66, base.b / max(base.r, .01))').replace(/vAy/g, 'vAy'));
    };
    mat.customProgramCacheKey = () => 'angel4' + key + m.name;
  });
  function air() {
    sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: haloTexture(), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false })); sprite.position.set(0, 1.2, -.35); sprite.scale.set(6.6, 7.4, 1); sprite.renderOrder = 4; rig().model.add(sprite);
    const n = 150, p = new Float32Array(n * 3), r = new Float32Array(n * 4); for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, y = .1 + Math.random() * 1.75, w = .12 + .16 * Math.random(); p.set([Math.sin(a) * w, y, Math.cos(a) * w], i * 3); r.set([Math.random(), .5 + Math.random(), Math.random() * 6.28, Math.random()], i * 4); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('aR', new THREE.BufferAttribute(r, 4));
    motes = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: time, uShine: k }, vertexShader: `attribute vec4 aR; uniform float uTime; varying float vA; void main() { float l = fract(aR.x + uTime * .055 * aR.y); vec3 q = position; q.xz *= 1. + l * 6. * aR.w + l * 2.; q.y += l * (.35 + .7 * aR.y); q.x += sin(uTime * .4 + aR.z) * .08 * l; q.z += cos(uTime * .33 + aR.z * 2.) * .08 * l; vA = sin(l * 3.1416) * (.5 + .5 * sin(uTime * 1.7 + aR.z * 5.)); vec4 v = modelViewMatrix * vec4(q, 1.); gl_Position = projectionMatrix * v; gl_PointSize = clamp((6. + 9. * aR.w) / -v.z * 1.5, 1., 6.); }`, fragmentShader: `uniform float uShine; varying float vA; void main() { float d = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vec3(1., .84, .56) * 1.6, max(0., 1. - d) * max(0., 1. - d) * vA * uShine); }` })); motes.frustumCulled = false; motes.renderOrder = 5; rig().model.add(motes);
  }
  return { set(v) { k.value = v; if (v > 0 && !sprite) air(); if (sprite) { sprite.visible = v > .01; sprite.material.opacity = Math.min(1, v) * .30; motes!.visible = v > .01; } }, tick(t) { time.value = t; air_.value = rig().model.scale.x > 1.2 ? 1 : 0; } };
}
