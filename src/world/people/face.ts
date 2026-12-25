/** What the body tells the face, every frame, and the material that does it: shape targets for lips, jaw and lids, eyeballs that turn, skin that takes firelight softly. */
import * as THREE from 'three';
import { soften, kindly, KIND } from './cloth';
export interface FacePose { jaw: number; round: number; wide: number; blink: number; smile: number; brow: number; gx: number; gy: number }
export interface FaceDrive { set(p: FacePose): void }

/** Sixteen ways to look out from the head; the bake (sight in bust.py) says how open each is at every point. The light's own way is looked up in them, so hood, brow, nose and chin throw a soft shade that no shadow map is fine enough for. */
const D = Math.PI / 180, way = (az: number, el: number) => `vec3(${(Math.sin(az * D) * Math.cos(el * D)).toFixed(4)}, ${Math.sin(el * D).toFixed(4)}, ${(Math.cos(az * D) * Math.cos(el * D)).toFixed(4)})`;
const WAYS = [way(0, 85), ...[0, 1, 2, 3, 4, 5].map(k => way(k * 60, 48)), ...[0, 48, 100, 180, -100, -48].map(k => way(k, 10)), ...[0, 80, -80].map(k => way(k, -35))];
const SELF = `uniform mat3 uHead; varying vec4 vA0, vA1, vA2, vA3; const vec3 WAYS[16] = vec3[16](${WAYS.join(', ')});
  float seen(vec3 l) { l = normalize(uHead * l); float s = 0., t = 0.; for (int i = 0; i < 4; i++) { vec4 w = exp(9. * (vec4(dot(l, WAYS[i * 4]), dot(l, WAYS[i * 4 + 1]), dot(l, WAYS[i * 4 + 2]), dot(l, WAYS[i * 4 + 3])) - 1.)); s += dot(w, i == 0 ? vA0 : i == 1 ? vA1 : i == 2 ? vA2 : vA3); t += w.x + w.y + w.z + w.w; } return mix(.26, 1., smoothstep(.10, .80, s / t)); }
  float openness() { return clamp(dot(vA0 + vA1 + vA2 + vA3, vec4(1. / 16.)) * 1.55, 0., 1.); }
  #define SELF(l) seen(l)\n`;
