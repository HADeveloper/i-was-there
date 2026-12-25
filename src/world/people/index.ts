/** People: rigged bodies in robes that stand, sit, kneel, walk, talk and look at you. */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import type { Ctx, Land, Light, Part, Person, Pose } from '../types';
import { glb, take } from '../fetch';
import { Rig } from './rig';
import { Host } from './host';
import { glow, type Shine } from './glow';
/** those whose clothes are light: the angel at Christmas, and the two men at the tomb */
const SHINES = /^(angel$|shining_)/;
import { strands } from './hair';
import { faceDrive } from './face';
import { fleece, wear, kindly, fine } from './cloth';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { Ground } from './ground';

export interface CrowdSpot { id?: string; at: [number, number]; yaw: number; y?: number; pose?: Pose; tint?: number }
export type Body = Rig;
export { childArms } from './arms';
export interface People extends Part {
  /** The newborn in his bands, asleep on his back: head to -z, face up, his back on the origin. Empty until his model is there. */
  babe(): THREE.Object3D;
  add(id: string, at: [number, number], yaw: number, y?: number): Promise<Rig>;
  remove(p: Person): void;
  /** Simple villagers standing about: `spots`, or `n` of them scattered round a place. */
  crowd(spots: CrowdSpot[] | { at: [number, number]; r: number; n: number; seed?: number }): Part;
  /** The sky filled with figures of light, 0 to 1. */
  host(level: number): void;
  /** Optional: ground that also knows rooms, steps and roofs, for walking in the town. */
  setGround(f: (x: number, z: number, y: number) => number): void;
  list: Rig[];
  /** The hour sets how much light a face is given at the least. */
  hour(t: string): void;
  cook?: (o: THREE.Object3D) => Promise<void>;
  /** Fetches someone and their shaders ahead of time. */
  ready(id: string): Promise<void>;
}
const unseen = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, shadowSide: THREE.BackSide });
const EXTRAS = ['man_a', 'woman_a', 'man_b', 'woman_b', 'traveller_a', 'traveller_b'];

