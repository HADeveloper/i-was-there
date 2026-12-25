import { DOORS, type Zone, zoneOf } from './plan';
import { clamp, LIGHT, lerp, ss } from './stuff';

// The hours of the story, each with a sun of its own, and how much of it comes in where you stand.
export type State = Record<string, number | number[]>;
const base = { stars: 0, moon: 0, sun: 1, cloud: .3, glory: 0 };
export const HOURS: Record<string, State> = {
  morning: { ...base, zen: [.080, .145, .320], mid: [.215, .300, .480], hor: [.88, .74, .58], glow: [1.5, 1.05, .62], dir: [.66, .52, .54], col: [1, .82, .62], k: 9.2, lit: [1.55, 1.30, 1.08], dark: [.46, .47, .55], fog: [.68, .59, .48], dens: .0015, env: .44, gnd: [.62, .50, .36] },
  noon: { ...base, zen: [.100, .165, .320], mid: [.270, .345, .500], hor: [.74, .73, .70], glow: [.95, .85, .68], dir: [-.20, .86, .47], col: [1, .92, .80], k: 11, lit: [1.45, 1.40, 1.30], dark: [.55, .56, .60], fog: [.70, .64, .55], dens: .0021, env: .38, gnd: [.70, .56, .40], cloud: .18 },
  late: { ...base, zen: [.080, .135, .290], mid: [.250, .290, .420], hor: [.95, .72, .48], glow: [1.8, 1.10, .55], dir: [-.80, .36, .48], col: [1, .74, .48], k: 8.6, lit: [1.62, 1.22, .90], dark: [.42, .41, .50], fog: [.68, .54, .41], dens: .0015, env: .44, gnd: [.56, .42, .28] },
  dusk: { ...base, zen: [.030, .048, .135], mid: [.13, .12, .21], hor: [.82, .37, .18], glow: [1.7, .60, .22], dir: [-.90, .15, .40], col: [1, .54, .30], k: 3.6, stars: .25, cloud: .5, lit: [1.25, .52, .30], dark: [.11, .09, .14], fog: [.26, .18, .17], dens: .0012, env: .80, gnd: [.16, .11, .08] },
  night: { ...base, zen: [.0016, .0042, .015], mid: [.0042, .0105, .030], hor: [.012, .021, .042], glow: [.02, .03, .05], dir: [.62, .66, .42], col: [.46, .68, 1], k: 1.5, stars: 1, moon: 1, sun: 0, cloud: .26, lit: [.075, .095, .14], dark: [.012, .018, .035], fog: [.010, .019, .037], dens: .0011, env: 3.4, gnd: [.040, .050, .070] },
  third: { ...base, zen: [.085, .150, .330], mid: [.235, .310, .480], hor: [.92, .80, .64], glow: [1.7, 1.22, .72], dir: [.74, .56, .37], col: [1, .85, .66], k: 9, lit: [1.62, 1.40, 1.15], dark: [.46, .47, .55], fog: [.62, .55, .46], dens: .0012, env: .44, gnd: [.60, .50, .38] },
  parade: { ...base, zen: [.090, .165, .360], mid: [.250, .345, .540], hor: [.80, .76, .68], glow: [1.2, .98, .70], dir: [.60, .62, .50], col: [1, .87, .69], k: 10.4, lit: [1.6, 1.5, 1.35], dark: [.54, .56, .62], fog: [.70, .63, .53], dens: .0016, env: .44, gnd: [.68, .55, .39], cloud: .42 },
  joy: { ...base, zen: [.075, .140, .320], mid: [.245, .310, .470], hor: [1.0, .80, .55], glow: [2.0, 1.35, .70], dir: [-.62, .44, .65], col: [1, .80, .55], k: 9.8, lit: [1.75, 1.42, 1.10], dark: [.46, .45, .52], fog: [.74, .61, .46], dens: .0013, env: .50, gnd: [.62, .50, .34], cloud: .45 },
};
/** which hour it is, from this beat on */
export const HOUR: [number, string][] = [[0, 'morning'], [26, 'noon'], [42, 'late'], [51, 'dusk'], [53, 'night'], [60, 'third'], [74, 'night'], [87, 'parade'], [93, 'night'], [117, 'joy']];
export const hourAt = (i: number) => { let h = 'morning'; for (const [n, k] of HOUR) if (i >= n) h = k; return h; };
interface Skies { now: State; from: State; to: State; k: number; baked: number; apply(s: State, r: number): void }
export class Light {
  private a = HOURS.morning!; private b = HOURS.morning!; private k = 1; private secs = 1; private step = -1; private s = -1; private e = -1; hour = 'morning'; now: State = HOURS.morning!; /** how much of the day's light gets in where you are: 1 outside */ sun = 1; env = 1;
  constructor(private sky: Skies, private high: boolean) {}
  set(h: string, secs: number) { if (h === this.hour && this.k >= 1 && secs) return; this.a = this.now; this.b = HOURS[h]!; this.hour = h; this.secs = Math.max(.01, secs); this.k = secs ? 0 : 1; this.step = -1; }
  /** x, z where you stand; `open`: how far the great doors are open */
  update(dt: number, x: number, z: number, snap = false) {
    const zone: Zone = zoneOf(z), hi = this.high; let s = 1, e = 1;
    if (zone === 'gate') { const room = ss(-z, 24.6, 27.4), porch = ss(-z, 21.6, 23), pass = Math.abs(x) < 2.4 ? ss(5.4 - Math.abs(z), 0, 2.2) : 0; s = hi ? 1 : 1 - .94 * Math.max(room, pass * .9, porch * .85); e = 1 - Math.max(.36 * room, .42 * pass, .26 * porch); }
    else if (zone === 'hall') { const q = ss(DOORS + 1.4 - z, 0, 2.4); s = lerp(1, .17, q); e = lerp(1, .62, q); } else { s = .02; e = .34; }
    const f = snap ? 1 : Math.min(1, dt * 3.2); this.sun += (s - this.sun) * f; this.env += (e - this.env) * f; if (this.k < 1) this.k = Math.min(1, this.k + dt / this.secs);
    const n = Math.floor(this.k * 14), moved = n !== this.step; if (moved) { this.step = n; const t = this.k * this.k * (3 - 2 * this.k); this.now = this.k >= 1 ? this.b : Object.fromEntries(Object.keys(this.b).map(q => { const u = this.a[q]!, v = this.b[q]!; return [q, typeof u === 'number' ? lerp(u, v as number, t) : u.map((c, i) => lerp(c, (v as number[])[i]!, t))]; })); }
    if (moved || Math.abs(this.s - this.sun) > .004) { this.s = this.sun; const st = { ...this.now, k: (this.now.k as number) * this.sun }; this.sky.now = this.sky.from = this.sky.to = st; this.sky.k = 1; this.sky.apply(st, 1); if (moved && (n % 7 === 0 || this.k >= 1)) this.sky.baked = -1; }
    this.e = this.env; const L = LIGHT; L.uSunOut.value = clamp(1 / this.sun, 1, 60); L.uEnvOut.value = 1 / this.env; L.uSunIn.value = zone === 'hall' ? .11 / this.sun : zone === 'feast' ? 0 : hi ? 1 / this.sun : 0; L.uEnvIn.value = (zone === 'hall' ? .50 : zone === 'feast' ? .34 : .78) / this.env;
    const day = clamp((this.now.k as number) / 9, 0, 1); if (zone === 'hall') L.uFill.value.setRGB(.34, .27, .19).multiplyScalar(day); else if (zone === 'feast') L.uFill.value.setRGB(.46, .32, .21); else L.uFill.value.setRGB(.62, .52, .40).multiplyScalar(day).add(NIGHT); return (this.now.env as number) * this.env; }
}
const NIGHT = { r: .012, g: .012, b: .018, isColor: true } as never;
