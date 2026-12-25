// The lines of the ship, in metres from the middle of her deck: x to starboard, y up, z toward the stern (the bow looks to -z). Everything built, walked on or washed by the sea is measured with these.
export const X = 400, Z = 420, DECK = 12, WL = -1.5, FLOOR = -2.12, LONG = 9.8, BEAM = 3.2;
const p = (v: number, e: number) => Math.pow(Math.max(0, v), e);
/** half her width at the rail */
export const half = (z: number) => BEAM * p(1 - p(Math.abs(z) / LONG, 2.7), .62);
/** the deck lifts a little toward both ends */
export const deckY = (z: number) => .55 * p(Math.min(1, Math.abs(z) / LONG), 3);
export const railY = (z: number) => .90 + 1.35 * p(Math.min(1, Math.abs(z) / LONG), 2.8);
export const keelY = (z: number) => -2.98 + 2.5 * p(Math.min(1, Math.abs(z) / LONG), 4.5);
/** half her width at a height: round-bellied, as merchantmen were */
export const wide = (z: number, y: number) => { const k = keelY(z), v = Math.min(1, Math.max(0, (y - k) / (railY(z) - k))); return half(z) * Math.sqrt(1 - p(1 - v, 2.4)); };
/** the way down */
export const HATCH = { x: .78, z0: 1.6, z1: 4.0 }, STEP = 1.75;
export const MAST = -1.2;
/** the landing stage at Joppa, along her port side */
export const QUAY = { x0: -13.5, x1: -3.75, z0: -17, z1: 17, y: -.32 };
export const rng = (s: number) => () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
type P3 = [number, number, number];
/** Jars lashed on deck, along both sides; the last ones are the ones that go over the rail. */
export const JAR_AT: [P3, P3][] = (() => { const o: [P3, P3][] = [], R = rng(12); for (const [s, z0, n] of [[-1, 1.1, 5], [-1, 3.9, 4], [1, 4.1, 5]] as const) for (let i = 0; i < n; i++) { const z = z0 + i * .335; o.push([[s * (wide(z, .5) - .30), deckY(z) + .0, z], [(R() - .5) * .1, R() * 6, -s * .06]]); } return o; })();
/** what is stowed below: jars leaning in rows against her ribs */
export const STOW: [P3, P3][] = (() => { const o: [P3, P3][] = [], R = rng(15); for (const s of [1, -1]) for (let i = 0; i < 13; i++) { const z = -6.0 + i * .80 + (R() - .5) * .1; if (s > 0 && z > -5.0 && z < -2.2) continue; o.push([[s * (wide(z, FLOOR + .3) - .30), FLOOR + .02, z], [(R() - .5) * .14, R() * 6, -s * (.10 + R() * .12)]]); if (R() < .55 && Math.abs(z) < 5) o.push([[s * (wide(z, FLOOR + .3) - .66), FLOOR + .01, z + .38], [(R() - .5) * .2, R() * 6, -s * .2]]); } o.push([[1.52, FLOOR + .08, -4.95], [.12, 1, -.12]], [[1.35, FLOOR + .06, -2.0], [-.10, 2, -.1]], [[1.72, FLOOR + .1, -4.55], [0, 3, -.2]]); return o; })();
