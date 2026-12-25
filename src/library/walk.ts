import * as THREE from 'three';
import { Thumbs } from '../thumbs';

/** floor plan in three.js x,z. Boxes are [x0,z0,x1,z1]. */
export class Floor {
  static R = .27; private nx: number; private nz: number; private free: Uint8Array; private S = .15;
  constructor(private b: [number, number, number, number], public boxes: [number, number, number, number][]) {
    this.nx = Math.ceil((b[2] - b[0]) / this.S); this.nz = Math.ceil((b[3] - b[1]) / this.S); this.free = new Uint8Array(this.nx * this.nz);
    for (let j = 0; j < this.nz; j++) for (let i = 0; i < this.nx; i++) this.free[j * this.nx + i] = this.clear(...this.pt(i, j), Floor.R + .03) ? 1 : 0;
  }
  private pt(i: number, j: number): [number, number] { return [this.b[0] + (i + .5) * this.S, this.b[1] + (j + .5) * this.S]; }
  clear(x: number, z: number, r = Floor.R - .005) {
    const b = this.b; if (x < b[0] + r || x > b[2] - r || z < b[1] + r || z > b[3] - r) return false;
    for (const q of this.boxes) { const dx = x - Math.max(q[0], Math.min(x, q[2])), dz = z - Math.max(q[1], Math.min(z, q[3])); if (dx * dx + dz * dz < r * r) return false; } return true;
  }
  /** push a circle out of walls and furniture */
  solve(p: THREE.Vector3) {
    const R = Floor.R, b = this.b;
    for (let k = 0; k < 4; k++) for (const q of this.boxes) {
      const cx = Math.max(q[0], Math.min(p.x, q[2])), cz = Math.max(q[1], Math.min(p.z, q[3])), dx = p.x - cx, dz = p.z - cz, d2 = dx * dx + dz * dz; if (d2 >= R * R) continue;
      if (d2 > 1e-9) { const d = Math.sqrt(d2), m = (R - d) / d; p.x += dx * m; p.z += dz * m; }
      else { const e = [p.x - q[0], q[2] - p.x, p.z - q[1], q[3] - p.z], i = e.indexOf(Math.min(...e)); if (i === 0) p.x = q[0] - R; else if (i === 1) p.x = q[2] + R; else if (i === 2) p.z = q[1] - R; else p.z = q[3] + R; }
    }
    p.x = Math.max(b[0] + R, Math.min(b[2] - R, p.x)); p.z = Math.max(b[1] + R, Math.min(b[3] - R, p.z));
  }
  private sight(a: [number, number], c: [number, number]) { const d = Math.hypot(c[0] - a[0], c[1] - a[1]), n = Math.ceil(d / .06); for (let i = 0; i <= n; i++) { const t = i / n; if (!this.clear(a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, Floor.R + .01)) return false; } return true; }
  private near(x: number, z: number) { let best = -1, bd = 1e9; for (let i = 0; i < this.free.length; i++) if (this.free[i]) { const [a, c] = this.pt(i % this.nx, (i / this.nx) | 0), d = (a - x) ** 2 + (c - z) ** 2; if (d < bd) { bd = d; best = i; } } return best; }
  /** A* on the grid, then pulled straight */
  path(x0: number, z0: number, x1: number, z1: number): [number, number][] {
    const end: [number, number] = this.clear(x1, z1, Floor.R + .01) ? [x1, z1] : (i => this.pt(i % this.nx, (i / this.nx) | 0))(this.near(x1, z1)); if (this.sight([x0, z0], end)) return [end];
    const s = this.near(x0, z0), g = this.near(...end), nx = this.nx, G = new Float32Array(this.free.length).fill(1e9), from = new Int32Array(this.free.length).fill(-1), open = new Set([s]), H = (i: number) => Math.hypot(i % nx - g % nx, ((i / nx) | 0) - ((g / nx) | 0)); G[s] = 0;
    while (open.size) { let c = -1, bf = 1e9; for (const i of open) { const f = G[i] + H(i); if (f < bf) { bf = f; c = i; } } if (c === g) break; open.delete(c); const ci = c % nx, cj = (c / nx) | 0;
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { if (!di && !dj) continue; const i = ci + di, j = cj + dj; if (i < 0 || j < 0 || i >= nx || j >= this.nz) continue; const n = j * nx + i; if (!this.free[n] || (di && dj && (!this.free[cj * nx + i] || !this.free[j * nx + ci]))) continue; const w = G[c] + Math.hypot(di, dj); if (w < G[n] - 1e-6) { G[n] = w; from[n] = c; open.add(n); } } }
    if (from[g] < 0) return []; const pts: [number, number][] = [end]; for (let i = g; i >= 0; i = from[i]) pts.push(this.pt(i % nx, (i / nx) | 0)); pts.push([x0, z0]); pts.reverse();
    const out: [number, number][] = []; let i = 0; while (i < pts.length - 1) { let j = pts.length - 1; while (j > i + 1 && !this.sight(pts[i], pts[j])) j--; out.push(pts[j]); i = j; } return out;
  }
}

