import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

// Every animal of a kind is drawn in at most three calls (one per level of detail). Bones live in a small float texture, a row per animal.
export const BONES = ['body', 'hips', 'chest', 'neck1', 'neck2', 'head', 'jaw', 'earL', 'earR', 'tail1', 'tail2', 'f1L', 'f2L', 'f3L', 'f4L', 'f1R', 'f2R', 'f3R', 'f4R', 'h1L', 'h2L', 'h3L', 'h4L', 'h1R', 'h2R', 'h3R', 'h4R'] as const;
export const NB = BONES.length, PARENT = [-1, 0, 0, 2, 3, 4, 5, 5, 5, 1, 9, 2, 11, 12, 13, 2, 15, 16, 17, 1, 19, 20, 21, 1, 23, 24, 25];
const SKIN = /* glsl */`
attribute vec4 bIdx; attribute vec4 bWgt; attribute float aRow; uniform sampler2D tBones; varying vec3 vRest, vRestN; varying mat3 vRV;
mat4 boneAt(float i) { int x = int(i + .5) * 3, y = int(aRow + .5); vec4 a = texelFetch(tBones, ivec2(x, y), 0), b = texelFetch(tBones, ivec2(x + 1, y), 0), c = texelFetch(tBones, ivec2(x + 2, y), 0); return mat4(a.x, b.x, c.x, 0., a.y, b.y, c.y, 0., a.z, b.z, c.z, 0., a.w, b.w, c.w, 1.); }`;
const SKIN_M = `mat4 mB = boneAt(bIdx.x) * bWgt.x + boneAt(bIdx.y) * bWgt.y + boneAt(bIdx.z) * bWgt.z + boneAt(bIdx.w) * bWgt.w;`;
const WOOL = /* glsl */`varying vec3 vRest, vRestN; varying mat3 vRV; uniform float uWool, uCurl; uniform sampler2D tCurl;
vec4 coat(vec3 p) { vec3 w = pow(abs(normalize(vRestN)), vec3(5.)); w /= w.x + w.y + w.z; vec3 k = uCurl * mix(vec3(1., .42, .16), vec3(1.), step(.5, uWool)), a = texture2D(tCurl, p.zy * k.zy).rgb, b = texture2D(tCurl, p.xz * k.xz + .37).rgb, c = texture2D(tCurl, p.xy * k.xy + .71).rgb; a.gb -= .5; b.gb -= .5; c.gb -= .5; return vec4(w.x * vec3(0., a.b, a.g) + w.y * vec3(b.g, 0., b.b) + w.z * vec3(c.g, c.b, 0.), dot(w, vec3(a.r, b.r, c.r))); }
// woven wool for saddle cloths and bags: bands round the body, dyed with madder, indigo and weld, with rows of diamonds
vec3 weave(vec3 p) { float s = atan(abs(p.x) + .02, p.y - 1.05) * .42, z = p.z, b = s / .034, i = floor(b), f = fract(b), k = mod(i, 8.), fz = abs(fract(z / .068) - .5) * 2., fy = abs(f - .5) * 2.; vec3 red = vec3(.155, .026, .016), blue = vec3(.016, .024, .048), pale = vec3(.33, .25, .15), gold = vec3(.24, .115, .025), nut = vec3(.05, .03, .02);
 vec3 c = k < 1. ? red : k < 2. ? mix(nut, pale, step(.35, fy)) : k < 3. ? mix(blue, mix(gold, red, step(.32, fz + fy * .6)), step(fz + fy, .95)) : k < 4. ? pale : k < 5. ? red : k < 6. ? mix(red, gold, step(abs(fz - f), .28)) : k < 7. ? nut : mix(blue, pale, step(fz + fy, .8)); return c; }`;
