import * as THREE from 'three';

export interface Meta { n: number; cell: number; lo: number; k: number; trees: number[][]; walls: number[][]; lamps: number[][]; gate: number[]; pen: { x: number; z: number; w: number; d: number; yaw: number }; cave: { x: number; z: number; yaw: number; y: number } }
/** uniforms every land material shares */
export const shared = { uTime: { value: 0 }, uWind: { value: new THREE.Vector3(1, .35, .5) }, uNoise: { value: null as THREE.Texture | null }, tC: { value: null as THREE.Texture | null }, tN: { value: null as THREE.Texture | null }, tG: { value: null as THREE.Texture | null }, tS: { value: null as THREE.Texture | null }, uWall: { value: null as THREE.Texture | null } };
export const SIZE = 960, HALF = 480;

export class Field {
  h: Float32Array; n: number; c: number; splat = new Uint8ClampedArray(0); sn = 0;
  constructor(public meta: Meta, raw: Uint8Array) {
    const n = this.n = meta.n, t = n * n, h = this.h = new Float32Array(t); this.c = meta.cell; let first = 0;
    for (let r = 0; r < n; r++) { let v = 0; for (let c = 0; c < n; c++) { const i = r * n + c, d = raw[i] | raw[t + i] << 8; if (c) v = v + d & 65535; else v = first = first + d & 65535; h[i] = v * meta.k + meta.lo; } }
  }
  /** the drawn triangle under a point (cells are cut from their -x-z corner to +x+z) */
  height = (x: number, z: number) => {
    const n = this.n, u = Math.min(n - 1.001, Math.max(0, (x + HALF) / this.c)), v = Math.min(n - 1.001, Math.max(0, (z + HALF) / this.c)), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * n + i, h = this.h;
    return a > b ? h[k] + (h[k + 1] - h[k]) * a + (h[k + n + 1] - h[k + 1]) * b : h[k] + (h[k + n] - h[k]) * b + (h[k + n + 1] - h[k + n]) * a;
  };
  normal(x: number, z: number, o = new THREE.Vector3(), e = .75) { return o.set(this.height(x - e, z) - this.height(x + e, z), 2 * e, this.height(x, z - e) - this.height(x, z + e)).normalize(); }
  /** 0 rock, 1 grass, 2 path; each 0..1 */
  mask(x: number, z: number, ch: number) { const s = this.sn, i = Math.round((x + HALF) / SIZE * (s - 1)), j = Math.round((z + HALF) / SIZE * (s - 1)); return i < 0 || j < 0 || i >= s || j >= s ? 0 : this.splat[(j * s + i) * 4 + ch] / 255; }
}
export const img = async (url: string) => { const r = await fetch(url); if (!r.ok) throw new Error('missing ' + url); return createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); };
export const pixels = (b: ImageBitmap, s = b.width) => { const c = new OffscreenCanvas(s, s * b.height / b.width | 0), x = c.getContext('2d', { willReadFrequently: true })!; x.drawImage(b, 0, 0, c.width, c.height); return x.getImageData(0, 0, c.width, c.height).data; };
export async function layers(urls: string[], s: number, srgb: boolean, aniso: number) {
  const d = new Uint8Array(s * s * 4 * urls.length); (await Promise.all(urls.map(img))).forEach((b, i) => { d.set(pixels(b, s), i * s * s * 4); b.close(); });
  const t = new THREE.DataArrayTexture(d, s, s, urls.length); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true; t.onUpdate = () => { t.image.data = null as unknown as Uint8Array<ArrayBuffer>; }; return t;
}
/** tiling cloud noise: r broad, g another, b fine, a white */
export function noiseTexture(n = 256) {
  const d = new Uint8Array(n * n * 4), seed = (s: number) => () => (s = Math.imul(s ^ s >>> 15, 2246822519) + 3266489917 | 0, (s >>> 0) / 4294967296);
  const val = (cells: number, r: () => number) => { const g = Float32Array.from({ length: cells * cells }, r); return (x: number, y: number) => { const u = x * cells, v = y * cells, i = Math.floor(u), j = Math.floor(v), f = u - i, e = v - j, a = f * f * (3 - 2 * f), b = e * e * (3 - 2 * e), q = (p: number, o: number) => g[(o % cells) * cells + p % cells]; return (q(i, j) * (1 - a) + q(i + 1, j) * a) * (1 - b) + (q(i, j + 1) * (1 - a) + q(i + 1, j + 1) * a) * b; }; };
  const fbm = (c: number, o: number, s: number) => { const r = seed(s), l = Array.from({ length: o }, (_, i) => val(c << i, r)); return (x: number, y: number) => { let v = 0, a = .5, t = 0; for (const f of l) { v += f(x, y) * a; t += a; a *= .52; } return v / t; }; };
  const A = fbm(4, 6, 7), B = fbm(5, 5, 99), C = fbm(32, 3, 5), W = seed(3), st = (v: number) => Math.min(255, Math.max(0, ((v - .5) * 1.7 + .5) * 255));
  for (let y = 0, i = 0; y < n; y++) for (let x = 0; x < n; x++, i += 4) { const u = x / n, v = y / n; d[i] = st(A(u, v)); d[i + 1] = st(B(u, v)); d[i + 2] = st(C(u, v)); d[i + 3] = W() * 255; }
  const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}

