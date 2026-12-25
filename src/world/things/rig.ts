import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

// Every animal of a kind is drawn in at most three calls (one per level of detail). Bones live in a small float texture, a row per animal.
export const BONES = ['body', 'hips', 'chest', 'neck1', 'neck2', 'head', 'jaw', 'earL', 'earR', 'tail1', 'tail2', 'f1L', 'f2L', 'f3L', 'f4L', 'f1R', 'f2R', 'f3R', 'f4R', 'h1L', 'h2L', 'h3L', 'h4L', 'h1R', 'h2R', 'h3R', 'h4R'] as const;
export const NB = BONES.length, PARENT = [-1, 0, 0, 2, 3, 4, 5, 5, 5, 1, 9, 2, 11, 12, 13, 2, 15, 16, 17, 1, 19, 20, 21, 1, 23, 24, 25];
const SKIN = /* glsl */`
attribute vec4 bIdx; attribute vec4 bWgt; attribute float aRow; uniform sampler2D tBones; varying vec3 vRest, vRestN; varying mat3 vRV; varying float vIn; flat varying float vSeed;
mat4 boneAt(float i) { int x = int(i + .5) * 3, y = int(aRow + .5); vec4 a = texelFetch(tBones, ivec2(x, y), 0), b = texelFetch(tBones, ivec2(x + 1, y), 0), c = texelFetch(tBones, ivec2(x + 2, y), 0); return mat4(a.x, b.x, c.x, 0., a.y, b.y, c.y, 0., a.z, b.z, c.z, 0., a.w, b.w, c.w, 1.); }`;
const SKIN_M = `mat4 mB = boneAt(bIdx.x) * bWgt.x + boneAt(bIdx.y) * bWgt.y + boneAt(bIdx.z) * bWgt.z + boneAt(bIdx.w) * bWgt.w;`;
const WOOL = /* glsl */`varying vec3 vRest, vRestN; varying mat3 vRV; uniform float uWool, uCurl, uTall; uniform sampler2D tCurl, tHair; uniform vec2 uLie;
// a short coat: single hairs lying back along the body, down the legs, and from the poll to the muzzle on neck and head
vec4 strands(vec3 p, float k, float off) { vec3 w = pow(abs(normalize(vRestN)), vec3(5.)); w /= w.x + w.y + w.z; float leg = smoothstep(uLie.x + .05, uLie.x - .07, vRest.y), hd = smoothstep(uLie.y - .06, uLie.y + .10, vRest.z) * (1. - leg), bd = 1. - leg - hd; const float D = .7071; p *= k; p += off;
  vec3 a = texture2D(tHair, p.zy).rgb, b = texture2D(tHair, p.yz).rgb, c = texture2D(tHair, vec2(p.z - p.y, p.z + p.y) * D).rgb, t = texture2D(tHair, p.zx + .37).rgb, f = texture2D(tHair, p.yx + .71).rgb; a.gb -= .5; b.gb -= .5; c.gb -= .5; t.gb -= .5; f.gb -= .5;
  return vec4(w.x * (bd * vec3(0., a.b, a.g) + leg * vec3(0., b.g, b.b) + hd * vec3(0., (c.b - c.g) * D, (c.b + c.g) * D)) + w.y * vec3(t.b, 0., t.g) + w.z * vec3(f.b, f.g, 0.), w.x * (bd * a.r + leg * b.r + hd * c.r) + w.y * t.r + w.z * f.r); }
vec4 coat(vec3 p) { if (uCurl > 8.) return strands(p, 5., 0.); vec3 w = pow(abs(normalize(vRestN)), vec3(5.)); w /= w.x + w.y + w.z; vec3 k = uCurl * mix(vec3(1., .42, .16), vec3(1.), step(.5, uWool)), a = texture2D(tCurl, p.zy * k.zy).rgb, b = texture2D(tCurl, p.xz * k.xz + .37).rgb, c = texture2D(tCurl, p.xy * k.xy + .71).rgb; a.gb -= .5; b.gb -= .5; c.gb -= .5; return vec4(w.x * vec3(0., a.b, a.g) + w.y * vec3(b.g, 0., b.b) + w.z * vec3(c.g, c.b, 0.), dot(w, vec3(a.r, b.r, c.r))); }
`;
const WEAVE = /* glsl */`
// woven wool for saddle cloths and bags: bands round the body, dyed with madder, indigo and weld, with rows of diamonds
vec3 weave(vec3 p) { float s = atan(abs(p.x) + .02, p.y - 1.05) * .42, z = p.z, b = s / .034, i = floor(b), f = fract(b), k = mod(i, 8.), fz = abs(fract(z / .068) - .5) * 2., fy = abs(f - .5) * 2.; vec3 red = vec3(.155, .026, .016), blue = vec3(.016, .024, .048), pale = vec3(.33, .25, .15), gold = vec3(.24, .115, .025), nut = vec3(.05, .03, .02);
 vec3 c = k < 1. ? red : k < 2. ? mix(nut, pale, step(.35, fy)) : k < 3. ? mix(blue, mix(gold, red, step(.32, fz + fy * .6)), step(fz + fy, .95)) : k < 4. ? pale : k < 5. ? red : k < 6. ? mix(red, gold, step(abs(fz - f), .28)) : k < 7. ? nut : mix(blue, pale, step(fz + fy, .8)); return c; }
`;
const CLOTH = -3, THIN = -2, CURLS = { value: null as THREE.Texture | null }, HAIR = { value: null as THREE.Texture | null }; let curlsP: Promise<THREE.Texture> | null = null;
/** The drawn locks of fleece every woolly thing shares. */
export const curls = (base: string) => curlsP ??= new THREE.TextureLoader().loadAsync(`${base}curls.webp`).then(t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return CURLS.value = t; });
/** The short hair of ox, donkey and goat. */
export const hairs = (base: string) => new THREE.TextureLoader().loadAsync(`${base}hair.webp`).then(t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; HAIR.value = t; });
function patch(m: THREE.Material, tex: { value: THREE.Texture }, wool: number, curl: number, depth = false, fleece = 0, tall = 1, lie = new THREE.Vector2()) {
  m.onBeforeCompile = s => {
    s.uniforms.tBones = tex; s.uniforms.uWool = { value: wool }; s.uniforms.uCurl = { value: curl }; s.uniforms.tCurl = CURLS; s.uniforms.tHair = HAIR; s.uniforms.uLie = { value: lie }; s.uniforms.uTall = { value: tall };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + SKIN).replace('#include <begin_vertex>', `#include <begin_vertex>\n vRest = position; ${depth ? SKIN_M : ''} transformed = (mB * vec4(transformed, 1.)).xyz; ${depth ? '' : 'if (vIn > .5) vIn = 1. + max(0., transformed.y) * length(instanceMatrix[1].xyz);'}`);
    if (depth) return;
    s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n ${SKIN_M} vIn = step(.15, fract(aRow)); vSeed = floor(aRow + .5); vRestN = normal; vRV = normalMatrix * mat3(instanceMatrix) * mat3(mB); objectNormal = normalize(mat3(mB) * objectNormal);\n #ifdef USE_TANGENT\n objectTangent = mat3(mB) * objectTangent;\n #endif`);
    if (fleece) {                                                          // fleece: thin layers standing off the skin, each keeping only the curls that reach that high
      s.uniforms.uDeep = { value: fleece }; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n attribute float aLay; uniform float uDeep; varying float vLay;').replace('vRest = position;', 'vRest = position; vLay = aLay; transformed += (normalize(normal) * aLay - vec3(0., aLay * aLay * .3, 0.)) * uDeep * color.a;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n varying float vLay;').replace('#include <color_fragment>', '#include <color_fragment>\n FLEECE_');
    }
    // under a roof there is no blue sky: the coat takes the room's own light instead, the glow that lamp-lit walls and straw give back, and no lamp from the floor above
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n varying float vIn; flat varying float vSeed;')
      .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('getPointLightInfo( pointLight, geometryPosition, directLight );', `getPointLightInfo( pointLight, geometryPosition, directLight );
        if (vIn > .5) { vec3 q = pointLight.position + vViewPosition; float up = dot(q, viewMatrix[1].xyz), d2 = dot(q, q); if (up + vIn - 1. > 2.1) directLight.color = vec3(0.); else { directLight.color *= 1.35 * d2 / (d2 + .9); roomGlow += pointLight.color * 1.5 / (d2 + 5.) * (.45 + .55 * dot(geometryNormal, normalize(q))) * step(sqrt(d2), pointLight.distance); } }`).replace('IncidentLight directLight;', 'IncidentLight directLight; vec3 roomGlow = vec3(0.);'))
      .replace('#include <lights_fragment_end>', `if (vIn > .5) { irradiance = irradiance * .08 + roomGlow * vec3(1.2, 1.02, .8) * ROOM;
        #if defined(USE_ENVMAP) && defined(STANDARD)
        iblIrradiance *= .08; radiance = radiance * .08 + roomGlow * .1;
        #endif
        }\n#include <lights_fragment_end>`.replace('ROOM', '1.1'));
    if (wool > 0) s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + WOOL + WEAVE)
      .replace('#include <color_fragment>', `#include <color_fragment>\n vec4 wv = coat(vRest); float wk = uCurl > 8. ? 0. : uWool * mix(.3, 1., vColor.a) * mix(1.7, 1., step(.5, uWool)); FURCUT diffuseColor.rgb *= mix(1., .52 + .85 * wv.w, wk); 
      { // the road and the fold leave their mark: dust along the back and flanks, mud up the legs, more on some than on others
        float h = vRest.y / uTall, r1 = fract(vSeed * .618 + .21), r2 = fract(vSeed * .377 + .53); vec2 o = vec2(r1, r2) * 7.; float n1 = texture2D(tCurl, vRest.zy * .83 + o).r, n2 = texture2D(tCurl, vRest.xz * 1.9 + o.yx).r, n3 = texture2D(tCurl, vRest.zy * 3.1 - o).r, n = n1 * .45 + n2 * .25 + n3 * .3;
        float dust = smoothstep(.50, .74, n) * (.12 + .3 * r1), mud = smoothstep(.5 + .2 * r2, .1, h + (n - .5) * .7) * (.3 + .6 * r2), lum = dot(diffuseColor.rgb, vec3(.3, .55, .15)); float skin = step(.05, vColor.a);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.27, .19, .105) * (.35 + lum * 1.7), dust * skin * (uCurl > 8. ? smoothstep(.03, .09, lum) * .7 : 1.)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.115, .080, .050), mud * mix(.35, 1., skin) * step(.03, lum)); }
      if (uCurl > 8.) { float hk = smoothstep(.02, .05, vColor.a);
#ifdef FLEECE
        diffuseColor.rgb *= .45 + 1.1 * wv.w; wk = .8;
#else
        vec4 h2 = strands(vRest, 2.3, .43); diffuseColor.rgb *= mix(1., (.50 + 1.0 * wv.w) * (.84 + .32 * h2.w), hk); wv.xyz = wv.xyz + h2.xyz * .45; wk = 1.05 * hk;
#endif
      } else if (uWool < .5) { vec4 h2 = coat(vRest * vec3(2.9, 2.6, 2.2) + .4), h3 = coat(vRest * vec3(.55, .8, .7) + 2.); float hk = smoothstep(.02, .2, vColor.a); diffuseColor.rgb *= mix(1., (.50 + .95 * h2.w) * (.78 + .42 * h3.w), .85 * hk); wv.xyz += h2.xyz * 1.1 * hk; }
      float woven = step(.004, vColor.a) * step(vColor.a, .018) * step(vColor.g * 2.6, vColor.r); if (woven > .5 && uCurl > 11.5) { vec4 th = texture2D(tCurl, vRest.zy * vec2(3., 9.)).gbar; th.w = texture2D(tCurl, vRest.zy * vec2(9., 5.)).r; float w1 = sin(vRest.z * 1100.) * sin((vRest.y + vRest.x) * 1100.); diffuseColor.rgb = weave(vRest + (th.w - .5) * .006) * (.62 + .7 * th.w) * (1. + .16 * w1); wk = 0.; } float wet = step(max(vColor.r, vColor.g), .012) * step(vColor.a, .02);`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n roughnessFactor = uCurl > 8. ? .82 - .16 * wv.w : roughnessFactor; if (wet > .5) roughnessFactor = .3;`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n if (wet < .5) normal = normalize(normal - vRV * wv.xyz * wk * mix(1., 1.6, step(.5, uWool)));`)
      .replace('#include <aomap_fragment>', `#include <aomap_fragment>\n if (uCurl > 8.) { float dry = wet > .5 ? .14 : .26; reflectedLight.directSpecular *= dry; reflectedLight.indirectSpecular *= dry; }         // dry hair scatters light, it does not shine
`)
      .replace('#include <opaque_fragment>', `{ float rim = pow(1. - clamp(dot(normal, normalize(vViewPosition)), 0., 1.), 2.5); outgoingLight += (reflectedLight.indirectDiffuse + reflectedLight.directDiffuse * .6) * rim * .7 * uWool; float lu = dot(outgoingLight, vec3(.3, .55, .15)); outgoingLight = mix(outgoingLight, lu * normalize(diffuseColor.rgb + .02) * 1.75, .4 * uWool); if (wet > .5) { float sx = normal.x < 0. ? -1. : 1.; outgoingLight += smoothstep(.975, .99, dot(normal, normalize(vec3(sx * .5, .5, .68)))) * (.03 + 7. * reflectedLight.indirectDiffuse); } }\n#include <opaque_fragment>`);
    if (wool === -1) s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n varying vec3 vRest, vRestN; varying mat3 vRV; uniform float uCurl; uniform sampler2D tCurl;')      // a light fleece for slow machines: the drawn curls as shade and relief, no layers
      .replace('#include <color_fragment>', `#include <color_fragment>\n vec3 fl_w = abs(normalize(vRestN)); fl_w *= fl_w * fl_w; fl_w /= fl_w.x + fl_w.y + fl_w.z; vec3 fl_a = texture2D(tCurl, vRest.zy * uCurl).rgb, fl_b = texture2D(tCurl, vRest.xz * uCurl + .37).rgb, fl_c = texture2D(tCurl, vRest.xy * uCurl + .71).rgb; float fl_k = smoothstep(.1, .6, vColor.a), fl_h = dot(fl_w, vec3(fl_a.r, fl_b.r, fl_c.r)); diffuseColor.rgb *= mix(1., .40 + 1.05 * fl_h, fl_k);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n normal = normalize(normal - vRV * (fl_w.x * vec3(0., fl_a.b - .5, fl_a.g - .5) + fl_w.y * vec3(fl_b.g - .5, 0., fl_b.b - .5) + fl_w.z * vec3(fl_c.g - .5, fl_c.b - .5, 0.)) * fl_k * 1.5);`);
    if (wool === CLOTH) s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n varying vec3 vRest, vRestN; varying mat3 vRV; uniform sampler2D tCurl;')      // a hand-woven blanket of undyed wool: natural stripes across it, a thread of madder, and the weave itself close by. vColor: r shade, g how far from the spine, b fringe
      .replace('#include <color_fragment>', `vec2 cl_p = vec2(vRest.z, vColor.g * .47); vec3 cl_f = texture2D(tCurl, cl_p * 5.).rgb, cl_g = texture2D(tCurl, cl_p * vec2(2., 23.)).rgb; float cl_z = abs(vRest.z + .055 + (cl_f.r - .5) * .003), cl_u = fract(cl_z / .098) * .098, cl_e = .0012;
        #define BAND(a, b) (smoothstep(a - cl_e, a + cl_e, cl_u) - smoothstep(b - cl_e, b + cl_e, cl_u))
        vec3 cl_c = mix(vec3(.315, .250, .168), vec3(.092, .056, .036), BAND(.030, .052) + BAND(.058, .0615) + BAND(.0205, .024)); cl_c = mix(cl_c, vec3(.15, .038, .024), BAND(.0395, .0425)); cl_c = mix(cl_c, vec3(.33, .255, .165), vColor.b * .8);
        float cl_n = 1. - smoothstep(.5, 2.2, length(fwidth(cl_p)) * 1400.), cl_w = sin(cl_p.x * 1500.) * .5 + sin(cl_p.y * 1100. + step(0., sin(cl_p.x * 750.)) * 3.14) * .5; cl_n *= 1. - vColor.b;
        diffuseColor.rgb = cl_c * vColor.r * (.72 + .30 * cl_f.r + .26 * cl_g.r) * (1. + .30 * cl_w * cl_n);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n normal = normalize(normal - vRV * vec3(0., (cl_f.b - .5) * .5 + (cl_g.b - .5) * .5, (cl_f.g - .5) * .5) * (1. - vColor.b));`);
    if (wool === THIN) s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n varying vec3 vRest, vRestN; varying mat3 vRV; uniform float uCurl; uniform sampler2D tHair; uniform vec2 uLie;' + WEAVE)      // short hair for slow machines: one drawing of it, laid along the body, down the legs and over the back
      .replace('#include <color_fragment>', `#include <color_fragment>\n vec3 th_w = abs(normalize(vRestN)); th_w *= th_w * th_w; th_w /= th_w.x + th_w.y + th_w.z; float th_l = max(smoothstep(uLie.x + .05, uLie.x - .07, vRest.y), uCurl > 11.5 ? smoothstep(uLie.y + .15, uLie.y + .4, vRest.z) : 0.); vec3 th_a = texture2D(tHair, vRest.zy * 4.).rgb, th_b = mix(texture2D(tHair, vRest.yz * 4.).rgb, texture2D(tHair, vRest.yx * 4. + .71).rgb, th_w.z / (th_w.x + th_w.z + .001)), th_c = texture2D(tHair, vRest.zx * 4. + .37).rgb; vec3 th_k = vec3(th_w.x * (1. - th_l), th_w.x * th_l + th_w.z, th_w.y); float th_h = smoothstep(.02, .05, vColor.a);
        diffuseColor.rgb *= mix(1., .52 + .96 * dot(th_k, vec3(th_a.r, th_b.r, th_c.r)), th_h); if (uCurl > 11.5 && vColor.a > .004 && vColor.a < .018 && vColor.r > vColor.g * 2.6) { diffuseColor.rgb = weave(vRest + (th_b.r - .5) * .004) * (.7 + .5 * th_a.r); }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n normal = normalize(normal - vRV * (th_k.x * vec3(0., th_a.b - .5, th_a.g - .5) + th_k.y * vec3((th_b.b - .5) * th_w.z, th_b.g - .5, (th_b.b - .5) * th_w.x) + th_k.z * vec3(th_c.b - .5, 0., th_c.g - .5)) * th_h * .9);`);
    s.fragmentShader = s.fragmentShader.replace('FURCUT', fleece ? 'float cut = smoothstep(vLay * .93 - .03, vLay * .93 + .10, wv.w); if (cut < .08 || vColor.a < .02) discard;' : '');
    if (fleece) s.fragmentShader = s.fragmentShader.replace('FLEECE_', '').replace('#include <common>', '#define FLEECE\n#include <common>').replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n diffuseColor.a = cut; diffuseColor.rgb *= mix(1., .55 + .62 * vLay, min(1., vColor.a * 1.6));`);
  };
  m.customProgramCacheKey = () => `beast14${depth ? 'd' : ''}${fleece ? 'f' : ''}${wool > 0 ? 'w' : wool === CLOTH ? 'c' : wool === THIN ? 't' : wool < 0 ? 'l' : ''}`;
}
export interface Shape { rest: THREE.Vector3[]; tips: Record<string, THREE.Vector3>; belly: number; geos: THREE.BufferGeometry[] }
/** Reads the files that tools/world/things/pack.mjs has squeezed. */
export const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const MAX = 64, LAYERS = 12; export const LAYS = [9, 6, 4, 3, 2];
export class Herd {
  group = new THREE.Group(); shape!: Shape; tex: THREE.DataTexture; data = new Float32Array(NB * 3 * 4 * MAX); meshes: THREE.InstancedMesh[] = []; private rows: THREE.InstancedBufferAttribute[] = []; private fur: THREE.InstancedMesh | null = null; private furRow!: THREE.InstancedBufferAttribute; private furLay!: THREE.InstancedBufferAttribute; private furN = 0; private n = [0, 0, 0]; private shade: THREE.InstancedMesh | null = null; private shadeRow!: THREE.InstancedBufferAttribute; private shadeN = 0; private rug: THREE.InstancedMesh | null = null; private rugRow!: THREE.InstancedBufferAttribute; private rugN = 0;
  constructor(public kind: string) { this.tex = new THREE.DataTexture(this.data, NB * 3, MAX, THREE.RGBAFormat, THREE.FloatType); this.tex.needsUpdate = true; }
  async load(url: string, wool: number, curl: number, shadows: boolean, fleece = 0) {
    const g = await loader.loadAsync(url); g.scene.updateMatrixWorld(true); const sk: THREE.SkinnedMesh[] = []; g.scene.traverse(o => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) sk.push(o as THREE.SkinnedMesh); }); sk.sort((a, b) => a.name.localeCompare(b.name)); const cloth = sk.findIndex(s => s.name.endsWith('_cloth')), rug = cloth < 0 ? null : sk.splice(cloth, 1)[0];
    const by = new Map<string, THREE.Vector3>(); for (const b of sk[0].skeleton.bones) by.set(b.name, b.getWorldPosition(new THREE.Vector3())); const rest = BONES.map(b => by.get(b)!), geos: THREE.BufferGeometry[] = [];
    const lie = new THREE.Vector2(rest[BONES.indexOf('f2L')].y, rest[3].z), uni = { value: this.tex as THREE.Texture }; let belly = 1e9; sk[0].geometry.computeBoundingBox(); const tall = sk[0].geometry.boundingBox!.max.y;
    for (const s of sk) {
      const G = s.geometry.clone(), cc = G.attributes.color; if (cc && cc.itemSize === 3) { const q = new Float32Array(cc.count * 4).fill(1); for (let i = 0; i < cc.count; i++) q.set([cc.getX(i), cc.getY(i), cc.getZ(i)], i * 4); G.setAttribute('color', new THREE.BufferAttribute(q, 4)); } const map = s.skeleton.bones.map(b => BONES.indexOf(b.name as never)), ix = G.attributes.skinIndex, wt = G.attributes.skinWeight, a = new Uint8Array(ix.count * 4), w = new Float32Array(ix.count * 4);
      for (let i = 0; i < ix.count; i++) { let sum = 0; for (let k = 0; k < 4; k++) { a[i * 4 + k] = Math.max(0, map[ix.getComponent(i, k)]); sum += w[i * 4 + k] = wt.getComponent(i, k); } for (let k = 0; k < 4; k++) w[i * 4 + k] /= sum || 1; if (!geos.length && a[i * 4] === 0 && w[i * 4] > .5) belly = Math.min(belly, G.attributes.position.getY(i)); }
      G.deleteAttribute('skinIndex'); G.deleteAttribute('skinWeight'); G.setAttribute('bIdx', new THREE.BufferAttribute(a, 4)); G.setAttribute('bWgt', new THREE.BufferAttribute(w, 4)); const row = new THREE.InstancedBufferAttribute(new Float32Array(MAX), 1); row.setUsage(THREE.DynamicDrawUsage); G.setAttribute('aRow', row); geos.push(G); this.rows.push(row);
      const m = (s.material as THREE.MeshStandardMaterial).clone(); m.metalness = 0; m.side = THREE.FrontSide; m.transparent = false; m.depthWrite = true; patch(m, uni, wool, curl, false, 0, tall, lie); if (m.map) m.map.anisotropy = 4;
      const I = new THREE.InstancedMesh(G, m, MAX); I.instanceMatrix.setUsage(THREE.DynamicDrawUsage); I.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 3).fill(1), 3); I.frustumCulled = false; I.count = 0; I.receiveShadow = shadows;
      this.meshes.push(I); this.group.add(I);
    }
    if (shadows) {                                                         // every shadow is thrown by the farthest, lightest body, drawn a little inwards; only the lamps ever see it
      const G = geos[geos.length - 1].clone(), row = this.shadeRow = new THREE.InstancedBufferAttribute(new Float32Array(MAX), 1); row.setUsage(THREE.DynamicDrawUsage); G.setAttribute('aRow', row); const P = G.attributes.position.clone(), N = G.attributes.normal, h = .010 * tall; for (let i = 0; i < P.count; i++) P.setXYZ(i, P.getX(i) - N.getX(i) * h, P.getY(i) - N.getY(i) * h, P.getZ(i) - N.getZ(i) * h); G.setAttribute('position', P);
      const I = this.shade = new THREE.InstancedMesh(G, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }), MAX), d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), e = new THREE.MeshDistanceMaterial(); patch(d, uni, 0, 1, true); patch(e, uni, 0, 1, true); I.customDepthMaterial = d; I.customDistanceMaterial = e; I.instanceMatrix.setUsage(THREE.DynamicDrawUsage); I.frustumCulled = false; I.castShadow = true; I.count = 0; I.raycast = () => { }; I.onBeforeShadow = () => { I.count = this.shadeN; }; I.onAfterShadow = () => { I.count = 0; }; this.group.add(I);
    }
    if (rug) {                                                             // the saddle blanket, moved by the same bones, drawn only for those who wear one
      const G = rug.geometry.clone(), ix = G.attributes.skinIndex, a = new Uint8Array(ix.count * 4), map = rug.skeleton.bones.map(b => BONES.indexOf(b.name as never)); for (let i = 0; i < a.length; i++) a[i] = Math.max(0, map[ix.getComponent(i >> 2, i & 3)]); G.setAttribute('bIdx', new THREE.BufferAttribute(a, 4)); G.setAttribute('bWgt', G.attributes.skinWeight); G.deleteAttribute('skinIndex'); G.deleteAttribute('skinWeight'); this.rugRow = new THREE.InstancedBufferAttribute(new Float32Array(8), 1); this.rugRow.setUsage(THREE.DynamicDrawUsage); G.setAttribute('aRow', this.rugRow);
      const m = (rug.material as THREE.MeshStandardMaterial).clone(); m.metalness = 0; m.roughness = .95; m.side = THREE.DoubleSide; m.transparent = false; m.depthWrite = true; patch(m, uni, CLOTH, curl, false, 0, tall, lie); const I = this.rug = new THREE.InstancedMesh(G, m, 8); I.instanceMatrix.setUsage(THREE.DynamicDrawUsage); I.frustumCulled = false; I.count = 0; I.visible = false; I.receiveShadow = shadows; this.group.add(I);
    }
    if (fleece && geos[1]) {
      const G = geos[1].clone(), cap = LAYERS * (wool >= 1 ? 14 : 6), lay = this.furLay = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1); lay.setUsage(THREE.DynamicDrawUsage); this.furRow = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1); this.furRow.setUsage(THREE.DynamicDrawUsage); G.setAttribute('aRow', this.furRow); G.setAttribute('aLay', lay);
      const m = (sk[1].material as THREE.MeshStandardMaterial).clone(); m.metalness = 0; m.side = THREE.FrontSide; m.transparent = m.depthWrite = true; patch(m, uni, wool, curl, false, fleece, tall, lie); const F = this.fur = new THREE.InstancedMesh(G, m, cap); F.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3).fill(1), 3); F.frustumCulled = false; F.count = 0; F.receiveShadow = shadows; this.group.add(F);
    }
    const tip = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), P = geos[0].attributes.position, box = new THREE.Box3().setFromBufferAttribute(P as THREE.BufferAttribute); let nose = rest[5].clone(); const B = geos[0].attributes.bIdx;
    for (let i = 0; i < P.count; i++) if (B.getX(i) === 5 && P.getZ(i) > nose.z) nose.set(0, P.getY(i), P.getZ(i)); this.shape = { rest, tips: { nose, top: tip(0, box.max.y, 0), tail: tip(0, 0, box.min.z) }, belly, geos }; return this;
  }
  begin() { this.n = [0, 0, 0]; this.furN = this.shadeN = this.rugN = 0; }
  /** One more shadow on the ground; for the ones near enough to show it. */
  cast(row: number, m: THREE.Matrix4) { if (!this.shade || this.shadeN >= MAX) return; this.shade.setMatrixAt(this.shadeN, m); this.shadeRow.setX(this.shadeN++, row); }
  /** The blanket on its back. */
  drape(row: number, m: THREE.Matrix4, roof = false) { if (!this.rug || this.rugN >= 8) return; this.rug.setMatrixAt(this.rugN, m); this.rugRow.setX(this.rugN++, row + (roof ? .3 : 0)); }
  /** The near ones get real depth to their wool, in fewer layers a step further off (step 0 to 4). */
  fluff(row: number, m: THREE.Matrix4, tint: THREE.Color, roof = false, step = 0) { const F = this.fur, L = LAYS[step]; if (!F || this.furN + L > F.instanceMatrix.count) return; for (let i = 0; i < L; i++) { this.furLay.setX(this.furN, (i + 1) / L); F.setMatrixAt(this.furN, m); F.setColorAt(this.furN, tint); this.furRow.setX(this.furN++, row + (roof ? .3 : 0)); } }
  put(row: number, lod: number, m: THREE.Matrix4, tint: THREE.Color, roof = false) { const L = Math.min(lod, this.meshes.length - 1), i = this.n[L]++, I = this.meshes[L]; I.setMatrixAt(i, m); I.setColorAt(i, tint); this.rows[L].setX(i, row + (roof ? .3 : 0)); }
  end() { if (this.rug) { this.rug.count = this.rugN; this.rug.visible = this.rugN > 0; if (this.rugN) this.rug.instanceMatrix.needsUpdate = this.rugRow.needsUpdate = true; } if (this.shade) { this.shade.visible = this.shadeN > 0; if (this.shadeN) this.shade.instanceMatrix.needsUpdate = this.shadeRow.needsUpdate = true; } this.meshes.forEach((I, k) => { I.count = this.n[k]; I.visible = I.count > 0; if (I.count) { I.instanceMatrix.needsUpdate = true; I.instanceColor!.needsUpdate = true; this.rows[k].needsUpdate = true; } }); this.tex.needsUpdate = true; const F = this.fur; if (F) { F.count = this.furN; F.visible = F.count > 0; if (F.count) { F.instanceMatrix.needsUpdate = true; F.instanceColor!.needsUpdate = true; this.furRow.needsUpdate = this.furLay.needsUpdate = true; } } }
}
