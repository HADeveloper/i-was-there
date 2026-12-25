/** Skin, wool, linen and fleece: one material for a whole person. The `_K` attribute says what each point is: 0 skin, 1 cloth, 2 head and hair, 4 to 5 fleece (the part after 4 is how long the hairs are). */
import * as THREE from 'three';
/** Light wraps a little round soft things, further and redder on skin, so the edge of the firelight is never a hard line. Needs a float `vSoft`: 1 skin, .5 cloth, 0 hard. */
export const kindly = { value: .3 };
/** `kindly` is how much light a face or a hand is given at the least; the hour sets it. It comes from the watcher's side, as a kind photographer would add: no face is a dark hole, and by night skin keeps the colour of the living. */
export const KIND = `uniform float uKind;
  void kindSkin(inout ReflectedLight R, vec3 dc, float facing, float o) {
    float al = max(dot(dc, vec3(.3, .6, .1)), .02), got = dot(R.directDiffuse + R.indirectDiffuse, vec3(.3, .6, .1)) / al, want = uKind * mix(.42, 1., clamp(facing, 0., 1.)) * mix(.42, 1., o); vec3 warm = vec3(1.10, .98, .86);
    R.indirectDiffuse += dc * warm * max(0., want - got) * .72;
    vec3 sum = R.directDiffuse + R.indirectDiffuse; float ls = dot(sum, vec3(.3, .6, .1)); vec3 living = dc / al * ls * warm; float cold = smoothstep(0., .5, 1. - (sum.r / max(sum.b, 1e-4)) / max(dc.r / max(dc.b, 1e-3), 1e-3)); R.indirectDiffuse += (living - sum) * cold * .75; R.directSpecular *= .48; float isl = dot(R.indirectSpecular, vec3(.3, .6, .1)); R.indirectSpecular = isl * vec3(1.06, .98, .88) * .75; }\n`;
export function soften(fragment: string) {
  const c = THREE.ShaderChunk.lights_physical_pars_fragment, from = 'float dotNL = saturate( dot( geometryNormal, directLight.direction ) );', at = c.lastIndexOf(from), line = 'vec3 irradiance = dotNL * directLight.color;';
  if (at < 0 || c.indexOf(line, at) < 0) return fragment;
  const out = '#ifndef SELF\n#define SELF(l) 1.\n#endif\nfloat bySun = 0.;\n' + c.slice(0, at) + `float rawNL = dot( geometryNormal, directLight.direction ), dotNL = saturate( rawNL ); vec3 wrapBy = mix( vSoft > .75 ? vec3( .20, .13, .10 ) : vec3( .22 * step( .25, vSoft ) ), vSoft > .75 ? vec3( .06, .035, .025 ) : vec3( .05 * step( .25, vSoft ) ), bySun );` + c.slice(at + from.length).replace(line, 'vec3 irradiance = clamp( ( vec3( rawNL ) + wrapBy ) / ( 1. + wrapBy ), 0., 1. ) * directLight.color * SELF( directLight.direction );').replace(/reflectedLight\.directSpecular \+= irradiance/g, 'reflectedLight.directSpecular += dotNL * directLight.color * SELF( directLight.direction )');
  // what the fire throws on walls and ground comes back to the side turned away from it
  const sunAt = '#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )', back = `${THREE.ShaderChunk.lights_fragment_begin.replace(sunAt, sunAt + '\n bySun = 1.;')}      // the sun is one hard light: wrapped as far as a fire it paints a red edge, and shows the grain of its own shadow map
  #if NUM_POINT_LIGHTS > 0
  { vec3 room = vec3(0.); IncidentLight far_; for (int i = 0; i < NUM_POINT_LIGHTS; i++) { getPointLightInfo(pointLights[i], geometryPosition, far_); room += min(far_.color, vec3(6.)) * (.55 - .45 * dot(geometryNormal, far_.direction)); }
    float down = .5 - .5 * dot(geometryNormal, (viewMatrix * vec4(0., 1., 0., 0.)).xyz); reflectedLight.indirectDiffuse += room * mix(.035, .085, down) * material.diffuseColor * vec3(1., .86, .72) * RECIPROCAL_PI * 2.; }
  #endif`;
  return fragment.replace('#include <lights_physical_pars_fragment>', out).replace('#include <lights_fragment_begin>', back).replace('#include <opaque_fragment>', 'if (!(dot(abs(outgoingLight), vec3(1.)) < 60.)) outgoingLight = diffuseColor.rgb * .2; outgoingLight = min(outgoingLight, vec3(4.));\n#include <opaque_fragment>');
}
/** Whether skin and cloth show what only a near eye sees; a phone goes without. */
export const fine = { on: true };
export const NOISE = `float h3(vec3 p) { p = fract(p * .3183099 + vec3(.1, .2, .3)); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n3(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }`;

