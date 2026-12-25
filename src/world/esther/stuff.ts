import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { glb, picture } from '../fetch';
import { shared } from '../land/ground';
import { Mold } from '../jonah/mold';

// What Shushan is made of: glazed brick, coloured marble, cedar, gold, and white, green and blue hangings (Esther 1:6). Pictures from tools/world/shushan/paint.py, bulls from bulls.py.
export type P3 = [number, number, number]; export type P2 = [number, number];
const V = THREE.Vector3, PI = Math.PI; export const lerp = THREE.MathUtils.lerp, ss = THREE.MathUtils.smoothstep, clamp = THREE.MathUtils.clamp;
/** Rooms and open air are lit apart: what stands indoors gets its own share of sun and sky, whatever the light on the people just now (a phone throws no shadows). */
export const LIGHT = { uSunIn: { value: 1 }, uSunOut: { value: 1 }, uEnvIn: { value: 1 }, uEnvOut: { value: 1 }, uFill: { value: new THREE.Color(0, 0, 0) }, uAir: { value: 0 }, uTime: shared.uTime, uNoise: shared.uNoise };
type Std = THREE.MeshStandardMaterial;
const LIGHTS = () => THREE.ShaderChunk.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color *= SUNK;');
export function lit(m: Std, indoor: boolean, key: string, code = '', move = '') {
  m.onBeforeCompile = s => { Object.assign(s.uniforms, LIGHT); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform float uTime, uAir;').replace('#include <begin_vertex>', `#include <begin_vertex>\n { vec4 q = vec4(transformed, 1.);\n#ifdef USE_INSTANCING\n q = instanceMatrix * q;\n#endif\n vW = (modelMatrix * q).xyz; ${move} }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n#define SUNK ${indoor ? 'uSunIn' : 'uSunOut'}\nvarying vec3 vW; uniform float uSunIn, uSunOut, uEnvIn, uEnvOut, uTime; uniform vec3 uFill; uniform sampler2D uNoise;`).replace('#include <color_fragment>', `#include <color_fragment>\n${code}`).replace('#include <lights_fragment_begin>', LIGHTS()).replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>\n { float e_ = ${indoor ? 'uEnvIn' : 'uEnvOut'}; irradiance *= e_; iblIrradiance *= e_; radiance *= e_; ${indoor ? `irradiance += uFill * (.75 + .25 * normalize(vNormal).y);
#ifdef USE_COLOR
 { float o_ = clamp(max(vColor.r, max(vColor.g, vColor.b)) * 1.15, .25, 1.); iblIrradiance *= o_; irradiance *= o_; }
#endif` : ''}
 }`); };
  m.customProgramCacheKey = () => 'shushan-' + key + indoor; return m;
}
const GRAIN = '{ vec4 n = texture2D(uNoise, vW.xz * .23 + vW.y * .17), n2 = texture2D(uNoise, vW.zy * 1.3 + vW.x * .9); diffuseColor.rgb *= .80 + .30 * n.r + .14 * n2.g; }', DUST = '{ vec4 n = texture2D(uNoise, vW.xz * .06), n2 = texture2D(uNoise, vW.xz * .41); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.46, .345, .22) * (.75 + .5 * n2.r), smoothstep(.35, .75, n.r * .7 + n2.g * .35) * .75); }', WEAR = '{ float d = 1. - smoothstep(.0, 1.1, vW.y - 12. + .5 * texture2D(uNoise, vW.xz * .3 + vW.y * .2).r); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.86, .76, .62) , d * .55); diffuseColor.rgb *= .84 + .32 * texture2D(uNoise, (vW.xz + vW.y) * .13).g; }';
export type Kind = 'tile' | 'lion' | 'archer' | 'border' | 'pave' | 'slab' | 'dusty' | 'cloth' | 'carpet' | 'plaster' | 'mud' | 'earth' | 'wood' | 'stone' | 'plain' | 'gold' | 'silver' | 'fabric';
export type Mats = Awaited<ReturnType<typeof materials>>;
export async function materials(base: string, high: boolean) {
  const all: THREE.Texture[] = [], tex = async (n: string, colour = true) => { const t = await picture(`${base}world/${n}.webp`); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = high ? 8 : 3; t.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace; all.push(t); return t; }, T: Record<string, THREE.Texture> = {};
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), [, model] = await Promise.all([Promise.all(['tile', 'lion', 'archer', 'border', 'pave', 'slab', 'cloth', 'carpet'].map(async n => { T[n] = await tex('shushan/' + n); }).concat([['plaster', 'town/plaster'], ['earth', 'town/floor'], ['planks', 'town/planks']].map(async ([k, n]) => { T[k!] = await tex(n!); }))), glb(loader, `${base}world/things/shushan.glb`)]);
  const made = new Map<string, Std>(), bump = (t: THREE.Texture, k: number) => high ? { bumpMap: t, bumpScale: k } : {};
  const make = (k: Kind, inn: boolean): Std => {
    const o = { vertexColors: true }, S = (p: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial({ ...o, ...p });
    switch (k) {
      case 'tile': case 'lion': case 'archer': case 'border': return lit(S({ map: T[k]!, roughness: .34, ...bump(T[k]!, 1.2) }), inn, 'glaze');
      case 'pave': return lit(S({ map: T.pave!, roughness: .26 }), inn, 'pave'); case 'slab': return lit(S({ map: T.slab!, roughness: .24 }), inn, 'pave'); case 'dusty': return lit(S({ map: T.slab!, roughness: .95 }), inn, 'dusty', DUST);
      case 'cloth': return lit(S({ map: T.cloth!, roughness: .95, side: THREE.DoubleSide }), inn, 'cloth', '', 'float f_ = uv.y < .001 ? 0. : 1.; transformed += normal * sin(uTime * 1.1 + vW.x * 1.3 + vW.z * 1.7 + position.y * 1.2) * .035 * (1. - color.g * 0.) * uAir;'); case 'carpet': return lit(S({ map: T.carpet!, roughness: 1 }), inn, 'pave');
      case 'plaster': return lit(S({ map: T.plaster!, roughness: .95 }), inn, 'pave'); case 'mud': return lit(S({ map: T.plaster!, roughness: 1, color: 0xc9b294 }), inn, 'mud', WEAR); case 'earth': return lit(S({ map: T.earth!, roughness: 1 }), inn, 'earth', '{ vec4 n = texture2D(uNoise, vW.xz * .021), n2 = texture2D(uNoise, vW.xz * .17); diffuseColor.rgb *= .74 + .34 * n.r + .22 * n2.g; }');
      case 'wood': return lit(S({ map: T.planks!, roughness: .72 }), inn, 'pave'); case 'stone': case 'plain': return lit(S({ roughness: k === 'stone' ? .72 : .9 }), inn, 'grain', GRAIN); case 'fabric': return lit(S({ roughness: .96, side: THREE.DoubleSide }), inn, 'grain', GRAIN);
      case 'gold': return lit(S({ color: 0xffc566, metalness: .82, roughness: .34 }), inn, 'pave'); case 'silver': return lit(S({ color: 0xf0efe8, metalness: .82, roughness: .28 }), inn, 'pave');
    }
  };
  const get = (k: Kind, inn: boolean) => { const id = k + (inn ? '1' : '0'); let m = made.get(id); if (!m) made.set(id, m = make(k, inn)); return m; };
  const bull = (n: string) => { const m = model.scene.getObjectByName(n) as THREE.Mesh, g = new THREE.BufferGeometry(), p = m.geometry.getAttribute('position'), f = (a: THREE.BufferAttribute | THREE.InterleavedBufferAttribute, k: number, q = 3) => { const o = new Float32Array(a.count * q); for (let i = 0; i < a.count; i++) for (let c = 0; c < q; c++) o[i * q + c] = c < 3 ? a.getComponent(i, c) * k : 0; return new THREE.BufferAttribute(o, q); }; g.setAttribute('position', f(p, 1)); g.setAttribute('normal', f(m.geometry.getAttribute('normal'), 1)); g.setAttribute('color', m.geometry.getAttribute('color') ? f(m.geometry.getAttribute('color'), 1) : new THREE.BufferAttribute(new Float32Array(p.count * 3).fill(1), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(p.count * 2), 2)); g.setIndex(m.geometry.index); m.updateWorldMatrix(true, false); g.applyMatrix4(m.matrixWorld); return g; };
  return { get, bulls: bull('bulls'), far: bull('bulls_l'), tex: T, high, dispose() { for (const m of made.values()) m.dispose(); for (const t of all) t.dispose(); } };
}

/** Collects walls, floors and beams by what they are made of; one mesh for each at the end. */
export class Kit {
  private bags = new Map<string, { m: Mold; k: Kind; inn: boolean }>(); constructor(public M: Mats, public inn = false) {}
  at(k: Kind, inn = this.inn) { const id = k + inn; let b = this.bags.get(id); if (!b) this.bags.set(id, b = { m: new Mold(this.bags.size + 7), k, inn }); return b.m; }
  /** A wall seen from the side where `a` is on your left and `b` on your right; `per`: metres to one width and one height of the picture. Darker toward floor, ceiling and corners. */
  wall(k: Kind, a: P2, b: P2, y0: number, y1: number, per: P2 = [2, 2], o: { base?: number; u0?: number; flip?: boolean; ao?: number[]; tint?: number[]; inn?: boolean; lo?: number; hi?: number } = {}) {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.ceil(L / 1.1)), m = Math.max(1, Math.ceil((y1 - y0) / .9)), ao = o.ao ?? [.7, .8, .78], lo = o.lo ?? y0, hi = o.hi ?? y1, was = this.at(k, o.inn ?? this.inn), M = was; M.tint = o.tint ?? [1, 1, 1];
    M.grid(n, m, (u, v) => [lerp(a[0], b[0], u), lerp(y0, y1, v), lerp(a[1], b[1], u)], (u, v) => [(o.u0 ?? 0) + (o.flip ? -1 : 1) * u * L / per[0], (v * (y1 - y0) + (o.base ?? 0)) / per[1]], true, (u, v) => { const y = lerp(y0, y1, v), d = Math.min(u, 1 - u) * L; return lerp(ao[0]!, 1, ss(y - lo, 0, 1.1)) * lerp(ao[1]!, 1, ss(hi - y, 0, 1.2)) * lerp(ao[2]!, 1, ss(d, 0, 1)); }); return this;
  }
  /** the same, with an opening cut in it: from `u0` to `u1` metres along, up to `h` (from `l`) */
  holed(k: Kind, a: P2, b: P2, y0: number, y1: number, hole: [number, number, number, number], per: P2 = [2, 2], o: Parameters<Kit['wall']>[6] = {}) {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]), at = (d: number): P2 => [lerp(a[0], b[0], d / L), lerp(a[1], b[1], d / L)], [u0, u1, l, h] = hole, w = (d0: number, d1: number, p: number, q: number) => { if (d1 - d0 > .01 && q - p > .01) this.wall(k, at(d0), at(d1), p, q, per, { ...o, lo: o.lo ?? y0, hi: o.hi ?? y1, ao: [...(o.ao ?? [.7, .8]).slice(0, 2), 1], base: (o.base ?? 0) + p - y0, u0: (o.u0 ?? 0) + (o.flip ? -d0 : d0) / per[0] }); };
    w(0, u0, y0, y1); w(u1, L, y0, y1); w(u0, u1, Math.max(y0, h), y1); w(u0, u1, y0, Math.min(y1, l)); return this;
  }
  floor(k: Kind, x0: number, x1: number, z0: number, z1: number, y: number, per: P2 = [4, 4], o: { up?: boolean; tint?: number[]; inn?: boolean; edge?: number; step?: number; turn?: boolean } = {}) {
    const q = o.step ?? 1.5, n = Math.max(1, Math.ceil((x1 - x0) / q)), m = Math.max(1, Math.ceil((z1 - z0) / q)), M = this.at(k, o.inn ?? this.inn), e = o.edge ?? .7; M.tint = o.tint ?? [1, 1, 1];
    M.grid(n, m, (u, v) => [lerp(x0, x1, u), y, lerp(z0, z1, v)], (_u, _v, p) => o.turn ? [(p[2] - z0) / per[1], (p[0] - x0) / per[0]] : [(p[0] - x0) / per[0], (p[2] - z0) / per[1]], o.up === false, (u, v) => lerp(e, 1, ss(Math.min(Math.min(u, 1 - u) * (x1 - x0), Math.min(v, 1 - v) * (z1 - z0)), 0, 1.2))); return this;
  }
  box(k: Kind, w: number, h: number, d: number, at: P3, tint: number[] = [1, 1, 1], rot: P3 = [0, 0, 0], inn = this.inn) { const M = this.at(k, inn); M.tint = tint; M.box(w, h, d, at, rot); return this; }
  into(g: THREE.Object3D, cast = true) { for (const b of this.bags.values()) { const o = b.m.mesh(this.M.get(b.k, b.inn), b.k); o.castShadow = cast && this.M.high && !/pave|slab|earth|dusty|carpet/.test(b.k); g.add(o); } return g; }
}
/** many of one thing, each where it is put */
export function many(g: THREE.BufferGeometry, m: THREE.Material, at: [number, number, number, number?, number?][], shadow = true) { const o = new THREE.InstancedMesh(g, m, at.length), q = new THREE.Matrix4(), e = new THREE.Quaternion(), up = new V(0, 1, 0); at.forEach(([x, y, z, yaw = 0, s = 1], i) => o.setMatrixAt(i, q.compose(new V(x, y, z), e.setFromAxisAngle(up, yaw), new V(s, s, s)))); o.instanceMatrix.needsUpdate = true; o.castShadow = o.receiveShadow = shadow; o.computeBoundingSphere(); return o; }

/** A column as they stood at Susa: a bell for a foot, a slim fluted shaft, a neck of leaves and scrolls, two bulls under the beam. */
export function column(M: Mats, h: number, r: number, far = !M.high, paint = true) {
  const m = new Mold(3), s = r * 2.05, top = h - s * .90, neck = r * 3.0, n = far ? 28 : 64, fl = far ? 14 : 16, P = [.60, .565, .50], C = paint ? { a: [.13, .30, .32], b: [.62, .43, .15], c: [.42, .12, .09] } : { a: P, b: P, c: P }; m.tint = P;
  const ring = (prof: [number, number][], k = far ? 14 : 28) => { m.grid(k, prof.length - 1, (u, v) => { const q = prof[Math.round(v * (prof.length - 1))]!, a = u * PI * 2; return [Math.cos(a) * q[0], q[1], Math.sin(a) * q[0]]; }, (u, v) => [u, v], false, (_u, v) => .82 + .18 * v); };
  const b = r * 1.15; m.box(r * 3.1, r * .26, r * 3.1, [0, r * .13, 0]); ring([[r * 1.50, r * .26], [r * 1.52, r * .45], [r * 1.42, r * .75], [r * 1.20, r * 1.0], [r * 1.12, b]]); m.tint = C.b; ring([[r * 1.12, b], [r * 1.22, b + r * .07], [r * 1.22, b + r * .17], [r * 1.05, b + r * .24]]); m.tint = P;
  const y0 = b + r * .22, y1 = top - neck; m.grid(n, far ? 2 : 4, (u, v) => { const a = u * PI * 2, f = Math.abs(Math.cos(a * fl / 2)), q = r * (1 - .15 * v) * (1 - (far ? .07 : .085) * f * f); return [Math.cos(a) * q, lerp(y0, y1, v), Math.sin(a) * q]; }, (u, v) => [u, v], false, u => .72 + .30 * (1 - Math.abs(Math.cos(u * PI * fl))));
  const q = r * .85; m.tint = C.b; ring([[q, y1], [q * 1.22, y1 + r * .08], [q * 1.22, y1 + r * .16], [q, y1 + r * .24]]); m.tint = C.a; ring([[q * .98, y1 + r * .24], [q * 1.06, y1 + r * .55], [q * 1.38, y1 + r * .95], [q * 1.44, y1 + r * 1.02], [q * 1.05, y1 + r * 1.08]]); m.tint = C.b; ring([[q * 1.05, y1 + r * 1.08], [q * 1.35, y1 + r * 1.30], [q * 1.22, y1 + r * 1.55], [q * .9, y1 + r * 1.62]]);
  m.tint = P; m.box(r * 1.15, neck - r * 1.55, r * 1.15, [0, (y1 + r * 1.55 + top) / 2, 0]); for (const sx of [1, -1]) for (const y of [y1 + r * 1.95, top - r * .42]) for (const [dx, dz] of [[1, 0], [0, 1]] as const) { m.tint = C.c; const c: P3 = [dx * sx * r * .78, y, dz * sx * r * .78], e = r * .46; m.tube([[c[0] - dz * e, c[1], c[2] - dx * e], [c[0] + dz * e, c[1], c[2] + dx * e]], r * .34, r * .34, far ? 7 : 14); m.tint = C.b; if (!far) m.tube([[c[0] - dz * e * 1.05, c[1], c[2] - dx * e * 1.05], [c[0] + dz * e * 1.05, c[1], c[2] + dx * e * 1.05]], r * .13, r * .13, 8); }
  const g = m.geometry(); g.deleteAttribute('sway'); const u = (far ? M.far : M.bulls).clone().scale(s, s, s).translate(0, top, 0), c = u.getAttribute('color') as THREE.BufferAttribute, p = u.getAttribute('position'); for (let i = 0; i < c.count; i++) { const k = c.getX(i) * .92, x = Math.abs(p.getX(i)) / s, y = (p.getY(i) - top) / s, horn = y > 1.04, col = paint && horn ? [.72, .52, .20] : paint && y > .36 && y < .5 && x < .55 ? [.60, .55, .47] : [.64, .60, .53]; c.setXYZ(i, col[0]! * k, col[1]! * k, col[2]! * k); }
  const o = mergeGeometries([g, u])!; o.computeBoundingSphere(); return o;
}
/** stepped battlements, one every metre and a half */
export function merlon(M: Mats) { const m = new Mold(9); m.tint = [.40, .32, .225]; for (const [w, y] of [[1.12, .16], [.80, .48], [.44, .80]] as const) m.box(w, .32, .46, [0, y, 0]); const g = m.geometry(); void M; return g; }
/** a hanging `w` wide and `h` high, gathered on its cords; its top at 0 */
export function hanging(w: number, h: number, high: boolean, drawn = 0) { const m = new Mold(4), nu = high ? 40 : 20, folds = Math.round(w / .34); m.tint = [1, 1, 1]; m.grid(nu, high ? 10 : 6, (u, v) => { const y = -h * v, k = 1 - drawn * Math.sin(Math.min(1, v * 1.6) * PI) * .55, x = (u - .5) * w * k, sag = Math.abs(Math.sin(u * PI * Math.round(w / .8))) * .10 * (1 - v); return [x, y - .10 + sag, Math.sin(u * PI * 2 * folds) * (.035 + .055 * v)]; }, (u, v) => [u * w / 1.0, 1 - v * h / 1.0], false, (u, v) => .80 + .20 * Math.sin(u * PI * 2 * folds + .6) - .12 * (1 - v)); const g = m.geometry(); g.deleteAttribute('sway'); return g; }
export { Mold };
