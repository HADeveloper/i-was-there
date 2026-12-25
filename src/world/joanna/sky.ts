import type * as THREE from 'three';
import { clamp, lerp, soft } from './plan';

// The hours of these three days: a noon gone black, a quick red evening, the dark before the first day of the week, and the sun coming up.
export type State = Record<string, number | number[]>;
const base = { stars: 0, moon: 0, sun: 1, cloud: .3, glory: 0, lit: [1.5, 1.2, 1.0], dark: [.42, .42, .5] };
export const HOURS: Record<string, State> = {
  dark: { ...base, sun: 0, zen: [.011, .012, .017], mid: [.022, .023, .030], hor: [.27, .125, .060], glow: [.10, .045, .02], dir: [-.10, .80, .55], col: [.62, .66, .80], k: .55, cloud: 1, lit: [.10, .075, .065], dark: [.018, .018, .024], fog: [.060, .042, .034], dens: .0016, env: 1.25, gnd: [.045, .036, .030] },
  burial: { ...base, sun: 0, zen: [.040, .055, .135], mid: [.17, .15, .22], hor: [.98, .46, .20], glow: [2.0, .74, .24], dir: [-.94, .17, -.28], col: [1, .55, .28], k: 2.4, cloud: .55, lit: [1.5, .62, .32], dark: [.13, .10, .14], fog: [.24, .165, .150], dens: .0011, env: 1.15, gnd: [.20, .15, .11] },
  before: { ...base, sun: 0, zen: [.0022, .0052, .019], mid: [.0062, .0135, .040], hor: [.034, .042, .075], glow: [.10, .060, .070], dir: [.96, .06, .10], col: [.55, .68, 1], k: .22, stars: 1, cloud: .25, lit: [.06, .06, .09], dark: [.010, .015, .032], fog: [.012, .020, .042], dens: .0022, env: 2.6, gnd: [.030, .036, .050] },
  grey: { ...base, sun: 0, zen: [.030, .050, .120], mid: [.115, .125, .215], hor: [.62, .37, .31], glow: [1.15, .56, .36], dir: [.985, .045, .02], col: [1, .66, .58], k: .75, stars: .10, cloud: .45, lit: [1.1, .55, .44], dark: [.10, .10, .16], fog: [.24, .195, .215], dens: .0030, env: 1.25, gnd: [.15, .13, .13] },
  rose: { ...base, sun: 0, zen: [.050, .080, .185], mid: [.200, .195, .310], hor: [.98, .58, .42], glow: [1.9, .92, .50], dir: [.985, .075, .015], col: [1, .64, .48], k: 1.8, stars: 0, cloud: .5, lit: [1.6, .82, .58], dark: [.18, .16, .23], fog: [.42, .31, .29], dens: .0030, env: 1.1, gnd: [.24, .20, .18] },
  sunrise: { ...base, zen: [.075, .130, .290], mid: [.270, .300, .430], hor: [1.18, .80, .48], glow: [2.5, 1.40, .62], dir: [.982, .150, .012], col: [1, .73, .45], k: 7.6, cloud: .5, lit: [1.9, 1.25, .82], dark: [.34, .32, .40], fog: [.74, .54, .37], dens: .0026, env: .95, gnd: [.44, .35, .25] },
  morning: { ...base, zen: [.085, .150, .330], mid: [.260, .320, .470], hor: [1.10, .84, .56], glow: [2.4, 1.45, .70], dir: [.955, .235, .16], col: [1, .80, .55], k: 8.8, cloud: .4, lit: [1.8, 1.35, .98], dark: [.40, .39, .46], fog: [.80, .62, .43], dens: .0021, env: .72, gnd: [.52, .42, .30] },
  // for the rooms: no sky is seen there, only what the walls throw back on faces
  den_dusk: { ...base, sun: 0, zen: [.055, .040, .032], mid: [.110, .078, .060], hor: [.150, .098, .070], glow: [.2, .1, .05], dir: [-.94, .3, .1], col: [1, .6, .3], k: 0, fog: [0, 0, 0], dens: 0, env: 1, gnd: [.085, .060, .042] },
  den_night: { ...base, sun: 0, zen: [.022, .020, .026], mid: [.040, .034, .036], hor: [.055, .042, .038], glow: [.05, .03, .02], dir: [-.94, .3, .1], col: [1, .6, .3], k: 0, fog: [0, 0, 0], dens: 0, env: 1, gnd: [.034, .026, .021] },
  den_day: { ...base, sun: 0, zen: [.120, .112, .098], mid: [.175, .160, .135], hor: [.215, .190, .155], glow: [.2, .18, .15], dir: [-.3, .8, .3], col: [1, .9, .75], k: 0, fog: [0, 0, 0], dens: 0, env: 1, gnd: [.190, .160, .122] },
  up_day: { ...base, sun: 0, zen: [.170, .155, .130], mid: [.255, .225, .180], hor: [.330, .280, .210], glow: [.4, .3, .2], dir: [.8, .4, .3], col: [1, .85, .6], k: 0, fog: [0, 0, 0], dens: 0, env: 1, gnd: [.260, .205, .145] },
  up_night: { ...base, sun: 0, zen: [.060, .040, .026], mid: [.105, .068, .042], hor: [.140, .088, .052], glow: [.1, .06, .03], dir: [.2, .8, .3], col: [1, .7, .4], k: 0, fog: [0, 0, 0], dens: 0, env: 1.35, gnd: [.090, .058, .036] },
};
interface Skies { now: State; from: State; to: State; k: number; baked: number; apply(s: State, r: number): void }
export class Hours {
  private a = HOURS.dark!; private b = HOURS.dark!; private k = 1; private secs = 1; private step = -1; private was = -1; name = ''; now: State = HOURS.dark!;
  /** how much of the day's light there is where you are: 1 outside, next to nothing in the tomb */ sun = 1; env = 1;
  constructor(private sky: Skies) {}
  to(h: string, secs: number) { if (h === this.name && (this.k >= 1 || secs)) return; this.a = this.now; this.b = HOURS[h]!; this.name = h; this.secs = Math.max(.01, secs); this.k = secs ? 0 : 1; this.step = -1; }
  /** 0 to 1: how far the morning has come between grey and full sunrise */
  update(dt: number, scene: THREE.Scene) {
    if (this.k < 1) this.k = Math.min(1, this.k + dt / this.secs); const n = this.k >= 1 ? 99 : Math.floor(this.k * Math.max(8, this.secs * 1.2)), moved = n !== this.step; if (this.k < 1 || moved) { const t = soft(this.k); this.now = this.k >= 1 ? this.b : Object.fromEntries(Object.keys(this.b).map(q => { const u = this.a[q]!, v = this.b[q]!; return [q, typeof u === 'number' ? lerp(u, v as number, t) : u.map((c, i) => lerp(c, (v as number[])[i]!, t))]; })); }
    if (moved || this.k < 1 || Math.abs(this.was - this.sun) > .004) { this.was = this.sun; const st = { ...this.now, k: (this.now.k as number) * this.sun }; const s = this.sky; s.now = s.from = s.to = st; s.k = 1; s.apply(st, 1); if (moved) { this.step = n; s.baked = -1; } } scene.environmentIntensity = (this.now.env as number) * clamp(this.env, 0, 4);
  }
}