/** Skin near by: pores and the fine crossed lines between them, as height; `P` is a place on the resting body, in metres. */
export const SKIN = `float pore(vec3 p) { return n3(p * 780.) * .6 + n3(p * 1750. + 7.) * .4 + abs(n3(p * vec3(330., 520., 330.) + 3.) - .5) * .9; }
  vec2 poreSlope(vec3 p, float deep) { vec3 a = dFdx(p), b = dFdy(p); float f = 1. - smoothstep(.35, 1.3, max(length(a), length(b)) * 780.); if (f < .02) return vec2(0.); float h = pore(p); return vec2(pore(p + a) - h, pore(p + b) - h) * deep * f; }
  // sun-browned, never chalk; and blotched a little, redder here, darker there, as skin is
  vec3 tan_(vec3 c, vec3 p, float much) { float l = dot(c, vec3(.3, .6, .1)); vec3 k = c * mix(vec3(1.), vec3(.80, .72, .66), smoothstep(.16, .46, l)); float a = n3(p * 85.), b = n3(p * 31. + 11.), f = n3(p * 780.); return mix(c, k * (1. + vec3(.13, .02, -.02) * (a - .5) + vec3(.10) * (b - .5) + vec3(.16) * (f - .5)), much); }
  vec3 leanBy(vec3 N, vec3 P, vec2 dH, float face) { vec3 dx = dFdx(P), dy = dFdy(P), r1 = cross(dy, N), r2 = cross(N, dx); float dt = dot(dx, r1) * face; return normalize(abs(dt) * N - sign(dt) * (dH.x * r1 + dH.y * r2)); }\n`;

