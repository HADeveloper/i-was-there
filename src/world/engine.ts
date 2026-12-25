import * as THREE from 'three';
import { Controls } from './controls';
import { LightPool } from './lights';
import * as stand from './standins';
import type { Ctx, Land, Needs, Part, Person, Quality, Time, Town } from './types';
import { Lens } from './lens';
import { Ground } from './walk';
import layout from '../../content/world/judea.json';

// The open world: ground, town, people and animals, and the person you are, walking through it.
type Mod = Record<string, (...a: unknown[]) => Promise<unknown>>;
const mods = import.meta.glob<Mod>(['./land/index.ts', './town/index.ts', './people/index.ts', './things/index.ts']);
type People = Part & { add(id: string, at: [number, number], yaw: number, y?: number): Promise<Person>; remove(p: Person): void; crowd?(...a: unknown[]): Part; host?(v: number): void; /** makes shaders ready; the world lends it */ cook?: (o: THREE.Object3D) => Promise<void>; /** fetches someone ahead of time */ ready?(id: string): Promise<void> };
export type Animal = { group: THREE.Object3D; pose(p: string): void; walkTo?(p: [number, number][], s?: number): Promise<void>; look?(t: THREE.Vector3 | null): void; seat?(h: number, back: number, p: THREE.Vector3, q: THREE.Quaternion): THREE.Vector3; gait?(): [number, number]; dress?(on: boolean): void };
export type Flock = { alert(on?: boolean): void; scatter?(): void };
type Things = Part & { flock(at: [number, number], n: number, r: number): Flock; animal(k: string, at: [number, number], yaw: number): Animal; prop(k: string): THREE.Object3D; need?(what: string[]): Promise<void> };
export const LAYOUT = layout;
const EYE = 1.45;

