import * as THREE from 'three';
import { shared } from '../land/ground';
import type { Floor2, Solid, Time } from '../types';

// The lake at Capernaum: water, the hills across it, and the village's own ground (tools/world/town/capernaum.py) as something to stand on.
export const WATER = 38;
export type Grid = { x: number; z: number; c: number; n: number; m: number; y: number; h: number[] };
/** height of the village's ground above the map's own, or null where the map's ground is on top */
const cell = (g: Grid, i: number, j: number) => { const v = g.h[j * g.n + i]; return v < 0 ? null : g.y + v / 100; };

/** Small tilted plates, one per square metre, so everybody walks on the slope as it is drawn; and a line of stones you can't wade past. */
export function footing(g: Grid, land: (x: number, z: number) => number) {
  const floors: Floor2[] = [], solids: Solid[] = [], C = g.c;
  for (let j = 0; j + 1 < g.m; j++) for (let i = 0; i + 1 < g.n; i++) {
    const a = cell(g, i, j), b = cell(g, i + 1, j), c = cell(g, i, j + 1), d = cell(g, i + 1, j + 1), x = g.x + (i + .5) * C, z = g.z + (j + .5) * C; if (a === null || b === null || c === null || d === null) continue;
    const lo = Math.min(a, b, c, d), hi = Math.max(a, b, c, d); if (hi - lo > .8) { floors.push({ x, z, w: C + .1, d: C + .1, yaw: 0, y: lo }, { x, z, w: C + .1, d: C + .1, yaw: 0, y: hi }); continue; }      // the terrace wall: you are above it or below it
    const gx = (b + d - a - c) / 2 / C, gz = (c + d - a - b) / 2 / C, s = Math.hypot(gx, gz), w = C * 1.45, y = (a + b + c + d) / 4; floors.push(s < .01 ? { x, z, w: C + .1, d: C + .1, yaw: 0, y } : { x, z, w, d: w, yaw: Math.atan2(-gx, -gz), y: y - s * w / 2, slope: s * w });
  }
  for (let j = 0; j < g.m; j += 2) for (let i = 0; i < g.n; i += 2) { const x = g.x + i * C, z = g.z + j * C, d = WATER - (cell(g, i, j) ?? land(x, z)); if (d > .3 && d < 1.6) solids.push({ x, z, r: 1.3, y0: 30, y1: 40 }); }
  return { floors, solids };
}

