import * as THREE from 'three';
import { shared } from '../land/ground';
import type { P3 } from './plan';

// Light indoors. What comes in at a door or a window is worked out for every point of the walls: the soft sky as from a bright pane, and the sun as a beam with its edges, so that a phone, which throws no shadows, has the same blade of light on the floor. Lamps are the game's own.
const V = THREE.Vector3, N = 3;
/** an opening: its middle, half its width, half its height, and the way in */
export interface Pane { at: P3; u: P3; v: P3; n: P3; /** bars of a shutter across it, and how much of each is open */ slats?: number; gap?: number }
const MARKS = /* glsl */`float h2(vec2 p) { p = fract(p * vec2(.1031, .1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
        /** the marks of an iron pick: short strokes in rows, leaning one way and then the other */
        float picks(vec2 p) { float row = floor(p.y / .52 + .25 * sin(p.x * 1.7)), a = (h2(vec2(row, 3.)) - .5) * .7 + (mod(row, 2.) < .5 ? .50 : -.50); p = mat2(cos(a), sin(a), -sin(a), cos(a)) * p; float far_ = max(length(dFdx(p)), length(dFdy(p))); vec2 s = vec2(.062, .19); float cx = floor(p.x / s.x); p.y += h2(vec2(cx, row)) * s.y; float cy = floor(p.y / s.y), r = h2(vec2(cx + row * 7., cy)), q = h2(vec2(cy, cx + 11.)); vec2 f = vec2(p.x / s.x - cx, p.y / s.y - cy) - .5; f.x += (r - .5) * .44 + f.y * (q - .5) * .5; return -smoothstep(.24, .0, abs(f.x)) * smoothstep(.44, .12, abs(f.y) + .16 * q) * smoothstep(.25, .8, r) * smoothstep(.016, .005, far_); }`;
