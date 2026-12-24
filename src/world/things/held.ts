import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

// The lamb you carry (tools/world/things/held.py). It is seen from half a metre, so it has a body of its own: skin, a coat of thin shells that carry drawn locks (curls.webp), wet eyes that blink, and two sleeves that hold it.
// Vertex colour alpha is the length of the fur; uv is how much a point goes with the head, and with the left ear.
const PIVOT = new THREE.Vector3(-.108, .035, 0), EAR = new THREE.Vector3(-.082, .0885, .039), F = new THREE.Vector3(.401, -.361, .842).normalize();
const VERT = /* glsl */`varying vec3 vRest, vRestN; uniform mat3 uHead; uniform vec3 uBr;
vec3 spin(vec3 v, vec3 a, float r) { return mix(a * dot(a, v), v, cos(r)) + cross(a, v) * sin(r); }`;
const BODY = /* glsl */`vRest = position; vRestN = normal; { vec3 pv = vec3(${PIVOT.toArray().join(',')}), pe = vec3(${EAR.toArray().join(',')}), ax = vec3(${F.toArray().join(',')});
#ifdef EYE
 float hw = 1., ew = 0.;
#else
 float hw = uv.x, ew = uv.y; vec3 bq = (position - vec3(.02, 0., -.03)) / vec3(.13, .09, .09); transformed += normal * uBr.x * .0042 * exp(-dot(bq, bq));
#endif
#ifdef SHELL
 float L = color.a; transformed += normalize(normal) * aLay * L * uLen + vec3(0., -.0032, .0012) * aLay * aLay * L; vLay = aLay;
#endif
 transformed = mix(transformed, pe + spin(transformed - pe, ax, uBr.y * ew), step(.001, ew)); transformed = mix(transformed, pv + uHead * (transformed - pv), hw); }`;
