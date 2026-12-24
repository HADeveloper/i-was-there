import * as THREE from 'three';
import type { Quality, Time } from '../types';
import { shared } from './ground';

// Fog that thins with height, for every material in the world: scene.fog = FogExp2(colour, density); half as thick every 22 m up.
const C = THREE.ShaderChunk as Record<string, string>;
C.fog_pars_vertex = '#ifdef USE_FOG\n varying float vFogDepth; varying vec3 vFogW;\n#endif';
C.fog_vertex = '#ifdef USE_FOG\n vFogDepth = length(mvPosition.xyz); vFogW = transpose(mat3(viewMatrix)) * mvPosition.xyz;\n#endif';
C.fog_pars_fragment = '#ifdef USE_FOG\n uniform vec3 fogColor; varying float vFogDepth; varying vec3 vFogW;\n #ifdef FOG_EXP2\n uniform float fogDensity;\n #else\n uniform float fogNear; uniform float fogFar;\n #endif\n#endif';
C.fog_fragment = `#ifdef USE_FOG
 #ifdef FOG_EXP2
  float fk = .032, fy = vFogW.y * fk; float fogA = fogDensity * exp(-(cameraPosition.y - 12.) * fk) * vFogDepth * (abs(fy) > .001 ? (1. - exp(-fy)) / fy : 1.) + fogDensity * .16 * vFogDepth; float fogFactor = 1. - exp(-fogA);
 #else
  float fogFactor = smoothstep(fogNear, fogFar, vFogDepth);
 #endif
 gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor, fogFactor);
#endif`;

interface State { zen: number[]; mid: number[]; hor: number[]; glow: number[]; dir: number[]; col: number[]; k: number; stars: number; moon: number; sun: number; cloud: number; lit: number[]; dark: number[]; fog: number[]; dens: number; env: number; glory: number; gnd: number[] }
const MOON = [.77, .60, -.18], S: Record<Time, State> = {
  night: { zen: [.0016, .0042, .015], mid: [.0042, .0105, .030], hor: [.011, .021, .044], glow: [.02, .03, .05], dir: MOON, col: [.46, .68, 1], k: 1.65, stars: 1, moon: 1, sun: 0, cloud: .30, lit: [.075, .095, .14], dark: [.012, .018, .035], fog: [.010, .019, .037], dens: .0011, env: 3.8, glory: 0, gnd: [.040, .054, .078] },
  glory: { zen: [.0012, .0022, .0065], mid: [.0020, .0032, .0085], hor: [.0042, .0048, .0085], glow: [0, 0, 0], dir: MOON, col: [.46, .68, 1], k: .62, stars: .85, moon: 0, sun: 0, cloud: .26, lit: [.020, .017, .014], dark: [.002, .003, .006], fog: [.0040, .0042, .0060], dens: .0010, env: 2.1, glory: 1, gnd: [.034, .026, .017] },
  predawn: { zen: [.010, .022, .062], mid: [.035, .062, .125], hor: [.21, .16, .15], glow: [.55, .22, .10], dir: [.95, .11, .10], col: [.72, .78, 1], k: .5, stars: .45, moon: 0, sun: 0, cloud: .42, lit: [.34, .20, .19], dark: [.035, .045, .085], fog: [.085, .092, .130], dens: .0013, env: 1.2, glory: 0, gnd: [.05, .05, .055] },
  dawn: { zen: [.060, .13, .33], mid: [.16, .21, .36], hor: [.95, .62, .38], glow: [2.2, 1.0, .42], dir: [.955, .165, .12], col: [1, .66, .42], k: 7, stars: 0, moon: 0, sun: 1, cloud: .46, lit: [1.7, .92, .60], dark: [.24, .22, .29], fog: [.42, .34, .31], dens: .0011, env: .85, glory: 0, gnd: [.13, .12, .13] },
  day: { zen: [.040, .135, .42], mid: [.14, .31, .70], hor: [.50, .66, .86], glow: [.9, .8, .6], dir: [-.60, .57, .56], col: [1, .885, .755], k: 10, stars: 0, moon: 0, sun: 1, cloud: .44, lit: [1.5, 1.45, 1.35], dark: [.48, .53, .62], fog: [.44, .56, .74], dens: .0008, env: .74, glory: 0, gnd: [.86, .69, .50] },
  dusk: { zen: [.035, .055, .15], mid: [.12, .13, .22], hor: [.72, .34, .18], glow: [1.6, .55, .2], dir: [-.93, .17, .28], col: [1, .55, .30], k: 4, stars: .22, moon: 0, sun: 1, cloud: .5, lit: [1.2, .50, .30], dark: [.10, .09, .14], fog: [.23, .17, .17], dens: .0011, env: .7, glory: 0, gnd: [.12, .09, .07] },
  dark: { zen: [0, 0, 0], mid: [0, 0, 0], hor: [0, 0, 0], glow: [0, 0, 0], dir: [0, 1, .01], col: [1, 1, 1], k: 0, stars: 0, moon: 0, sun: 0, cloud: 0, lit: [0, 0, 0], dark: [0, 0, 0], fog: [0, 0, 0], dens: .0005, env: 1, glory: 0, gnd: [.004, .004, .005] },
};
const lerp = (a: number, b: number, t: number) => a + (b - a) * t, mixS = (a: State, b: State, t: number) => Object.fromEntries(Object.keys(a).map(k => { const x = a[k as keyof State], y = b[k as keyof State]; return [k, typeof x === 'number' ? lerp(x, y as number, t) : x.map((v, i) => lerp(v, (y as number[])[i], t))]; })) as unknown as State;