type Sky = { now: { zen: number[]; mid: number[]; hor: number[]; fog: number[]; dir: number[]; col: number[]; k: number; sun: number; moon: number } };
export function lake(g: Grid, land: (x: number, z: number) => number, sky?: Sky) {
  const group = new THREE.Group(); group.name = 'lake'; const v3 = () => ({ value: new THREE.Vector3() }), U = { uT: { value: 0 }, uZen: v3(), uMid: v3(), uHor: v3(), uFog: v3(), uDir: v3(), uCol: v3(), uNoise: shared.uNoise, uDeep: { value: null as THREE.Texture | null } };
  const C = .5, gn = Math.ceil(g.n * g.c / C), gm = Math.ceil((-40 - g.z) / C) + 1, under = (x: number, z: number) => { const u = (x - g.x) / g.c, v = (z - g.z) / g.c, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, at = (i: number, j: number) => (i < g.n && j < g.m ? cell(g, i, j) : null) ?? land(g.x + i * g.c, g.z + j * g.c); return j + 1 < g.m ? (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b : land(x, z); };
  const d = new Float32Array(gn * gm); for (let j = 0; j < gm; j++) for (let i = 0; i < gn; i++) d[j * gn + i] = WATER - under(g.x + i * C, g.z + j * C);      // from the village along the shore to the hillside of the five thousand
  const half = new Uint16Array(d.length); d.forEach((v, i) => { half[i] = THREE.DataUtils.toHalfFloat(v); }); const t = new THREE.DataTexture(half, gn, gm, THREE.RedFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; U.uDeep.value = t;
  const out = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n';
  const water = new THREE.Mesh(new THREE.PlaneGeometry(2300, 3400).rotateX(-Math.PI / 2).translate(-2300 / 2 - 440, WATER, -400), new THREE.ShaderMaterial({ transparent: true, uniforms: U, vertexShader: 'varying vec3 vP; void main() { vP = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
    fragmentShader: /* glsl */`uniform float uT; uniform vec3 uZen, uMid, uHor, uFog, uDir, uCol; uniform sampler2D uNoise, uDeep; varying vec3 vP;
      vec2 wave(vec2 p, float s, vec2 go) { vec2 q = p * s + go * uT; const float e = .012; float a = texture2D(uNoise, q).r; return vec2(texture2D(uNoise, q + vec2(e, 0.)).r - a, texture2D(uNoise, q + vec2(0., e)).r - a) / e; }
      vec3 skyAt(float y) { y = max(y, 0.); return mix(mix(uHor, uMid, smoothstep(.0, .30, y)), uZen, smoothstep(.22, .95, y)); }
      void main() { vec3 V = cameraPosition - vP; float D = length(V); V /= D; vec2 p = vP.xz, g = (p - vec2(${g.x.toFixed(1)}, ${g.z.toFixed(1)})) / vec2(${((gn - 1) * C).toFixed(1)}, ${((gm - 1) * C).toFixed(1)});
        float deep = 3.2 + .01 * D; if (g.x > 0. && g.y > 0. && g.x < 1. && g.y < 1.) deep = mix(3.2, min(texture2D(uDeep, g).r, 3.2), smoothstep(.0, .14, g.x)); deep += .035 * sin(uT * .9 + p.y * .35 + p.x * .2) + .03 * (texture2D(uNoise, p * .07 + uT * .01).r - .5); if (deep < .0) discard;
        float calm = smoothstep(.0, .9, deep), wind = .55 + .9 * smoothstep(.35, .7, texture2D(uNoise, p * vec2(.0013, .0021) + uT * .0006).g);
        vec2 n = wave(p, .031, vec2(.006, .004)) * .055 * smoothstep(8., 90., D) + wave(p.yx, .093, vec2(-.011, .008)) * .030 * smoothstep(2., 40., D) * exp(-D * .004) + wave(p, .37, vec2(.021, -.027)) * .017 * exp(-D * .02) + wave(p.yx + p * .3, .91, vec2(-.05, .041)) * .010 * exp(-D * .06); n *= wind * (.3 + .7 * calm) * .55; vec3 N = normalize(vec3(-n.x, 1., -n.y));
        float nv = max(dot(N, V), .02), F = .02 + .98 * pow(1. - nv, 5.); F = min(F, .72); vec3 R = reflect(-V, N); R.y = abs(R.y) + .02; float day = clamp(dot(uCol, vec3(.3)) * .1 + .02, 0., 1.);
        vec3 body = mix(vec3(.030, .115, .125), vec3(.010, .052, .098), smoothstep(.6, 3., deep)) * (uMid * 1.25 + uCol * .045) ; vec3 c = mix(body, skyAt(R.y), F);
        float s = max(dot(normalize(R), uDir), 0.), far = smoothstep(20., 400., D); c += uCol * (pow(s, mix(420., 90., far)) * mix(1.6, .30, far) + pow(s, 12.) * .012) * F * 3.;
        float edge = 1. - smoothstep(.0, .11, deep), foam = edge * smoothstep(.35, .65, texture2D(uNoise, p * .9 + uT * .02).r); c = mix(c, (uCol * .05 + uMid) * .7, foam * .5);
        float haze = 1. - exp(-D * .00075); c = mix(c, mix(uFog, uHor, .5), haze); gl_FragColor = vec4(c, max(max(F, foam * .6), 1. - exp(-deep * 1.5)));${out}}` })); water.frustumCulled = false; water.renderOrder = 2; group.add(water);
  // The hills across the water, nearer and lower than the real ones and seen through a warm morning's haze.
  const A = 150, B = 22, P: number[] = [], ix: number[] = [], n2 = (x: number, y: number) => Math.sin(x * 1.7 + 2.1 * Math.sin(y * 1.3)) * Math.cos(y * 1.9 + 1.4 * Math.sin(x * .9)), f = (x: number, y: number) => n2(x, y) * .5 + n2(x * 2.3 + 4, y * 2.1) * .27 + n2(x * 5.1, y * 4.7 + 2) * .14 + n2(x * 11.3 + 1, y * 10.1) * .07;
  for (let i = 0; i <= A; i++) for (let j = 0; j <= B; j++) { const u = i / A, a = (u - .5) * 2.9, k = j / B, shore = 780 + 210 * f(a * 1.6 + 3, 1) + 260 * Math.pow(Math.abs(u - .5) * 2, 3), r = shore + k * 900, x = -440 - Math.cos(a) * r, z = -320 + Math.sin(a) * r, e = THREE.MathUtils.smoothstep(Math.min(u, 1 - u), 0, .10), h = Math.pow(k, .75) * (112 + 62 * f(a * 2.4, 7.3)) * (1 + .1 * f(a * 9, k * 3)) + 34 * k * f(a * 8.5 + 2, k * 2.6) + 9 * Math.min(1, k * 4) * f(a * 26, k * 7); P.push(x, WATER - 1.5 + Math.max(h, k * 6) * (.25 + .75 * e), z); if (i < A && j < B) { const q = i * (B + 1) + j; ix.push(q, q + 1, q + B + 1, q + 1, q + B + 2, q + B + 1); } }
  const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); G.setIndex(ix); G.computeVertexNormals();
  const hills = new THREE.Mesh(G, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: U, vertexShader: 'varying vec3 vP, vN; void main() { vP = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
    fragmentShader: /* glsl */`uniform vec3 uZen, uMid, uHor, uFog, uDir, uCol; uniform sampler2D uNoise; varying vec3 vP, vN; void main() { vec3 N = normalize(vN); if (N.y < 0.) N = -N; float D = distance(vP, cameraPosition); vec4 a = texture2D(uNoise, vP.xz * .0016), b = texture2D(uNoise, vP.xz * .0091 + vP.y * .004), e = texture2D(uNoise, vP.xz * .043);
      N = normalize(N + vec3(b.r - .5, 0., b.g - .5) * .9 + vec3(e.r - .5, 0., e.g - .5) * .5); vec3 c = mix(vec3(.17, .145, .085), vec3(.115, .125, .062), smoothstep(.35, .65, a.g * .6 + b.b * .4)); c = mix(c, vec3(.085, .078, .070), smoothstep(.56, .72, b.r * .5 + e.b * .5) * .6);
      c *= (uCol * max(dot(N, uDir), 0.) + (uMid * 2.2 + uHor * .4) * (.6 + .4 * N.y)) * .3183 * 1.15; float low = exp(-(vP.y - ${WATER.toFixed(1)}) * .028); vec3 air = mix(uMid * 1.05, uFog, .35 + .35 * low); gl_FragColor = vec4(mix(c, air, clamp(1. - exp(-D * (.00052 + .00022 * low)), 0., 1.)), 1.);${out}}` })); hills.frustumCulled = false; group.add(hills);
  return { group, update(t: number) { U.uT.value = t; const s = sky?.now; if (s) { U.uZen.value.fromArray(s.zen); U.uMid.value.fromArray(s.mid); U.uHor.value.fromArray(s.hor); U.uFog.value.fromArray(s.fog); U.uDir.value.fromArray(s.dir).normalize(); U.uCol.value.fromArray(s.col).multiplyScalar(s.k); } }, dispose() { t.dispose(); for (const m of [water, hills]) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); } } };
}
/** how much daylight there is to fall through an opened roof */
export const DAYLIGHT: Record<Time, number> = { night: .012, glory: .05, predawn: .05, dawn: .5, day: 1, gold: .8, dusk: .35, dark: 1 };