const HEAD = /* glsl */`
  uniform mediump sampler2DArray tC, tN; uniform sampler2D tG, tS, uNoise; varying vec3 vWp; vec3 gWN; float gAO; float gR;
  void lay(vec2 p, float l, float w, vec2 dx, vec2 dy, inout vec3 c, inout vec3 n, inout float sum, float bias) {
    if (w < .02) return; vec4 m = texture(uNoise, p * .013 + l * .37); mat2 r = mat2(.8, .6, -.6, .8); vec2 a = p * .5, b = r * p * .37 + l * .3; float k = smoothstep(.42, .58, m.r);
    vec4 na, nb; vec3 ca, cb; if (k < .99) { ca = textureGrad(tC, vec3(a, l), dx * .5, dy * .5).rgb; na = textureGrad(tN, vec3(a, l), dx * .5, dy * .5); } else { ca = vec3(0.); na = vec4(.5, .5, .5, 1.); }
    if (k > .01) { cb = textureGrad(tC, vec3(b, l), r * dx * .37, r * dy * .37).rgb; nb = textureGrad(tN, vec3(b, l), r * dx * .37, r * dy * .37); nb.xy = (nb.xy - .5) * r + .5; } else { cb = vec3(0.); nb = vec4(.5, .5, .5, 1.); }
    vec3 q = mix(na.xyz, nb.xyz, k); float e = pow(clamp(w * (.35 + q.z) + bias, 0., 2.), 4.); c += mix(ca, cb, k) * e; n += vec3(q.xy * 2. - 1., q.z) * e; sum += e; }
`;
/** photographic limestone on any land mesh, projected from three sides in world space; `vertex` colours multiply it */
export function rockMaterial(o: { scale?: number; tint?: number; inst?: boolean; layer?: number } = {}) {
  const m = new THREE.MeshStandardMaterial({ color: o.tint ?? 0xffffff, roughness: .95, metalness: 0, vertexColors: true });
  m.onBeforeCompile = s => { Object.assign(s.uniforms, shared); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp, vWn;').replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 q = vec4(transformed, 1.); vec3 nn = objectNormal;\n#ifdef USE_INSTANCING\n q = instanceMatrix * q; nn = mat3(instanceMatrix) * nn;\n#endif\n vWp = (modelMatrix * q).xyz; vWn = normalize(mat3(modelMatrix) * nn); }');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform mediump sampler2DArray tC, tN; uniform sampler2D uNoise; varying vec3 vWp, vWn; vec3 gWN; float gR;`)
      .replace('#include <map_fragment>', /* glsl */`{ vec3 N = normalize(vWn), w = pow(abs(N), vec3(5.)); w /= w.x + w.y + w.z; vec3 p = vWp * ${(o.scale ?? .75).toFixed(3)}; const float L = ${(o.layer ?? 2).toFixed(1)};
        vec3 c = vec3(0.); vec3 t = vec3(0.); if (w.x > .02) { c += texture(tC, vec3(p.zy, L)).rgb * w.x; vec3 q = texture(tN, vec3(p.zy, L)).xyz * 2. - 1.; t += vec3(0., q.y, q.x) * w.x; gR += q.z * w.x; } if (w.y > .02) { c += texture(tC, vec3(p.xz, L)).rgb * w.y; vec3 q = texture(tN, vec3(p.xz, L)).xyz * 2. - 1.; t += vec3(q.x, 0., q.y) * w.y; gR += q.z * w.y; } if (w.z > .02) { c += texture(tC, vec3(p.xy, L)).rgb * w.z; vec3 q = texture(tN, vec3(p.xy, L)).xyz * 2. - 1.; t += vec3(q.xy, 0.) * w.z; gR += q.z * w.z; }
        vec4 n = texture(uNoise, vWp.xz * .11 + vWp.y * .07); c *= .72 + .55 * n.g; c = mix(c, c * vec3(1.08, .98, .82), n.r * .6); gWN = normalize(N + t * .85); diffuseColor.rgb *= c; }`)
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularColor *= .4; material.specularF90 = .3;').replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix * vec4(gWN, 0.)).xyz);'); }; return m;
}

export class Ground {
  group = new THREE.Group(); private live = new Map<string, THREE.Mesh>(); private cache = new Map<string, THREE.BufferGeometry>(); private idx: THREE.BufferAttribute; private mat: THREE.MeshStandardMaterial; private at = new THREE.Vector3(1e9, 0, 0); static Q = 40;
  constructor(public f: Field, public detail = 1) {
    const Q = Ground.Q, w = Q + 3, ix: number[] = []; for (let j = 0; j < Q + 2; j++) for (let i = 0; i < Q + 2; i++) { const a = j * w + i, b = a + 1, c = a + w, d = c + 1; ix.push(a, d, b, a, c, d); } this.idx = new THREE.BufferAttribute(new Uint16Array(ix), 1);
    this.mat = this.material(); this.group.add(this.far());
  }
  private material() {
    const m = new THREE.MeshStandardMaterial({ roughness: .96, metalness: 0 }); m.onBeforeCompile = s => { Object.assign(s.uniforms, shared); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;').replace('#include <project_vertex>', '#include <project_vertex>\nvWp = transformed;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + HEAD).replace('#include <map_fragment>', /* glsl */`{
        vec2 p = vWp.xz, uv = (p + 480.) / 960. * (1280. / 1281.) + .5 / 1281.; vec4 g = texture(tG, uv); vec3 sp = texture(tS, uv).rgb; vec3 N; N.xz = g.xy * 2. - 1.; N.y = sqrt(max(.02, 1. - dot(N.xz, N.xz))); gAO = g.z;
        float dist = length(vWp - cameraPosition); vec4 m = texture(uNoise, p * .021), m2 = texture(uNoise, p * .0043 + .3), m3 = texture(uNoise, p * .11);
        float des = smoothstep(150., 330., p.x - p.y * .45 + (m2.r - .5) * 130.), steep = 1. - N.y; float jit = (m3.r - .5) * .5 + (m3.b - .5) * .3;
        float wr = clamp(smoothstep(.35, .75, sp.r + jit * .8) + smoothstep(.13, .3, steep + jit * .1), 0., 1.), wp = smoothstep(.3, .75, sp.b + jit * .7) * (1. - smoothstep(.2, .4, steep)), wg = smoothstep(.28, .72, sp.g + jit) * (1. - wr) * (1. - wp), wd = des * (1. - wr) * (1. - wp) * (1. - wg), ws = max(0., 1. - wr - wp - wg - wd);
        vec2 dx = dFdx(p), dy = dFdy(p); vec3 c = vec3(0.), n = vec3(0.); float s = 1e-4; lay(p, 0., ws, dx, dy, c, n, s, 0.); lay(p, 1., wg, dx, dy, c, n, s, .06); lay(p, 3., wp, dx, dy, c, n, s, 0.); lay(p, 4., wd, dx, dy, c, n, s, 0.);
        float side = smoothstep(.12, .3, steep); if (side < .99) lay(p * .72, 2., wr * (1. - side), dx * .72, dy * .72, c, n, s, .03); c /= s; n /= s; vec3 W = vec3(n.x, 0., n.y);
        if (side > .01 && wr > .02) { vec3 a = pow(abs(N), vec3(3.)); a.y *= .35; a /= a.x + a.y + a.z; vec3 q = vWp * .42; vec3 cc = texture(tC, vec3(q.zy, 2.)).rgb * a.x + texture(tC, vec3(q.xy, 2.)).rgb * a.z + texture(tC, vec3(q.xz, 2.)).rgb * a.y; vec3 nx = texture(tN, vec3(q.zy, 2.)).xyz * 2. - 1., nzz = texture(tN, vec3(q.xy, 2.)).xyz * 2. - 1.; float k = side * wr; c = mix(c, cc, k); W = mix(W, vec3(0., nx.y, nx.x) * a.x + vec3(nzz.xy, 0.) * a.z, k); }
        c *= mix(.80, 1.22, m.r) * mix(.84, 1.16, m2.g); c = mix(c, c * vec3(1.05, .97, .84), smoothstep(.4, .7, m2.r)); c = mix(c, c * vec3(.86, .93, .72), smoothstep(.55, .8, m2.g) * wg * .7); float cav = smoothstep(.0, .55, n.z / 1.); gAO *= mix(1., .45 + .55 * cav, .8);
        diffuseColor.rgb = c; gWN = normalize(N + W * mix(1.1, .55, smoothstep(10., 70., dist))); gR = .97 - .12 * wp; }`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = gR;').replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix * vec4(gWN, 0.)).xyz);').replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularColor *= .3; material.specularF90 = .25;').replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= gAO; reflectedLight.indirectSpecular *= gAO; reflectedLight.directDiffuse *= mix(1., gAO, .35);'); }; return m;
  }
  private node(l: number, i: number, j: number) {
    const key = `${l},${i},${j}`, old = this.cache.get(key); if (old) return old; const Q = Ground.Q, st = 1 << l, n = this.f.n, h = this.f.h, c = this.f.c, w = Q + 3, p = new Float32Array(w * w * 3), up = new Int8Array(w * w * 3); let lo = 1e9, hi = -1e9;
    for (let b = -1, k = 0; b <= Q + 1; b++) for (let a = -1; a <= Q + 1; a++, k++) { const ca = Math.min(Q, Math.max(0, a)), cb = Math.min(Q, Math.max(0, b)), x = (i * Q + ca) * st, z = (j * Q + cb) * st, y = h[z * n + x]; const sk = ca !== a || cb !== b; p[k * 3] = x * c - HALF; p[k * 3 + 1] = sk ? y - .25 * st - .35 * st * (l > 0 ? 1 : .3) : y; p[k * 3 + 2] = z * c - HALF; up[k * 3 + 1] = 127; if (y < lo) lo = y; if (y > hi) hi = y; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(up, 3, true)); g.setIndex(this.idx); const s = Q * st * c / 2; g.boundingSphere = new THREE.Sphere(new THREE.Vector3((i * 2 + 1) * s - HALF, (lo + hi) / 2, (j * 2 + 1) * s - HALF), Math.hypot(s, s, (hi - lo) / 2 + st)); this.cache.set(key, g);
    if (this.cache.size > 260) for (const [k, v] of this.cache) if (!this.live.has(k) && k !== key) { v.dispose(); this.cache.delete(k); if (this.cache.size < 200) break; } return g;
  }
  /** picks finer pieces near the eye */
  update(eye: THREE.Vector3) {
    if (Math.hypot(eye.x - this.at.x, eye.z - this.at.z) < 3) return; this.at.copy(eye); const want = new Set<string>(), K = this.detail, go = (l: number, i: number, j: number) => {
      const s = Ground.Q * (1 << l) * this.f.c, x = i * s - HALF, z = j * s - HALF, d = Math.hypot(Math.max(x - eye.x, eye.x - x - s, 0), Math.max(z - eye.z, eye.z - z - s, 0)); if (l && d < s * .62 * K + (l === 1 ? 12 : 0)) { for (let k = 0; k < 4; k++) go(l - 1, i * 2 + (k & 1), j * 2 + (k >> 1)); return; }
      const key = `${l},${i},${j}`; want.add(key); if (!this.live.has(key)) { const m = new THREE.Mesh(this.node(l, i, j), this.mat); m.receiveShadow = true; m.castShadow = l === 0; m.matrixAutoUpdate = false; this.live.set(key, m); this.group.add(m); } };
    for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) go(4, i, j); for (const [k, m] of this.live) if (!want.has(k)) { this.group.remove(m); this.live.delete(k); }
  }
  /** hills past the edge of the map, rising to a ragged skyline */
  private far() {
    const f = this.f, per = 64, side = per * 4, rings = 18, p: number[] = [], c: number[] = [], ix: number[] = [], hash = (x: number, z: number) => { let v = 0, a = 1; for (const [s, q] of [[620, 1.3], [290, 4.1], [140, 2.2], [66, 5.7]] as const) { v += a * (Math.sin(x / s + q + 1.7 * Math.sin(z / s * .8 + q * 2)) * Math.cos(z / s * 1.1 - q)); a *= .5; } return v; };
    for (let r = 0; r <= rings; r++) { const s = 1 + Math.pow(r / rings, 2) * 3.8; for (let k = 0; k < side; k++) { const e = k / per | 0, t = (k % per) / per * 2 - 1, x = [t, 1, -t, -1][e] * HALF, z = [-1, t, 1, -t][e] * HALF, rd = HALF * s / Math.hypot(x, z), kr = Math.min(1, r / 9), X = x * (s + (rd - s) * kr), Z = z * (s + (rd - s) * kr), b = f.height(x, z), m = Math.min(1, r / 5), q = Math.hypot(X, Z), east = Math.min(1, Math.max(0, (X / q + .2)));
      const y = b * (1 - m) + m * (18 + hash(X, Z) * (16 + 52 * Math.min(1, (q - 480) / 1500)) + Math.min(1, (q - 480) / 2200) * (70 - 75 * east) - east * 20); p.push(X, r ? y - (r === 1 ? .5 : 0) : y - .05, Z); const v = .78 + .2 * hash(X * 3, Z * 3); c.push(.40 * v, .325 * v, .22 * v); } }
    for (let r = 0; r < rings; r++) for (let k = 0; k < side; k++) { const a = r * side + k, b = r * side + (k + 1) % side, d = a + side, e = b + side; ix.push(a, b, d, b, e, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.setIndex(ix); g.computeVertexNormals(); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: THREE.DoubleSide })); m.frustumCulled = false; return m;
  }
}
/** slope and hollow shading for every point, so far ground is lit as finely as near */
export function groundMap(f: Field) {
  const n = f.n, h = f.h, d = new Uint8Array(n * n * 4), at = (r: number, c: number) => h[(r < 0 ? 0 : r >= n ? n - 1 : r) * n + (c < 0 ? 0 : c >= n ? n - 1 : c)];
  for (let r = 0, i = 0; r < n; r++) for (let c = 0; c < n; c++, i += 4) { const y = h[r * n + c], gx = (at(r, c - 1) - at(r, c + 1)) / 1.5, gz = (at(r - 1, c) - at(r + 1, c)) / 1.5, l = Math.hypot(gx, 1, gz), k = (at(r, c - 3) + at(r, c + 3) + at(r - 3, c) + at(r + 3, c)) / 4 - y, k2 = (at(r, c - 9) + at(r, c + 9) + at(r - 9, c) + at(r + 9, c)) / 4 - y; d[i] = (gx / l * .5 + .5) * 255; d[i + 1] = (gz / l * .5 + .5) * 255; d[i + 2] = 255 * Math.min(1, Math.max(.35, .95 - k * .55 - k2 * .10)); d[i + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}
