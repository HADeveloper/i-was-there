import * as THREE from 'three';

/** Everything that shares light: ten desk lamps, the table candles, the glow of an open book. */
export const LAMPS = 10;
export const shared = {
  uLampPos: { value: Array.from({ length: LAMPS }, () => new THREE.Vector3()) },
  uLampGain: { value: new Array<number>(LAMPS).fill(1) },
  uCandle: { value: 1 },
  uTable: { value: new THREE.Vector3() },
  uGlowPos: { value: new THREE.Vector3(0, -9, 0) },
  uGlowCol: { value: new THREE.Color(0, 0, 0) },
  uEnv: { value: null as THREE.Texture | null },
  uEnvPos: { value: new THREE.Vector3(0, 1.9, -7) },
  uBoxMin: { value: new THREE.Vector3(-4.3, 0, -14.9) },
  uBoxMax: { value: new THREE.Vector3(4.3, 4.86, 0) },
  uTime: { value: 0 },
  uLE: { value: 1 },          // scale of the encoded light
  uHaze: { value: new THREE.Color(0.0105, 0.0085, 0.0075) },
};

const vert = /* glsl */`
attribute vec3 color;
#ifdef LM
attribute vec2 uv1; varying vec2 vUv1;
#else
#ifndef PROBE
attribute vec3 _le; attribute vec3 _ld; varying vec3 vLE; varying vec3 vLD;
#endif
#endif
uniform vec3 uLampPos[${LAMPS}]; uniform float uLampGain[${LAMPS}]; uniform vec3 uTable; uniform float uCandle; uniform float uUv;
varying vec2 vUv; varying vec3 vN; varying vec3 vW; varying vec3 vT; varying float vF;
void main() {
  vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); vUv = uv * uUv;
  #ifdef PROBE
  vT = color;
  #else
  vT = color * 2.5;
  #endif
  #ifdef FLIPU
  vUv.x = 1. - vUv.x;
  #endif
  #ifdef LM
  vUv1 = uv1;
  #elif !defined(PROBE)
  vLE = _le * _le * _le; vLD = _ld * 2. - 1.;
  #endif
  // how much of the baked light here belongs to which flame
  float s = .012, f = .012;
  for (int i = 0; i < ${LAMPS}; i++) { vec3 d = uLampPos[i] - vW; float k = 1. / (dot(d, d) + .05); k *= k; s += k; f += k * uLampGain[i]; }
  { vec3 d = uTable - vW; float k = 1. / (dot(d, d) + .25); k *= k * .6; s += k; f += k * uCandle; }
  vF = f / s;
  gl_Position = projectionMatrix * viewMatrix * w;
}`;