const DOME = /* glsl */`
  uniform vec3 uZen, uMid, uHor, uGlow, uDir, uLit, uDark, uFog, uGnd, uAng; uniform float uTime, uMoon, uSun, uCloud, uGlory, uStars, uEnv, uRift; uniform sampler2D uNoise; varying vec3 vD;
  void main() { vec3 d = normalize(vD); float y = d.y, u = max(y, 0.); vec3 c = mix(uHor, uMid, smoothstep(0., .26, u)); c = mix(c, uZen, smoothstep(.12, .95, u));
    float m = max(0., dot(d, uDir)); vec2 hd = normalize(d.xz + 1e-5), hs = normalize(uDir.xz + 1e-5); float az = dot(hd, hs) * .5 + .5; c = mix(c, uHor * .55 + uMid * .45, (1. - az) * exp(-u * 7.) * .7 * (1. - uMoon));
    c += uGlow * (pow(m, 6.) * .22 + pow(m, 40.) * .5 + pow(az, 5.) * exp(-u * 9.) * .35) * (1. - uMoon * .5);
    // the milky way
    if (uStars > .01) { vec3 P = normalize(vec3(.62, .42, -.66)), Q = normalize(cross(P, vec3(0., 1., 0.))), T = cross(P, Q); float b = dot(d, P), a = atan(dot(d, T), dot(d, Q)) / 6.28318; vec4 n = texture2D(uNoise, vec2(a * 4., b * 1.1)), n2 = texture2D(uNoise, vec2(a * 14., b * 3.6 + .4)), n3 = texture2D(uNoise, vec2(a * 37., b * 9.)); float core = .55 + .45 * cos((a - .12) * 6.28318);
      float mw = exp(-pow(b / .20, 2.)) * (.35 + .9 * n.r) * core; float lane = smoothstep(.42, .92, n2.g * .42 + n3.r * .26 + .42 * exp(-pow((b + (n.g - .5) * .20 + (n2.r - .5) * .06) / .05, 2.))); mw *= (1. - lane * .62) * (.72 + .56 * n3.g); c += (vec3(.030, .033, .044) + vec3(.022, .014, .006) * core) * mw * uStars * smoothstep(-.02, .28, u); }
    if (uMoon > .01) { float r = acos(clamp(dot(d, uDir), -1., 1.)); vec3 q = d - uDir * dot(d, uDir); vec4 n = texture2D(uNoise, q.xy * 5.5 + .2 + q.z); float disc = smoothstep(.0205, .0193, r); float sea = smoothstep(.45, .7, n.r); c = mix(c, vec3(5.2, 5.3, 5.2) * mix(1., .5, sea) * (.75 + .25 * sqrt(max(0., 1. - r * r / .00042))), disc * uMoon * (1. - uEnv)); c += vec3(.55, .70, 1.) * uMoon * (.020 * exp(-r * 9.) + .16 * exp(-r * 42.) + .010 * exp(-r * 2.6)); }
    if (uSun > .01) { float r = acos(clamp(dot(d, uDir), -1., 1.)); c += (uGlow + .6) * uSun * (smoothstep(.0125, .0105, r) * 14. * (1. - uEnv) + .5 * exp(-r * 22.)); }
    if (uCloud > .01 && y > .01) { vec2 p = d.xz / (y + .16); vec2 w = vec2(uTime * .0011, uTime * .0004); vec4 a = texture2D(uNoise, p * .085 + w), b = texture2D(uNoise, p * .31 + w * 2.6 + a.gb * .06); float den = a.r * .66 + b.r * .27 + b.b * .10, cov = 1. - uCloud; float k = smoothstep(cov - .06, cov + .20, den) * smoothstep(.01, .16, y);
      vec2 s = normalize(uDir.xz + 1e-4) * .16; float dl = texture2D(uNoise, (p + s) * .085 + w).r * .7 + texture2D(uNoise, (p + s) * .31 + w * 2.6).r * .3; float l = clamp((den - dl) * 2.6 + .55 - (den - cov) * .9, 0., 1.); vec3 cl = mix(uDark, uLit, l * (.35 + .65 * az)); cl += uLit * pow(m, 14.) * 1.3 * (1. - k * .7); c = mix(c, cl, k * .86); }
    if (uGlory > .003) { vec3 g = normalize(uAng), q = normalize(cross(vec3(0., 1., 0.), g)), t = cross(g, q); float f = dot(d, g), x = dot(d, q) / max(f, .05), v = dot(d, t) / max(f, .05); float r = length(vec2(x, v)); float on = step(.05, f);
      c += vec3(1., .72, .42) * uGlory * on * (.10 * exp(-r * 6.) + .55 * exp(-r * 12.)) * smoothstep(.46, .12, r);                                  // air lit round the angel
    }
    c = mix(c, uFog, exp(-u * 26.) * .75); if (y < 0.) c = mix(uFog, uGnd, (1. - smoothstep(-.12, 0., y)) * uEnv); c = mix(c, vec3(dot(c, vec3(.3, .55, .15))) * vec3(.94, 1., 1.10), .42 * uEnv); gl_FragColor = vec4(max(c, 0.), 1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

export class Sky {
  group = new THREE.Group(); sun = new THREE.DirectionalLight(0xffffff, 1); beam = new THREE.SpotLight(new THREE.Color(1, .80, .56), 0, 90, 1.2, .7, 1.35); private motes: THREE.Points; private riftTo = .0; private riftK = 1; aim = new THREE.Vector3(215, 12, 185); fog = new THREE.FogExp2(0, .001); now: State = S.night; time: Time = 'night'; angel = new THREE.Vector3(231, 21, 201); private from = S.night; private to = S.night; private k = 1; private dur = 0; private ramp = 1;
  private u: Record<string, THREE.IUniform>; private dome: THREE.Mesh; private stars: THREE.Points; private bright: THREE.Mesh; private env: THREE.Scene; private envU: Record<string, THREE.IUniform>; private pm: THREE.PMREMGenerator; private rt: THREE.WebGLRenderTarget | null = null; private baked = -1; private half = 40; private sunK = 1; private starAt: THREE.Vector3 | null = null; private starL = { value: 0 }; private sizeU = { value: 1 }; private dir = new THREE.Vector3();
  constructor(private r: THREE.WebGLRenderer, q: Quality) {
    const v = () => ({ value: new THREE.Vector3() }), f = () => ({ value: 0 }); this.u = { uZen: v(), uMid: v(), uHor: v(), uGlow: v(), uDir: v(), uLit: v(), uDark: v(), uFog: v(), uGnd: v(), uAng: v(), uMoon: f(), uSun: f(), uCloud: f(), uGlory: f(), uRift: f(), uStars: f(), uEnv: f(), uTime: shared.uTime, uNoise: shared.uNoise }; this.envU = { ...this.u, uEnv: { value: 1 }, uStars: { value: 0 } };
    const vs = 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; }', mat = (u: typeof this.u, tm: boolean) => new THREE.ShaderMaterial({ uniforms: u, vertexShader: vs, fragmentShader: DOME, side: THREE.BackSide, depthWrite: false, toneMapped: tm }), ball = new THREE.SphereGeometry(1, 24, 16);
    this.dome = new THREE.Mesh(ball, mat(this.u, true)); this.dome.frustumCulled = false; this.dome.renderOrder = 50; this.env = new THREE.Scene(); this.env.add(new THREE.Mesh(ball, mat(this.envU, false))); this.env.children[0].frustumCulled = false; this.pm = new THREE.PMREMGenerator(r);
    this.stars = this.makeStars(q === 'low' ? 3000 : 8500); this.bright = this.makeStar(); this.motes = this.makeMotes(); this.group.add(this.dome, this.stars, this.bright, this.sun, this.sun.target, this.beam, this.beam.target, this.motes); { const b = this.beam.shadow; this.beam.castShadow = true; b.mapSize.setScalar(q === 'high' ? 3072 : q === 'mid' ? 2048 : 1024); b.camera.near = 2.3; b.camera.far = 90; b.bias = -.00008; b.normalBias = .03; b.radius = 2; b.intensity = .8; b.autoUpdate = false; b.needsUpdate = true; }
    const s = this.sun.shadow; this.sun.castShadow = true; this.half = q === 'low' ? 26 : 40; s.mapSize.setScalar(q === 'low' ? 1024 : q === 'mid' ? 2048 : 3072); s.camera.left = s.camera.bottom = -this.half; s.camera.right = s.camera.top = this.half; s.camera.near = 1; s.camera.far = 260; s.bias = -.00005; s.normalBias = .028; s.radius = 2.2; this.apply(S.night, 1);
  }
  private makeStars(n: number) {
    const p = new Float32Array(n * 3), c = new Float32Array(n * 4); let s = 1234567; const R = () => (s = Math.imul(s ^ s >>> 15, 2246822519) + 3266489917 | 0, (s >>> 0) / 4294967296), P = new THREE.Vector3(.62, .42, -.66).normalize(), d = new THREE.Vector3(), col = new THREE.Color();
    for (let i = 0; i < n;) { d.set(R() * 2 - 1, R() * 2 - 1, R() * 2 - 1); const l = d.length(); if (l > 1 || l < .1) continue; d.divideScalar(l); if (d.y < -.05) continue; const mw = Math.exp(-((d.dot(P) / .2) ** 2)); if (i > n * .25 && R() > .28 + .72 * mw) continue;
      const mag = i < 34 ? 1.4 + R() * R() * 2.6 : Math.min(1.6, .05 * Math.pow(1 - R() * .994, -.72)); const k = R(); col.setRGB(...(k < .14 ? [1, .74, .5] : k < .34 ? [1, .92, .78] : k < .72 ? [.95, .97, 1] : [.72, .84, 1]) as [number, number, number]); d.toArray(p, i * 3); c.set([col.r, col.g, col.b, mag], i * 4); i++; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('c', new THREE.BufferAttribute(c, 4));
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: shared.uTime, uStars: this.u.uStars, uDir: this.u.uDir, uMoon: this.u.uMoon, uGlory: this.u.uGlory, uAng: this.u.uAng, uRift: this.u.uRift, uPx: this.sizeU },
      vertexShader: /* glsl */`attribute vec4 c; varying vec3 vC; varying float vS; uniform float uTime, uStars, uPx, uMoon, uGlory, uRift; uniform vec3 uDir, uAng; void main() { vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; float h = position.y, a = c.a; float tw = 1. + (.16 + .5 * exp(-h * 5.)) * sin(uTime * (3. + fract(a * 91.) * 5.) + a * 700.) * sin(uTime * 1.7 + position.x * 90.); float near = uMoon * smoothstep(.80, .985, dot(position, uDir)); float e = a * tw * smoothstep(.0, .22, h) * uStars * (1. - .85 * near) * (1. - uGlory * smoothstep(.45, .97, dot(position, normalize(uAng + vec3(0., .25 * uRift, 0.)))));
        float px = uPx * (1.35 + 2.0 * sqrt(min(a, 2.8))); vS = a; gl_PointSize = px; vC = c.rgb * e * 2.4; }`,
      fragmentShader: /* glsl */`varying vec3 vC; varying float vS; void main() { vec2 q = gl_PointCoord * 2. - 1.; float r = dot(q, q); float a = exp(-r * 5.) * smoothstep(1., .6, r); gl_FragColor = vec4(vC * a, 1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
    const o = new THREE.Points(g, m); o.frustumCulled = false; o.renderOrder = -9; return o;
  }
  private makeStar() {
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uL: this.starL, uTime: shared.uTime }, vertexShader: 'varying vec2 vP; void main() { vP = position.xy * 2.; vec4 v = modelViewMatrix * vec4(0., 0., 0., 1.); float s = -v.z * 1.1; v.xy += position.xy * s; gl_Position = projectionMatrix * v; }',
      fragmentShader: /* glsl */`varying vec2 vP; uniform float uL, uTime; void main() { float r = length(vP), f = max(0., 1. - r); float tw = 1. + .06 * sin(uTime * 2.3) + .04 * sin(uTime * 5.1); float core = exp(-r * r * 9000.) * 30. + exp(-r * 60.) * 2.2 + exp(-r * 14.) * .20; float ray = exp(-abs(vP.x) * 190.) * exp(-abs(vP.y) * 7.) * .9 * (1. + step(vP.y, 0.) * .6) + exp(-abs(vP.y) * 230.) * exp(-abs(vP.x) * 16.) * .55; vec3 c = vec3(.92, .95, 1.) * core + vec3(.8, .88, 1.) * ray; gl_FragColor = vec4(c * f * f * uL * tw, 1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
    const o = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m); o.frustumCulled = false; o.visible = false; o.renderOrder = -8; return o;
  }
  /** dust hanging in the angel's light, near you */
  private makeMotes() {
    const n = 420, p = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) p[i] = Math.random(); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: shared.uTime, uK: { value: 0 }, uAt: { value: new THREE.Vector3() } },
      vertexShader: 'uniform float uTime, uK; uniform vec3 uAt; varying float vA; void main() { vec3 b = vec3(11., 5., 11.), q = position * b + vec3(uTime * .11, uTime * .025 + sin(uTime * .3 + position.x * 40.) * .15, uTime * .05 + sin(uTime * .4 + position.y * 40.) * .2); vec3 w = cameraPosition + mod(q - cameraPosition, b) - b * .5; vec4 v = viewMatrix * vec4(w, 1.); gl_Position = projectionMatrix * v; float d = -v.z, l = distance(w, uAt); float fwd = max(0., dot(normalize(w - cameraPosition), normalize(uAt - w))); vA = uK * smoothstep(.25, 1., d) * smoothstep(5.5, 3., length(w - cameraPosition)) * (420. / (l * l + 30.)) * (.10 + 1.1 * pow(fwd, 5.)) * (.5 + .5 * sin(uTime * (.7 + position.z) + position.x * 90.)); gl_PointSize = clamp(6. / d, 1.2, 3.5); }',
      fragmentShader: 'varying float vA; void main() { vec2 q = gl_PointCoord * 2. - 1.; float r = dot(q, q); gl_FragColor = vec4(vec3(1., .82, .58) * exp(-r * 3.5) * step(r, 1.) * vA * .55, 1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' }); const o = new THREE.Points(g, m); o.frustumCulled = false; o.visible = false; o.renderOrder = 9; return o;
  }
  /** how near you are to a burning fire, 0 to 1: eyes by a fire see less of the moonlight */
  blaze = 0; private seen = 0;
  /** the great company shines from the sky behind the angel (people/host.ts draws it): 0 to 1 */
  rift(level: number, sec = 6) { this.riftTo = level; this.riftK = Math.abs(level - (this.u.uRift.value as number)) / Math.max(.01, sec); }
  /** the wise men's star; a world position (far things are fine), or null to put it away */
  star(pos: THREE.Vector3 | null, level = 1) { if (pos) this.starAt = pos.clone(); this.starL.value = pos ? level : 0; this.bright.visible = !!pos && level > 0; if (pos) this.bright.position.copy(pos); }
  /** how brightly far windows show */
  get lamps() { const n = this.now; return Math.min(1, n.stars * 1.2 + (n.glory ? .3 : 0)); }
  setTime(t: Time, sec = 0) { this.time = t; this.from = this.now; this.to = S[t]; this.dur = sec; this.k = sec > 0 ? 0 : 1; if (this.k === 1) { this.now = S[t]; this.ramp = 1; this.apply(this.now, 1); this.baked = -1; } }
  private apply(s: State, ramp: number) {
    const u = this.u, set = (k: string, v: number[]) => (u[k].value as THREE.Vector3).fromArray(v); set('uZen', s.zen); set('uMid', s.mid); set('uHor', s.hor); set('uGlow', s.glow); set('uLit', s.lit); set('uDark', s.dark); set('uFog', s.fog); set('uGnd', s.gnd); u.uMoon.value = s.moon; u.uSun.value = s.sun; u.uCloud.value = s.cloud; u.uGlory.value = s.glory; u.uStars.value = s.stars;
    this.dir.fromArray(s.dir).normalize(); (u.uDir.value as THREE.Vector3).copy(this.dir); this.sun.color.setRGB(s.col[0], s.col[1], s.col[2]); this.sunK = s.k * ramp; this.fog.color.setRGB(s.fog[0], s.fog[1], s.fog[2]); this.fog.density = s.dens;
  }
  private bake(scene: THREE.Scene | null) { const old = this.rt; const tm = this.r.toneMapping; this.r.toneMapping = THREE.NoToneMapping; const xr = this.r.xr.enabled; this.r.xr.enabled = false; this.rt = this.pm.fromScene(this.env, .03, .1, 10); this.r.xr.enabled = xr; this.r.toneMapping = tm; if (scene) { scene.environment = this.rt.texture; } old?.dispose(); }
  private right = new THREE.Vector3(); private up = new THREE.Vector3(); private eye = new THREE.Vector3();
  update(dt: number, cam: THREE.Camera, scene: THREE.Scene | null, deep = false) {
    cam.getWorldPosition(this.eye); if (this.k < 1) { this.k = Math.min(1, this.k + dt / this.dur); const e = this.k * this.k * (3 - 2 * this.k), s = mixS(this.from, this.to, e), move = new THREE.Vector3(...this.from.dir as [number, number, number]).normalize().dot(new THREE.Vector3(...this.to.dir as [number, number, number]).normalize()) < .9; if (move) { s.dir = e < .5 ? this.from.dir : this.to.dir; s.k = e < .5 ? this.from.k * (1 - e * 2) : this.to.k * (e * 2 - 1); s.moon = e < .5 ? this.from.moon * (1 - e * 2) : this.to.moon * (e * 2 - 1); s.sun = e < .5 ? this.from.sun * (1 - e * 2) : this.to.sun * (e * 2 - 1); } this.now = this.k === 1 ? this.to : s; this.apply(this.now, 1); }
    this.seen += (this.blaze - this.seen) * (1 - Math.exp(-dt * 1.4)); const dim = 1 - .55 * this.seen * this.now.stars * (1 - this.now.glory);
    const gl = this.now.glory; (this.u.uAng.value as THREE.Vector3).subVectors(this.angel, this.eye).normalize(); const rf = this.u.uRift.value as number, rt = this.riftTo * gl; this.u.uRift.value = gl < .001 ? 0 : rf + Math.sign(rt - rf) * Math.min(Math.abs(rt - rf), dt * Math.max(this.riftK, .05));
    { const b = this.beam, on = gl > .004 && !deep, breathe = 1 + .03 * Math.sin(shared.uTime.value * 1.9) + .02 * Math.sin(shared.uTime.value * 4.3); b.intensity = on ? 62 * gl * gl * breathe * (1 - .72 * (this.u.uRift.value as number)) : 0; b.position.copy(this.angel); b.position.y += .5; const to = this.right.subVectors(this.eye, this.angel).setY(0); if (to.lengthSq() < .01) to.set(-1, 0, 0); to.normalize(); b.target.position.copy(b.position).addScaledVector(to, 5); b.target.position.y -= 3.2; b.target.updateMatrixWorld(); if (on) b.shadow.needsUpdate = true; this.motes.visible = on; const mu = (this.motes.material as THREE.ShaderMaterial).uniforms; mu.uK.value = gl; mu.uAt.value.copy(this.angel); this.sun.shadow.autoUpdate = this.now.k > .01 && !deep; }
    const mark = this.k < 1 ? Math.floor(this.k * 14) : 99; if (mark !== this.baked) { this.baked = mark; this.bake(scene); } if (scene) { scene.environmentIntensity = deep ? (this.time === 'day' ? .75 : this.time === 'dawn' || this.time === 'dusk' ? .40 : this.time === 'glory' ? .20 : .16 * this.now.env) : this.now.env * (1 - (1 - dim) * .7) * (1 - .45 * gl * (this.u.uRift.value as number)); if (scene.fog !== this.fog) scene.fog = this.fog; if (this.rt && scene.environment !== this.rt.texture) scene.environment = this.rt.texture; }
    // sets far below the ground are indoors: no sky, no sun, no haze
    this.dome.visible = this.stars.visible = !deep; this.bright.visible = !deep && this.starL.value > 0; this.sun.visible = true; this.sun.castShadow = !deep; this.sun.intensity = deep ? 0 : this.sunK * dim; this.fog.density = deep ? 0 : this.now.dens; if (deep) return; shared.uSun.value.copy(this.dir); this.sun.shadow.intensity = lerp(.92, .62, Math.min(1, this.now.stars + this.now.glory));
    this.sizeU.value = this.r.getPixelRatio() * (this.r.domElement.height / this.r.getPixelRatio() / 900 * .5 + .5);
    // once the sky is open it lights the land, from behind the angel
    const open = (this.u.uRift.value as number) * gl; if (open > .001) { this.right.subVectors(this.angel, this.eye).setY(0).normalize().multiplyScalar(.84).setY(.545); this.dir.fromArray(this.now.dir).normalize().lerp(this.right, open).normalize(); this.sun.color.setRGB(lerp(this.now.col[0], .86, open), lerp(this.now.col[1], .90, open), lerp(this.now.col[2], 1, open)); this.sun.intensity = lerp(this.sunK, 1.0, open); shared.uSun.value.copy(this.dir); }
    // the shadow map follows you, looking a little ahead, moving in whole texels so edges don't swim
    const f = cam.getWorldDirection(this.right), c = this.eye.clone().add(this.up.set(f.x, 0, f.z).normalize().multiplyScalar(this.half * .55)), t = this.half * 2 / this.sun.shadow.mapSize.x, z = this.dir, x = this.right.set(0, 1, 0).cross(z).normalize(), y = this.up.crossVectors(z, x), a = Math.round(c.dot(x) / t) * t, b = Math.round(c.dot(y) / t) * t, d = c.dot(z); c.set(0, 0, 0).addScaledVector(x, a).addScaledVector(y, b).addScaledVector(z, d); this.sun.target.position.copy(c); this.sun.position.copy(c).addScaledVector(z, 120); this.sun.target.updateMatrixWorld();
  }
  dispose() { this.rt?.dispose(); this.pm.dispose(); }
}
