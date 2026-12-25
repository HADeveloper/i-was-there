import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { surface, type Surf } from './material';
import { drawSlip, drawCover, drawLeft, drawPlain, drawRight, placeholder, canvasTex, PIC, PW, PH, type Leaf } from './pages';
import type { LibraryBook } from './index';

const W = .385, H = .44, CW = .402, CH = .462, T = .07, TH = .0055, TAU = T - 2 * TH, NX = 22, K = 9;
const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = (t: number) => { t = clamp(t); return t * t * (3 - 2 * t); };
const PIC_COVERS = ['#8c4a3a', '#6d5a3c', '#5b6a50', '#4d6470', '#3f5872', '#7a3f55', '#4a4f78', '#7b5f40', '#8a7040', '#75505a', '#54613f', '#6b3f36', '#46566e'];

/** where a page lies: heights along x from the gutter, m=0 closed block, m=1 lying open */
function rest(out: Float32Array, tau: number, m: number, zg: number) {
  const l = .042, rise = Math.max(0, TH + tau - zg), A = Math.min(1.15, rise / l * 1.12), ds = W / NX; let x = 0, z = zg;
  for (let i = 0; i <= NX; i++) {
    const s = i * ds, cx = .004 + s, cz = TH + tau; out[i * 2] = cx + (x - T / 2 - cx) * m; out[i * 2 + 1] = cz + (z - cz) * m;
    const a = A * Math.exp(-(s + ds / 2) / l) - .055 * (s / W) * m; x += Math.cos(a) * ds; z += Math.sin(a) * ds;
  }
}
const angle = (tau: number, zg: number, s: number) => { const l = .042; return Math.min(1.15, Math.max(0, TH + tau - zg) / l * 1.12) * Math.exp(-s / l) - .055 * (s / W); };

/** a block of pages: top surface plus its three cut edges */
class Stack {
  top = new THREE.BufferGeometry(); edge = new THREE.BufferGeometry(); private tp = new Float32Array((NX + 1) * 2 * 3); private tn = new Float32Array((NX + 1) * 2 * 3); private ep: Float32Array; private en: Float32Array;
  constructor(private left: boolean) {
    const uv: number[] = [], ix: number[] = [], col: number[] = []; for (let i = 0; i <= NX; i++) for (const j of [0, 1]) { uv.push(left ? 1 - i / NX : i / NX, j); col.push(1, 1, 1); }
    for (let i = 0; i < NX; i++) { const a = i * 2; left ? ix.push(a, a + 1, a + 2, a + 2, a + 1, a + 3) : ix.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    this.top.setAttribute('position', new THREE.BufferAttribute(this.tp, 3)); this.top.setAttribute('normal', new THREE.BufferAttribute(this.tn, 3)); this.top.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); this.top.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); this.top.setIndex(ix);
    const n = (NX + 1) * 4 + 4; this.ep = new Float32Array(n * 3); this.en = new Float32Array(n * 3); const eu: number[] = [], ei: number[] = [], ec: number[] = [];
    for (const k of [0, 1]) for (let i = 0; i <= NX; i++) for (const j of [0, 1]) { eu.push(i / NX * 1.1 + k * .37, j * .62 + k * .3); ec.push(.92, .86, .76); }
    for (const [u, v] of [[0, 0], [0, .62], [1.2, 0], [1.2, .62]]) { eu.push(u + .13, v + .6); ec.push(.92, .86, .76); }
    for (const k of [0, 1]) for (let i = 0; i < NX; i++) { const a = k * (NX + 1) * 2 + i * 2; (k === 0) !== left ? ei.push(a, a + 2, a + 1, a + 1, a + 2, a + 3) : ei.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); }
    const f = (NX + 1) * 4; left ? ei.push(f, f + 1, f + 2, f + 2, f + 1, f + 3) : ei.push(f, f + 2, f + 1, f + 1, f + 2, f + 3);
    this.edge.setAttribute('position', new THREE.BufferAttribute(this.ep, 3)); this.edge.setAttribute('normal', new THREE.BufferAttribute(this.en, 3)); this.edge.setAttribute('uv', new THREE.Float32BufferAttribute(eu, 2)); this.edge.setAttribute('color', new THREE.Float32BufferAttribute(ec, 3)); this.edge.setIndex(ei);
  }
  set(c: Float32Array) {
    const sg = this.left ? -1 : 1, cx = (i: number) => this.left ? -T - c[i * 2] : c[i * 2], { tp, tn, ep, en } = this;
    for (let i = 0; i <= NX; i++) {
      const a = Math.max(0, i - 1), b = Math.min(NX, i + 1); let nx = -(c[b * 2 + 1] - c[a * 2 + 1]) * sg, nz = Math.abs(c[b * 2] - c[a * 2]); const l = Math.hypot(nx, nz) || 1; nx /= l; nz /= l;
      for (const j of [0, 1]) { const o = (i * 2 + j) * 3; tp[o] = cx(i); tp[o + 1] = (j - .5) * H; tp[o + 2] = c[i * 2 + 1]; tn[o] = nx; tn[o + 1] = 0; tn[o + 2] = nz; }
      for (const k of [0, 1]) for (const j of [0, 1]) { const o = ((NX + 1) * 2 * k + i * 2 + j) * 3; ep[o] = cx(i); ep[o + 1] = (k - .5) * H; ep[o + 2] = j ? c[i * 2 + 1] : TH; en[o] = 0; en[o + 1] = k ? 1 : -1; en[o + 2] = 0; }
    }
    const f = (NX + 1) * 4; [[-.5, 0], [-.5, 1], [.5, 0], [.5, 1]].forEach(([y, j], q) => { const o = (f + q) * 3; ep[o] = cx(NX); ep[o + 1] = y * H; ep[o + 2] = j ? c[NX * 2 + 1] : TH; en[o] = sg; en[o + 1] = en[o + 2] = 0; });
    for (const g of [this.top, this.edge]) { g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true; }
  }
}