const NORM = /* glsl */`
#ifdef EYE
 objectNormal = uHead * objectNormal;
#else
 objectNormal = normalize(mix(objectNormal, uHead * objectNormal, uv.x));
#endif`;
const FRAG = /* glsl */`varying vec3 vRest, vRestN; uniform sampler2D tCurl;
uniform mat3 normalMatrix; vec3 triW() { vec3 w = pow(abs(normalize(vRestN)), vec3(5.)); return w / (w.x + w.y + w.z); }
float hair(vec3 p, float k) { vec3 w = triW(); return texture2D(tCurl, p.zy * k).r * w.x + texture2D(tCurl, p.xz * k + .37).r * w.y + texture2D(tCurl, p.xy * k + .71).r * w.z; }
vec4 curls(vec3 p, float k) { vec3 w = triW(), a = texture2D(tCurl, p.zy * k).rgb, b = texture2D(tCurl, p.xz * k + .37).rgb, c = texture2D(tCurl, p.xy * k + .71).rgb; a.gb -= .5; b.gb -= .5; c.gb -= .5; return vec4(w.x * vec3(0., a.b, a.g) + w.y * vec3(b.g, 0., b.b) + w.z * vec3(c.g, c.b, 0.), dot(w, vec3(a.r, b.r, c.r))); }`;
const RIM = (k: string) => `{ float rim = pow(1. - clamp(dot(normal, normalize(vViewPosition)), 0., 1.), 2.2); outgoingLight += (reflectedLight.indirectDiffuse + reflectedLight.directDiffuse * .7) * rim * ${k}; float lu = dot(outgoingLight, vec3(.3, .55, .15)); outgoingLight = mix(outgoingLight, lu * normalize(diffuseColor.rgb + .02) * 1.75, .5) * (1. + .55 * exp(-lu * 9.)); }\n#include <opaque_fragment>`;   // moonlight would turn cream to blue: half its colour is taken back
export async function loadHeld(base: string, high: boolean) {
  const [g, curl] = await Promise.all([new GLTFLoader().loadAsync(`${base}held.glb`), new THREE.TextureLoader().loadAsync(`${base}curls.webp`)]); curl.wrapS = curl.wrapT = THREE.RepeatWrapping; curl.anisotropy = 4;
  const U = { uHead: { value: new THREE.Matrix3() }, uBr: { value: new THREE.Vector3() }, tCurl: { value: curl }, uLen: { value: .0125 }, uLid: { value: 1 } };
  const geo = (n: string) => (g.scene.getObjectByName(n) as THREE.Mesh).geometry;
  const mat = (name: string, defs: string, frag: (f: string) => string, o: THREE.MeshStandardMaterialParameters = {}) => { const m = new THREE.MeshStandardMaterial({ vertexColors: name !== 'eye', roughness: .92, ...o }); m.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.vertexShader = `${defs}\n` + s.vertexShader.replace('#include <common>', `#include <common>\n${VERT}\n#ifdef EYE\n varying vec2 vE;\n#endif\n#ifdef SHELL\n attribute float aLay; varying float vLay; uniform float uLen;\n#endif`).replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n${NORM}`).replace('#include <begin_vertex>', `#include <begin_vertex>\n${BODY}\n#ifdef EYE\n vE = uv * 2. - 1.;\n#endif`); s.fragmentShader = frag(`${defs}\n` + s.fragmentShader.replace('#include <common>', `#include <common>\n${FRAG}`)); }; m.customProgramCacheKey = () => 'held-' + name; return m; };
  const uvs = '#ifndef USE_UV\n#define USE_UV\n#endif';
  const skin = mat('skin', uvs, f => f.replace('#include <color_fragment>', `float fur = vColor.a; diffuseColor.rgb *= vColor.rgb; float hr = hair(vRest * vec3(1., 1., .5), 21.); diffuseColor.rgb *= mix(.80 + .34 * hr, .42, smoothstep(.2, .7, fur));`).replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n roughnessFactor = mix(.9, .42, smoothstep(.03, .0, fur) * step(vColor.r, .31));`).replace('#include <opaque_fragment>', RIM('.5')));
  const coat = mat('coat', uvs + '\n#define SHELL', f => f.replace('#include <common>', '#include <common>\n varying float vLay;').replace('#include <color_fragment>', `float fur = vColor.a, hr = hair(vRest * vec3(1., 1., .5), 24.); vec4 c = curls(vRest, 5.2); float lk = smoothstep(.16, .5, fur), h = mix(.15 + .85 * hr, c.w + (hr - .5) * .12, lk), cut = smoothstep(vLay * .93 - .03, vLay * .93 + .10, h); if (cut < .06) discard; diffuseColor.a = cut; diffuseColor.rgb *= vColor.rgb * mix(1., (.40 + .72 * vLay) * (.55 + .75 * c.w), lk) * (.86 + .28 * hr);`)
    .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n normal = normalize(normal - normalMatrix * c.xyz * lk * 1.5); normal = normalize(mix(normal, normalize(vViewPosition), .16));`).replace('#include <opaque_fragment>', RIM('.8')), { transparent: true });
  const eye = mat('eye', uvs + '\n#define EYE', f => f.replace('#include <common>', '#include <common>\n varying vec2 vE; uniform float uLid;').replace('#include <color_fragment>', `float rr = length(vE), pup = smoothstep(.34, .24, length(vE * vec2(.55, 1.1))), lid = smoothstep(uLid - .05, uLid + .02, vE.y + vE.x * vE.x * .25); vec3 iris = mix(vec3(.030, .013, .006), vec3(.010, .005, .003), smoothstep(.35, .72, rr)); diffuseColor.rgb = mix(mix(iris, vec3(.002), pup), vec3(.22, .13, .085), lid);`).replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = mix(.07, .8, lid);').replace('#include <opaque_fragment>', `{ float sx = normal.x < 0. ? -1. : 1.; float sky = smoothstep(.982, .992, dot(normal, normalize(vec3(sx * .55, .48, .68)))) + .3 * smoothstep(.86, .97, dot(normal, normalize(vec3(sx * .5, -.35, .75)))) * .25; outgoingLight += (1. - lid) * (sky * (.12 + 2.2 * (reflectedLight.indirectDiffuse.g / max(diffuseColor.g, .003)) * .25) * vec3(1., .96, .9)); }\n#include <opaque_fragment>`), { color: 0xffffff });
  const cloth = mat('cloth', uvs, f => f.replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.rgb; { float hr = hair(vRest, 26.), wv = sin(vRest.x * 2600. + hr * 3.) * sin((vRest.y + vRest.z) * 2600.); diffuseColor.rgb *= .72 + .5 * hr + .10 * wv; }').replace('#include <opaque_fragment>', RIM('.35')));
  const N = high ? 16 : 8, top = new THREE.Box3(new THREE.Vector3(-.17, -.1, -.1), new THREE.Vector3(.17, .035, .1)), still = geo('sleeves'); still.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(still.attributes.position.count * 2), 2));
  const make = () => {
    const o = new THREE.Group(), add = (m: THREE.Mesh) => { m.frustumCulled = false; m.receiveShadow = high; (m as unknown as { boundingBox: THREE.Box3 }).boundingBox = top; o.add(m); return m; };
    const S = add(new THREE.Mesh(geo('skin'), skin)); add(new THREE.Mesh(geo('eye'), eye)); add(new THREE.Mesh(still, cloth));
    const G = geo('coat').clone(); G.setAttribute('aLay', new THREE.InstancedBufferAttribute(Float32Array.from({ length: N }, (_, i) => (i + 1) / N), 1)); const C = new THREE.InstancedMesh(G, coat, N), I = new THREE.Matrix4(); for (let i = 0; i < N; i++) C.setMatrixAt(i, I); add(C);
    let last = performance.now(), t = 0, blink = 2, shut = 0, ear = 0, nextEar = 1.5, look = 1, yaw = 0, pitch = 0, ty = 0, tp = 0; const q = new THREE.Quaternion(), e = new THREE.Euler(), m4 = new THREE.Matrix4(), R = (a: number, b: number) => a + Math.random() * (b - a);
    S.onBeforeRender = () => {                                               // it shakes with cold at first, then warms, breathes slower and lets its head grow heavy
      const now = performance.now(), dt = Math.min(.1, (now - last) / 1000); if (dt < .004) return; last = now; t += dt; const cold = Math.max(0, 1 - t / 16), sh = cold * (Math.sin(t * 1.4) > -.35 ? 1 : .15);
      if ((look -= dt) < 0) { look = R(1.8, 5); ty = R(-.20, .16); tp = R(-.09, .06) + (1 - cold) * .05; } const k = 1 - Math.exp(-dt * 2.6); yaw += (ty - yaw) * k; pitch += (tp - pitch) * k;
      if ((blink -= dt) < 0) { blink = R(1.6, 5) * (.5 + cold * .5); shut = 1; } shut = Math.max(0, shut - dt * 4.5); if ((nextEar -= dt) < 0) { nextEar = R(1.2, 5); ear = 1; } ear *= Math.exp(-dt * 5);
      const rate = 2.6 + cold * 2.4, br = Math.sin(t * rate); U.uBr.value.set(br, Math.sin(ear * 19) * ear * .5 + Math.sin(t * .8) * .04, 0); U.uLid.value = .62 - (1 - cold) * .12 - Math.sin(Math.min(1, shut * 1.4) * Math.PI) * 1.75;
      e.set(pitch + br * .012 + Math.sin(t * 57) * sh * .008, yaw, Math.sin(t * 49) * sh * .008 + yaw * .15); U.uHead.value.setFromMatrix4(m4.makeRotationFromQuaternion(q.setFromEuler(e))); o.rotation.z = Math.sin(t * 61) * sh * .0035; o.position.y = o.userData.y + Math.sin(t * 53) * sh * .0007;
    };
    const G2 = new THREE.Group(); o.userData.y = 0; G2.add(o); G2.name = 'lamb'; return G2;
  };
  return make;
}
