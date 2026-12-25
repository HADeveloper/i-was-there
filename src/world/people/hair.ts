/** Hair: every strip is cut into strands of uneven length, each a little lighter or darker and turned its own way, so that the hairline is soft and the ends break up. */
import * as THREE from 'three';
import { soften } from './cloth';
export function strands(m: THREE.SkinnedMesh, msaa = true) {
  const mat = m.material as THREE.MeshStandardMaterial; mat.side = THREE.DoubleSide; mat.metalness = 0; mat.roughness = .62; mat.vertexColors = true; mat.alphaToCoverage = msaa; m.castShadow = false; m.receiveShadow = true;
  mat.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 _s; varying vec2 vS;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vS = _s;');
    s.fragmentShader = soften(s.fragmentShader).replace('#include <common>', `#include <common>\nvarying vec2 vS; float vSoft; float hs(vec2 p) { p = fract(p * vec2(.1031, .1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x * 7.13); }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
      vSoft = .5; float card = floor(vS.x), x = fract(vS.x), t = vS.y; float turn = 0., co = step(127.5, card), sh = step(63.5, card) - co, cnt = mix(15., 6., sh);
      { float X = x + .035 * sin(t * 7. + card * 2.1) * t, q = X * cnt, id = floor(q), f = abs(fract(q) - .5) * 2., r = hs(vec2(id, card)), r2 = hs(vec2(id + 40., card + 7.)), far_ = smoothstep(.5, 1.3, fwidth(q)); float rim = mix(smoothstep(0., .22, min(x, 1. - x)), .75, sh);
        float len = mix(.55, 1., r) * mix(.72, 1., rim), root = r2 * mix(.11 * (1.6 - rim), .30, sh), wide = mix(smoothstep(root, root + .10, t) * (1. - smoothstep(len - .42, len, t)) * mix(.45, 1.25, rim), smoothstep(root, root + .25, t) * (1. - smoothstep(root + .2, len, t)) * .85, sh); wide = mix(wide, smoothstep(0., .06, t) * (1. - smoothstep(len - .30, len, t)) * mix(.45, 1.5, rim), co); float cov = wide - mix(f, .5, far_), soft_ = max(fwidth(cov), .03); cov = wide < .02 ? 0. : clamp(.5 + cov / soft_, 0., 1.); if (cov < ${msaa ? '.02' : '.5'}) discard; diffuseColor.a = cov;
        float fine = hs(vec2(floor(X * 4.1 * cnt), card + 3.)), fade = 1. - smoothstep(.5, 1.3, fwidth(X * 4.1 * cnt)); diffuseColor.rgb *= mix(.62, 1.36, r) * mix(1., mix(.66, 1.36, fine), fade); turn = (r - .5) * 1.1 + (fine - .5) * .7 * fade; }`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      { float al = dot(diffuseColor.rgb, vec3(.3, .6, .1)), li = dot(reflectedLight.indirectDiffuse, vec3(.3, .6, .1)); reflectedLight.indirectDiffuse = mix(reflectedLight.indirectDiffuse, li * diffuseColor.rgb / max(al, 1e-3) * mix(vec3(1.06, 1., .90), vec3(1.20, .965, .80), smoothstep(.10, .3, al)), .92) * mix(1., 2.1, smoothstep(.12, .32, al)); reflectedLight.indirectSpecular = dot(reflectedLight.indirectSpecular, vec3(.3, .6, .1)) * vec3(1.06, 1., .90) * .35; }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 a = dFdx(-vViewPosition), b = dFdy(-vViewPosition), S = a * dFdy(vS.y) - b * dFdx(vS.y); float l = length(S); if (l > 1e-9) normal = normalize(normal + S / l * turn); }`);
  };
  mat.customProgramCacheKey = () => 'hair9' + msaa;
}