const BUMP = (bump: string) => `#include <normal_fragment_maps>\n{ ${bump} vec3 dx = dFdx(vViewPosition), dy = dFdy(vViewPosition), r1 = cross(dy, normal), r2 = cross(normal, dx); float det = dot(dx, r1); vec3 g = sign(det) * (dFdx(bump_) * r1 + dFdy(bump_) * r2); normal = normalize(abs(det) * normal + g); }`;
const POS = '#include <project_vertex>\n{ vec4 q = vec4(transformed, 1.); vec3 nn = objectNormal;\n#ifdef USE_INSTANCING\n q = instanceMatrix * q; nn = mat3(instanceMatrix) * nn;\n#endif\n vW = (modelMatrix * q).xyz; vM = mat3(modelMatrix) * nn; }';
/** stone out of doors: the game's own light, with its colour and its marks worked out for every point */
export function carved(m: THREE.MeshStandardMaterial, key: string, code: string, bump: string) {
  m.onBeforeCompile = s => { s.uniforms.uNoise = shared.uNoise; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW, vM;').replace('#include <project_vertex>', POS); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW, vM; uniform sampler2D uNoise; float bump_ = 0.; ${MARKS}`).replace('#include <map_fragment>', '').replace('#include <color_fragment>', `#include <color_fragment>\n${code}`).replace('#include <normal_fragment_maps>', BUMP(bump)); };
  m.customProgramCacheKey = () => 'carved-' + key; return m;
}
const vs = (n: number) => ({ value: Array.from({ length: n }, () => new V()) });
export class Inside {
  readonly U = { uPc: vs(N), uPu: vs(N), uPv: vs(N), uPn: vs(N), uPs: vs(N), uPb: { value: [new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4()] }, uS: { value: new V(0, 1, 0) }, uSc: { value: new V() }, uAmb: { value: new V() }, uGp: vs(2), uGc: vs(2), uEye: { value: 1 }, uNoise: shared.uNoise, uTime: shared.uTime };
  private made: THREE.Material[] = [];
  constructor(public panes: Pane[], public origin: THREE.Vector3) { panes.forEach((p, i) => { this.U.uPc.value[i]!.set(...p.at).add(origin); this.U.uPu.value[i]!.set(...p.u); this.U.uPv.value[i]!.set(...p.v); this.U.uPn.value[i]!.set(...p.n); this.shut(i, 1, p.slats ?? 0, p.gap ?? 1); }); }
  /** how far a shutter stands open (from its middle), its bars, and how much shows between them */
  shut(i: number, open: number, slats = 0, gap = 1) { this.U.uPb.value[i]!.set(open, slats, gap, 0); }
  sky(i: number, r: number, g: number, b: number) { this.U.uPs.value[i]!.set(r, g, b); }
  sun(dir: P3, r: number, g: number, b: number) { this.U.uS.value.set(...dir).normalize(); this.U.uSc.value.set(r, g, b); }
  ambient(r: number, g: number, b: number) { this.U.uAmb.value.set(r, g, b); }
  glow(i: number, at: THREE.Vector3, r: number, g: number, b: number) { this.U.uGp.value[i]!.copy(at); this.U.uGc.value[i]!.set(r, g, b); }
  static LIGHT = /* glsl */`
    uniform vec3 uPc[3], uPu[3], uPv[3], uPn[3], uPs[3], uS, uSc, uAmb, uGp[2], uGc[2]; uniform vec4 uPb[3]; uniform float uEye;
    /** how much of the sun gets to a point through opening i */
    float beam_(int i, vec3 P) { vec3 c = uPc[i], n = uPn[i]; float sn = dot(uS, n); if (sn > -.02 || uPb[i].x <= 0.) return 0.; float t = dot(c - P, n) / sn; if (t < 0.) return 0.; vec3 q = P + uS * t - c; float lu = length(uPu[i]), lv = length(uPv[i]), a = dot(q, uPu[i]) / lu, b = dot(q, uPv[i]) / lv, w = .006 + t * .007; float k = smoothstep(w, -w, abs(a) - lu * uPb[i].x) * smoothstep(w, -w, abs(b) - lv);
      if (uPb[i].y > 0.) { float s = 2. * lv / uPb[i].y, f = fract(b / s) * s; k *= smoothstep(-w, w, f) * smoothstep(w, -w, f - s * uPb[i].z); } return k; }
    vec3 inner(vec3 P, vec3 M, float ao) { vec3 E = uAmb * (.80 + .20 * M.y) * ao;
      for (int i = 0; i < 3; i++) { if (uPs[i].x + uPs[i].z > 0.) { vec3 L = uPc[i] - P; float d2 = dot(L, L); vec3 l = L / sqrt(d2 + 1e-5); float A = 4. * length(uPu[i]) * length(uPv[i]), cs = max(0., (dot(M, l) + .18) / 1.18), cd = max(0., dot(-l, uPn[i])); E += uPs[i] * A * cs * cd / (3.1416 * d2 + A) * mix(1., ao, .5); } E += uSc * beam_(i, P) * max(0., dot(M, uS)) * step(1e-4, uSc.x); }
      for (int i = 0; i < 2; i++) if (uGc[i].x > 0.) { vec3 L = uGp[i] - P; float d2 = dot(L, L); E += uGc[i] * max(0., (dot(M, L / sqrt(d2 + 1e-4)) + .35) / 1.35) / (d2 + .55) * mix(1., ao, .6); } return E * uEye; }`;
  /** makes a material one that is lit in here; `code` may change diffuseColor, and `bump_` is a height in metres */
  lit(m: THREE.MeshStandardMaterial, key: string, code = '', bump = '') {
    m.onBeforeCompile = s => { Object.assign(s.uniforms, this.U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW, vM;').replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 q = vec4(transformed, 1.); vec3 nn = objectNormal;\n#ifdef USE_INSTANCING\n q = instanceMatrix * q; nn = mat3(instanceMatrix) * nn;\n#endif\n vW = (modelMatrix * q).xyz; vM = mat3(modelMatrix) * nn; }');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW, vM; uniform sampler2D uNoise; uniform float uTime; float bump_ = 0.; ${Inside.LIGHT}
        ${MARKS}`)
        .replace('#include <color_fragment>', `#include <color_fragment>\n${code}`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${bump ? `{ ${bump} vec3 dx = dFdx(vViewPosition), dy = dFdy(vViewPosition), r1 = cross(dy, normal), r2 = cross(normal, dx); float det = dot(dx, r1); vec3 g = sign(det) * (dFdx(bump_) * r1 + dFdy(bump_) * r2); normal = normalize(abs(det) * normal + g); }` : ''}`)
        .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularColor *= .4; material.specularF90 = .25;')
        .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color *= 0.;'))
        .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>\n { float ao = 1.;\n#ifdef USE_COLOR\n ao = clamp(max(vColor.r, max(vColor.g, vColor.b)), .2, 1.);\n#endif\n iblIrradiance = vec3(0.); radiance = vec3(0.); irradiance = inner(vW, normalize((vec4(normal, 0.) * viewMatrix).xyz), ao); }`); };
    m.customProgramCacheKey = () => 'inside-' + key; this.made.push(m); return m;
  }
  /** the dust in the air of a room `w` by `h` by `d`, where the sun goes through it */
  dust(at: P3, w: number, h: number, d: number, steps: number) {
    const U = { ...this.U, uLo: { value: new V(at[0] - w / 2, at[1], at[2] - d / 2).add(this.origin) }, uHi: { value: new V(at[0] + w / 2, at[1] + h, at[2] + d / 2).add(this.origin) }, uK: { value: 1 }, uHaze: { value: new V() } };
    const m = new THREE.ShaderMaterial({ side: THREE.BackSide, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, uniforms: U, vertexShader: 'varying vec3 vP; void main() { vP = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.); }', fragmentShader: `varying vec3 vP; uniform vec3 uLo, uHi, uHaze; uniform float uK, uTime; uniform sampler2D uNoise; ${Inside.LIGHT}
      /** where the line of sight goes into the beam through opening i and out of it */
      vec2 cross_(int i, vec3 o, vec3 d, float t0, float t1) { vec3 n = uPn[i], c = uPc[i]; float sn = dot(uS, n); if (sn > -.02 || uPb[i].x <= 0.) return vec2(1., 0.); for (int e = 0; e < 2; e++) { vec3 w = e == 0 ? uPu[i] : uPv[i]; float lw = length(w), h = lw * (e == 0 ? uPb[i].x : 1.) + .02; w /= lw; vec3 g = w - n * dot(uS, w) / sn; float a = dot(o - c, g), b = dot(d, g); if (abs(b) < 1e-5) { if (abs(a) > h) return vec2(1., 0.); continue; } float p = (-h - a) / b, q = (h - a) / b; t0 = max(t0, min(p, q)); t1 = min(t1, max(p, q)); } float a = dot(o - c, n), b = dot(d, n); if (abs(b) > 1e-5) { float q = -a / b; if (b > 0.) t0 = max(t0, q); else t1 = min(t1, q); } return vec2(t0, t1); }
      void main() { vec3 o = cameraPosition, d = vP - o; float L = length(d); d /= L; vec3 a = (uLo - o) / d, b = (uHi - o) / d, lo = min(a, b), hi = max(a, b); float t0 = max(0., max(lo.x, max(lo.y, lo.z))), t1 = min(hi.x, min(hi.y, hi.z)); if (t1 <= t0) discard; const int S = ${steps}; float j = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.06711, .00584)))), k = 0.;
        for (int i = 0; i < 3; i++) { vec2 w = cross_(i, o, d, t0, t1); if (w.y <= w.x) continue; float dt = (w.y - w.x) / float(S); for (int s = 0; s < S; s++) { vec3 P = o + d * (w.x + (float(s) + j) * dt); k += beam_(i, P) * dt * (.55 + .9 * texture2D(uNoise, P.xz * .35 + vec2(P.y * .4 - uTime * .010, uTime * .007)).r); } }
        gl_FragColor = vec4((uSc * k * .075 + uHaze) * uK * uEye, 1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
    const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d).translate(at[0], at[1] + h / 2, at[2]), m); o.name = 'dust'; o.frustumCulled = false; o.renderOrder = 40; this.made.push(m); return { mesh: o, U };
  }
  dispose() { for (const m of this.made) m.dispose(); }
}
