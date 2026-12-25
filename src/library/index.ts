import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { small } from '../lite';
import { shared, surface, type Surf } from './material';
import { Post } from './post';
import { flames, lampGlass, windowGlass, moonbeam, dust, type Flame } from './air';
import { StoryBook, PageSet, disposeShared, type BookTex } from './book';
import { loadFonts } from './pages';
import { Floor, Input } from './walk';

export interface LibraryBook { id: string; order: number; title: string; ref: string; roleLine: string; blurb: string; cover: string; done: boolean; /** false: the book stays shut under a slip that says it is coming */ ready?: boolean; /** books of one group lie together on the big table */ group?: string; /** chapters: shown as books of their own, in one group */ parts?: { id: string; title: string; ref: string; roleLine: string; ready?: boolean; done?: boolean; blurb?: string; cover?: string }[] }
interface Desk { i: number; p: number[]; yaw: number; tilt: number; stand: number[]; lamp: number; light?: number[] }
interface Meta { bounds: number[]; desks: Desk[]; flames: { p: number[]; s: number; k: string }[]; colliders: number[][]; window: { hw: number; z0: number; z1: number; y: number }; start: number[]; table: number[]; moon: number[]; le: number; mats: Record<string, { ns?: number; rm?: number; ro?: number; metal?: number; spec?: number; tint?: number; map?: string }>; probes: { up: number[]; down: number[]; lamp: number }[]; expo?: number }
interface Pose { p: THREE.Vector3; q: THREE.Quaternion }

const BASE = import.meta.env.BASE_URL + 'library/', EYE = 1.6, V = (p: number[]) => new THREE.Vector3(p[0], p[2] ?? 0, -p[1]);
const XMAS = ['hills', 'road', 'shepherd', 'star'], WALL = 10;
/** books in reading order, chapters unfolded into books of their own */
const unfold = (bs: LibraryBook[]): LibraryBook[] => [...bs].sort((a, c) => a.order - c.order).flatMap(b => b.parts ? b.parts.map(p => ({ blurb: '', cover: `stories/${p.id}/cover.jpg`, done: b.done, ...p, order: b.order, group: b.id })) : [XMAS.includes(b.id) ? { group: 'christmas', ...b } : b]);
const smooth = (t: number) => { t = Math.min(1, Math.max(0, t)); return t * t * t * (t * (t * 6 - 15) + 10); };
const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));
const wrapA = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

/** the room comes gzipped (tools/library/glb.mjs); a host may have unpacked it already */
async function loadRoom(url: string, on: (f: number) => void) {
  const r = await fetch(url); if (!r.ok || !r.body) throw new Error(`${url}: ${r.status}`); const all = +(r.headers.get('content-length') ?? 0), rd = r.body.getReader(), parts: Uint8Array<ArrayBuffer>[] = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; if (all) on(Math.min(1, n / all)); }
  const b = new Blob(parts), h = new Uint8Array(await b.slice(0, 2).arrayBuffer()), data = h[0] === 0x1f && h[1] === 0x8b ? await new Response(b.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : await b.arrayBuffer();
  return new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(data, '');
}

export class Library {
  onNear?: (book: LibraryBook | null) => void; onPick?: (book: LibraryBook) => void;
  scene = new THREE.Scene(); camera = new THREE.PerspectiveCamera(62, 1.6, .02, 60); post: Post; stories: StoryBook[] = []; pos = new THREE.Vector3(0, 0, -1.45); yaw = 0; pitch = 0; near: StoryBook | null = null; free: Pose | null = null; adapt = true; ready = false; floor!: Floor; input: Input;
  private meta!: Meta; private vel = new THREE.Vector3(); private time = 0; private bob = 0; private bobK = 0; private route: [number, number][] = []; private face: StoryBook | null = null; private lookTo: { yaw: number; pitch: number } | null = null; private fl!: ReturnType<typeof flames>; private lampOf: number[] = [];
  private lean: { book: StoryBook; t: number; dir: 1 | -1; from: Pose; dur: number } | null = null; private sets: PageSet[] = []; private trash: { dispose(): void }[] = []; private reduced: boolean; private glow = 0; private ray = new THREE.Raycaster(); private fps: number[] = []; private motes!: THREE.Points; private rise!: THREE.Points; private hot = 0; private stands: THREE.Vector3[] = []; private yaws: number[] = []; private veilTo = 0; private marker!: THREE.Mesh; private idle = 0; private gone = false;

