import * as THREE from 'three';
import { take } from '../fetch';

// Hundreds of men and camels seen from some way off. Every attitude was written down beforehand (tools/world/things/men.mjs); the graphics chip looks up where each point belongs, so a whole army is a handful of draws.
type Look = { id: string; points: number; frames: string[]; lods: [number, number][]; flame: number[][] | null; index: [number, number]; colour: [number, number]; tex: [number, number] };
export const CARRY = { torch: 1, horn: 2, jar: 4, spear: 8 };
/** the same places in men_elah.bin.gz */
export const SOLDIER = { crest: 2, shield: 4, spear: 8 };
export interface Man {
  look: number; x: number; y: number; z: number; yaw: number; size: number; tint: [number, number, number]; clip: string; seed: number; parts: number;
  /** warm light on him: where from, in his own space (he looks along -z), and how strong; a torch in his hand sets it by itself */ lit?: [number, number, number, number];
  /** places to go, one after another */ path?: [number, number][]; speed?: number; then?: string; wait?: number; hide?: boolean; flame?: { pos: THREE.Vector3 } | null; now?: number;
}
const SHADE = /* glsl */`attribute float aV; attribute vec4 aC, iF, iL; attribute vec3 iC; uniform highp usampler2D tM; uniform int uN; varying vec3 vCol, vWarm;
  void frame(float f, out vec3 p, out vec3 n) { int i = int(f + .5) * uN + int(aV + .5); uvec4 t = texelFetch(tM, ivec2(i & 1023, i >> 10), 0); p = vec3(t.xyz) / 65535. * 6. - 2.; vec2 o = vec2(float(t.w & 255u), float(t.w >> 8)) / 255. * 2. - 1.; n = vec3(o, 1. - abs(o.x) - abs(o.y)); if (n.z < 0.) n.xy = (1. - abs(n.yx)) * vec2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.); n = normalize(n); }
  vec3 mP, mN; void man() { vec3 a, b, na, nb; frame(iF.x, a, na); frame(iF.y, b, nb); mP = mix(a, b, iF.z); mN = normalize(mix(na, nb, iF.z)); int k = int(aC.a * 255. + .5); if (k > 0 && k < 16 && (int(iF.w + .5) & k) == 0) mP = vec3(0., -.3, 0.); }`;