export class World {
  scene = new THREE.Scene(); camera = new THREE.PerspectiveCamera(64, 1, .06, 2600); rig = new THREE.Group(); ctl: Controls; lights: LightPool; ground!: Ground;
  land!: Land; town!: Town; people!: People; things: Things | null = null; time: Time = 'night'; quality: Quality;
  yaw = 0; pitch = 0; free = true; pace = 1; motion = 1; speed = 0; onStep: ((hard: boolean) => void) | null = null; paused = false; private vel = new THREE.Vector2(); private bob = 0; private stepAt = 0; private t = 0; private shake = 0; private snap = false; feet = new THREE.Vector3(); private eye = EYE;
  cast = new Map<string, Person>(); private veil: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>; private veilAt = 1; private veilTo = 1; private veilK = 1; held = new THREE.Group(); private gate: ((x: number, z: number) => boolean) | null = null;
  constructor(public r: THREE.WebGLRenderer, el: HTMLElement, quality: Quality) {
    this.quality = quality; this.ctl = new Controls(el); this.lights = new LightPool(quality === 'low' ? 3 : 6, quality === 'high'); this.scene.add(this.rig, this.lights.group); this.rig.add(this.camera); this.camera.rotation.order = 'YXZ'; this.camera.add(this.held);
    this.veil = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ color: 0, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, fog: false })); this.veil.position.z = -.1; this.veil.renderOrder = 990; this.veil.frustumCulled = false; this.camera.add(this.veil);
  }
  static async create(r: THREE.WebGLRenderer, el: HTMLElement, quality: Quality, tell: (f: number, what: string) => void = () => {}, only?: Set<string>, first?: Needs) {
    const w = new World(r, el, quality); w.setup(); w.lens = new Lens(r, quality); const ctx: Ctx = { renderer: r, quality, lights: w.lights, base: './', first };
    const make = async <T>(k: string, fn: string, fall: () => Promise<T>, ...a: unknown[]): Promise<T> => { const m = mods[`./${k}/index.ts`]; if (!m || (only && !only.has(k))) return fall(); try { return await (await m())[fn](ctx, ...a) as T; } catch (e) { console.error(`${k} failed, using a stand-in`, e); return fall(); } };
    tell(.05, 'land'); w.land = await make('land', 'createLand', () => stand.land(ctx)); w.scene.add(w.land.group); w.ground = new Ground(w.land.height.bind(w.land)); w.camera.updateMatrixWorld(); (w.land as Land & { sky?: { update(dt: number, c: THREE.Camera, s: THREE.Scene, deep: boolean): void } }).sky?.update(0, w.camera, w.scene, false); void w.cook(); w.lens.cook(); tell(.4, 'town');
    const [town, people, things] = await Promise.all([make('town', 'createTown', stand.town, w.land), make<People>('people', 'createPeople', async () => { const group = new THREE.Group(), all = new Set<Person>(); return { group, update(dt, t, c) { all.forEach(p => p.update(dt, t, c)); }, async add(id, at, yaw, y) { const p = stand.person(id, w.land); p.group.position.set(at[0], y ?? w.land.height(...at), at[1]); p.face(yaw); group.add(p.group); all.add(p); return p; }, remove(p) { all.delete(p); p.group.removeFromParent(); } }; }, w.land), make<Things | null>('things', 'createThings', async () => null, w.land)]);
    w.town = town; w.bare = !!first?.old; w.people = people; w.meet(people); w.things = things; w.scene.add(town.group, people.group); if (things) w.scene.add(things.group);
    w.ground.addSolids(w.land.solids); w.ground.addSolids(town.solids); w.ground.addFloors(town.floors); town.grow = (s, f) => { w.ground.addSolids(s); w.ground.addFloors(f); }; (people as People & { setGround?(f: (x: number, z: number, y: number) => number): void }).setGround?.((x, z, y) => w.ground.height(x, z, y)); w.people.cook = o => w.cook(o); tell(1, 'ready'); return w;
  }
  /** Opened on a story from before the town was built: it is fetched when a later one asks. */
  bare = false;
  /** Resolves when all of this can be put on stage. */
  async need(n: Needs) { if (this.bare && !n.old) { this.bare = false; await this.town.rest?.(true).catch(() => {}); } await Promise.all([this.things?.need?.(n.things), ...n.at.map(([x, z]) => this.town.need?.(x, z))]).catch(e => console.warn('not here yet', e)); }
  /** Sends the shaders of `o` (or of all that shows here) to be made, all at once and off this thread; the promise is for when they can be drawn. Met one by one while drawing, each of some fifty stops the picture until it is done. */
  cook(o?: THREE.Object3D) { const r = this.r, was = r.getRenderTarget(), here = this.scene, seen = { traverse: (f: (o: THREE.Object3D) => void) => here.traverseVisible(f), traverseVisible() {} } as unknown as THREE.Object3D; r.setRenderTarget(this.lens?.target ?? null); const all = r.compileAsync(o ?? seen, this.camera, here); r.setRenderTarget(was); return Promise.race([all, new Promise<void>(ok => setTimeout(ok, 6000))]).then(() => {}); }
  private setup() { const r = this.r; r.outputColorSpace = THREE.SRGBColorSpace; r.toneMapping = THREE.AgXToneMapping; r.toneMappingExposure = 1; r.shadowMap.enabled = this.quality !== 'low'; r.shadowMap.type = THREE.PCFShadowMap; r.shadowMap.autoUpdate = true; r.autoClear = true; r.setRenderTarget(null); }
  /** Call when coming back from the library, which draws with other settings. */
  enter() { this.setup(); this.ctl.start(); }
  leave() { this.ctl.stop(); this.unload([...this.met.splice(0), this.town.group]); }
  /** Everyone who has been on since you came in. */
  private met: THREE.Object3D[] = [];
  private meet(p: People) {
    const add = p.add.bind(p), crowd = p.crowd?.bind(p), remove = p.remove.bind(p); p.add = async (...a) => { const q = await add(...a); this.met.push(q.group); return q; }; if (crowd) p.crowd = (...a) => { const c = crowd(...a); this.met.push(c.group); return c; };
    p.remove = q => { remove(q); const i = this.met.indexOf(q.group); if (i >= 0 && this.quality === 'low') this.unload(this.met.splice(i, 1)); };
  }
  /** Gives back the graphics memory of people who have left, and of the rooms a chapter went through, or the chip would hold everyone from every chapter at once. What comes back is sent to the graphics chip again. */
  private unload(who: THREE.Object3D[]) {
    for (const o of who) o.traverse(n => { const m = n as THREE.SkinnedMesh; if (!m.isMesh) return; m.geometry.dispose(); m.skeleton?.dispose(); for (const k of [m.material].flat()) for (const v of Object.values(k)) if ((v as THREE.Texture)?.isTexture) (v as THREE.Texture).dispose(); });
  }
  /** Draws with the world's own settings before you are in it. */
  rehearse() { this.setup(); }
  /** 1 is normal sight; more leans in toward what matters. */
  private shove = 0; zoom = 1; private zoomAt = 1; private fov = 62;
  resize(w: number, h: number) { this.camera.aspect = w / h; this.fov = w > h ? 62 : 74; this.camera.fov = this.fov / this.zoomAt; this.camera.updateProjectionMatrix(); }

  // Places --------------------------------------------------------------------------------------------------
  /** A named mark, a place's local [x, z, height?], or a mark with an offset ["mark", dx, dz, height?]. Gives a point in the world. */
  at(p: unknown, place = ''): THREE.Vector3 {
    const A = layout.anchors as Record<string, { x: number; z: number; yaw: number }>;
    if (typeof p === 'string') { if (A[p]) return new THREE.Vector3(A[p].x, this.land.height(A[p].x, A[p].z), A[p].z); const m = this.town.places[p]; if (m) return new THREE.Vector3(...m.pos); const g = (layout.gates as unknown as Record<string, number[]>)[p]; if (g) return new THREE.Vector3(g[0], this.land.height(g[0], g[1]), g[1]); return this.at(A[place] ? place : 'town'); }
    const a = p as (string | number)[]; if (typeof a[0] === 'string') { const o = this.at(a[0], place), y = this.placeYaw(a[0]), c = Math.cos(y), s = Math.sin(y), dx = +(a[1] || 0), dz = +(a[2] || 0), v = new THREE.Vector3(o.x + dx * c + dz * s, o.y, o.z - dx * s + dz * c); v.y = this.ground.height(v.x, v.z, o.y + .1) + +(a[3] || 0); return v; }
    const q = A[place]; if (!q) return this.at([place, ...(a as number[])]); const y = q.yaw * Math.PI / 180, c = Math.cos(y), s = Math.sin(y), x = q.x + +a[0] * c + +a[1] * s, z = q.z - +a[0] * s + +a[1] * c; return new THREE.Vector3(x, this.land.height(x, z) + +(a[2] || 0), z);
  }
  placeYaw(place: string) { const a = (layout.anchors as Record<string, { yaw: number }>)[place]; return a ? a.yaw * Math.PI / 180 : this.town.places[place]?.yaw ?? 0; }
  road(id: string): [number, number][] { const back = id.startsWith('-'), r = layout.roads.find(r => r.id === id.replace('-', ''))!, p = r.pts.map(q => [q[0], q[1]] as [number, number]); return back ? p.reverse() : p; }
  setTime(t: Time, s = 0) { if (t === this.time && s) return; this.time = t; this.land.setTime(t, s); this.town.setTime(t); (this.people as { hour?(t: string): void } | undefined)?.hour?.(t); }

  // You -----------------------------------------------------------------------------------------------------
  /** The trailer's camera: takes the eyes over, used only by tools/film.mjs. */
  film: ((c: THREE.PerspectiveCamera) => void) | null = null;
  put(p: THREE.Vector3, yaw: number, pitch = 0) { this.feet.copy(p); this.feet.y = this.ground.height(p.x, p.z, p.y + .6); this.yaw = yaw; this.pitch = pitch; this.vel.set(0, 0); this.snap = true; }
  yawTo(p: THREE.Vector3) { return Math.atan2(this.feet.x - p.x, this.feet.z - p.z); }
  /** Keep the player inside a shape for a while (a room during a quiet moment); null lets them go anywhere. */
  fence(f: ((x: number, z: number) => boolean) | null) { this.gate = f; }
  jolt(v: number) { this.shake = Math.max(this.shake, v * this.motion); }
  fade(to: number, s: number, white = false) { this.veil.material.color.set(white ? 0xfff6e6 : 0); this.veilTo = to; this.veilK = 1 / Math.max(.01, s); return new Promise<void>(r => setTimeout(r, s * 1000)); }
  get head() { return this.camera.getWorldPosition(new THREE.Vector3()); }
  get gaze() { return this.camera.getWorldDirection(new THREE.Vector3()); }
  dist(p: THREE.Vector3) { return Math.hypot(p.x - this.feet.x, p.z - this.feet.z); }
  /** Angle between where you look and a point, in radians. */
  off(p: THREE.Vector3) { return this.gaze.angleTo(p.clone().sub(this.head)); }

  update(dt: number) {
    this.t += dt; const c = this.ctl, xr = this.r.xr.isPresenting; c.read(dt); this.yaw += c.yaw; this.pitch = Math.max(-1.35, Math.min(1.4, this.pitch + c.pitch));
    if (!xr) this.follow(dt); const headYaw = xr ? Math.atan2(-this.gaze.x, -this.gaze.z) : this.yaw, top = (c.run ? 5.2 : c.touch ? 3.4 : 2.7) * this.pace * (this.free ? 1 : 0), s = Math.sin(headYaw), k = Math.cos(headYaw), wx = (c.x * k + c.z * s) * top, wz = (-c.x * s + c.z * k) * top, a = 1 - Math.exp(-dt * (wx || wz ? 14 : 22)); this.vel.x += (wx - this.vel.x) * a; this.vel.y += (wz - this.vel.y) * a;
    const f = this.feet, ox = f.x, oz = f.z; let nx = f.x + this.vel.x * dt, nz = f.z + this.vel.y * dt; const p = { x: nx, z: nz }; this.ground.solve(p, f.y); nx = p.x; nz = p.z;
    let near = false; for (const q of this.cast.values()) { const g = q.group.position, dx = nx - g.x, dz = nz - g.z, d = Math.hypot(dx, dz); if (d < .5 && d > .01 && Math.abs(g.y - f.y) < 1.4) { near = true; if (this.shove < .7 && d < .46) { nx = g.x + dx / d * .46; nz = g.z + dz / d * .46; } } } this.shove = near ? this.shove + (Math.hypot(this.vel.x, this.vel.y) > .4 ? dt : 0) : 0; for (const q of this.cast.values()) { const g = q.group.position, d = Math.hypot(this.feet.x - g.x, this.feet.z - g.z); if (d < .4 && this.shove > .7) q.group.visible = false; else if (d > .6 && !q.group.visible) q.group.visible = true; }
    const lim = 470; nx = Math.max(-lim, Math.min(lim, nx)); nz = Math.max(-lim, Math.min(lim, nz)); if (this.gate && !this.gate(nx, nz) && this.gate(ox, oz)) { nx = ox; nz = oz; }
    const gy = this.ground.height(nx, nz, f.y); if (gy - f.y > .75 && !this.snap) { nx = ox; nz = oz; } else f.y += this.snap ? gy - f.y : (gy - f.y) * Math.min(1, dt * 12); f.x = nx; f.z = nz; this.snap = false;
    if (c.jump && !this.hop && !this.vy && this.free && !xr && this.eye > EYE - .1) this.vy = 3.9; if (this.vy || this.hop) { this.vy -= dt * 14; this.hop += this.vy * dt; if (this.hop <= 0) { this.hop = this.vy = 0; this.onStep?.(true); } }
    this.speed = Math.hypot(nx - ox, nz - oz) / Math.max(dt, 1e-3); if (!this.hop && this.speed > .3 && this.speed < 9) { this.bob += dt * (3.6 + this.speed * 1.5); const n = Math.floor(this.bob / Math.PI); if (n !== this.stepAt) { this.stepAt = n; this.onStep?.(this.speed > 3.6); } }
    const amp = Math.min(1, this.speed / 2) * .022 * this.motion; this.shake = Math.max(0, this.shake - dt * 2.2); this.rig.position.copy(f);
    if (xr) { this.rig.rotation.y = this.yaw; } else { this.rig.rotation.y = 0; const j = this.shake * .012; this.camera.position.set(Math.cos(this.bob) * amp * .6 + Math.sin(this.t * 71) * j, this.eye + this.hop + Math.abs(Math.sin(this.bob)) * amp + Math.sin(this.t * 83) * j, 0); this.camera.rotation.set(this.pitch + Math.sin(this.t * 67) * j * .5, this.yaw, 0); }
    this.veilAt += Math.sign(this.veilTo - this.veilAt) * Math.min(Math.abs(this.veilTo - this.veilAt), dt * this.veilK); this.veil.material.opacity = this.veilAt; this.veil.visible = this.veilAt > .003;
    const zt = this.motion < .5 || xr ? 1 : this.zoom; if (Math.abs(zt - this.zoomAt) > .001) { this.zoomAt += (zt - this.zoomAt) * (1 - Math.exp(-dt * .9)); this.camera.fov = this.fov / this.zoomAt; this.camera.updateProjectionMatrix(); }
    const h = this.camera; this.film?.(h); h.updateMatrixWorld(); this.lights.update(dt, this.t, this.head); this.land.update(dt, this.t, h); if (this.town.group.visible) this.town.update(dt, this.t, h); this.people.update(dt, this.t, h); this.things?.update(dt, this.t, h);
  }
  /** With no mouse in hand, your head eases round the way you walk sideways, so the keys alone can take you anywhere. */
  private follow(dt: number) { const c = this.ctl; if ((c.locked && c.lookedAt > 0) || c.touch || Math.abs(c.x) < .2 || this.speed < 1 || performance.now() - c.lookedAt < 2500) return; this.yaw -= c.x * .9 * Math.min(1, this.speed / 2.4) * dt; }
  private hop = 0; private vy = 0;
  crouch(v: number) { this.eye = EYE - v; }
  /** What it draws through: shade in corners, glow round flames, night eyes. Null draws straight to the screen, as headsets do. */
  lens: Lens | null = null;
  draw() { const l = this.lens; if (!l || this.r.xr.isPresenting) return this.r.render(this.scene, this.camera); const on = this.veil.visible; this.veil.visible = false; l.night += ((this.time === 'night' ? 1 : 0) - l.night) * .05; l.draw(this.scene, this.camera, this.t, on ? this.veilAt : 0, this.veil.material.color); this.veil.visible = on; }
}