export function wear(m: THREE.SkinnedMesh, asleep = false, child?: { value: number }, msaa = true): { value: number } | null {
  const breath = { value: 0 };
  const mat = m.material as THREE.MeshStandardMaterial; if (!m.geometry.attributes._k || !mat.map) return null; mat.map.anisotropy = 8; mat.metalness = 0; mat.shadowSide = THREE.BackSide; mat.alphaToCoverage = msaa; const EDGE = msaa ? '.02' : '.5';
  mat.onBeforeCompile = s => {
    s.uniforms.uBreath = breath; s.uniforms.uKind = kindly; if (child) s.uniforms.uChild = child; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float _k; varying float vK; varying vec3 vP, vPN; uniform float uBreath;' + (child ? ' uniform float uChild;' : '')).replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>' + (child ? '\n if (uChild > 0. && _k > .6 && _k < 1.4) { float sy = position.y > .95 ? .12 : .16, h = uChild * .13 * exp(-pow(position.x / .125, 2.) - pow((position.y - .95) / sy, 2.)) * smoothstep(.0, .09, position.z); objectNormal = normalize(objectNormal + vec3(2. * position.x / .0156 * h, 2. * (position.y - .95) / (sy * sy) * h, 0.) * max(objectNormal.z, 0.)); }' : '')).replace('#include <begin_vertex>', '#include <begin_vertex>\n vK = _k; vP = position; vPN = normal;' + (asleep ? ' { float b = sin(uBreath * 3.1) * .5 + .5; transformed.y += b * b * .0032 * smoothstep(.02, .09, position.y) * exp(-pow((position.z + .02) / .075, 2.)); }' : '') + (child ? ' if (uChild > 0. && _k > .6 && _k < 1.4) { float w = exp(-pow(position.x / .125, 2.) - pow((position.y - .95) / (position.y > .95 ? .12 : .16), 2.)) * smoothstep(.0, .09, position.z); transformed.z += uChild * .13 * w; transformed.x += uChild * .22 * position.x * w; }' : ''));
    s.fragmentShader = soften(s.fragmentShader).replace('#include <common>', `#include <common>\nvarying float vK; varying vec3 vP, vPN; float vSoft;
#define EDGE_MIN ${EDGE}
${NOISE}
${KIND}
${SKIN}
      float weave(out float fade) { vec3 a = abs(vPN); vec2 q = vec2(a.x > a.z ? vP.z : vP.x, vP.y) * 4400.; vec2 fw = fwidth(q); fade = 1. - smoothstep(.9, 2.6, max(fw.x, fw.y)); float j = n3(vP * 90.); q += j * 5.; vec2 w = sin(q); return (w.x * w.y * .55 + (w.x + w.y) * .22) * fade + (n3(vP * vec3(420., 130., 420.)) - .5) * .9; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
      vSoft = vK < .5 ? 1. : .5; if (vK < .5) { diffuseColor.rgb = tan_(diffuseColor.rgb, vP, 1.); float l = dot(diffuseColor.rgb, vec3(.3, .6, .1)); diffuseColor.rgb = mix(diffuseColor.rgb, l * vec3(1.40, .90, .60), .42) * .72; } float edgeA = 1.; float isCloth = step(.6, vK) * step(vK, 1.5), fade = 0., wv = 0.; if (isCloth > .5) { float e = (vK - 1.) / .39; if (e > .55 && vK < 1.395) { vec3 a = abs(vPN); float along = a.x > a.z ? vP.z : vP.x, th = n3(vec3(along * 900., vP.y * 60., 3.)) * .7 + n3(vP * 70.) * .3; float cut = e - .60 - .55 * th, wide = max(fwidth(cut), .02); if (fwidth(vK) < 30. * length(fwidth(vP))) edgeA = clamp(.5 - cut / wide, 0., 1.); if (edgeA < EDGE_MIN) discard; } wv = weave(fade); diffuseColor.rgb *= 1. + .13 * wv + .22 * (n3(vP * 26.) - .5); } if (!gl_FrontFacing && isCloth > .5) diffuseColor.rgb *= vK > 1.42 ? .42 : .55; diffuseColor.a = edgeA;`)
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n if (vK < .5) kindSkin(reflectedLight, material.diffuseColor, normal.z, .55); else if (isCloth > .5) { float e_ = 1. - clamp(dot(normal, normalize(vViewPosition)), 0., 1.); reflectedLight.directDiffuse *= 1. + .55 * e_ * e_ * e_; reflectedLight.indirectDiffuse *= 1. + .80 * e_ * e_ * e_; }').replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = vK < .5 ? .52 + .14 * (n3(vP * 210.) - .5) : vK > 2.6 && vK < 3.4 ? .42 : .95;').replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n if (vK > 2.6 && vK < 3.4) metalnessFactor = .55;')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      if (isCloth > .5) { vec3 dx = dFdx(-vViewPosition), dy = dFdy(-vViewPosition); ${fine.on ? 'float cr = n3(vP * vec3(46., 24., 46.)) * .0010 + n3(vP * vec3(120., 70., 120.) + 5.) * .0004;' : 'float cr = 0.;'} float hx = dFdx(wv) * .00020 + dFdx(cr), hy = dFdy(wv) * .00020 + dFdy(cr); vec3 r1 = cross(dy, normal), r2 = cross(normal, dx); float dt = dot(dx, r1) * faceDirection; normal = normalize(abs(dt) * normal - sign(dt) * (hx * r1 + hy * r2)); }${fine.on ? ' else if (vK < .5) { normal = leanBy(normal, -vViewPosition, poreSlope(vP, .00012) + vec2(dFdx(n3(vP * vec3(210., 90., 210.))), dFdy(n3(vP * vec3(210., 90., 210.)))) * .00022, faceDirection); }' : ''}`);
  };
  mat.customProgramCacheKey = () => 'wear24' + fine.on + asleep + !!child + msaa; return breath;
}

