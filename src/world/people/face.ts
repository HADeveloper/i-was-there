/** What the body tells the face, every frame, and the material that does it: shape targets for lips, jaw and lids, eyeballs that turn, skin that takes firelight softly. */
import * as THREE from 'three';
export interface FacePose { jaw: number; round: number; wide: number; blink: number; smile: number; brow: number; gx: number; gy: number }
export interface FaceDrive { set(p: FacePose): void }

export function faceDrive(m: THREE.SkinnedMesh, own = true): FaceDrive {
  const mat = (own ? (m.material as THREE.MeshStandardMaterial).clone() : m.material) as THREE.MeshStandardMaterial; m.material = mat; const gaze = { value: new THREE.Vector2() }, open = { value: 0 }, shut = { value: 0 };
  mat.side = THREE.DoubleSide; mat.roughness = .62; mat.metalness = 0; if (mat.map) { mat.map.anisotropy = 8; mat.bumpMap = mat.map; mat.bumpScale = 1.6; }
  mat.onBeforeCompile = s => {
    s.uniforms.uGaze = gaze; s.uniforms.uOpen = open; s.uniforms.uShut = shut;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
      attribute float _k; attribute vec3 _e; uniform vec2 uGaze; varying float vK, vShade;
      vec3 turnEye(vec3 v) { float a = uGaze.x, b = uGaze.y; v.yz = mat2(cos(b), sin(b), -sin(b), cos(b)) * v.yz; v.xz = mat2(cos(a), -sin(a), sin(a), cos(a)) * v.xz; return v; }`)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n vK = _k; if (_k > .5 && _k < 1.5) objectNormal = turnEye(objectNormal);')
      .replace('#include <morphtarget_vertex>', `#include <morphtarget_vertex>
      vShade = 1.; if (_k > .5 && _k < 1.5) { transformed = _e + turnEye(transformed - _e); vec3 d = normalize(transformed - _e); vShade = (1. - .72 * smoothstep(.05, .52, d.y)) * (1. - .45 * smoothstep(.45, .95, abs(d.x))) * (1. - .3 * smoothstep(-.1, -.5, d.y)); }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vK, vShade; uniform float uOpen;')
      .replace('#include <map_fragment>', '#include <map_fragment>\n if (vK > 1.5) diffuseColor.rgb *= vK > 2.5 ? .35 + .3 * uOpen : .5 + .4 * uOpen; diffuseColor.rgb *= vShade;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n if (vK > .5 && vK < 1.5) roughnessFactor = .11; else if (vK > 1.5) roughnessFactor = .42;')
      .replace('#include <normal_fragment_maps>', 'if (vK < .5) {\n#include <normal_fragment_maps>\n}')
      // light goes a little way into skin: the edge of the shadow is wide and red
      .replace('#include <lights_fragment_begin>', '#include <lights_fragment_begin>\n if (vK < .5) { reflectedLight.directDiffuse *= vec3(1.0, .97, .95); }');
  };
  mat.customProgramCacheKey = () => 'face3';
  const d = m.morphTargetDictionary ?? {}, w = m.morphTargetInfluences ?? [], put = (n: string, v: number) => { const i = d[n]; if (i !== undefined) w[i] = v; };
  return { set(p) {
    put('jaw', p.jaw); put('round', p.round * (1 - p.smile * .6)); put('wide', p.wide); put('smile', p.smile); put('brow', p.brow); put('blink', Math.min(1, p.blink + Math.max(0, p.gy) * .55 * (1 - p.blink))); put('squint', p.smile * .7 + Math.max(0, -p.brow) * .5);
    gaze.value.set(p.gx, p.gy); open.value = p.jaw; shut.value = p.blink;
  } };
}