export async function createPeople(ctx: Ctx, land: Land): Promise<People> { let kind = .4; fine.on = ctx.quality !== 'low';
  const group = new THREE.Group(); group.name = 'people'; const list: Rig[] = [], loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), cache = new Map<string, Promise<THREE.Group>>(), lights = new Map<Rig, Light>(), grounds = new Map<Rig, Ground>(), shines = new Set<[Rig, Shine]>();
  const base = ctx.base.replace(/\/?$/, '/') + 'world/people/';
  const have: Set<string> = new Set(await take(base + 'index.json').then(b => JSON.parse(new TextDecoder().decode(b)) as string[]).catch(() => []));
  const get = (id: string) => { const f = have.has(id) || id.startsWith('zz_') ? id : 'standin'; let p = cache.get(f); if (!p) cache.set(f, p = glb(loader, `${base}${f}.glb`).then(g => { prepare(g.scene, f); return g.scene as unknown as THREE.Group; })); return p; };
  let ground = (x: number, z: number, _y: number) => land.height(x, z); const height = (x: number, z: number, y: number) => ground(x, z, y);
  const host = new Host(ctx.renderer, () => make('angel', [0, 0], Math.PI, 0), ctx.quality === 'low' ? .5 : 1, () => list.find(r => r.id === 'angel')?.group.position ?? null); group.add(host.group);
  const wombs: Record<string, { value: number }> = { elizabeth: { value: 1 }, mary: { value: 0 } };
  function prepare(o: THREE.Object3D, id = '') { const near: THREE.SkinnedMesh[] = []; o.traverse(m => { if (m instanceof THREE.SkinnedMesh) { m.castShadow = m.name === 'far' && !SHINES.test(id); m.receiveShadow = true; m.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .9, 0), 1.7); if (m.name === 'near') near.push(m); if (m.name === 'hair') strands(m, ctx.quality !== 'low'); } }); for (const m of near) { fleece(m, ctx.quality === 'low' ? 6 : 12); wear(m, false, wombs[id], ctx.quality !== 'low'); } }

  async function make(id: string, at: [number, number], yaw: number, y?: number, tint?: number) {
    const src = await get(id), o = cloneSkinned(src); let root!: THREE.Bone; o.traverse(b => { if (b.name === 'hips') root = b as THREE.Bone; });
    let shine: Shine | null = null; const u = root.userData as { hem?: number; rad?: [number, number] };
    const rig = new Rig(id, root, at, yaw, height, y, null, v => { lights.get(rig)?.set(v); shine?.set(v); }, u.rad ?? [.19, .29]);
    if (wombs[id] && have.has(id)) rig.womb = wombs[id]!; rig.hemY = u.hem ?? .1; rig.skR = (u.rad?.[1] ?? .29) * .85; rig.model.add(o);
    o.traverse(m => { if (m instanceof THREE.SkinnedMesh && m.name === 'face') { const hr = o.getObjectByName('hair') as THREE.SkinnedMesh | undefined, st = hr?.geometry?.attributes._s; let bearded = false; if (st) for (let i = 0; i < st.count && !bearded; i += 3) bearded = st.getX(i) >= 64 && st.getX(i) < 192; rig.faceDrive = faceDrive(m, true, id === 'herod' ? .17 : id === 'angel' ? .10 : id === 'mary' ? .30 : id === 'jesus' ? .20 : id.startsWith('woman') ? .28 : .32, bearded); m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .9, 0), 1.7); } else if (m instanceof THREE.SkinnedMesh) { m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .9, 0), 1.7); if (tint !== undefined) { const was = m.material as THREE.MeshStandardMaterial, c = was.clone(); c.onBeforeCompile = was.onBeforeCompile; c.customProgramCacheKey = was.customProgramCacheKey; c.color.multiply(new THREE.Color(tint)); m.material = c; } } });
    // the light body throws the shadow for the fine one: a skin nobody sees, on the same bones
    let ghost: THREE.SkinnedMesh | null = null; const light = id.endsWith('_l'); if (!SHINES.test(id)) { let f: THREE.SkinnedMesh | null = null, any = false; o.traverse(m => { if (m instanceof THREE.SkinnedMesh) { any = true; if (m.name === 'far' && !light) f = m; } }); const F = f as THREE.SkinnedMesh | null; if (F) { ghost = new THREE.SkinnedMesh(F.geometry, unseen); ghost.name = 'ghost'; ghost.bind(F.skeleton, F.bindMatrix); ghost.castShadow = true; ghost.boundingSphere = F.boundingSphere; F.parent!.add(ghost); } else if (any) o.traverse(m => { if (m instanceof THREE.SkinnedMesh) m.castShadow = true; }); }
    if (SHINES.test(id)) { shine = glow(o, () => rig, !have.has(id)); shines.add([rig, shine]); }
    const near: THREE.Object3D[] = [], far: THREE.Object3D[] = []; o.traverse(m => { if (m.name === 'near' || m.name === 'face' || m.name === 'fur' || m.name === 'hair') near.push(m); if (m.name === 'far' && !light) { far.push(m); m.visible = false; } });
    if (far.length) { let out = false; rig.detail = () => { const f = rig.near > (out ? 10 : 11) * (ctx.quality === 'low' ? .6 : 1); if (f !== out) { out = f; near.forEach(m => m.visible = !f); far.forEach(m => m.visible = f); if (ghost) ghost.visible = !f; } }; }
    rig.bring = what => what === 'babe' ? newborn() : tool(what);
    if (!SHINES.test(id)) { const g = new Ground(rig, o, height); group.add(g.mesh); grounds.set(rig, g); }
    return rig;
  }
  function newborn() {
    const o = new THREE.Group(); o.name = 'babe'; glb(loader, base + 'babe.glb').then(g => { const m = g.scene.getObjectByName('babe') as THREE.Mesh; m.castShadow = m.receiveShadow = true; (m.material as THREE.MeshStandardMaterial).color.setRGB(.80, .77, .72); const time = wear(m as unknown as THREE.SkinnedMesh, true); m.onBeforeRender = () => { if (time) time.value = performance.now() / 1000; }; o.add(m); o.userData.ready = true; }).catch(() => { o.userData.missing = true; });
    return o;
  }
  /** A small wooden tablet, rubbed pale, and the reed that writes on it. */
  function tool(what: 'tablet' | 'stylus') {
    const g = new THREE.Group(), wood = new THREE.MeshStandardMaterial({ color: 0xa88f6c, roughness: .85 }), wax = new THREE.MeshStandardMaterial({ color: 0xb8a888, roughness: .8 }), box = (w: number, h: number, l: number, x: number, y: number, z: number, m: THREE.Material) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, l), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; g.add(b); };
    if (what === 'stylus') { const s = new THREE.Mesh(new THREE.CylinderGeometry(.0032, .0012, .13, 8), new THREE.MeshStandardMaterial({ color: 0x8a7040, roughness: .8 })); s.rotation.set(.5, 0, .2); s.position.set(0, -.02, .01); g.add(s); return g; }
    box(.21, .008, .15, 0, .004, 0, wood); box(.18, .002, .12, 0, .0086, 0, wax); for (const k of [-1, 1]) { box(.21, .006, .015, 0, .011, k * .0675, wood); box(.015, .006, .15, k * .0975, .011, 0, wood); } return g;
  }
  let warmT = 0;
  const people: People = {
    group, list,
    async ready(id) { void people.cook?.(await get(id)); },
    async add(id, at, yaw, y) {
      const r = await make(id, at, yaw, y); await people.cook?.(r.group); list.push(r); group.add(r.group);
      if (id === 'angel') { const l = ctx.lights.add(new THREE.Vector3(0, 1.9, 0), 0xffe2b0, 60, 0, 40); lights.set(r, l); l.set(r.lit); }
      return r;
    },
    babe: newborn,
    hour(t) { kind = { day: 1.15, gold: 1.05, dawn: 1.0, dusk: .62, predawn: .42, night: .40, glory: .5, dark: .46 }[t] ?? .5; },
    host(level) { host.set(level); }, setGround(f) { ground = f; },
    remove(p) { const i = list.indexOf(p as Rig); if (i >= 0) list.splice(i, 1); lights.get(p as Rig)?.remove(); lights.delete(p as Rig); for (const s of shines) if (s[0] === p) shines.delete(s); p.group.removeFromParent(); grounds.get(p as Rig)?.dispose(); grounds.delete(p as Rig); },
    crowd(where) {
      const g = new THREE.Group(), all: Rig[] = []; let spots: CrowdSpot[], gone = false;
      if (Array.isArray(where)) spots = where; else { let s = (where.seed ?? 1) * 9301 + 7; const rnd = () => (s = (s * 9301 + 49297) % 233280) / 233280; spots = Array.from({ length: where.n }, () => { const a = rnd() * 6.283, r = Math.sqrt(rnd()) * where.r; return { at: [where.at[0] + Math.cos(a) * r, where.at[1] + Math.sin(a) * r] as [number, number], yaw: rnd() * 6.283 }; }); }
      const cloth = [0xffffff, 0xd9c7ae, 0xb9b2a6, 0xc9a58c, 0xa9b0b8, 0xe6dcc8, 0x9c8f80];
      spots.forEach(async (s, i) => { const r = await make(s.id ?? EXTRAS[i % EXTRAS.length]!, s.at, s.yaw, s.y, s.tint ?? cloth[(i * 5 + 1) % cloth.length]); if (gone) { grounds.get(r)?.dispose(); grounds.delete(r); return; } if (s.pose) r.pose(s.pose, 0); all.push(r); g.add(r.group); });
      group.add(g); return { group: g, update(dt, t, cam) { for (const r of all) r.update(dt, t, cam); }, dispose() { gone = true; for (const r of all) { grounds.get(r)?.dispose(); grounds.delete(r); } g.removeFromParent(); } };
    },
    update(dt, t, cam) { host.update(dt, t, cam); kindly.value += (kind - kindly.value) * Math.min(1, dt * 2); if ((warmT -= dt) < 0) { warmT = .8; const ls = (ctx.lights as unknown as { group?: THREE.Object3D }).group?.children ?? []; for (const r of list) { const p = r.group.position; let best: THREE.PointLight | null = null, v = 0; for (const o of ls) { const l = o as THREE.PointLight; if (!l.isPointLight || l.intensity < 3 || l.position.y - p.y > 1.1) continue; const d = l.position.distanceTo(p); if (d < 4.2 && l.intensity / (1 + d * d) > v) { v = l.intensity / (1 + d * d); best = l; } } if (best) (r.fire ??= new THREE.Vector3()).copy(best.position); else r.fire = null; } } for (const r of list) { r.update(dt, t, cam); const l = lights.get(r); if (l) l.pos.copy(r.group.position).setY(r.group.position.y + 1.7); if (l && r.id === 'angel') { l.pos.x -= Math.sin(r.group.rotation.y) * 1.3; l.pos.z -= Math.cos(r.group.rotation.y) * 1.3; } } for (const g of grounds.values()) g.update(); for (const s of shines) s[1].tick(t); },
    dispose() { group.removeFromParent(); },
  };
  return people;
}
