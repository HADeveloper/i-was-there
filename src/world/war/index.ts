import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import './poses';
import { glb } from '../fetch';
import type { World } from '../engine';
import type { Light, Person } from '../types';
import { Camp, NEAR, rng } from './camp';
import { Flames, type Flame } from './flames';
import { hold, type Kind } from './hold';
import { CARRY, loadMen, Men, type Man } from './men';
import { LEVEL, spring } from './spring';
import { rockMaterial } from '../land/ground';

// Gideon's night: the host in the valley, the spring, the hundred beside you and the two hundred across, and what you hold in your hands. A shot of the staging names a phase (`"war": "dark"`); everything a phase needs is set up here.
type Model = 'jar' | 'jar1' | 'horn' | 'horn1' | 'torch' | 'torch1' | 'spear' | 'shield';
type Shard = { o: THREE.Object3D; v: THREE.Vector3; w: THREE.Vector3; t: number };
type Lit = Man & { delay?: number; mouth?: Flame };
const E = -Math.PI / 2, W = Math.PI / 2, N = 0, S = Math.PI, YOU: [number, number] = [-206, -262], POOL: [number, number] = [-234.4, -215];
/** a fieldstone with a flat top */
const boulder = () => { const g = new THREE.SphereGeometry(1, 22, 14), p = g.getAttribute('position'), v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const k = 1 + .10 * Math.sin(v.x * 3.1 + 1) * Math.cos(v.z * 2.7) + .05 * Math.sin(v.y * 7 + v.x * 6); p.setXYZ(i, v.x * k, Math.min(v.y * k, .72 + .04 * Math.sin(v.x * 5)), v.z * k); } g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(p.count * 3).fill(1), 3)); g.computeVertexNormals(); return g; };
export type War = Awaited<ReturnType<typeof createWar>>;
export async function createWar(w: World) {
  const base = './', high = w.quality !== 'low', h = (x: number, z: number) => w.land.height(x, z), much = high ? 1 : .55, [model, file] = await Promise.all([glb(new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), base + 'world/things/war.glb').then(g => g.scene), loadMen(base), w.things?.need?.(['prop:staff', 'prop:loaf'])]);
  const free = (x: number, z: number, r: number) => !w.land.solids.some(s => Math.hypot(s.x - x, s.z - z) < r), root = new THREE.Group(), men = new Men(file, h, high), camp = new Camp(model, h, high, free), flames = new Flames(h), pool = spring(h, (w.land as unknown as { sky?: Parameters<typeof spring>[1] }).sky), L = (id: string) => men.ids.indexOf(id), MAN = ['man_a', 'man_b', 'traveller_a'].map(L), CAMEL = L('camel');
  w.town.group.visible = false; root.name = 'war';       // Bethlehem is not built yet: this is a thousand years before
  root.add(men.group, camp.group, flames.group, pool.mesh); w.scene.add(root); model.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = false; m.receiveShadow = high; } });
  const copy = (k: Model) => { const o = model.getObjectByName(k)!.clone(); o.position.set(0, 0, 0); return o; }, at = (x: number, z: number, y = 0) => new THREE.Vector3(x, h(x, z) + y, z);
  let phase = '', R = rng(1), t = 0, low = false, fires: Flame[] = [], ours: Lit[] = [], theirs: Man[] = [], guard: Man | null = null, clock = 0;
  const pick = <T>(a: T[]) => a[Math.floor(R() * a.length)], look = (a: [number, number], b: [number, number]) => Math.atan2(a[0] - b[0], a[1] - b[1]);
  const clear = () => { men.clear(); flames.clear(); fires = []; ours = []; theirs = []; guard = null; camp.flat(false); for (const c of camp.tents) { c.fall = c.falling = 0; } camp.night = 0; for (const a of worn.values()) if (a.flame) { a.flame.gone = false; flames.all.push(a.flame); } if (mine) { mine.gone = false; flames.all.push(mine); } };

  // Crowds --------------------------------------------------------------------------------------------------
  /** men sitting and standing round a fire */
  const ring = (x: number, z: number, n: number, clips: string[], list: Man[], warm: number, r0 = 1.5) => { for (let i = 0; i < n; i++) { const a = i / n * 6.283 + R() * .7, r = r0 + R() * .8, px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r; list.push(men.add({ look: pick(MAN), x: px, z: pz, yaw: look([px, pz], [x, z]) + (R() - .5) * .5, clip: pick(clips), lit: warm ? [0, .45, -r, warm] : undefined })); } };
  const herds = (n: number, clips: string[]) => { for (let i = 0; i < n * much; i++) { const c = [[-150, -240], [-128, -283], [-112, -232], [-98, -262], [-74, -290], [-62, -244], [-140, -318], [-96, -322], [-40, -270]][i % 9], a = R() * 6.28, r = 2 + R() * 9, x = c[0] + Math.cos(a) * r, z = c[1] + Math.sin(a) * r; if (camp.tents.some(q => Math.hypot(q.x - x, q.z - z) < 5)) continue; const s = .55 + R() * .5; men.add({ look: CAMEL, x, z, yaw: R() * 6.28, clip: pick(clips), size: .92 + R() * .16, tint: [s * 1.05, s, s * .92] }); } };
  const host = (night: boolean, k = 1) => {
    camp.night = night ? k : 0; for (const c of camp.tents) if (c.fire) { if (night) { const f = flames.add(c.fire, .7 + .35 * (c.warm - .8), 3.6); f.pos.y += .06; f.level = k; fires.push(f); } if (R() < (night ? .55 : .3) * much) ring(c.fire.x, c.fire.z, 2 + Math.floor(R() * 4), night ? ['sit', 'sit', 'lie', 'sit'] : ['sit', 'stand', 'talk'], theirs, night ? 4.5 * k : 0); }
    if (!night) for (let i = 0; i < 60 * much; i++) { const c = pick(camp.tents), a = R() * 6.28; theirs.push(men.add({ look: pick(MAN), x: c.x + Math.cos(a) * 6, z: c.z + Math.sin(a) * 6, yaw: R() * 6.28, clip: pick(['stand', 'talk', 'stand']) })); }
  };
  const camped = (share: number) => {                      // Israel on the slope below you
    for (const [i, [x, z]] of ([[-224, -258.5], [-219, -249], [-217, -262], [-222.5, -268], [-212, -256], [-211, -270], [-216, -276], [-222, -281], [-207, -264], [-212, -285], [-219, -290], [-206, -278], [-225, -240.5], [-218, -238]] as [number, number][]).entries()) { if (i / 14 >= share && i) continue; if (i % 3 !== 1) { const f = flames.add(at(x, z, .05), .55); f.level = .8; } ring(x, z, 6 + Math.floor(R() * 5), ['sit', 'sit', 'stand', 'talk'], ours, 0, 1.4); }
    for (let i = 0; i < 70 * share * much; i++) { const x = -226 + R() * 24, z = -296 + R() * 62; if (Math.hypot(x + 232, z + 252) > 7 && Math.abs(z + 252 - (x + 232) * .1) > 1.2) ours.push(men.add({ look: pick(MAN), x, z, yaw: R() * 6.28, clip: pick(['stand', 'talk', 'stand', 'sit']), parts: R() < .3 ? CARRY.spear : 0 })); }
  };
  /** the hundred on their side of the camp */
  const rank = (n: number, from: [number, number], to: [number, number], yaw: number, deep: number, wait: (d: number) => number) => { const out: Lit[] = [], dx = to[0] - from[0], dz = to[1] - from[1], l = Math.hypot(dx, dz), fx = -Math.sin(yaw), fz = -Math.cos(yaw); for (let i = 0; i < n; i++) { const u = (i + R() * .6) / n, d = (i % 3 - 1) * deep + R() * .7, x = from[0] + dx * u + fx * d, z = from[1] + dz * u + fz * d; if (Math.hypot(x - YOU[0], z - YOU[1]) < 3.1 || x > YOU[0] + .2 && Math.hypot(x - YOU[0], z - YOU[1]) < 9 && Math.abs(z - YOU[1]) < 5) continue; const m = men.add({ look: pick(MAN), x, z, yaw: yaw + (R() - .5) * .25, clip: 'jar', parts: CARRY.jar | CARRY.horn }) as Lit; m.delay = wait(l * u); out.push(m); } return out; };
  const light = (m: Lit, now = false) => { m.parts = CARRY.torch | CARRY.horn; m.clip = now ? 'torch' : R() < .55 ? 'horn' : 'torch'; m.tint = m.tint.map(v => v * 1.1) as Man['tint']; const f = flames.add(men.tip(m, new THREE.Vector3()), .30 + R() * .08, 2.7); f.level = now ? 1 : 0; m.flame = f; if (m.mouth) m.mouth.gone = true; };
  const flee = () => {
    const out = (x: number, z: number): [number, number] => z < -285 ? [-120 + R() * 90, -352] : R() < .5 ? [-22 + R() * 16, -330 + R() * 60] : [-10, -240 + R() * 30];
    theirs.forEach(m => { const a = R() * 6.28, r = 5 + R() * 12, p: [number, number][] = [[m.x + Math.cos(a) * r, m.z + Math.sin(a) * r]]; if (R() < .6) p.push([p[0][0] + (R() - .5) * 26, p[0][1] + (R() - .5) * 26]); p.push([(m.x + p[0][0]) / 2 + 14, p[0][1] + (R() - .5) * 20], out(m.x, m.z)); m.path = p; m.speed = 3.4 + R() * 2.2; m.wait = 1 + R() * 5; m.then = 'gone'; m.lit = undefined; m.parts = R() < .4 ? CARRY.spear : 0; });
    men.all.filter(m => m.look === CAMEL).forEach(m => { m.path = [[m.x + (R() - .5) * 40, m.z + (R() - .5) * 40], out(m.x, m.z)]; m.speed = 4 + R() * 3; m.wait = .5 + R() * 5; m.then = 'gone'; }); camp.tents.forEach(c => { if (R() < .6) setTimeout(() => { if (phase === 'blaze') c.falling = .5 + R() * .6; }, 1500 + R() * 14000); });
  };
  const dark = () => {                                   // the beginning of the middle watch
    host(true, .62); for (let i = 0; i < 70 * much; i++) { const c = pick(camp.tents), a = R() * 6.28; theirs.push(men.add({ look: pick(MAN), x: c.x + Math.cos(a) * 5, z: c.z + Math.sin(a) * 5, yaw: R() * 6.28, clip: 'lie' })); } herds(60, ['sit', 'lie', 'lie']);
    ours = rank(100, [-206, -304], [-206, -224], E, 1.5, d => Math.abs(d - 42) * .035 + R() * .5); for (const m of ours) if (Math.hypot(m.x - YOU[0], m.z - YOU[1]) < 22) { const f = flames.add(at(m.x, m.z, 1.16 * m.size), .05); f.pos.x -= Math.sin(m.yaw - .5) * .3; f.pos.z -= Math.cos(m.yaw - .5) * .3; f.level = .5; m.mouth = f; }
    for (const m of [...rank(100 * (high ? 1 : .7), [-194, -207], [-146, -207], S, 1.6, d => 1 + d * .035 + R() * .6), ...rank(100 * (high ? 1 : .7), [-84, -306], [-84, -222], W, 1.6, d => 1.8 + d * .03 + R() * .6)]) { m.hide = true; m.delay! += 100; ours.push(m); }
  };

  /** what they dropped as they ran */
  const litter = new THREE.Group(); litter.visible = false; root.add(litter);
  const drop = () => { if (litter.children.length) return; const r = rng(23), M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), one = new THREE.Vector3(1, 1, 1); for (const [k, n] of [['spear', 26], ['shield', 16], ['jar1', 12]] as [Model, number][]) { const src = model.getObjectByName(k) as THREE.Mesh, m = new THREE.InstancedMesh(src.geometry, src.material, n); m.receiveShadow = high; for (let i = 0; i < n; i++) { const near = i < n * .55, a = r() * 6.28, d = near ? 3.5 + r() * 13 : 14 + r() * 40, x = -154 + Math.cos(a) * d, z = -258 + Math.sin(a) * d; e.set(k === 'spear' ? Math.PI / 2 : k === 'shield' ? (r() - .5) * .25 : 1.45, r() * 6.28, 0, 'YXZ'); M.compose(at(x, z, k === 'spear' ? .035 : k === 'shield' ? .05 : .11), q.setFromEuler(e), one); m.setMatrixAt(i, M); } m.frustumCulled = false; litter.add(m); }
    const stone = new THREE.Mesh(boulder(), rockMaterial({ scale: 1.4 })); stone.scale.set(.30, .24, .25); stone.position.copy(at(-155.5, -260.2, .02)); stone.castShadow = stone.receiveShadow = high; const loaf = w.things?.prop('loaf'); if (loaf) { loaf.position.copy(at(-155.5, -260.2, .185)); loaf.rotation.y = .6; litter.add(loaf); } litter.add(stone); };

  // What you hold --------------------------------------------------------------------------------------------
  const hand = new THREE.Group(), jar = copy('jar'), torch = copy('torch'), horn = copy('horn'), tip = new THREE.Vector3(); let kind: string | null = null, raise = 0, raiseTo = 0, lift = 0, liftTo = 0, mine: Flame | null = null, myLight: Light | null = null, jarLight: Light | null = null, near: Light | null = null, heat = 0; hand.name = 'mine'; hand.add(jar, torch, horn);
  const grip = (o: THREE.Object3D, y: number, rot: [number, number, number], flip = false) => { const s = w.things?.prop('staff').getObjectByName('staff_hand'); if (!s) return; const g = new THREE.Group(), q = s.clone(); q.visible = true; q.position.set(0, 0, 0); q.traverse(m => { m.castShadow = false; }); g.add(q); g.position.y = y; g.rotation.set(...rot); if (flip) g.scale.x = -1; o.add(g); return g; };
  grip(torch, .17, [0, .5, 0], true); { const g = grip(horn, 0, [-1.35, Math.PI, 0]); if (g) g.position.set(0, .015, -.15); }
  const glow = new THREE.Mesh(new THREE.CircleGeometry(.062, 24).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { k: { value: 1 }, t: { value: 0 } }, vertexShader: 'varying vec2 p; void main() { p = position.xz / .062; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 p; uniform float k, t; void main() { float r = length(p), f = .85 + .15 * sin(t * 9. + p.x * 3.) * sin(t * 6.1 + p.y * 4.); vec3 c = mix(vec3(1., .60, .20), vec3(1., .20, .02), smoothstep(.0, .8, r)); gl_FragColor = vec4(c * (.12 + 1.25 * pow(1. - r, 1.6)) * k * f, smoothstep(1., .82, r));\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); glow.position.y = .245; glow.renderOrder = 7; jar.add(glow);
  const show = () => { jar.visible = kind === 'jar' || kind === 'pot'; glow.visible = kind === 'jar'; torch.visible = kind === 'torch'; horn.visible = kind === 'jar' || kind === 'torch'; if (kind === 'torch') { mine ??= flames.add(new THREE.Vector3(), .40); myLight ??= w.lights.add(at(...YOU, 2), 0xffa04c, 4.6, .16, 15); } else { if (mine) { mine.gone = true; mine = null; } myLight?.remove(); myLight = null; } if (kind === 'jar') jarLight ??= w.lights.add(at(...YOU, 1), 0xff8a3a, .5, .12, 2.4); else { jarLight?.remove(); jarLight = null; } };
  const carry = (k: string | null): THREE.Object3D | null => { kind = k; raiseTo = liftTo = 0; show(); return k && ['jar', 'pot', 'torch'].includes(k) ? hand : k === 'hands' ? new THREE.Group() : null; };

  // Breaking it ---------------------------------------------------------------------------------------------
  const shards: Shard[] = []; let flash: Light | null = null, bright = 0;
  const smash = () => {
    jar.updateWorldMatrix(true, true); const M = jar.matrixWorld, c = new THREE.Vector3(0, .15, 0).applyMatrix4(M), f = w.gaze; for (let i = 0; i < 13; i++) { const s = model.getObjectByName('shard' + i); if (!s) continue; const o = s.clone(); o.position.copy(s.position).applyMatrix4(M); o.quaternion.setFromRotationMatrix(new THREE.Matrix4().extractRotation(M)); o.scale.setScalar(jar.scale.x); root.add(o); const v = o.position.clone().sub(c).normalize().multiplyScalar(1.1 + Math.random() * 1.3).addScaledVector(f, .9); v.y += .9 + Math.random() * .7; shards.push({ o, v, w: new THREE.Vector3(Math.random() - .5, Math.random() - .5, Math.random() - .5).multiplyScalar(16), t: 0 }); }
    flash = w.lights.add(c, 0xffa050, 24, 0, 14); bright = 1; w.jolt(.8);
  };

  // What the others hold --------------------------------------------------------------------------------------
  type Worn = { who: Person; as: string; parts: Partial<Record<Kind, THREE.Object3D>>; flame: Flame | null }; const worn = new Map<string, Worn>(), TAKE: Record<string, Kind[]> = { jar: ['jar', 'horn'], torch: ['torch', 'horn'], horn: ['torch', 'horn'] }, TIP = new THREE.Vector3(0, .60, 0);
  const strip = (id: string) => { const a = worn.get(id); if (!a) return; Object.values(a.parts).forEach(o => o!.removeFromParent()); if (a.flame) a.flame.gone = true; worn.delete(id); };
  const equip = () => {
    for (const [id, a] of worn) if (w.cast.get(id) !== a.who) strip(id); let best = 9, bp: THREE.Vector3 | null = null; const eye = w.head;
    for (const [id, p] of w.cast) {
      const pose = (p as Person & { posing?: string }).posing || '', want = TAKE[pose]; let a = worn.get(id); if (!want) { if (a) strip(id); continue; } if (!a) { a = { who: p, as: '', parts: {}, flame: null }; worn.set(id, a); }
      if (a.as !== want.join()) { a.as = want.join(); for (const k of ['jar', 'torch', 'horn'] as Kind[]) { const o = a.parts[k]; if (want.includes(k) && !o) { const c = copy((k + '1') as Model); c.matrixAutoUpdate = false; p.group.add(c); a.parts[k] = c; } else if (o && !want.includes(k)) { o.removeFromParent(); delete a.parts[k]; } } }
      p.group.updateMatrixWorld(true); for (const [k, o] of Object.entries(a.parts)) { hold(k as Kind, p.group, pose === 'horn', o!.matrix); o!.matrixWorldNeedsUpdate = true; }
      if (a.parts.torch) { a.flame ??= flames.add(new THREE.Vector3(), .36, 3); a.flame.pos.copy(TIP).applyMatrix4(a.parts.torch.matrix).applyMatrix4(p.group.matrixWorld); const d = a.flame.pos.distanceTo(eye); if (d < best) { best = d; bp = a.flame.pos; } } else if (a.flame) { a.flame.gone = true; a.flame = null; }
    }
    if (bp) { near ??= w.lights.add(bp, 0xffa04c, 5, .18, 12); near.pos.lerp(bp, .2); } else { near?.remove(); near = null; }
  };

  // Moments -------------------------------------------------------------------------------------------------
  const crawl = { to: null as THREE.Vector3 | null, n: 0 }; type Body = { x: number; z: number; fixedY?: number };
  function set(name: string) {
    if (name === phase || name === 'lit' && phase === 'blaze') return; const was = phase; phase = name; low = name === 'creep' || name === 'tent'; w.pace = low ? .42 : 1; crawl.to = null; clock = 0; raiseTo = liftTo = 0; const night = ['sleep', 'creep', 'tent', 'kneel', 'jars', 'dark', 'lit', 'blaze'].includes(name); R = rng(name === 'few' ? 3 : 7);
    if (name === 'lit' && was === 'dark') return; if (name === 'blaze' && (was === 'lit' || was === 'dark')) { for (const m of ours) if (m.hide) { m.hide = false; m.delay! -= 100; } flee(); return; }
    clear(); litter.visible = name === 'dawn'; if (name === 'dawn') drop();
    if (name === 'camp') { host(false); herds(150, ['stand', 'graze', 'sit', 'stand']); camped(1); }
    else if (name === 'few') { host(false); herds(150, ['stand', 'graze', 'sit', 'stand']); camped(.34); for (let i = 0; i < 110 * much; i++) { const k = i * .42, x = -224 + (i % 4) * 1.1 + R() * .7, z = -258 - k; men.add({ look: pick(MAN), x, z, clip: 'walk', path: [[-221 + (i % 4) * 1.1, -300], [-214 + (i % 4) * 1.1, -345]], speed: 1 + R() * .25, then: 'gone' }); } }
    else if (name === 'water') {
      const [cx, cz] = POOL, shore = (a: number) => { let r = 1.5; while (r < 13 && h(cx + Math.sin(a) * r, cz + Math.cos(a) * r) < LEVEL - .03) r += .1; return r; }; for (let i = 0; i < 40; i++) { const a = -2.0 + i / 39 * 4.0 + (R() - .5) * .05, r = shore(a) + .42, x = cx + Math.sin(a) * r, z = cz + Math.cos(a) * r; if (r > 12 || Math.hypot(x + 230.6, z + 213.4) < 1.1) continue; const lap = i % 9 === 4; ours.push(men.add({ look: pick(MAN), x, z, yaw: look([x, z], [cx, cz]) + (R() - .5) * .3, clip: lap ? 'lap' : R() < .84 ? 'drink' : 'stand' })); }
      for (let i = 0; i < 60 * much; i++) { const a = (R() - .5) * 2.4, r = shore(a) + 2.2 + R() * 9, x = cx + Math.sin(a) * r, z = cz + Math.cos(a) * r; if (free(x, z, .8)) ours.push(men.add({ look: pick(MAN), x, z, yaw: look([x, z], [cx, cz]) + (R() - .5) * 1.2, clip: pick(['stand', 'stand', 'talk']), parts: R() < .4 ? CARRY.spear : 0 })); }
    } else if (name === 'sleep') { host(true, .8); for (let i = 0; i < 26; i++) { const x = -228 + R() * 14, z = -272 + R() * 40; if (Math.hypot(x + 232, z + 252) > 4) ours.push(men.add({ look: pick(MAN), x, z, yaw: R() * 6.28, clip: 'lie' })); } }
    else if (name === 'creep' || name === 'tent' || name === 'kneel') { host(true, .8); herds(80, ['sit', 'lie', 'lie']); for (let i = 0; i < 40 * much; i++) { const c = pick(camp.tents); if (Math.hypot(c.x - NEAR[0], c.z - NEAR[1]) < 9) continue; const a = R() * 6.28; theirs.push(men.add({ look: pick(MAN), x: c.x + Math.cos(a) * 5, z: c.z + Math.sin(a) * 5, yaw: R() * 6.28, clip: 'lie' })); } if (name !== 'kneel') guard = men.add({ look: MAN[1], x: -167, z: -267.4, yaw: name === 'creep' ? look([-167, -267.4], [-176, -262]) : 2.6, clip: 'stand', parts: CARRY.spear, tint: [.7, .65, .6] }); if (name === 'tent') { for (const [x, z, y] of [[-158.6, -264.6, 1.3], [-159.8, -266.2, 1.7], [-159.6, -260.4, 1.4]]) men.add({ look: pick(MAN), x, z, yaw: y, clip: 'lie', lit: [0, .6, -4, 3] }); } }
    else if (name === 'jars') for (let i = 0; i < 60 * much; i++) { const a = R() * 6.28, r = 5.2 + R() * R() * 11, x = -257.5 + Math.cos(a) * r, z = -253 + Math.sin(a) * r; if (free(x, z, 1.4) && !(z > -251 && Math.abs(x + 257.5) < 2.5)) ours.push(men.add({ look: pick(MAN), x, z, yaw: look([x, z], [-257.5, -253]) + (R() - .5) * .4, clip: 'jar', parts: CARRY.jar | CARRY.horn, lit: [0, .5, -r, 6] })); }
    else if (name === 'dark') dark();
    else if (name === 'lit' || name === 'blaze') { dark(); for (const m of ours) if (!m.hide) { light(m, true); m.delay = undefined; } if (name === 'blaze') { for (const m of ours) if (m.hide) { m.hide = false; m.delay! -= 100; } flee(); } }
    else if (name === 'dawn') { camp.flat(true); for (const c of camp.tents.slice(1)) if (R() < .62) c.fall = .8 + R() * .2; herds(26, ['stand', 'graze', 'stand']); for (const [n, a, b, y] of [[100, [-206, -300], [-206, -226], E], [100, [-84, -306], [-84, -222], W], [60, [-196, -207], [-146, -207], S]] as [number, [number, number], [number, number], number][]) for (const m of rank(n, a, b, y, 1.5, () => 0)) { m.delay = undefined; m.parts = CARRY.horn; m.clip = R() < .5 ? 'torch' : pick(['stand', 'talk']); } }
    if (!night) camp.night = 0; camp.touch();
  }
  const v = new THREE.Vector3(), q = new THREE.Quaternion();
  function update(dt: number) {
    t += dt; clock += dt; const cam = w.camera, eye = w.head, wide = Math.min(1, cam.aspect / 1.5), tan = Math.tan(cam.fov * Math.PI / 360);
    // the hundred break their jars after you, nearest first; the others answer from across the valley
    if (phase === 'lit' || phase === 'blaze') for (const m of ours) if (m.delay !== undefined && m.delay < 90) { m.delay -= dt; if (m.delay <= 0) { m.delay = undefined; light(m); } } else if (m.flame) { const f = m.flame as Flame; if (f.level < 1) f.level = Math.min(1, f.level + dt * 3); if (m.clip === 'horn' && clock > 9 && Math.random() < dt * .2) { m.clip = 'torch'; } men.tip(m, f.pos); }
    if (phase === 'blaze') for (const f of fires) if (f.level > .25) f.level -= dt * .02;
    // you
    raise += (raiseTo - raise) * Math.min(1, dt * 6); lift += (liftTo - lift) * Math.min(1, dt * 3); if (kind) { const X = (x: number, z: number) => Math.sign(x) * Math.min(Math.abs(x), tan * cam.aspect * z * .80), b = Math.sin(t * 1.5) * .004;
      jar.position.set(X(-.05, .5) * wide, -.43 + b - raise * .03, -.50); jar.rotation.set(.30, .5, .04); jar.scale.setScalar(.92); torch.position.set(X(-.33, .62) * (wide < .6 ? .82 : 1), -.40 + b * 1.4 + lift * (wide < .6 ? -.03 : .06), -.62 - lift * .04); torch.rotation.set(-.14 - lift * .05, 0, .10 - lift * .08); torch.scale.setScalar(wide < .6 ? .68 : 1);
      horn.position.set(THREE.MathUtils.lerp(X(.27, .5), .015, raise), THREE.MathUtils.lerp(-.62 + b, -.118, raise), THREE.MathUtils.lerp(-.40, -.17, raise)); horn.rotation.set(THREE.MathUtils.lerp(-.55, -.12, raise), THREE.MathUtils.lerp(-.5, .06, raise), 0); horn.visible = raise > .04;  }
    if (kind === 'torch' && mine) { torch.updateWorldMatrix(true, false); tip.copy(TIP).applyMatrix4(torch.matrixWorld); mine.pos.copy(tip); myLight?.pos.copy(tip); mine.size = (.38 + lift * .08) * (wide < .6 ? .6 : 1); myLight?.set(1 + lift * .5); }
    if (kind === 'jar') { heat = .8 + .2 * Math.sin(t * 5); const u = (glow.material as THREE.ShaderMaterial).uniforms; u.k.value = heat; u.t.value = t; glow.getWorldPosition(v); v.y += .10; jarLight?.pos.copy(v); }
    if (crawl.to && (w.ctl.x || w.ctl.z)) crawl.to = null; if (crawl.to) { const f = w.feet, d = Math.hypot(crawl.to.x - f.x, crawl.to.z - f.z); if (d > .02) { const k = Math.min(1, dt * 2.6); f.x += (crawl.to.x - f.x) * k; f.z += (crawl.to.z - f.z) * k; } const g = w.cast.get('gideon') as unknown as Body | undefined; if (g && phase === 'creep') { g.fixedY = undefined; const gx = f.x + 1.9, gz = f.z - 1.45; g.x += (gx - g.x) * Math.min(1, dt * 2); g.z += (gz - g.z) * Math.min(1, dt * 2); } }
    for (const s of shards) { s.t += dt; if (s.t > 14) { s.o.removeFromParent(); continue; } const y = h(s.o.position.x, s.o.position.z) + .02; if (s.o.position.y > y || s.v.y > 0) { s.v.y -= 9.8 * dt; s.o.position.addScaledVector(s.v, dt); s.o.quaternion.premultiply(q.setFromAxisAngle(v.copy(s.w).normalize(), s.w.length() * dt)); if (s.o.position.y < y) { s.o.position.y = y; if (s.v.y < -1) { s.v.y *= -.22; s.v.x *= .5; s.v.z *= .5; s.w.multiplyScalar(.4); } else { s.v.set(0, 0, 0); } } } } while (shards.length && shards[0].t > 14) shards.shift();
    if (flash) { bright -= dt * 2.2; flash.set(Math.max(0, bright)); if (bright <= 0) { flash.remove(); flash = null; } }
    equip(); men.update(dt, t, cam, eye); camp.update(dt, eye, cam); flames.update(t, eye); pool.mesh.visible = phase === 'water' || phase === 'camp' || phase === 'few'; if (pool.mesh.visible) { pool.update(t); if (phase === 'water' && Math.random() < dt * 2.2) { const m = pick2(ours.filter(o => o.clip === 'drink' || o.clip === 'lap')); if (m) pool.drop(m.x - Math.sin(m.yaw) * .75, m.z - Math.cos(m.yaw) * .75, .6); } }
  }
  const pick2 = <T>(a: T[]) => a[Math.floor(Math.random() * a.length)];
  return {
    set, update, carry, get low() { return low; }, get phase() { return phase; }, root,
    hint(k: string): [string, string] | undefined { return k === 'row' ? ['Press E, again and again', 'Tap, again and again'] : k === 'blow' ? ['Hold E to blow', 'Press and hold to blow'] : undefined; },
    /** every frame while your hands are busy: how far along, and whether you are pressing */
    act(k: string, p: number, held: boolean) { if (k === 'blow') raiseTo = held || p > .02 && p < 1 ? 1 : 0; if (k === 'hold' && kind === 'torch') liftTo = held ? 1 : .3; if (k === 'hold' && phase === 'water' && held && Math.random() < .05) pool.drop(w.feet.x - Math.sin(w.yaw) * .8, w.feet.z - Math.cos(w.yaw) * .8, .8); if (k === 'steady' && guard) guard.yaw = THREE.MathUtils.lerp(look([guard.x, guard.z], [w.feet.x, w.feet.z]), look([guard.x, guard.z], [w.feet.x, w.feet.z]) + 2.5, THREE.MathUtils.smoothstep(p, .55, 1)); },
    done(k: string) { raiseTo = 0; liftTo = 0; if (k === 'steady' && guard) { guard.path = [[-163, -276], [-150, -284]]; guard.speed = .9; } },
    hit(k: string, i: number) { if (k === 'row') { crawl.to ??= w.feet.clone(); crawl.to.x += 1.22; w.jolt(.15); } if (k === 'strike' && kind === 'jar') smash(); if (k === 'give') w.cast.get(['man_a', 'man_b', 'jezer'][i])?.pose('jar' as never, .8); },
    dispose() { phase = ''; for (const id of [...worn.keys()]) strip(id); carry(null); near?.remove(); flash?.remove(); hand.removeFromParent(); shards.forEach(s => s.o.removeFromParent()); men.dispose(); camp.dispose(); flames.dispose(); pool.dispose(); root.removeFromParent(); w.town.group.visible = true; w.pace = 1; const seen = new Set<unknown>(); model.traverse(o => { const m = o as THREE.Mesh; if (!m.isMesh) return; m.geometry.dispose(); for (const mm of [m.material].flat() as THREE.MeshStandardMaterial[]) if (!seen.has(mm)) { seen.add(mm); mm.map?.dispose(); mm.normalMap?.dispose(); mm.roughnessMap?.dispose(); mm.dispose(); } }); },
  };
}