  constructor(private renderer: THREE.WebGLRenderer, private books: LibraryBook[], opts: { reducedMotion?: boolean } = {}) {
    this.reduced = !!opts.reducedMotion || matchMedia('(prefers-reduced-motion: reduce)').matches; this.post = new Post(renderer); this.input = new Input(renderer.domElement);
    const s = renderer.getDrawingBufferSize(new THREE.Vector2()); this.camera.aspect = s.x / Math.max(1, s.y); this.post.size(s.x, s.y); this.fov();
  }

  async load(onProgress: (f: number) => void) {
    let done = 0, total = 30; const tick = () => onProgress(Math.min(.97, ++done / total)); const meta: Meta = this.meta = await (await fetch(BASE + 'room.json')).json(); tick();
    const bl = new THREE.ImageBitmapLoader(); bl.setOptions({ imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    const tex = async (f: string, srgb: boolean, tile = true, mip = true) => { const im = await bl.loadAsync(BASE + f); const t = new THREE.Texture(im as unknown as HTMLImageElement); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = tile ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = mip ? small ? 4 : 8 : 1; if (small) t.onUpdate = () => { im.close(); t.onUpdate = null; }; t.generateMipmaps = mip; if (!mip) t.minFilter = THREE.LinearFilter; t.needsUpdate = true; this.trash.push(t); tick(); return t; };
    const names = Object.keys(meta.mats), maps = new Set(names.map(n => meta.mats[n].map ?? n)); total = maps.size * 2 + 9;
    const T: Record<string, Promise<[THREE.Texture, THREE.Texture]>> = {}; for (const m of maps) T[m] = Promise.all([tex(`tex/${m}.webp`, true), tex(`tex/${m}_n.jpg`, false)]);
    const lm = [0, 1].map(a => Promise.all([tex(`lm${a}_e.webp`, false, false, false), tex(`lm${a}_d.webp`, false, false, false)]));
    const [gltf, env, night] = await Promise.all([loadRoom(BASE + (small ? 'room-lite.glb' : 'room.glb'), f => onProgress(f * .5)), tex('env.webp', false), tex('night.webp', true, false), loadFonts()]); tick();
    env.wrapT = THREE.ClampToEdgeWrapping; shared.uEnv.value = env; shared.uLE.value = meta.le; shared.uTable.value.copy(V([meta.table[0], meta.table[1], 1.2]));
    const flat = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); flat.colorSpace = THREE.SRGBColorSpace; flat.needsUpdate = true; this.trash.push(flat);
    const TX: Record<string, [THREE.Texture, THREE.Texture]> = {}; for (const m of maps) TX[m] = await T[m]; const LM = await Promise.all(lm);
    const surfOf = (n: string): Surf => { const q = meta.mats[n], [map, nr] = TX[q.map ?? n]; return { map, nr, ns: q.ns, rm: q.rm, ro: q.ro, metal: q.metal, spec: q.spec, tint: q.tint }; };
    const cache = new Map<string, THREE.Material>();
    gltf.scene.traverse(o => { const m = o as THREE.Mesh; if (!m.isMesh) return; const key = (m.material as THREE.Material).name; let mt = cache.get(key); if (!mt) { const [n, a] = key.split('|'); mt = n === 'lampglass' ? lampGlass() : n === 'glass' ? windowGlass(night) : surface(surfOf(n), a === 'v' ? 'vertex' : { e: LM[+a][0], d: LM[+a][1] }, n === 'wax' ? { WAX: '' } : {}); cache.set(key, mt); this.trash.push(mt); }
      (m.material as THREE.Material).dispose(); m.material = mt; m.matrixAutoUpdate = false; m.updateMatrix(); if (key.startsWith('lampglass')) m.renderOrder = 5; this.trash.push(m.geometry); });
    this.scene.add(gltf.scene);
    // light in the air
    const dir = V([meta.moon[0], meta.moon[1], meta.moon[2]]).normalize(); this.fl = flames(meta.flames.map(f => ({ p: V(f.p).toArray() as [number, number, number], s: f.s, k: f.k }) as Flame), night); this.motes = dust(1100, dir, meta.window); this.scene.add(this.fl.group, moonbeam(meta.window, dir), this.motes);
    this.lampOf = meta.desks.map(d => d.lamp); meta.desks.slice(0, WALL).forEach((d, i) => shared.uLampPos.value[i].copy(V(meta.flames[d.lamp].p)));
    this.floor = new Floor([meta.bounds[0], -meta.bounds[3], meta.bounds[2], -meta.bounds[1]], meta.colliders.map(c => [c[0], -c[3], c[2], -c[1]]));
    // the ten books
    const bt: BookTex = { leather: { ...surfOf('leather'), tint: undefined }, vellum: { ...surfOf('parchment'), tint: undefined }, edges: { ...surfOf('vellumedge'), tint: undefined }, leatherImg: TX.leather[0].image as CanvasImageSource, vellumImg: TX.parchment[0].image as CanvasImageSource, flat };
    // the bitmaps are stored upside down for the GPU; turn them back for the canvas
    for (const k of ['leatherImg', 'vellumImg'] as const) { const im = bt[k] as ImageBitmap, c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d')!; x.translate(0, c.height); x.scale(1, -1); x.drawImage(im, 0, 0); bt[k] = c; }
    const all = unfold(this.books), together = all.some(b => b.group), walls = [...Array(WALL).keys()].filter(i => !together || i !== 6), table = meta.desks.map((_, i) => i).slice(WALL);
    this.sets = Array.from({ length: 2 + (together ? table.length : 0) }, () => new PageSet());
    for (const [k, b] of all.entries()) {
      const i = (b.group ? table : walls).shift(), d = i === undefined ? undefined : meta.desks[i]; if (i === undefined || !d) continue; const pr = meta.probes[i], lp = d.light ? V(d.light) : shared.uLampPos.value[i], col = new THREE.Color(1, .64, .33).multiplyScalar(pr.lamp);
      const s = new StoryBook(b, k + 1, i, bt, { pos: lp.clone().add(new THREE.Vector3(0, .02, 0)), col, up: new THREE.Color(...pr.up), down: new THREE.Color(...pr.down) }, this.sets), g = s.group;
      const c = Math.cos(d.tilt), n = Math.sin(d.tilt), R = (x: number, y: number, z: number) => V([x * Math.cos(d.yaw) - y * Math.sin(d.yaw), x * Math.sin(d.yaw) + y * Math.cos(d.yaw), z]);
      g.matrixAutoUpdate = false; g.matrix.makeBasis(R(1, 0, 0), R(0, c, n), R(0, -n, c)).setPosition(V(d.p)); g.updateMatrixWorld(true); s.setDone(b.done); this.stories.push(s); this.stands.push(V(d.stand)); this.yaws.push(Math.atan2(-R(0, 1, 0).x, -R(0, 1, 0).z)); this.scene.add(g);
    }
    this.makeRise(); this.makeMarker(); this.pos.copy(V([meta.start[0], meta.start[1], 0])); if (meta.expo) this.post.final.uniforms.expo.value = meta.expo;
    // compile and upload now, so the first steps don't stutter
    this.place(); this.scene.traverse(o => { if ((o as THREE.Mesh).isMesh) { o.userData.fc = o.frustumCulled; o.frustumCulled = false; } }); await this.renderer.compileAsync(this.scene, this.camera).catch(() => {}); this.post.veil = 1; this.post.render(this.scene, this.camera, 0); this.scene.traverse(o => { if ('fc' in o.userData) { o.frustumCulled = o.userData.fc; delete o.userData.fc; } }); this.stories.forEach(s => s.group.traverse(o => { o.frustumCulled = false; }));
    this.ready = true; onProgress(1);
  }

  /** sparks of light that climb from the open page */
  private makeRise() {
    const n = 46, g = new THREE.BufferGeometry(), p = new Float32Array(n * 3); for (let i = 0; i < n; i++) p.set([Math.random(), Math.random(), Math.random()], i * 3); g.setAttribute('position', new THREE.BufferAttribute(p, 3));
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uTime: shared.uTime, k: { value: 0 }, uPx: { value: 900 } },
      vertexShader: `uniform float uTime, k, uPx; varying float vA; void main() { float t = fract(position.y + uTime * (.05 + .05 * position.z)); vec3 q = vec3((position.x - .5) * .72 + sin(uTime * .7 + position.z * 30.) * .02 * (1. + t * 2.), (position.z - .5) * .38, .05 + t * .55); vec4 v = modelViewMatrix * vec4(q, 1.); vA = k * smoothstep(0., .12, t) * pow(1. - t, 1.6); gl_PointSize = max(1.5, uPx * (.0022 + .002 * position.x) / -v.z); gl_Position = projectionMatrix * v; }`,
      fragmentShader: `varying float vA; void main() { vec2 q = gl_PointCoord * 2. - 1.; float a = max(0., 1. - dot(q, q)); gl_FragColor = vec4(vec3(1., .66, .30) * a * a * vA * 1.6, 1.); }` });
    this.rise = new THREE.Points(g, m); this.rise.frustumCulled = false; this.rise.renderOrder = 8; this.rise.matrixAutoUpdate = false; this.rise.visible = false; this.scene.add(this.rise); this.trash.push(g, m);
  }
  private makeMarker() {
    const g = new THREE.PlaneGeometry(.5, .5).rotateX(-Math.PI / 2), m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { k: { value: 0 } }, vertexShader: `varying vec2 v; void main() { v = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`, fragmentShader: `varying vec2 v; uniform float k; void main() { float r = length(v), w = .3 + .5 * (1. - k); gl_FragColor = vec4(vec3(1., .7, .4) * k * .10 * (smoothstep(.10, .0, abs(r - w)) + .5 * smoothstep(w, 0., r)), 1.); }` });
    this.marker = new THREE.Mesh(g, m); this.marker.renderOrder = 3; this.scene.add(this.marker); this.trash.push(g, m);
  }

  private fov() { const a = this.camera.aspect, h = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(58) / 2) / a) * 180 / Math.PI; this.camera.fov = Math.min(78, Math.max(56, h)); this.camera.updateProjectionMatrix(); }
  resize(w: number, h: number) { const pr = this.renderer.getPixelRatio(); this.camera.aspect = w / Math.max(1, h); this.fov(); this.post.size(Math.round(w * pr), Math.round(h * pr)); const px = h * pr; if (this.motes) { (this.motes.material as THREE.ShaderMaterial).uniforms.uPx.value = px; (this.rise.material as THREE.ShaderMaterial).uniforms.uPx.value = px; } }

  enter(from?: string) {
    const i = from ? this.stories.findIndex(s => s.book.id === from || s.book.group === from) : -1; this.lean = null; this.route = []; this.face = null; this.lookTo = null; this.vel.set(0, 0, 0); this.gone = false; this.post.picA = 0; this.setNear(null);
    if (i >= 0) {
      const s = this.stories[i]; this.pos.copy(this.stands[i]); this.floor.solve(this.pos); this.aim(s); this.yaw = this.lookTo!.yaw; this.pitch = this.lookTo!.pitch; this.lookTo = null; if (s.ready) { s.open(this.time); s.o = 1; s.pose(1); } this.setNear(s); this.place(); this.post.veil = this.reduced || !s.ready ? 1 : 0; this.veilTo = 0;
      if (!this.reduced && s.ready) this.lean = { book: s, t: 1, dir: -1, from: this.pose(), dur: 1.7 };
    } else { this.pos.copy(V([this.meta.start[0], this.meta.start[1], 0])); this.yaw = 0; this.pitch = -.02; this.post.veil = 1; this.veilTo = 0; }
    this.input.start();
  }
  leave() { this.input.stop(); this.route = []; this.vel.set(0, 0, 0); if (this.marker) this.marker.visible = false; }
  setDone(id: string) { for (const s of this.stories) if (s.book.id === id || s.book.group === id) s.setDone(true); const b = this.books.find(k => k.id === id); if (b) b.done = true; }

  private pose(): Pose { return { p: this.camera.position.clone(), q: this.camera.quaternion.clone() }; }
  private aim(s: StoryBook) { const c = s.centre(), i = this.stories.indexOf(s), e = this.route.length ? this.stands[i] : this.pos, dx = c.x - e.x, dz = c.z - e.z; this.lookTo = { yaw: Math.atan2(-dx, -dz), pitch: Math.atan2(c.y - .02 - EYE, Math.hypot(dx, dz)) }; }
  private setNear(s: StoryBook | null) { if (s === this.near) return; if (!this.near?.book.group) this.near?.close(); this.near = s; if (s?.ready) s.open(this.time); this.onNear?.(s ? s.book : null); }

  goTo(id: string) { const i = this.stories.findIndex(s => s.book.id === id); if (i < 0) return; const p = this.stands[i]; this.route = this.floor.path(this.pos.x, this.pos.z, p.x, p.z); this.face = this.stories[i]; }
  pick(s = this.near) { if (!s || !s.ready || this.lean || s.o < .55) return false; s.loadPicture(); this.route = []; this.lean = { book: s, t: 0, dir: 1, from: this.pose(), dur: this.reduced ? .7 : 1.9 }; return true; }

  private hit(t: { x: number; y: number }): { book?: StoryBook; floor?: THREE.Vector3 } {
    const r = this.renderer.domElement.getBoundingClientRect(); this.ray.setFromCamera(new THREE.Vector2((t.x - r.left) / r.width * 2 - 1, 1 - (t.y - r.top) / r.height * 2), this.camera); const o = this.ray.ray.origin, d = this.ray.ray.direction, box = new THREE.Box3(), v = new THREE.Vector3();
    let best: StoryBook | undefined, bd = 1e9; for (const s of this.stories) { const c = s.centre(v.clone()); box.setFromCenterAndSize(c, s.book.group ? new THREE.Vector3(.56, .45, .95) : new THREE.Vector3(1.0, .55, 1.0)); const h = this.ray.ray.intersectBox(box, v); if (h) { const q = h.distanceTo(o); if (q < bd) { bd = q; best = s; } } }
    // first solid thing along the ray: piers hide what is behind them
    let wall = 1e9; for (const b of this.floor.boxes) { const tall = b[2] - b[0] > 1 && Math.abs(b[2] - b[0] - 1.15) < .02; box.set(new THREE.Vector3(b[0], 0, b[1]), new THREE.Vector3(b[2], tall ? 4.8 : .85, b[3])); const h = this.ray.ray.intersectBox(box, v); if (h) wall = Math.min(wall, h.distanceTo(o)); }
    if (best && bd < wall + .9) return { book: best }; if (d.y < -.02) { const k = -o.y / d.y; if (k < wall + .5) return { floor: o.clone().addScaledVector(d, k) }; if (wall < 1e8) return { floor: o.clone().addScaledVector(d, wall) }; } return {};
  }

  private walk(dt: number) {
    const I = this.input, k = I.keys, T = I.thumbs; I.read(); T.say(this.near?.ready && this.near.o > .55 && !this.lean ? 'Open' : ''); this.yaw += I.dYaw; this.pitch = Math.max(-1.15, Math.min(.95, this.pitch + I.dPitch)); if (I.dYaw || I.dPitch) { this.lookTo = null; } I.dYaw = I.dPitch = 0;
    if (I.tap) { const h = this.hit(I.tap); I.tap = null; if (h.book) { if (h.book === this.near && this.near.o > .55) this.pick(); else this.goTo(h.book.book.id); } else if (h.floor) { this.route = this.floor.path(this.pos.x, this.pos.z, h.floor.x, h.floor.z); this.face = null; this.lookTo = null; const e = this.route.at(-1); if (e) { this.marker.position.set(e[0], .035, e[1]); this.marker.visible = true; (this.marker.material as THREE.ShaderMaterial).uniforms.k.value = 1; } } }
    if (I.use) { I.use = false; this.pick(); }
    if (I.hover && (this.hot = (this.hot + 1) % 6) === 0) this.renderer.domElement.style.cursor = I.dragging ? 'grabbing' : this.hit(I.hover).book ? 'pointer' : 'grab';
    let f = (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0), s = (k.has('KeyD') ? 1 : 0) - (k.has('KeyA') ? 1 : 0); f -= T.z; s += T.x; const turn = (k.has('ArrowLeft') ? 1 : 0) - (k.has('ArrowRight') ? 1 : 0); if (turn) { this.yaw += turn * dt * 1.9; this.lookTo = null; }
    let tx = 0, tz = 0, sp = k.has('ShiftLeft') ? 3.4 : 2.4; if (f || s) { this.route = []; this.face = null; const l = Math.max(1, Math.hypot(f, s)); f /= l; s /= l; tx = -Math.sin(this.yaw) * f + Math.cos(this.yaw) * s; tz = -Math.cos(this.yaw) * f - Math.sin(this.yaw) * s; }
    else if (this.route.length) { let [x, z] = this.route[0], dx = x - this.pos.x, dz = z - this.pos.z, d = Math.hypot(dx, dz); const last = this.route.length === 1; while (d < (last ? .05 : .22)) { this.route.shift(); if (!this.route.length) break; [x, z] = this.route[0]; dx = x - this.pos.x; dz = z - this.pos.z; d = Math.hypot(dx, dz); }
      if (this.route.length) { let rem = d; for (let i = 1; i < this.route.length; i++) rem += Math.hypot(this.route[i][0] - this.route[i - 1][0], this.route[i][1] - this.route[i - 1][1]); tx = dx / d; tz = dz / d; sp = Math.min(2.5, .25 + rem * 2.6);
        if (this.face && rem < 1.7) this.aim(this.face); else if (!I.dragging && performance.now() - I.touched > 600) this.lookTo = { yaw: Math.atan2(-dx, -dz), pitch: -.06 }; }
      else { if (this.face) this.aim(this.face); else this.lookTo = null; this.face = null; } }
    if (this.near && this.lookTo && !this.route.length && !f && !s && this.vel.lengthSq() > 1e-5) this.aim(this.near); // still gliding to a stop
    if (this.lookTo) { const e = wrapA(this.lookTo.yaw - this.yaw), g = 1 - Math.exp(-3.2 * dt); this.yaw += Math.max(-2.6 * dt, Math.min(2.6 * dt, e * g)); this.pitch += (this.lookTo.pitch - this.pitch) * g; if (Math.abs(e) < .004 && Math.abs(this.lookTo.pitch - this.pitch) < .004 && !this.route.length && this.vel.lengthSq() < 1e-5) this.lookTo = null; }
    this.vel.x = damp(this.vel.x, tx * sp, tx || tz ? 7 : 9, dt); this.vel.z = damp(this.vel.z, tz * sp, tx || tz ? 7 : 9, dt); const px = this.pos.x, pz = this.pos.z; this.pos.x += this.vel.x * dt; this.pos.z += this.vel.z * dt; this.floor.solve(this.pos); const moved = Math.hypot(this.pos.x - px, this.pos.z - pz) / Math.max(dt, 1e-4); this.vel.x = (this.pos.x - px) / Math.max(dt, 1e-4); this.vel.z = (this.pos.z - pz) / Math.max(dt, 1e-4);
    if (this.route.length && moved < .04) { this.idle += dt; if (this.idle > .5) { this.route = []; this.idle = 0; } } else this.idle = 0;
    { const n = this.near, w = n?.ready ? .47 : .25, need = n ? w / (Math.tan(THREE.MathUtils.degToRad(this.camera.fov) / 2) * this.camera.aspect) : 0, have = n ? n.centre().distanceTo(new THREE.Vector3(this.pos.x, EYE, this.pos.z)) : 0; this.back = damp(this.back, Math.min(.8, Math.max(0, need - have)), 3, dt); }
    this.bobK = damp(this.bobK, Math.min(1, moved / 2), 6, dt); this.bob += moved * dt * 4.1;
    // which book are we standing at?
    let b: StoryBook | null = null, bs = 1e9; this.stories.forEach((q, i) => { const d = Math.hypot(this.pos.x - this.stands[i].x, this.pos.z - this.stands[i].z), a = Math.abs(wrapA(this.yaws[i] - this.yaw)), lim = q === this.near ? 1.15 : .78; if (d < lim && a < (q === this.near ? 1.75 : 1.25) && d < bs) { bs = d; b = q; } });
    if (b !== this.near) { this.setNear(b); if (b && !I.dragging && !this.route.length && !f && !s) this.aim(b); } else if (b && !this.lookTo && moved < .05 && this.near!.ready && this.near!.o < 1 && performance.now() - I.touched > 900 && !turn) this.aim(b);
  }
  private back = 0;
  private place() {
    const c = this.camera, k = this.reduced ? 0 : this.bobK, t = this.time, br = this.reduced ? 0 : 1; const sx = Math.sin(this.bob * .5 * Math.PI) * .012 * k, sy = -Math.abs(Math.sin(this.bob * .5 * Math.PI)) * .020 * k + .010 * k;
    c.position.set(this.pos.x + Math.cos(this.yaw) * sx, EYE + sy + Math.sin(t * .9) * .003 * br, this.pos.z - Math.sin(this.yaw) * sx); c.rotation.set(this.pitch + Math.sin(t * .53) * .0022 * br, this.yaw + Math.sin(t * .37) * .003 * br, Math.sin(this.bob * .5 * Math.PI) * .0022 * k, 'YXZ');
    // a tall screen can't hold an open book from here: ease back until it fits
    if (this.back > .001) c.position.addScaledVector(c.getWorldDirection(new THREE.Vector3()), -this.back);
  }

  private leaning(dt: number) {
    const L = this.lean!, s = L.book; L.t += dt / L.dur * L.dir; const t = Math.min(1, Math.max(0, L.t)), e = this.reduced ? 0 : smooth(t), P = s.picture(), f = Math.tan(THREE.MathUtils.degToRad(this.camera.fov) / 2), asp = this.camera.aspect;
    const d = Math.min(P.hh / f, P.hw / (f * asp)) * .97, to = P.c.clone().addScaledVector(P.n, d), z = P.n, x = new THREE.Vector3().crossVectors(P.u, z), q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, P.u, z));
    // rise over the book first, then sink towards the page
    const mid = P.c.clone().addScaledVector(P.n, .62).lerp(L.from.p, .25), a = L.from.p.clone().lerp(mid, e), b = mid.clone().lerp(to, e); this.camera.position.copy(a.lerp(b, e)); this.camera.quaternion.slerpQuaternions(L.from.q, q, smooth(Math.min(1, t * 1.25)) * (this.reduced ? 0 : 1)); s.flat(e);
    const u = this.post.final.uniforms; if (s.pic) { u.pic.value = s.pic; u.picAspect.value = s.picAspect; } this.post.picA = s.pic ? (this.reduced ? t : smooth((t - .80) / .19)) : 0;
    if (L.dir > 0 && L.t >= 1) { this.post.picA = s.pic ? 1 : 0; if (!this.gone) { this.gone = true; this.input.use = false; this.onPick?.(s.book); } L.t = 1; } else if (L.dir < 0 && L.t <= 0) { this.lean = null; this.post.picA = 0; s.flat(0); }
  }

  update(dt: number) {
    if (!this.ready) return; const raw = dt; dt = Math.min(dt, .05); this.time += dt; const t = this.time; shared.uTime.value = t % 1000;
    if (this.free) { this.camera.position.copy(this.free.p); this.camera.quaternion.copy(this.free.q); } else if (this.lean) this.leaning(dt); else { if (this.input.on) this.walk(dt); this.place(); }
    // the books on the table open one after another as you come up to them, and stay open while you are about
    if (!this.free) { let k = 0; for (const s of this.stories) if (s.book.group && s.ready) { const c = s.centre(), d = Math.hypot(c.x - this.pos.x, c.z - this.pos.z); if (!s.want && d < 5.9 - k * .35) s.open(t); else if (s.want && d > 8.5 && s !== this.near && !this.lean) s.close(); k++; } }
    for (const s of this.stories) s.update(dt, this.reduced);
    // flames breathe; the lamp of a finished story burns higher, and the one you stand at leans up to meet you
    const G = shared.uLampGain.value, ga = this.fl.gain.array as Float32Array, w = (i: number) => this.reduced ? 1 : 1 + .045 * Math.sin(t * 7.1 + i * 9.7) * Math.sin(t * 2.3 + i * 4.1) + .03 * Math.sin(t * 13.7 + i * 3.3) - .10 * Math.max(0, Math.sin(t * .61 + i * 2.7) * Math.sin(t * 3.9 + i) - .72);
    this.stories.forEach(s => { const i = s.slot, q = (!s.ready ? .5 : s.book.done ? 1.5 : 1.15) * (1 + .22 * s.o); if (i < WALL) G[i] = q * w(i); }); shared.uCandle.value = w(20); for (let i = 0; i < ga.length / 2; i++) { const l = this.lampOf.indexOf(i); ga[i * 2] = l >= 0 ? G[l] : w(i + 11); } this.fl.gain.needsUpdate = true;
    // light out of the open book
    const n = this.near ?? this.stories.find(s => s.o > 0 && !s.book.group) ?? null, go = n ? Math.pow(Math.max(0, (n.o - .30) / .7), 1.5) : 0; this.glow = damp(this.glow, go, 5, dt); const lk = this.lean ? 1 - smooth((this.lean.t - .3) / .6) * .55 : 1, gk = this.glow * lk * (.92 + .08 * Math.sin(t * 1.7) + .04 * Math.sin(t * 4.3));
    if (n) { shared.uGlowPos.value.set(0, .02, .17).applyMatrix4(n.group.matrixWorld); this.rise.matrix.copy(n.group.matrixWorld); n.glow(gk * .30); } shared.uGlowCol.value.setRGB(1, .62, .28).multiplyScalar(gk * .07); this.rise.visible = this.glow > .01; (this.rise.material as THREE.ShaderMaterial).uniforms.k.value = gk;
    for (const s of this.stories) if (s !== n) s.glow(s.book.group ? s.o * s.o * .10 : 0);
    if (this.marker.visible) { const u = (this.marker.material as THREE.ShaderMaterial).uniforms.k; u.value = damp(u.value, this.route.length ? .35 : 0, 2.5, dt); if (u.value < .01) this.marker.visible = false; }
    this.post.veil = damp(this.post.veil, this.veilTo, 2.2, dt); if (this.post.veil < .004) this.post.veil = 0; this.post.render(this.scene, this.camera, t); this.pace(raw);
  }
  /** drop the inner resolution a little if this machine can't hold 60 */
  private pace(dt: number) { if (!this.adapt || dt > .2) return; this.fps.push(dt); if (this.fps.length < 50) return; const m = [...this.fps].sort((a, b) => a - b)[25]; this.fps.length = 0; if (m > .0195) this.post.setScale(this.post.scale - .1); else if (m < .0115 && this.post.scale < 1) this.post.setScale(this.post.scale + .05); }
  dispose() { this.leave(); this.stories.forEach(s => s.dispose()); this.sets.forEach(s => { s.left.t.dispose(); s.right.t.dispose(); }); this.trash.forEach(t => t.dispose()); this.post.dispose(); this.fl?.group.traverse(o => { const m = o as THREE.Mesh; m.geometry?.dispose(); (m.material as THREE.Material)?.dispose?.(); }); disposeShared(); this.scene.clear(); this.ready = false; }
}