const frag = /* glsl */`
#ifdef GILT
uniform sampler2D tGilt;
#endif
#ifdef PIC
uniform sampler2D tPic; uniform vec4 uPicR; uniform float uPicOn, uPicFlat, uTime;
#endif
uniform sampler2D tMap, tNR, tE, tD, uEnv; uniform float uNrUv, uEmit; uniform float uNs, uRm, uRo, uMetal, uLE, uSpec; uniform vec3 uTint, uEnvPos, uBoxMin, uBoxMax, uGlowPos, uGlowCol, uHaze;
varying vec2 vUv; varying vec3 vN; varying vec3 vW; varying vec3 vT; varying float vF;
#ifdef LM
varying vec2 vUv1;
#elif defined(PROBE)
uniform vec3 uPL, uPLc, uPU, uPD; 
#else
varying vec3 vLE; varying vec3 vLD;
#endif
const float PI = 3.14159265;
vec3 env(vec3 r, float rough) {
  vec3 a = (uBoxMax - vW) / r, b = (uBoxMin - vW) / r, m = max(a, b); float t = min(min(m.x, m.y), m.z);
  vec3 d = normalize(vW + r * t - uEnvPos); d = normalize(mix(d, r, rough * .5));
  vec2 u = vec2(atan(d.x, -d.z) / (2. * PI) + .5, asin(clamp(d.y, -1., 1.)) / PI + .5);
  vec3 c = textureLod(uEnv, u, rough * 6.5).rgb; return c * c * c * 12.;
}
float ggx(float a, float nh) { float a2 = a * a, d = nh * nh * (a2 - 1.) + 1.; return a2 / (PI * d * d); }
void main() {
  #ifdef WAX
  vec3 alb = texture2D(tMap, vUv).rgb * uTint;   // the tint holds height below the flame here
  #else
  vec3 alb = texture2D(tMap, vUv).rgb * vT * uTint;
  #endif
  vec4 nr = texture2D(tNR, vUv * uNrUv);
  #ifdef PIC
    vec2 pu = (vUv - uPicR.xy) / uPicR.zw; vec2 pe = min(pu, 1. - pu); float pw = texture2D(tNR, vUv * 3.).z * .02; float pm = smoothstep(.0, .012, min(pe.x, pe.y * 1.0) - pw * .3) * uPicOn;
    float br = .5 + .5 * sin(uTime * .35); vec2 pz = (pu - .5) * (.955 - .025 * br) + .5 + vec2(.010 * sin(uTime * .21), .006 * cos(uTime * .17)); pz = mix(pz, pu, uPicFlat); vec3 pc = texture2D(tPic, clamp(pz, .002, .998)).rgb; alb = mix(alb, pc, pm);
  #endif
  vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N; vec3 V = normalize(cameraPosition - vW);
  vec3 p1 = dFdx(vW), p2 = dFdy(vW); vec2 u1 = dFdx(vUv), u2 = dFdy(vUv);
  vec3 q1 = cross(p2, N), q2 = cross(N, p1), T = q1 * u1.x + q2 * u2.x, B = q1 * u1.y + q2 * u2.y; float il = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); T *= il; B *= il;
  vec3 nt = vec3((nr.xy * 2. - 1.) * uNs, 0.); nt.z = sqrt(max(.05, 1. - dot(nt.xy, nt.xy))); nt = normalize(nt);
  vec3 n = normalize(T * nt.x + B * nt.y + N * nt.z);
  float rough = clamp(nr.z * uRm + uRo, .09, 1.);
  float metal = uMetal;
  #ifdef GILT
  { float g = texture2D(tGilt, vUv).a; metal = g; rough = mix(rough, .34, g); }
  #endif
  vec3 F0 = mix(vec3(uSpec), alb, metal), dif = alb * (1. - metal * .7);
  float nv = clamp(dot(n, V), .02, 1.); vec3 F = F0 + (max(vec3(1. - rough), F0) - F0) * pow(1. - nv, 5.);
  vec3 E, L; float Ip;
  #ifdef PROBE
    vec3 l = uPL - vW; float d2 = dot(l, l); L = l / sqrt(d2); vec3 e = uPLc / d2; float nl = dot(n, L);
    vec3 am = mix(uPD, uPU, n.y * .5 + .5); E = am + e * clamp((nl + .08) / 1.08, 0., 1.); vec3 Pc = e * step(0., dot(N, L)); Ip = 1.; rough = max(rough, .16);
  #else
    #ifdef LM
      vec3 le = texture2D(tE, vUv1).rgb; vec3 D = texture2D(tD, vUv1).rgb * 2. - 1.; E = le * le * le * uLE;
    #else
      E = vLE * uLE; vec3 D = vLD;
    #endif
    float q = min(length(D), .98), ez = max(1. - q + D.z, .12); E *= vF;
    vec3 Pc = E * min(q / ez, 4.) ; L = normalize(T * D.x + B * D.y + N * D.z);
    E *= max(1. - q + dot(D, nt), 0.) / ez; rough = clamp(rough + (1. - q) * .25, .09, 1.);
  #endif
  vec3 H = normalize(L + V); float nl2 = max(dot(n, L), 0.), nh = clamp(dot(n, H), 0., 1.), a = rough * rough, k = a * .5 + .0001;
  float vis = .25 / ((nl2 * (1. - k) + k) * (nv * (1. - k) + k));
  vec3 Fh = F0 + (1. - F0) * pow(1. - clamp(dot(V, H), 0., 1.), 5.);
  vec3 spec = Pc * PI * nl2 * min(ggx(a, nh) * vis, 40.) * Fh;
  float occ = clamp(sqrt(dot(E, vec3(.3, .6, .1)) * 7.), .05, 1.3);
  vec3 refl = env(reflect(-V, n), rough) * F * occ;
  vec3 c = dif * E + spec + refl;
  { vec3 g = uGlowPos - vW; float gd = dot(g, g); vec3 gl = g / sqrt(gd); float gn = max(dot(n, gl), 0.); vec3 ge = uGlowCol * gn / (gd + .03); vec3 gh = normalize(gl + V); c += ge * (dif + PI * ggx(a, max(dot(n, gh), 0.)) * vis * F0 * .5); }
  #ifdef WAX
    c += vec3(1., .52, .17) * pow(clamp(vT.z, 0., 1.), 1.6) * .9 + dif * vec3(1., .6, .3) * vT.z * .5;
  #endif
  #ifdef PIC
  c += alb * uEmit * mix(vec3(1., .74, .44) * .7, vec3(1.), pm);
  #else
  c += alb * uEmit * vec3(1., .74, .44) * .7;
  #endif
  float dist = length(cameraPosition - vW); c = mix(c, uHaze * vec3(1.), 1. - exp(-dist * .026));
  gl_FragColor = vec4(c, 1.);
}`;

export interface Surf { map: THREE.Texture; nr: THREE.Texture; ns?: number; rm?: number; ro?: number; metal?: number; spec?: number; nrUv?: number; tint?: THREE.ColorRepresentation }
export type Light = { e: THREE.Texture; d: THREE.Texture } | 'vertex' | { pos: THREE.Vector3; col: THREE.Color; up: THREE.Color; down: THREE.Color };

export function surface(s: Surf, light: Light, defines: Record<string, string> = {}): THREE.ShaderMaterial {
  const u: Record<string, THREE.IUniform> = {
    ...shared, tMap: { value: s.map }, tNR: { value: s.nr }, uNs: { value: s.ns ?? 1 }, uRm: { value: s.rm ?? 1 }, uRo: { value: s.ro ?? 0 },
    uMetal: { value: s.metal ?? 0 }, uSpec: { value: s.spec ?? .04 }, uTint: { value: new THREE.Color(s.tint ?? 0xffffff) }, uUv: { value: 1 }, uNrUv: { value: s.nrUv ?? 1 }, uEmit: { value: 0 },
  };
  const d: Record<string, string> = { ...defines };
  if (light === 'vertex') u.uUv.value = 8;
  else if ('e' in light) { d.LM = ''; u.tE = { value: light.e }; u.tD = { value: light.d }; u.uUv.value = 8; }
  else { d.PROBE = ''; u.uPL = { value: light.pos }; u.uPLc = { value: light.col }; u.uPU = { value: light.up }; u.uPD = { value: light.down }; }
  return new THREE.ShaderMaterial({ vertexShader: vert, fragmentShader: frag, uniforms: u, defines: d });
}