export interface Tap { x: number; y: number }
/** Keys, drag to look, click or tap to go somewhere; on a touch screen the same thumbs as in the stories. No pointer lock. */
export class Input {
  keys = new Set<string>(); dYaw = 0; dPitch = 0; tap: Tap | null = null; use = false; dragging = false; hover: Tap | null = null; on = false; touched = 0; private ab: AbortController | null = null; private p: { id: number; x: number; y: number; t: number; d: number } | null = null;
  thumbs: Thumbs; constructor(private el: HTMLElement) { this.thumbs = new Thumbs(el, false); }
  start() {
    if (this.on) return; this.on = true; this.thumbs.start(); this.ab = new AbortController(); const o = { signal: this.ab.signal }, el = this.el; el.style.touchAction = 'none';
    addEventListener('keydown', e => { const t = e.target as HTMLElement; if (e.metaKey || e.ctrlKey || e.altKey || t?.matches?.('input,textarea,select')) return; const k = e.code;
      if (['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ShiftLeft'].includes(k)) { this.keys.add(k); if (k.startsWith('Arrow')) e.preventDefault(); }
      else if ((k === 'KeyE' || k === 'Enter' || k === 'NumpadEnter' || k === 'Space') && !e.repeat && !t?.matches?.('button,a')) { this.use = true; e.preventDefault(); } }, o);
    addEventListener('keyup', e => this.keys.delete(e.code), o); addEventListener('blur', () => { this.keys.clear(); this.p = null; this.dragging = false; }, o);
    el.addEventListener('pointerdown', e => { if (e.pointerType === 'touch') return; if (this.p || (e.pointerType === 'mouse' && e.button)) return; this.p = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now(), d: 0 }; try { el.setPointerCapture(e.pointerId); } catch { /* synthetic */ } }, o);
    el.addEventListener('pointermove', e => { if (e.pointerType === 'mouse') this.hover = { x: e.clientX, y: e.clientY }; const p = this.p; if (!p || p.id !== e.pointerId) return; const dx = e.clientX - p.x, dy = e.clientY - p.y; p.d += Math.abs(dx) + Math.abs(dy); p.x = e.clientX; p.y = e.clientY; if (p.d > 6) { this.dragging = true; const k = .0036 * this.thumbs.scale; this.dYaw += dx * k; this.dPitch += dy * k; this.touched = performance.now(); } }, o);
    const up = (e: PointerEvent) => { const p = this.p; if (!p || p.id !== e.pointerId) return; if (e.type === 'pointerup' && p.d < 9 && performance.now() - p.t < 450) this.tap = { x: e.clientX, y: e.clientY }; this.p = null; this.dragging = false; };
    el.addEventListener('pointerup', up, o); el.addEventListener('pointercancel', up, o); el.addEventListener('pointerleave', () => { this.hover = null; }, o);
  }
  /** Once a frame: what the thumbs did. */
  read() { const T = this.thumbs; T.read(); if (T.yaw || T.pitch) { this.dYaw += T.yaw; this.dPitch += T.pitch; this.touched = performance.now(); } if (T.on) this.dragging = T.busy && T.held; if (T.tap) this.tap = T.tap; if (T.act) this.use = true; T.clear(); }
  stop() { this.thumbs.stop(); this.ab?.abort(); this.ab = null; this.on = false; this.keys.clear(); this.p = null; this.tap = null; this.use = false; this.dragging = false; this.dYaw = this.dPitch = 0; this.hover = null; this.el.style.cursor = ''; }
}