export interface BookTex { leather: Surf; vellum: Surf; edges: Surf; leatherImg: CanvasImageSource; vellumImg: CanvasImageSource; flat: THREE.Texture }
/** two sets of open-page canvases are enough: one book opening while another closes */
export class PageSet { left = canvasTex(PW, PH); right = canvasTex(PW, PH); owner: StoryBook | null = null; used = 0; }

let plain: Leaf | null = null;
export class StoryBook {
  group = new THREE.Group(); private rig = new THREE.Group(); o = 0; want = 0; pic: THREE.Texture | null = null; picAspect = 1.6; private picTried = false;
  private R = new Stack(false); private L = new Stack(true); private leaves: { g: THREE.BufferGeometry; a: THREE.Mesh; b: THREE.Mesh }[] = []; private front = new THREE.Group(); private spine: THREE.Mesh; private mats: THREE.ShaderMaterial[] = [];
  private pageL: THREE.ShaderMaterial; private pageR: THREE.ShaderMaterial; private leafBack: THREE.ShaderMaterial; private lastBack: THREE.ShaderMaterial; private lp: THREE.Mesh; private rm: THREE.Mesh; private plainL: THREE.ShaderMaterial; private ribbon: THREE.Mesh; private set: PageSet | null = null; private buf = new Float32Array((NX + 1) * 2); private shown = -1; private slip?: Leaf; private cover: { map: THREE.Texture; gilt: THREE.Texture };
  constructor(public book: LibraryBook, private n: number, public slot: number, tex: BookTex, probe: { pos: THREE.Vector3; col: THREE.Color; up: THREE.Color; down: THREE.Color }, private sets: PageSet[], private tx: BookTex = tex) {
    if (!plain) { plain = canvasTex(PW, PH); drawPlain(plain, tex.vellumImg); }
    const mk = (s: Surf, d = {}) => { const m = surface(s, probe, d); this.mats.push(m); return m; };
    this.cover = drawCover(book, n, tex.leatherImg, PIC_COVERS[(n - 1) % PIC_COVERS.length]);
    const tint = new THREE.Color(PIC_COVERS[(n - 1) % PIC_COVERS.length]).multiplyScalar(1.1);
    const lea = mk({ ...tex.leather, tint, ns: .6, spec: .035 }), art = mk({ map: this.cover.map, nr: tex.leather.nr, ns: .55, rm: 1.05, spec: .035 }, { GILT: '' }); art.uniforms.tGilt = { value: this.cover.gilt };
    const paste = mk({ ...tex.vellum, tint: 0xcbb894 }), edges = mk(tex.edges); const V = { nr: tex.vellum.nr, ns: .6, rm: 1, spec: .03 };
    this.pageL = mk({ map: plain.t, ...V }); this.pageR = mk({ map: plain.t, ...V }, { PIC: '' }); this.plainL = mk({ map: plain.t, ...V }); const lf = mk({ map: plain.t, ...V }); this.leafBack = mk({ map: plain.t, ...V }, { FLIPU: '' }); this.lastBack = mk({ map: plain.t, ...V }, { FLIPU: '' }); this.leafBack.side = this.lastBack.side = THREE.BackSide;
    Object.assign(this.pageR.uniforms, { tPic: { value: tex.flat }, uPicR: { value: new THREE.Vector4(0, 0, 1, 1) }, uPicOn: { value: 0 }, uPicFlat: { value: 0 } });
    const box = (w: number, h: number, d: number, m: THREE.Material[]) => { const g = new THREE.BoxGeometry(w, h, d); g.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 3).fill(1), 3));
      // one draw per material, not one per face
      const ms = [...new Set(m)], src = g.index!.array, ix: number[] = []; g.clearGroups(); ms.forEach((q, k) => { const from = ix.length; m.forEach((x, f) => { if (x === q) for (let i = 0; i < 6; i++) ix.push(src[f * 6 + i]); }); g.addGroup(from, ix.length - from, k); }); g.setIndex(ix); return new THREE.Mesh(g, ms.length > 1 ? ms : ms[0]); };
    const back = box(CW, CH, TH, [lea, lea, lea, lea, paste, lea]); back.position.set(CW / 2, 0, TH / 2);
    const fc = box(CW, CH, TH, [lea, lea, lea, lea, art, paste]); fc.position.set(CW / 2, 0, -TH / 2); this.front.add(fc);
    this.spine = box(T, CH, TH, [lea, lea, lea, lea, lea, lea]);
    const rm = this.rm = new THREE.Mesh(this.R.top, this.pageR), re = new THREE.Mesh(this.R.edge, edges); this.lp = new THREE.Mesh(this.L.top, this.pageL); const le = new THREE.Mesh(this.L.edge, edges); this.rig.add(back, this.front, this.spine, rm, re, this.lp, le);
    for (let k = 0; k < K; k++) { const g = new THREE.BufferGeometry(), n = (NX + 1) * 2, uv: number[] = [], ix: number[] = []; for (let i = 0; i <= NX; i++) uv.push(i / NX, 0, i / NX, 1); for (let i = 0; i < NX; i++) { const a = i * 2; ix.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(n * 3).fill(1), 3)); g.setIndex(ix);
      const a = new THREE.Mesh(g, lf), b = new THREE.Mesh(g, k === K - 1 ? this.lastBack : this.leafBack); this.leaves.push({ g, a, b }); this.rig.add(a, b); }
    // a ribbon for a finished story: out of the foot of the pages and over the ledge
    { const pts: number[] = [], nn: number[] = [], uv: number[] = [], c: number[] = [], ix: number[] = [], path = [[.012, .040], [-.004, .038], [-.016, .030], [-.026, .010], [-.031, -.02], [-.029, -.06], [-.034, -.10], [-.030, -.135]]; path.forEach(([y, z], i) => { const q = path[Math.min(i + 1, 7)], p = path[Math.max(i - 1, 0)]; const ty = q[0] - p[0], tz = q[1] - p[1], l = Math.hypot(ty, tz), sw = i * .0012; for (const s of [-1, 1]) { pts.push(.052 + s * .0085 + sw, -H / 2 + y, z + (i === 7 && s > 0 ? .012 : 0)); nn.push(0, tz / l, -ty / l); uv.push(s * .1, i * .2); c.push(1, 1, 1); } if (i) { const a = i * 2; ix.push(a - 2, a - 1, a, a, a - 1, a + 1); } });
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nn, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.setIndex(ix);
      const m = mk({ map: tex.flat, nr: tex.vellum.nr, ns: .5, tint: 0x8e2018, rm: .3, ro: .35 }); m.side = THREE.DoubleSide; this.ribbon = new THREE.Mesh(g, m); this.rig.add(this.ribbon); }
    if (!this.ready) { // a slip of parchment laid across the cover
      const w = .235, h = .098, g = new THREE.PlaneGeometry(w, h, 12, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, .0012 + .010 * Math.pow(Math.abs(p.getX(i)) / (w / 2), 5) * (p.getX(i) > 0 ? 1 : .5)); g.computeVertexNormals(); g.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(p.count * 3).fill(1), 3));
      this.slip = drawSlip(tex.vellumImg); const m = mk({ map: this.slip.t, ...V }); m.side = THREE.DoubleSide; const s = new THREE.Mesh(g, m); s.position.set(CW / 2 + .012, -.158, .0006); s.rotation.z = .05 + .03 * Math.sin(n * 2.3); this.front.add(s); }
    this.group.add(this.rig); this.pose(0); if (!this.ready) this.shut([back, fc, this.spine], [lea, art, paste], rm);
    this.group.traverse(o => { o.userData.book = this; });
  }
  /** a book that stays closed: one draw per material, and none for the page nobody sees */
  private shut(boxes: THREE.Mesh[], mats: THREE.Material[], page: THREE.Mesh) {
    this.rig.updateMatrixWorld(true); const inv = this.rig.matrixWorld.clone().invert();
    for (const m of mats) {
      const parts = boxes.flatMap(b => { const ms = Array.isArray(b.material) ? b.material : [b.material], g = b.geometry.groups[ms.indexOf(m)]; if (!g) return []; const q = b.geometry.clone(); q.setIndex([...b.geometry.index!.array].slice(g.start, g.start + g.count)); q.clearGroups(); return [q.applyMatrix4(inv.clone().multiply(b.matrixWorld))]; });
      this.rig.add(new THREE.Mesh(mergeGeometries(parts), m)); parts.forEach(p => p.dispose());
    }
    for (const b of boxes) b.visible = false; page.visible = false;
  }
  get ready() { return this.book.ready !== false; }
  get picH() { return Math.min(700, PIC.w / this.picAspect); }
  setDone(d: boolean) { this.book.done = d; this.ribbon.visible = d; if (this.set) drawLeft(this.set.left, this.book, this.n, this.tx.vellumImg); }
  loadPicture() {
    if (this.picTried) return; this.picTried = true; const use = (t: THREE.Texture, a: number) => { this.pic = t; this.picAspect = clamp(a, 1.25, 2); if (this.set) this.paint(); };
    const l = new THREE.TextureLoader(); l.load(this.book.cover || `stories/${this.book.id}/cover.jpg`, t => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const i = t.image as HTMLImageElement; if (!i?.width) return use(placeholder(this.n), 1.6); use(t, i.width / i.height); }, undefined, () => use(placeholder(this.n), 1.6));
  }
  private paint() {
    const s = this.set!; drawLeft(s.left, this.book, this.n, this.tx.vellumImg); drawRight(s.right, this.book, this.tx.vellumImg, this.picH); this.pageL.uniforms.tMap.value = this.lastBack.uniforms.tMap.value = s.left.t; const u = this.pageR.uniforms; u.tMap.value = s.right.t;
    u.uPicR.value.set(PIC.x / PW, 1 - (PIC.y + this.picH) / PH, PIC.w / PW, this.picH / PH); u.uPicOn.value = this.pic ? 1 : 0; if (this.pic) u.tPic.value = this.pic;
  }
  open(now: number) {
    this.want = 1; this.loadPicture(); if (this.set) return;
    const s = this.sets.find(q => !q.owner) ?? this.sets.reduce((a, b) => a.used < b.used ? a : b); if (s.owner) { s.owner.set = null; s.owner.o = 0; s.owner.want = 0; s.owner.pose(0); } s.owner = this; s.used = now; this.set = s; this.paint();
  }
  close() { this.want = 0; }
  /** centre of the picture, its half size, and the page's axes, in world space */
  picture() {
    const m = this.group.matrixWorld, cx = -T / 2 + W * (PIC.x + PIC.w / 2) / PW, cy = H * (.5 - (PIC.y + this.picH / 2) / PH), sh = this.rig.position.x;
    return { c: new THREE.Vector3(cx + sh, cy, TH + TAU * .5).applyMatrix4(m), hw: W * PIC.w / PW / 2, hh: H * this.picH / PH / 2, n: new THREE.Vector3(0, 0, 1).transformDirection(m), u: new THREE.Vector3(0, 1, 0).transformDirection(m) };
  }
  centre(v = new THREE.Vector3()) { return v.set(0, 0, .05).applyMatrix4(this.group.matrixWorld); }
  flat(k: number) { this.pageR.uniforms.uPicFlat.value = k; }
  glow(k: number) { for (const m of [this.pageL, this.pageR, this.lastBack, this.plainL]) m.uniforms.uEmit.value = k; }
  update(dt: number, quick: boolean) {
    if (this.o !== this.want) { const d = dt / (quick ? .5 : this.want ? 2.5 : 1.5); this.o = this.want > this.o ? Math.min(1, this.o + d) : Math.max(0, this.o - d); this.pose(this.o); if (this.o === 0 && this.set) { this.set.owner = null; this.set = null; } }
  }
  /** t: 0 closed .. 1 open with the last leaf down */
  pose(t: number) {
    if (t === this.shown) return; this.shown = t;
    const c = ease(t / .44), m = ease((t - .06) / .28), th = Math.PI / 2 * (1 + ease((t - .03) / .36)), sp = this.spine, zt = Math.sin(th) * T, xt = Math.cos(th) * T;
    this.rig.position.x = (-CW / 2) * (1 - c) + (T / 2) * c;
    sp.position.set(Math.cos(th) * T / 2 - Math.sin(th) * TH * .5 * (1 - m), 0, Math.sin(th) * T / 2 + TH * .5 * m); sp.rotation.set(0, -(th), 0);
    this.front.position.set(xt, 0, Math.max(zt, TH * 0) + TH * (m)); const phi = Math.PI * Math.pow(c, .9); this.front.rotation.y = -phi; if (c >= 1) this.front.position.z = 0;
    this.front.position.z = zt * (1) + 0; if (phi > Math.PI * .98) this.front.position.z = 0;
    const prog: number[] = []; for (let k = 0; k < K; k++) prog.push(clamp((t - .30 - k * .044) / .345)); let landed = 0, lifted = 0; for (const e of prog) { landed += ease((e - .75) / .25); lifted += ease(e / .3); }
    const tl = TAU * .5 * landed / K, tr = TAU * (1 - .5 * lifted / K), zg = TH + .010;
    rest(this.buf, tr, m, zg); this.R.set(this.buf); rest(this.buf, Math.max(tl, .0008), 1, zg * Math.min(1, .3 + landed / K)); this.L.set(this.buf);
    this.rm.material = m >= 1 ? this.pageR : this.plainL; const vis = landed > .02; this.lp.visible = vis; this.lp.material = t >= .995 ? this.pageL : this.plainL; (this.rig.children[6] as THREE.Mesh).visible = vis;
    const ds = W / NX;
    for (let k = 0; k < K; k++) {
      const e = prog[k], q = this.leaves[k], on = m >= 1 && e < 1 && (e > 0 || k === K - 1 || prog[k] > 0); q.a.visible = q.b.visible = on; if (!on) continue;
      const ee = ease(e), p = q.g.attributes.position.array as Float32Array, n = q.g.attributes.normal.array as Float32Array; let x = -T / 2, z = zg + .0006 * (1 - ee); const B = Math.sin(2 * Math.PI * ee) * .85, C = Math.sin(Math.PI * ee) * .22;
      for (let i = 0; i <= NX; i++) {
        const s = i * ds, u = s / W, a = (1 - ee) * angle(tr, zg, s) + ee * (Math.PI - angle(tl, zg, s)) + B * Math.pow(u, 1.4) + C * Math.sin(u * 5 + k); for (const j of [0, 1]) { const o = (i * 2 + j) * 3; p[o] = x; p[o + 1] = (j - .5) * H; p[o + 2] = Math.max(z, TH + .001) + (e > 0 && e < 1 ? .0009 : .0007); n[o] = -Math.sin(a); n[o + 1] = 0; n[o + 2] = Math.cos(a); }
        x += Math.cos(a) * ds; z += Math.sin(a) * ds;
      }
      q.g.attributes.position.needsUpdate = q.g.attributes.normal.needsUpdate = true;
    }
    this.R.top.computeBoundingSphere();
  }
  dispose() { this.mats.forEach(m => m.dispose()); this.cover.map.dispose(); this.cover.gilt.dispose(); this.slip?.t.dispose(); this.pic?.dispose(); this.group.traverse(o => (o as THREE.Mesh).geometry?.dispose()); }
}
export function disposeShared() { plain?.t.dispose(); plain = null; }
