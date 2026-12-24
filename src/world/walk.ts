import type { Floor2, Solid } from './types';

/** What stops you and what you stand on. Everything solid sits in a grid of 6 m cells. */
export class Ground {
  private C = 6; private cells = new Map<string, Solid[]>(); private floorCells = new Map<string, Floor2[]>(); extra: Solid[] = [];
  constructor(private land: (x: number, z: number) => number) {}
  addSolids(ss: Solid[]) { for (const s of ss) this.put(this.cells, s, s.r !== undefined ? s.r : Math.hypot(s.w, s.d) / 2); }
  addFloors(fs: Floor2[]) { for (const f of fs) this.put(this.floorCells, f, Math.hypot(f.w, f.d) / 2); }
  private put<T extends { x: number; z: number }>(m: Map<string, T[]>, s: T, R: number) { const C = this.C; for (let i = Math.floor((s.x - R - .6) / C); i <= Math.floor((s.x + R + .6) / C); i++) for (let j = Math.floor((s.z - R - .6) / C); j <= Math.floor((s.z + R + .6) / C); j++) { const k = i + ',' + j; (m.get(k) || m.set(k, []).get(k)!).push(s); } }
  private at<T>(m: Map<string, T[]>, x: number, z: number) { return m.get(Math.floor(x / this.C) + ',' + Math.floor(z / this.C)) || []; }
  /** Highest surface you could be standing on, given where your feet are now. */
  height(x: number, z: number, feet: number, step = .5) {
    let best = -1e9; const g = this.land(x, z); if (g <= feet + step + (feet > -100 ? 1.2 : 0)) best = g;
    for (const f of this.at(this.floorCells, x, z)) { const c = Math.cos(f.yaw), s = Math.sin(f.yaw), dx = x - f.x, dz = z - f.z, u = dx * c - dz * s, v = dx * s + dz * c; if (Math.abs(u) > f.w / 2 || Math.abs(v) > f.d / 2) continue; const y = f.y + (f.slope ? f.slope * (.5 - v / f.d) : 0); if (y <= feet + step && y > best) best = y; }
    return best < -1e8 ? g : best;
  }
  /** Pushes a circle out of everything solid at this height. */
  solve(p: { x: number; z: number }, y: number, R = .27) {
    for (let n = 0; n < 3; n++) { let hit = false; for (const s of [...this.at(this.cells, p.x, p.z), ...this.extra]) {
      if (s.y1 < y + .45 || s.y0 > y + 1.5) continue;
      if (s.r !== undefined) { const dx = p.x - s.x, dz = p.z - s.z, d = Math.hypot(dx, dz), m = s.r + R; if (d < m && d > 1e-5) { p.x = s.x + dx / d * m; p.z = s.z + dz / d * m; hit = true; } continue; }
      const c = Math.cos(s.yaw), q = Math.sin(s.yaw), dx = p.x - s.x, dz = p.z - s.z; let u = dx * c - dz * q, v = dx * q + dz * c; const a = s.w / 2, b = s.d / 2, cu = Math.max(-a, Math.min(a, u)), cv = Math.max(-b, Math.min(b, v)), eu = u - cu, ev = v - cv, d = Math.hypot(eu, ev); if (d >= R) continue;
      if (d > 1e-5) { u = cu + eu / d * R; v = cv + ev / d * R; } else { const e = [u + a, a - u, v + b, b - v], i = e.indexOf(Math.min(...e)); if (i === 0) u = -a - R; else if (i === 1) u = a + R; else if (i === 2) v = -b - R; else v = b + R; }
      p.x = s.x + u * c + v * q; p.z = s.z - u * q + v * c; hit = true; } if (!hit) return; }
  }
  blocked(x: number, z: number, y: number, R = .3) { const p = { x, z }; this.solve(p, y, R); return Math.hypot(p.x - x, p.z - z) > .02; }
}
