import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { shared } from '../land/ground';

// The tents of Midian: black goat hair on poles, one model drawn a few hundred times, plainer the farther off.
export const rng = (s: number) => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export type Tent = { x: number; z: number; yaw: number; size: number; fire: THREE.Vector3 | null; /** 0 stands, 1 lies flat */ fall: number; falling: number; warm: number; tint: number };
type Hgt = (x: number, z: number) => number;
/** everything under `o` as one plain geometry */
function flat(o: THREE.Object3D) {
  o.updateMatrixWorld(true); const inv = o.matrixWorld.clone().invert(), gs: THREE.BufferGeometry[] = []; o.traverse(n => { const m = n as THREE.Mesh; if (!m.isMesh) return; const s = m.geometry, g = new THREE.BufferGeometry(), M = inv.clone().multiply(m.matrixWorld); for (const [k, size] of [['position', 3], ['normal', 3], ['uv', 2], ['color', 3]] as const) { const a = s.getAttribute(k), out = new Float32Array(s.getAttribute('position').count * size).fill(k === 'color' ? 1 : 0); if (a) for (let i = 0; i < a.count; i++) for (let j = 0; j < size; j++) out[i * size + j] = a.getComponent(i, j); g.setAttribute(k, new THREE.BufferAttribute(out, size)); } g.setIndex(s.index ? Array.from(s.index.array) : null); g.applyMatrix4(M); gs.push(g); }); return mergeGeometries(gs)!;
}
/** goat hair: coarse threads in long strips sewn edge to edge */
function hair() {
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d')!, R = rng(5); g.fillStyle = '#808080'; g.fillRect(0, 0, 256, 256); for (let y = 0; y < 64; y++) { const v = 96 + R() * 60 | 0; g.fillStyle = `rgba(${v},${v},${v},.55)`; g.fillRect(0, y * 4, 256, 3); } for (let i = 0; i < 2600; i++) { const v = R() < .5 ? 50 + R() * 40 : 170 + R() * 60; g.strokeStyle = `rgba(${v | 0},${v | 0},${v | 0},.35)`; g.lineWidth = .8; const x = R() * 256, y = R() * 256; g.beginPath(); g.moveTo(x, y); g.lineTo(x + 4 + R() * 12, y + (R() - .5) * 3); g.stroke(); } g.fillStyle = 'rgba(30,30,30,.7)'; g.fillRect(0, 0, 256, 3);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}
export const NEAR: [number, number] = [-160, -262];
export class Camp {
  group = new THREE.Group(); tents: Tent[] = []; private lods: THREE.InstancedMesh[] = []; private w: THREE.InstancedBufferAttribute[] = []; private far: number[]; private mat: THREE.MeshStandardMaterial; private map = hair(); private wait = 0; private last = new THREE.Vector3(1e9, 0, 0); night = 0; tangle: THREE.Mesh | null = null;
  constructor(model: THREE.Object3D, private h: Hgt, high: boolean, free: (x: number, z: number, r: number) => boolean) {
    const R = rng(11); this.group.name = 'camp'; this.far = high ? [26, 80] : [14, 48];
    this.tents.push({ x: NEAR[0], z: NEAR[1], yaw: Math.PI / 2, size: 1, fire: null, fall: 0, falling: 0, warm: 0, tint: 1 });
    for (let gz = -345; gz <= -196; gz += 11.5) for (let gx = -176; gx <= -18; gx += 11.5) {
      const x = gx + (R() - .5) * 6, z = gz + (R() - .5) * 6, lump = Math.sin(x * .061 + 1.7) * Math.cos(z * .057 + .6) + .45 * Math.sin(x * .13 + z * .11), y = h(x, z), e = 4, sl = Math.hypot(h(x + e, z) - h(x - e, z), h(x, z + e) - h(x, z - e)) / (2 * e); const yaw = Math.PI / 2 * Math.round(R() * 4) * .35 + (R() - .5) * 1.5, size = .82 + R() * .5, fire = R() < .5, s = R();
      if (lump < -.52 || sl > .23 || y > 33.5 || Math.hypot(x - NEAR[0], z - NEAR[1]) < 15 || x < -150 && Math.abs(z + 264) < 15 || !free(x, z, 5)) continue;
      const f = new THREE.Vector3(x + Math.sin(yaw) * 6.2 * size, 0, z + Math.cos(yaw) * 6.2 * size); f.y = h(f.x, f.z); this.tents.push({ x, z, yaw, size, fire: fire ? f : null, fall: 0, falling: 0, warm: fire ? .8 + s * .5 : 0, tint: .75 + s * .6 });
    }
    this.mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: THREE.DoubleSide, map: this.map, bumpMap: this.map, bumpScale: 2 }); this.map.repeat.set(.9, .9);
    this.mat.onBeforeCompile = s => { s.uniforms.uTime = shared.uTime; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 iW; varying vec3 vWarm; uniform float uTime;').replace('#include <begin_vertex>', '#include <begin_vertex>\n { vec3 d = vec3(0., .55, 6.2) - position; float r = dot(d, d), n = abs(dot(normal, d)) / sqrt(r); vWarm = vec3(1., .47, .17) * iW.x * 30. * (n * .8 + .2) / (r + 2.) * (1. + .16 * sin(uTime * 7. + iW.y * 50.) + .10 * sin(uTime * 17. + iW.y * 90.)); }');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWarm;').replace('#include <map_fragment>', '{ float q = texture2D(map, vMapUv).r; diffuseColor.rgb *= .55 + .9 * q; }').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += diffuseColor.rgb * vWarm;').replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularColor *= .2;'); };
    this.mat.customProgramCacheKey = () => 'tent1';
    for (let l = 0; l < 3; l++) { const g = flat(model.getObjectByName('tent' + l)!), cap = [14, 70, this.tents.length][l], a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iW', a); const m = new THREE.InstancedMesh(g, this.mat, cap); m.frustumCulled = false; m.count = 0; m.castShadow = high && l < 2; m.receiveShadow = high; m.setColorAt(0, new THREE.Color(1, 1, 1)); if (l === 1 && high) { let was = 0; m.onBeforeShadow = (_r, _o, _c, eye) => { was = m.count; if ((eye as THREE.PerspectiveCamera).isPerspectiveCamera) m.count = 0; }; m.onAfterShadow = () => { m.count = was; }; } this.lods.push(m); this.w.push(a); this.group.add(m); }
    const T = this.tents[0], f = new THREE.Mesh(flat(model.getObjectByName('fallen')!), this.mat); f.geometry.setAttribute('iW', new THREE.BufferAttribute(new Float32Array(f.geometry.getAttribute('position').count * 4), 4)); f.position.set(T.x, h(T.x, T.z), T.z); f.quaternion.copy(this.lie(T)); f.visible = false; f.castShadow = f.receiveShadow = high; this.tangle = f; this.group.add(f);
  }
  private M = new THREE.Matrix4(); private q = new THREE.Quaternion(); private p = new THREE.Vector3(); private s = new THREE.Vector3(); private n = new THREE.Vector3(); private up = new THREE.Vector3(0, 1, 0); private c = new THREE.Color(); private fr = new THREE.Frustum(); private b = new THREE.Sphere();
  private lie(t: Tent) { const h = this.h, e = 3; this.n.set(h(t.x - e, t.z) - h(t.x + e, t.z), 2 * e, h(t.x, t.z - e) - h(t.x, t.z + e)).normalize(); return this.q.setFromUnitVectors(this.up, this.n).multiply(new THREE.Quaternion().setFromAxisAngle(this.up, t.yaw)); }
  /** the tent you listened at lies overturned */
  flat(on: boolean) { if (this.tangle) this.tangle.visible = on; this.last.x = 1e9; }
  touch() { this.last.x = 1e9; }
  update(dt: number, eye: THREE.Vector3, cam: THREE.Camera) {
    let live = false; for (const t of this.tents) if (t.falling && t.fall < 1) { t.fall = Math.min(1, t.fall + dt * t.falling); live = true; } this.wait -= dt; const turned = cam.matrixWorld.elements; const sig = turned[8] * 3 + turned[10] * 5; if (!live && this.wait > 0 && eye.distanceTo(this.last) < 1.5 && Math.abs(sig - this.sig) < .15) return; this.sig = sig; this.wait = .5; this.last.copy(eye);
    this.fr.setFromProjectionMatrix(this.M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const n = [0, 0, 0]; this.tents.forEach((t, i) => {
      if (!i && this.tangle?.visible) return; const d = Math.hypot(t.x - eye.x, t.z - eye.z), y = this.h(t.x, t.z); this.b.center.set(t.x, y + 1, t.z); this.b.radius = 9; if (d > 30 && !this.fr.intersectsSphere(this.b)) return; let l = d < this.far[0] ? 0 : d < this.far[1] ? 1 : 2; while (n[l] >= this.lods[l].instanceMatrix.count) l++; if (l > 2) return;
      const f = t.fall * t.fall * (3 - 2 * t.fall); this.lie(t); this.M.compose(this.p.set(t.x, y - .02, t.z), this.q, this.s.set(t.size * (1 + .12 * f), t.size * (1 - .86 * f), t.size * (1 + .10 * f))); this.lods[l].setMatrixAt(n[l], this.M); this.lods[l].setColorAt(n[l], this.c.setRGB(t.tint, t.tint * .97, t.tint * .92)); this.w[l].setXYZW(n[l]++, this.night * t.warm, (i * .618) % 1, 0, 0);
    });
    this.lods.forEach((m, l) => { m.count = n[l]; m.visible = n[l] > 0; m.instanceMatrix.needsUpdate = true; m.instanceColor!.needsUpdate = true; this.w[l].needsUpdate = true; });
  }
  private sig = 0;
  dispose() { this.group.removeFromParent(); for (const m of [...this.lods, this.tangle!]) { m.geometry.dispose(); (m as THREE.InstancedMesh).dispose?.(); } this.mat.dispose(); this.map.dispose(); }
}