const CURLS = { value: null as THREE.Texture | null }; let curlsP: Promise<THREE.Texture> | null = null;
/** The drawn locks of fleece every woolly thing shares. */
export const curls = (base: string) => curlsP ??= new THREE.TextureLoader().loadAsync(`${base}curls.webp`).then(t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return CURLS.value = t; });
function patch(m: THREE.Material, tex: { value: THREE.Texture }, wool: number, curl: number, depth = false, fleece = 0) {
  m.onBeforeCompile = s => {
    s.uniforms.tBones = tex; s.uniforms.uWool = { value: wool }; s.uniforms.uCurl = { value: curl }; s.uniforms.tCurl = CURLS;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + SKIN).replace('#include <begin_vertex>', `#include <begin_vertex>\n vRest = position; ${depth ? SKIN_M : ''} transformed = (mB * vec4(transformed, 1.)).xyz;`);
    if (depth) return;
    s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n ${SKIN_M} vRestN = normal; vRV = normalMatrix * mat3(instanceMatrix) * mat3(mB); objectNormal = normalize(mat3(mB) * objectNormal);\n #ifdef USE_TANGENT\n objectTangent = mat3(mB) * objectTangent;\n #endif`);
    if (fleece) {                                                          // fleece: thin layers standing off the skin, each keeping only the curls that reach that high
      s.uniforms.uDeep = { value: fleece }; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n attribute float aLay; uniform float uDeep; varying float vLay;').replace('vRest = position;', 'vRest = position; vLay = aLay; transformed += (normalize(normal) * aLay - vec3(0., aLay * aLay * .3, 0.)) * uDeep * color.a;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n varying float vLay;').replace('#include <color_fragment>', '#include <color_fragment>\n FLEECE');
    }
    if (wool > 0) s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + WOOL)
      .replace('#include <color_fragment>', `#include <color_fragment>\n vec4 wv = coat(vRest); float wk = uWool * mix(.3, 1., vColor.a); diffuseColor.rgb *= mix(1., .52 + .85 * wv.w, wk); float woven = step(.004, vColor.a) * step(vColor.a, .018); if (woven > .5 && uCurl < 7. && uWool < .5) { vec4 th = coat(vRest * vec3(3., 6., 9.)); float w1 = sin(vRest.z * 1100.) * sin((vRest.y + vRest.x) * 1100.); diffuseColor.rgb = weave(vRest + (th.w - .5) * .006) * (.62 + .7 * th.w) * (1. + .16 * w1); wk = 0.; } float wet = step(max(diffuseColor.r, diffuseColor.g), .012) * step(diffuseColor.r, vColor.r * 3.);`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n if (wet > .5) roughnessFactor = .12;`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n if (wet < .5) normal = normalize(normal - vRV * wv.xyz * wk * mix(1., 1.6, step(.5, uWool)));`)
      .replace('#include <opaque_fragment>', `{ float rim = pow(1. - clamp(dot(normal, normalize(vViewPosition)), 0., 1.), 2.5); outgoingLight += (reflectedLight.indirectDiffuse + reflectedLight.directDiffuse * .6) * rim * .7 * uWool; float lu = dot(outgoingLight, vec3(.3, .55, .15)); outgoingLight = mix(outgoingLight, lu * normalize(diffuseColor.rgb + .02) * 1.75, .4 * uWool); if (wet > .5) { float sx = normal.x < 0. ? -1. : 1.; outgoingLight += smoothstep(.975, .99, dot(normal, normalize(vec3(sx * .5, .5, .68)))) * (.05 + 14. * reflectedLight.indirectDiffuse); } }\n#include <opaque_fragment>`);
    if (fleece) s.fragmentShader = s.fragmentShader.replace('FLEECE', '').replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n float cut = smoothstep(vLay * .93 - .03, vLay * .93 + .10, wv.w); if (cut < .08 || vColor.a < .02) discard; diffuseColor.a = cut; diffuseColor.rgb *= mix(1., .55 + .62 * vLay, min(1., vColor.a * 1.6));`);
  };
  m.customProgramCacheKey = () => `beast${depth ? 'd' : ''}${fleece ? 'f' : ''}${wool > 0 ? 'w' : ''}`;
}
export interface Shape { rest: THREE.Vector3[]; tips: Record<string, THREE.Vector3>; belly: number; geos: THREE.BufferGeometry[] }
const loader = new GLTFLoader(), MAX = 64, LAYERS = 12;
export class Herd {
  group = new THREE.Group(); shape!: Shape; tex: THREE.DataTexture; data = new Float32Array(NB * 3 * 4 * MAX); meshes: THREE.InstancedMesh[] = []; private rows: THREE.InstancedBufferAttribute[] = []; private fur: THREE.InstancedMesh | null = null; private furRow!: THREE.InstancedBufferAttribute; private furN = 0; private n = [0, 0, 0];
  constructor(public kind: string) { this.tex = new THREE.DataTexture(this.data, NB * 3, MAX, THREE.RGBAFormat, THREE.FloatType); this.tex.needsUpdate = true; }
  async load(url: string, wool: number, curl: number, shadows: boolean, fleece = 0) {
    const g = await loader.loadAsync(url); g.scene.updateMatrixWorld(true); const sk: THREE.SkinnedMesh[] = []; g.scene.traverse(o => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) sk.push(o as THREE.SkinnedMesh); }); sk.sort((a, b) => a.name.localeCompare(b.name));
    const by = new Map<string, THREE.Vector3>(); for (const b of sk[0].skeleton.bones) by.set(b.name, b.getWorldPosition(new THREE.Vector3())); const rest = BONES.map(b => by.get(b)!), geos: THREE.BufferGeometry[] = [];
    const uni = { value: this.tex as THREE.Texture }; let belly = 1e9;
    for (const s of sk) {
      const G = s.geometry.clone(), map = s.skeleton.bones.map(b => BONES.indexOf(b.name as never)), ix = G.attributes.skinIndex, wt = G.attributes.skinWeight, a = new Uint8Array(ix.count * 4), w = new Float32Array(ix.count * 4);
      for (let i = 0; i < ix.count; i++) { let sum = 0; for (let k = 0; k < 4; k++) { a[i * 4 + k] = Math.max(0, map[ix.getComponent(i, k)]); sum += w[i * 4 + k] = wt.getComponent(i, k); } for (let k = 0; k < 4; k++) w[i * 4 + k] /= sum || 1; if (!geos.length && a[i * 4] === 0 && w[i * 4] > .5) belly = Math.min(belly, G.attributes.position.getY(i)); }
      G.deleteAttribute('skinIndex'); G.deleteAttribute('skinWeight'); G.setAttribute('bIdx', new THREE.BufferAttribute(a, 4)); G.setAttribute('bWgt', new THREE.BufferAttribute(w, 4)); const row = new THREE.InstancedBufferAttribute(new Float32Array(MAX), 1); row.setUsage(THREE.DynamicDrawUsage); G.setAttribute('aRow', row); geos.push(G); this.rows.push(row);
      const m = (s.material as THREE.MeshStandardMaterial).clone(); m.metalness = 0; m.side = THREE.FrontSide; m.transparent = false; m.depthWrite = true; patch(m, uni, wool, curl); if (m.map) m.map.anisotropy = 4;
      const I = new THREE.InstancedMesh(G, m, MAX); I.instanceMatrix.setUsage(THREE.DynamicDrawUsage); I.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 3).fill(1), 3); I.frustumCulled = false; I.count = 0; I.castShadow = I.receiveShadow = shadows;
      const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), e = new THREE.MeshDistanceMaterial(); patch(d, uni, 0, 1, true); patch(e, uni, 0, 1, true); I.customDepthMaterial = d; I.customDistanceMaterial = e; this.meshes.push(I); this.group.add(I);
    }
    if (fleece && geos[1]) {
      const G = geos[1].clone(), cap = LAYERS * 6, lay = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1); this.furRow = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1); this.furRow.setUsage(THREE.DynamicDrawUsage); G.setAttribute('aRow', this.furRow); G.setAttribute('aLay', lay); for (let i = 0; i < cap; i++) lay.setX(i, (i % LAYERS + 1) / LAYERS);
      const m = (sk[1].material as THREE.MeshStandardMaterial).clone(); m.metalness = 0; m.side = THREE.FrontSide; m.transparent = m.depthWrite = true; patch(m, uni, wool, curl, false, fleece); const F = this.fur = new THREE.InstancedMesh(G, m, cap); F.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3).fill(1), 3); F.frustumCulled = false; F.count = 0; F.receiveShadow = shadows; this.group.add(F);
    }
    const tip = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z), P = geos[0].attributes.position, box = new THREE.Box3().setFromBufferAttribute(P as THREE.BufferAttribute); let nose = rest[5].clone(); const B = geos[0].attributes.bIdx;
    for (let i = 0; i < P.count; i++) if (B.getX(i) === 5 && P.getZ(i) > nose.z) nose.set(0, P.getY(i), P.getZ(i)); this.shape = { rest, tips: { nose, top: tip(0, box.max.y, 0), tail: tip(0, 0, box.min.z) }, belly, geos }; return this;
  }
  begin() { this.n = [0, 0, 0]; this.furN = 0; }
  /** The near ones get real depth to their wool. */
  fluff(row: number, m: THREE.Matrix4, tint: THREE.Color) { const F = this.fur; if (!F || this.furN + LAYERS > F.instanceMatrix.count) return; for (let i = 0; i < LAYERS; i++) { F.setMatrixAt(this.furN, m); F.setColorAt(this.furN, tint); this.furRow.setX(this.furN++, row); } }
  put(row: number, lod: number, m: THREE.Matrix4, tint: THREE.Color) { const L = Math.min(lod, this.meshes.length - 1), i = this.n[L]++, I = this.meshes[L]; I.setMatrixAt(i, m); I.setColorAt(i, tint); this.rows[L].setX(i, row); }
  end() { this.meshes.forEach((I, k) => { I.count = this.n[k]; I.visible = I.count > 0; if (I.count) { I.instanceMatrix.needsUpdate = true; I.instanceColor!.needsUpdate = true; this.rows[k].needsUpdate = true; } }); this.tex.needsUpdate = true; const F = this.fur; if (F) { F.count = this.furN; F.visible = F.count > 0; if (F.count) { F.instanceMatrix.needsUpdate = true; F.instanceColor!.needsUpdate = true; this.furRow.needsUpdate = true; } } }
}
