// The king's house at Shushan, in metres from the middle of the king's gate: x east, z south (toward the town). Everything built or walked on is measured with these.
// One straight line runs through it: the queen's room, the garden court, the gate, the square, the street. The throne hall and the banquet room lie apart, each shown only while a scene is in it.
export const X = -400, Z = 420, Y = 12;
type P2 = [number, number]; type Rect = [number, number, number, number]; type Round = [number, number, number];
export const ROOM = { x: 5, z0: -36, z1: -26, h: 4.8, door: 1.2, dh: 3.4 }, PORCH = { z1: -22, h: 5.6 }, COURT = { x: 11, z0: -22, z1: -5, col: 7.6, h: 5.2 };
export const GATE = { x: 14, z0: -5, z1: 5, h: 9.5, pass: 2.3, ph: 5.6 }, SQUARE = { x: 19, z0: 5, z1: 40, gap: 3, end: 76 };
export const HALL = { z: -150, x: 19, z0: -27, z1: 23, h: 16, ante: 34, door: 2.6, dh: 8.2, cols: [-20, -12, -4, 4, 12, 20] as number[], xs: [-12, -4, 4, 12] as number[], r: .78 };
/** the steps before the throne: how far out each one comes, and how high it is */
export const DAIS: [number, number, number][] = [[4.3, -15.4, .17], [3.8, -15.95, .34], [3.3, -16.5, .51]], THRONE = -18.4;
export const FEAST = { z: -230, x: 4.5, z0: -4, z1: 4, h: 4.2 };
export type Zone = 'gate' | 'hall' | 'feast';
export const zoneOf = (z: number): Zone => z > -90 ? 'gate' : z > -195 ? 'hall' : 'feast';
/** where a foot may go: x0, x1, z0, z1 */
export const OPEN: Record<Zone, Rect[]> = {
  gate: [[-5, 5, -36, -26.3], [-1.15, 1.15, -28, -24.4], [-9, 9, -25.4, -21.2], [-2.6, 2.6, -23, -4.4], [-10.8, 10.8, -14.9, -12.1], [-10.8, -8.1, -21.6, -5.4], [8.1, 10.8, -21.6, -5.4], [-2.2, 2.2, -6, 7], [-18.6, 18.6, 6.3, 39.6], [-2.7, 2.7, 38, 74]],
  hall: [[-18.6, 18.6, HALL.z - 26.6, HALL.z + 22.6], [-2.4, 2.4, HALL.z + 21, HALL.z + 25], [-7.6, 7.6, HALL.z + 23.7, HALL.z + 33.6]],
  feast: [[-4.4, 4.4, FEAST.z - 3.9, FEAST.z + 3.9]],
};
/** the wells of the square, columns, beds, couches: x, z, radius */
export const STOP: Record<Zone, Round[]> = {
  gate: [[3.45, -31.6, .75], [3.45, -30.6, .75], [3.45, -32.5, .75], [-3.9, -34.9, .6], [-2.9, -22.5, .55], [2.9, -22.5, .55], [-7.4, -22.5, .55], [7.4, -22.5, .55], [-11.5, 14, 1.5], [0, 17, .75], ...[-19.4, -16.3, -13.2, -10.1, -7].flatMap(z => [[-7.6, z, .5], [7.6, z, .5]] as Round[])],
  hall: HALL.cols.flatMap(z => HALL.xs.map(x => [x, HALL.z + z, 1.25] as Round)),
  feast: [[0, FEAST.z - .8, .98], [0, FEAST.z - 3, .9], [-2.45, FEAST.z - 1.35, .85], [2.45, FEAST.z - 1.35, .85]],
};
/** which two parts of the hall are shut off from each other while the great doors are closed */
export const DOORS = HALL.z + HALL.z1;
export function solve(p: { x: number; z: number }, R: number, zone: Zone, shut: boolean, extra: Round[] = []) {
  for (let n = 0; n < 2; n++) {
    for (const [cx, cz, r] of [...STOP[zone], ...extra]) { const dx = p.x - cx, dz = p.z - cz, d = Math.hypot(dx, dz), m = r + R; if (d < m && d > 1e-4) { p.x = cx + dx / d * m; p.z = cz + dz / d * m; } }
    let best = 1e9, bx = p.x, bz = p.z; for (const [x0, x1, z0, z1] of OPEN[zone]) { let a = z0 + R, b = z1 - R; if (shut && zone === 'hall') { if (p.z > DOORS) a = Math.max(a, DOORS + .5 + R); else b = Math.min(b, DOORS - .4 - R); if (a > b) continue; } const x = Math.min(x1 - R, Math.max(x0 + R, p.x)), z = Math.min(b, Math.max(a, p.z)), d = Math.hypot(x - p.x, z - p.z); if (d < best) { best = d; bx = x; bz = z; } if (d === 0) break; } p.x = bx; p.z = bz;
  }
}
/** how high the ground is there */
export const level = (x: number, z: number) => { const q = z - HALL.z; if (q < 24 && q > -28) { let y = 0; for (const [w, f, h] of DAIS) if (Math.abs(x) < w && q < f && q > -21.5) y = h; return y; } return 0; };
export const rng = (s: number) => () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
export type { P2, Rect, Round };