export function faceDrive(m: THREE.SkinnedMesh, own = true, lid = .17): FaceDrive {
  const mat = (own ? (m.material as THREE.MeshStandardMaterial).clone() : m.material) as THREE.MeshStandardMaterial; m.material = mat; const gaze = { value: new THREE.Vector2() }, open = { value: 0 }, shut = { value: 0 }, turned = { value: new THREE.Matrix3() }, own_ = !!m.geometry.attributes._a0, bone = m.skeleton?.bones.find(b => b.name === 'head'), inv = bone ? m.skeleton.boneInverses[m.skeleton.bones.indexOf(bone)]! : null, M4 = new THREE.Matrix4();
  if (own_ && bone) m.onBeforeRender = (_r, _s, cam) => { M4.copy(cam.matrixWorldInverse).multiply(bone.matrixWorld).multiply(inv!); turned.value.setFromMatrix4(M4).transpose(); };
  mat.side = THREE.DoubleSide; mat.roughness = .66; mat.metalness = 0; if (mat.map) { mat.map.anisotropy = 8; mat.bumpMap = mat.map; mat.bumpScale = 1.0; }
  mat.onBeforeCompile = s => {
    s.uniforms.uGaze = gaze; s.uniforms.uOpen = open; s.uniforms.uShut = shut; s.uniforms.uHead = turned; s.uniforms.uKind = kindly;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
      attribute float _k; attribute vec3 _e; ${own_ ? 'attribute vec4 _a0, _a1, _a2, _a3; varying vec4 vA0, vA1, vA2, vA3;' : ''} uniform vec2 uGaze; varying float vK, vShade;
      vec3 turnEye(vec3 v) { float a = uGaze.x, b = uGaze.y; v.yz = mat2(cos(b), sin(b), -sin(b), cos(b)) * v.yz; v.xz = mat2(cos(a), -sin(a), sin(a), cos(a)) * v.xz; return v; }`)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + (own_ ? 'vA0 = _a0; vA1 = _a1; vA2 = _a2; vA3 = _a3;' : '') + ' vK = _k; if (_k > .5 && _k < 1.5) objectNormal = turnEye(objectNormal);')
      .replace('#include <morphtarget_vertex>', `#include <morphtarget_vertex>
      vShade = 1.; if (_k > .5 && _k < 1.5) { transformed = _e + turnEye(transformed - _e); vec3 d = normalize(transformed - _e); vShade = (1. - .62 * smoothstep(.02, .50, d.y)) * (1. - .30 * smoothstep(.5, .95, abs(d.x))) * (1. - .3 * smoothstep(-.1, -.5, d.y)); }`);
    if (own_) s.vertexShader = s.vertexShader.replace('#include <shadowmap_vertex>', THREE.ShaderChunk.shadowmap_vertex.replace(/(directionalLightShadows|spotLightShadows|pointLightShadows)\[ i \]\.shadowNormalBias/g, '($1[ i ].shadowNormalBias + .06)'));
    s.fragmentShader = soften(s.fragmentShader).replace('#include <common>', '#include <common>\nvarying float vK, vShade; uniform float uOpen; float vSoft;\n' + KIND + (own_ ? SELF : ''))
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>' + (own_ ? '\n{ float o = openness(); reflectedLight.indirectDiffuse *= mix(.45, 1., o); reflectedLight.indirectSpecular *= o * o; kindSkin(reflectedLight, material.diffuseColor, normal.z, o); if (vK < .5) { float hair_ = 1. - smoothstep(.015, .06, dot(material.diffuseColor, vec3(.3, .6, .1))); reflectedLight.directSpecular *= 1. - .92 * hair_; reflectedLight.indirectSpecular *= 1. - .92 * hair_; } }' : ''))
      .replace('#include <map_fragment>', '#include <map_fragment>\n vSoft = vK < .5 ? 1. : vK < 1.5 ? .5 : 0.; if (vK > 1.5) diffuseColor.rgb = vK > 2.5 ? diffuseColor.rgb * vec3(.09, .055, .05) * (1. + .5 * uOpen) : min(diffuseColor.rgb, vec3(.62, .53, .41)) * (.10 + .26 * uOpen); if (vK > .5 && vK < 1.5) { float lm = max(diffuseColor.r, .001); diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(.33))), diffuseColor.rgb, .8) * min(1., .34 / lm); } diffuseColor.rgb *= vShade;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n if (vK > .5 && vK < 1.5) roughnessFactor = .20; else if (vK > 1.5) roughnessFactor = .75;')
      .replace('#include <normal_fragment_maps>', 'if (vK < .5) {\n#include <normal_fragment_maps>\n}');
  };
  mat.customProgramCacheKey = () => 'face15' + own_;
  const d = m.morphTargetDictionary ?? {}, w = m.morphTargetInfluences ?? [], put = (n: string, v: number) => { const i = d[n]; if (i !== undefined) w[i] = v; };
  return { set(p) {
    const jaw = p.jaw < .05 ? 0 : p.jaw; put('jaw', jaw); put('round', p.round * (1 - p.smile * .6)); put('wide', p.wide); put('smile', p.smile); put('brow', p.brow); put('blink', Math.min(1, Math.max(lid * (1 - Math.max(0, p.brow)), p.blink) + Math.max(0, p.gy) * .55 * (1 - p.blink))); put('squint', p.smile * .8 + Math.max(0, -p.brow) * .5);
    gaze.value.set(p.gx, p.gy); open.value = p.jaw; shut.value = p.blink;
  } };
}