/** Fleece: thin layers standing off the hide, each keeping only the hairs that reach that far. */
export function fleece(m: THREE.SkinnedMesh, layers = 12): THREE.SkinnedMesh | null {
  const g = m.geometry, k = g.attributes._k, ix = g.index; if (!k || !ix) return null; const tri: number[] = []; for (let i = 0; i < ix.count; i += 3) { const a = ix.getX(i), b = ix.getX(i + 1), c = ix.getX(i + 2); if (k.getX(a) > 3.5 && k.getX(b) > 3.5 && k.getX(c) > 3.5) tri.push(a, b, c); }
  if (!tri.length) return null; const ids = [...new Set(tri)], re = new Map(ids.map((v, i) => [v, i])), n = ids.length, out = new THREE.BufferGeometry();
  for (const [name, a] of Object.entries(g.attributes)) { const T = a.array.constructor as new (n: number) => Float32Array, s = a.itemSize, d = new T(n * layers * s); for (let l = 0; l < layers; l++) ids.forEach((v, i) => { for (let c = 0; c < s; c++) d[(l * n + i) * s + c] = a instanceof THREE.InterleavedBufferAttribute ? a.data.array[v * a.data.stride + a.offset + c]! : a.array[v * s + c]!; }); out.setAttribute(name, new THREE.BufferAttribute(d, s, a.normalized)); }
  const sh = new Float32Array(n * layers); for (let i = 0; i < sh.length; i++) sh[i] = (Math.floor(i / n) + 1) / layers; out.setAttribute('aShell', new THREE.BufferAttribute(sh, 1)); const idx = new Uint32Array(tri.length * layers); for (let l = 0; l < layers; l++) tri.forEach((v, i) => { idx[l * tri.length + i] = l * n + re.get(v)!; }); out.setIndex(new THREE.BufferAttribute(idx, 1));
  const src = m.material as THREE.MeshStandardMaterial, mat = new THREE.MeshStandardMaterial({ map: src.map, roughness: .8, side: THREE.DoubleSide });
  mat.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute float _k, aShell; varying float vS, vL; varying vec3 vP; ${NOISE}`).replace('#include <begin_vertex>', `#include <begin_vertex>
      vS = aShell; vP = position; vL = clamp(_k - 4., 0., 1.); { float len = .006 + .040 * vL; vec3 lean = vec3(n3(position * 38.) - .5, -.62, n3(position * 38. + 9.) - .5); transformed += normal * len * vS * (1. - .25 * vS) + lean * len * vS * vS * 1.1; }`);
    s.fragmentShader = soften(s.fragmentShader).replace('#include <common>', `#include <common>\nvarying float vS, vL; varying vec3 vP; float vSoft; ${NOISE}`).replace('#include <map_fragment>', `#include <map_fragment>
      vSoft = .5; { float a = n3(vP * 520.), b = n3(vP * 95. + 3.), hair = a * .72 + b * .42; if (hair < .30 + vS * .52) discard; diffuseColor.rgb *= mix(.45, 1.35, vS) * (.72 + .6 * b); }`);
  };
  mat.customProgramCacheKey = () => 'fleece5'; const f = new THREE.SkinnedMesh(out, mat); f.name = 'fur'; f.bind(m.skeleton, m.bindMatrix); f.castShadow = false; f.receiveShadow = true; f.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .9, 0), 1.7); m.parent!.add(f); return f;
}