function dress(m: THREE.Material, tex: THREE.Texture, points: number, plain = false) {
  m.onBeforeCompile = s => { s.uniforms.tM = { value: tex }; s.uniforms.uN = { value: points };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + SHADE).replace('#include <begin_vertex>', plain ? 'man(); vec3 transformed = mP;' : 'vec3 transformed = mP;').replace('#include <beginnormal_vertex>', 'man(); vec3 objectNormal = mN;');
    if (plain) return; s.vertexShader = s.vertexShader.replace('#include <fog_vertex>', `#include <fog_vertex>\n vCol = aC.rgb * aC.rgb * (aC.a > .4 ? vec3(1.) : iC); { vec3 d = iL.xyz - mP; float r = dot(d, d); vWarm = vec3(1., .50, .19) * iL.w * (max(dot(mN, d) / sqrt(r), 0.) * .88 + .12) / (r + .35); }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vCol, vWarm;').replace('#include <color_fragment>', 'diffuseColor.rgb *= vCol;').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += diffuseColor.rgb * vWarm;').replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularColor *= .3; material.specularF90 = .2;'); };
  m.customProgramCacheKey = () => 'men2' + plain; return m;
}
type Lot = { mesh: THREE.InstancedMesh; f: THREE.InstancedBufferAttribute; l: THREE.InstancedBufferAttribute; c: THREE.InstancedBufferAttribute; n: number };
const CAP = [70, 260, 900];
/** wool as it comes off the sheep: cream, brown, grey, a little dull red and blue */
const DYE = [[1, 1.04, 1.18], [1.05, 1.02, 1], [.72, .70, .72], [.66, .56, .50], [.86, .90, 1.02], [.95, .98, 1.12], [.90, .66, .60], [.66, .74, .92]];
export async function loadMen(base: string, name = 'men') { const z = new Uint8Array(await take(base + `world/things/${name}.bin.gz`)), raw = z[0] === 31 && z[1] === 139 ? await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : z.buffer.slice(z.byteOffset, z.byteOffset + z.byteLength), n = new DataView(raw).getUint32(0, true); return { head: JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, n))) as { looks: Look[] }, raw, at: 4 + n }; }
export class Men {
  group = new THREE.Group(); all: Man[] = []; private lots: Lot[][] = []; private tex: THREE.Texture[] = []; looks: Look[]; private clips: Record<string, number[]>[] = []; private patch: THREE.InstancedMesh; ids: string[]; far: number[];
  constructor(file: Awaited<ReturnType<typeof loadMen>>, private height: (x: number, z: number) => number, private high: boolean) {
    this.looks = file.head.looks; this.ids = this.looks.map(l => l.id); this.group.name = 'men'; this.far = high ? [11, 42] : [4.5, 15];
    for (const L of this.looks) {
      const ix = new Uint16Array(file.raw, file.at + L.index[0], L.index[1]), col = new Uint8Array(file.raw, file.at + L.colour[0], L.colour[1]), px = new Uint16Array(file.raw, file.at + L.tex[0], L.tex[1]), t = new THREE.DataTexture(px, 1024, px.length / 4096, THREE.RGBAIntegerFormat, THREE.UnsignedShortType); t.internalFormat = 'RGBA16UI'; t.needsUpdate = true; this.tex.push(t);
      const clip: Record<string, number[]> = {}; L.frames.forEach((f, i) => (clip[f] ??= []).push(i)); this.clips.push(clip); const vid = new Float32Array(L.points).map((_, i) => i), aV = new THREE.BufferAttribute(vid, 1), aC = new THREE.BufferAttribute(col, 4, true), pos = new THREE.BufferAttribute(new Float32Array(L.points * 3), 3), index = new THREE.BufferAttribute(ix, 1);
      const mat = dress(new THREE.MeshStandardMaterial({ roughness: .95 }), t, L.points), deep = dress(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), t, L.points, true);
      this.lots.push(L.lods.map(([from, count], l) => {
        const G = new THREE.BufferGeometry(), cap = CAP[l]; G.setIndex(index); G.setDrawRange(from, count); G.setAttribute('position', pos); G.setAttribute('normal', pos); G.setAttribute('aV', aV); G.setAttribute('aC', aC); const at = (k: number, n: string) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(cap * k), k); a.setUsage(THREE.DynamicDrawUsage); G.setAttribute(n, a); return a; }, f = at(4, 'iF'), q = at(4, 'iL'), c = at(3, 'iC');
        const M = new THREE.InstancedMesh(G, mat, cap); M.instanceMatrix.setUsage(THREE.DynamicDrawUsage); M.frustumCulled = false; M.count = 0; M.castShadow = high && l < 2; M.receiveShadow = high; M.customDepthMaterial = deep; this.group.add(M);
        // shadows come from a plainer body, and a lamp's six-sided shadow only from the nearest men
        if (M.castShadow) { let was = 0; M.onBeforeShadow = (_r, _o, _c, eye) => { was = M.count; const lamp = (eye as THREE.PerspectiveCamera).isPerspectiveCamera, k = L.lods[l || lamp ? 2 : 1]; G.setDrawRange(...k); if (lamp && l) M.count = 0; }; M.onAfterShadow = () => { M.count = was; G.setDrawRange(from, count); }; } return { mesh: M, f, l: q, c, n: 0 };
      }));
    }
    const cv = document.createElement('canvas'); cv.width = cv.height = 64; const x = cv.getContext('2d')!, g = x.createRadialGradient(32, 32, 0, 32, 32, 32); for (let i = 0; i <= 8; i++) g.addColorStop(i / 8, `rgba(0,0,0,${.55 * (1 - i / 8) ** 1.4})`); x.fillStyle = g; x.fillRect(0, 0, 64, 64);
    this.patch = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cv), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6, color: 0 }), 220); this.patch.frustumCulled = false; this.patch.count = 0; this.patch.renderOrder = 1; this.group.add(this.patch);
  }
  clear() { this.all.length = 0; }
  add(m: Partial<Man> & { x: number; z: number }): Man { const k = Math.random, s = .62 + k() * .5, dye = DYE[Math.floor(k() * DYE.length)], o: Man = { look: 0, y: this.height(m.x, m.z), yaw: 0, size: .95 + k() * .1, tint: [s * dye[0], s * dye[1], s * dye[2]], clip: 'stand', seed: k(), parts: 0, ...m }; this.all.push(o); return o; }
  /** where the fire of his torch is */
  tip(m: Man, out: THREE.Vector3) { const F = this.looks[m.look].flame!, c = this.clips[m.look][m.clip] ?? [0], p = F[c[0]], s = Math.sin(m.yaw), k = Math.cos(m.yaw); return out.set(m.x + (p[0] * k + p[2] * s) * m.size, m.y + p[1] * m.size, m.z + (-p[0] * s + p[2] * k) * m.size); }
  private M = new THREE.Matrix4(); private q = new THREE.Quaternion(); private p = new THREE.Vector3(); private s = new THREE.Vector3(); private fr = new THREE.Frustum(); private ball = new THREE.Sphere(); private up = new THREE.Vector3(0, 1, 0); private n = new THREE.Vector3(); private q2 = new THREE.Quaternion(); private tick = 0;
  update(dt: number, t: number, cam: THREE.Camera, eye: THREE.Vector3) {
    this.tick++; this.fr.setFromProjectionMatrix(this.M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse.copy(cam.matrixWorld).invert())); for (const L of this.lots) for (const l of L) l.n = 0; let np = 0;
    this.all.forEach((m, i) => {
      if (m.wait && m.wait > 0) m.wait -= dt; else if (m.path?.length) {
        const [gx, gz] = m.path[0], dx = gx - m.x, dz = gz - m.z, d = Math.hypot(dx, dz), v = m.speed ?? 1.2; if (d < .4) { m.path.shift(); if (!m.path.length) { m.clip = m.then ?? 'stand'; if (m.then === 'gone') m.hide = true; } }
        else { const y = Math.atan2(-dx, -dz), off = Math.atan2(Math.sin(y - m.yaw), Math.cos(y - m.yaw)); m.yaw += off * Math.min(1, dt * 5); m.x += dx / d * v * dt; m.z += dz / d * v * dt; m.clip = v > 2.2 ? 'run' : 'walk'; if ((this.tick + i) % 3 === 0) m.y = this.height(m.x, m.z); }
      }
      if (m.hide) return; const d = Math.hypot(m.x - eye.x, m.y + 1 - eye.y, m.z - eye.z), camel = this.looks[m.look].id === 'camel'; this.ball.center.set(m.x, m.y + 1, m.z); this.ball.radius = camel ? 2.4 : 1.8; if (d > 330 || !this.fr.intersectsSphere(this.ball) && d > 14) return;
      const lod = d < this.far[0] ? 0 : d < this.far[1] * (camel ? 1.3 : 1) ? 1 : 2, C = this.clips[m.look], c = C[m.clip] ?? C.stand; let a = c[0], b = a, k = 0;
      if (c.length > 2) { const stride = camel ? 1 / (m.clip === 'run' ? 1.05 : 1.7) : 1 / Math.min(1.4, Math.max(.72, 1.32 - .2 * (m.speed ?? 1.2))), f = ((t * stride + m.seed) % 1) * c.length, j = Math.floor(f); a = c[j % c.length]; b = c[(j + 1) % c.length]; k = f - j; }
      else if (c.length === 2) { const w = m.clip === 'lap' ? 2.3 : m.clip === 'drink' ? 2.4 : 1, u = .5 + .5 * Math.sin(t * w * (.85 + .3 * m.seed) + m.seed * 40); a = c[0]; b = c[1]; k = u * u * (3 - 2 * u); }
      const lot = this.lots[m.look][lod], n = lot.n; if (n >= CAP[lod]) return; lot.n++; this.q.setFromAxisAngle(this.up, m.yaw); this.M.compose(this.p.set(m.x, m.y, m.z), this.q, this.s.setScalar(m.size)); lot.mesh.setMatrixAt(n, this.M); lot.f.setXYZW(n, a, b, k, m.parts); lot.c.setXYZ(n, ...m.tint);
      if (m.parts & 1) { const F = this.looks[m.look].flame![a], w = 7 * (1 + .10 * Math.sin(t * 9 + m.seed * 50) + .07 * Math.sin(t * 23 + m.seed * 90)); lot.l.setXYZW(n, F[0], F[1], F[2], w); } else if (m.lit) lot.l.setXYZW(n, m.lit[0], m.lit[1], m.lit[2], m.lit[3] * (1 + .12 * Math.sin(t * 8 + m.x) + .08 * Math.sin(t * 19 + m.x * 3))); else lot.l.setXYZW(n, 0, 3, 0, 0);
      if (d < 42 && np < 220) { const h = this.height, e = .35; this.n.set(h(m.x - e, m.z) - h(m.x + e, m.z), e * 2, h(m.x, m.z - e) - h(m.x, m.z + e)).normalize(); this.q2.setFromUnitVectors(this.up, this.n).multiply(this.q); const w = camel ? 2.2 : /sit|bow|drink|lap/.test(m.clip) ? 1.3 : m.clip === 'lie' ? 1.7 : .95; this.p.y += .015; this.patch.setMatrixAt(np++, this.M.compose(this.p, this.q2, this.s.set(w * (camel ? .6 : 1), 1, w * (camel ? 1.6 : 1)))); }
    });
    for (const L of this.lots) for (const l of L) { l.mesh.count = l.n; l.mesh.visible = l.n > 0; if (l.n) l.mesh.instanceMatrix.needsUpdate = l.f.needsUpdate = l.l.needsUpdate = l.c.needsUpdate = true; } this.patch.count = np; this.patch.visible = np > 0; this.patch.instanceMatrix.needsUpdate = true;
  }
  dispose() { this.group.removeFromParent(); this.tex.forEach(t => t.dispose()); for (const L of this.lots) { L.forEach(l => { l.mesh.geometry.dispose(); l.mesh.dispose(); }); (L[0].mesh.material as THREE.Material).dispose(); L[0].mesh.customDepthMaterial?.dispose(); } this.patch.geometry.dispose(); (this.patch.material as THREE.MeshBasicMaterial).map?.dispose(); (this.patch.material as THREE.Material).dispose(); this.patch.dispose(); }
}
