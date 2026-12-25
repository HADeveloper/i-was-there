/** Every way a person can hold themselves, as numbers the solver can blend. Model space: y up, facing +z, the person's left is +x. */
import type { Pose } from '../types';

/** Sizes of one body, from its skeleton. */
export interface Dims { hip: number; hipX: number; hipZ: number; thigh: number; shin: number; ankle: number; arm: number; shoulder: number; robe: number; robeHip: number; k: number }
/** Where a hand goes: 0 beside the shoulder (in arm lengths, x outward), 1 on the knee (metres, x outward), 2 in the room in front of the body (metres, x outward). */
export interface Hand { sp: 0 | 1 | 2; at: number[]; pole: number[]; rot: number[]; curl: number }
export interface Shape {
  root: number[];                                    // whole-body pitch, roll, lift
  hips: number[]; hipR: number[]; spine: number[]; chest: number[]; head: number[]; clav: number[];
  footL: number[]; footR: number[];                  // x, y, z, pitch, yaw
  kneeL: number[]; kneeR: number[];
  look: number[];                                    // how far the head may follow a look, how much idle life
  L: Hand; R: Hand; plant: boolean; talk: number;
}
const hand = (sp: 0 | 1 | 2, at: number[], pole = [.35, -.4, -1], rot = [0, 0, 0], curl = .25): Hand => ({ sp, at, pole, rot, curl });

/** With something in the arms that comes by itself: the newborn (standing or sitting), a writing tablet. */
export type Carry = 'cradle' | 'sit_cradle' | 'write';
/** Attitudes only the heavenly host takes. */
export type Heaven = 'praise' | 'hail' | 'heart' | 'sing' | 'low' | 'gaze';
/** How each one stands when nothing is asked of them. side: the leg that carries the weight; turn: how far the body stands off the one they talk to; what the hands do. */
interface Stand { side: 1 | -1; turn: number; L: string; R: string; stoop?: number; tilt?: number; wide?: number }
const STANDS: Record<string, Stand> = {
  joseph: { side: 1, turn: .42, L: 'loose', R: 'loose' }, mary: { side: -1, turn: -.38, L: 'clasp', R: 'clasped', tilt: .05 }, mattan: { side: 1, turn: .36, L: 'mantle', R: 'loose', stoop: .1 }, shimon: { side: -1, turn: -.48, L: 'loose', R: 'loose', wide: 1.25 },
  tirzah: { side: 1, turn: .44, L: 'clasp', R: 'clasped', wide: 1.1, tilt: -.05 }, elizabeth: { side: 1, turn: -.35, L: 'belly', R: 'loose', stoop: .05 }, zechariah: { side: -1, turn: .4, L: 'loose', R: 'mantle', stoop: .09 }, herod: { side: -1, turn: .3, L: 'loose', R: 'mantle', stoop: .06, wide: 1.2 },
  ardavan: { side: 1, turn: -.42, L: 'sleeve', R: 'sleeve', stoop: .1 }, mihran: { side: -1, turn: .4, L: 'loose', R: 'loose', wide: 1.2 }, priest: { side: 1, turn: .3, L: 'clasp', R: 'clasped' }, guard: { side: -1, turn: .22, L: 'loose', R: 'loose', wide: 1.35 }, angel: { side: 1, turn: .30, L: 'open', R: 'peace' },
  man_a: { side: 1, turn: .5, L: 'mantle', R: 'loose' }, woman_a: { side: -1, turn: -.45, L: 'clasp', R: 'clasped' }, man_b: { side: -1, turn: .55, L: 'loose', R: 'loose' }, woman_b: { side: 1, turn: .35, L: 'mantle', R: 'loose', stoop: .16 }, traveller_a: { side: -1, turn: -.5, L: 'belt', R: 'loose', wide: 1.2 }, traveller_b: { side: 1, turn: .45, L: 'loose', R: 'mantle' },
};
/** Resting hands. Beside the shoulder, in arm lengths: x outward (negative is across the body), y up, z forward. rot: bend, sideways, roll of the wrist. */
const REST: Record<string, [number[], number[], number[], number]> = {
  clasp: [[-.215, -.755, .40], [1, -.35, -.55], [0, -.30, .35], .55], clasped: [[-.205, -.80, .34], [1, -.35, -.55], [0, -.35, .25], .7],
  grip: [[-.12, -.60, .30], [1, -.45, -.6], [.05, -.1, .35], 1.05], loose: [[.08, -.93, .16], [.35, -.1, -1], [.12, .05, .1], .62], belt: [[-.10, -.58, .30], [1, -.35, -.55], [.15, -.35, .3], .85], hip: [[.10, -.62, .06], [1, -.1, -.45], [.5, -.5, .5], .7], mantle: [[-.13, -.57, .30], [1, -.40, -.5], [.10, -.32, .35], .80],
  belly: [[-.24, -.62, .33], [.95, -.5, -.4], [-.1, -.1, .35], .3], under: [[-.30, -.72, .36], [.9, -.6, -.35], [.1, -.25, .15], .4], fold: [[-.34, -.62, .40], [.85, -.8, -.25], [0, -.2, .4], .6], wrist: [[-.32, -.66, .37], [.85, -.8, -.25], [0, -.2, .2], .75],
  peace: [[.16, -.16, .46], [.7, -1, -.25], [-.85, .1, -.15], .14], sleeve: [[-.33, -.50, .37], [.85, -.9, -.2], [0, 0, .45], .5], cloth: [[-.22, -.52, .42], [.8, -.8, -.3], [.1, -.2, .2], .95], ring: [[-.20, -.48, .42], [.8, -.8, -.3], [.0, -.1, .5], .7], staff: [[.12, -.34, .55], [.75, -.8, -.4], [0, 0, 0], .95], open: [[.26, -.72, .36], [.5, -.4, -.8], [.05, 0, -.5], .22],
};
/** Turns feet, knees and pelvis together about the middle; the shoulders come half the way back and the head does the rest. */
function turnBody(s: Shape, y: number, back = .35) { const c = Math.cos(y), n = Math.sin(y); s.hipR[1]! += y; s.spine[1]! -= y * back * .5; s.chest[1]! -= y * back * .5; for (const f of [s.footL, s.footR, s.kneeL, s.kneeR]) { const x = f[0]!, q = f[2]!; f[0] = x * c + q * n; f[2] = q * c - x * n; } s.footL[4]! += y; s.footR[4]! += y; }
function atEase(s: Shape, d: Dims, t: number, seed: number, id: string, sh: number, out: number, womb: number) {
  const ids = Object.keys(STANDS), o = STANDS[id] ?? STANDS[ids[Math.floor(seed * 97) % ids.length]!]!, k = d.k, w = o.side, W = o.wide ?? 1, sway = .85 + .15 * sh, br = Math.sin(t * .31 + seed * 5);
  // the hips go out over the standing leg and rise there; the ribs lean back over them; the shoulders fall on that side; the free knee gives
  s.hips = [w * .042 * k * sway, d.hip - .016 * k, d.hipZ - .012]; s.hipR = [-.03, 0, w * .075 * sway]; s.spine = [.05 + (o.stoop ?? 0), 0, -w * .085 * sway]; s.chest = [.02 + (o.stoop ?? 0) * .7, 0, -w * .045 * sway]; s.head = [-(o.stoop ?? 0) * 1.1, 0, w * .035 + (o.tilt ?? 0)]; s.clav = [w > 0 ? -.05 : .03, w > 0 ? .03 : -.05];
  const free = [d.hipX * 1.35 * W + .01, d.ankle, .11 * k, 0, .42], still = [d.hipX * .92 * W, d.ankle, -.015, 0, .14]; const [l, r] = w > 0 ? [still, free] : [free, still]; s.footL = [...l]; s.footR = [-r[0]!, r[1]!, r[2]!, r[3]!, -r[4]!]; s.kneeL = [w > 0 ? .15 : .42, 0, 1]; s.kneeR = [w > 0 ? -.42 : -.15, 0, 1];
  const put = (n: string, q: number): Hand => { const [at, pole, rot, curl] = REST[n]!; return hand(0, [(n === 'loose' ? out + .02 : at[0]!) + br * .006 * q, at[1]! + Math.sin(t * .43 + q + seed) * .006, at[2]! + .006 * br], pole, rot, curl); }; s.L = put(womb && o.L === 'grip' ? 'belly' : o.L, 1); s.R = put(o.R, -1);
  if (id === 'mihran') for (const h of [s.L, s.R]) if (h.at[2]! > .2) h.at[2]! += .13;                // a stout man's hand rests on the outside of him
  if (o.R === 'cloth') { const b = Math.sin(t * 2.1) * Math.max(0, Math.sin(t * .35 + seed)); s.R.at[0]! += b * .05; s.R.at[1]! += b * .02; }        // wiping her hand on her dress, now and then
  turnBody(s, o.turn);
}
/** Poses a single story brings along (war/poses.ts). */
export const MORE: Record<string, (s: Shape, d: Dims, t: number, seed: number) => void> = {};
/** How each one sits when nobody asks anything of them. `warm` is where the fire is, as an angle from straight ahead (+ to their left), when there is one. */
function sitAs(s: Shape, d: Dims, t: number, seed: number, id: string, warm: number | null) {
  const k = d.k, br = Math.sin(t * .37 + seed * 5), slow = Math.sin(t * .13 + seed * 9), to = warm === null ? 0 : Math.max(-.62, Math.min(.62, warm)), sg = to < 0 ? -1 : 1;
  const kind = ({ mattan: 'warm', shimon: 'hip', joseph: 'elbows', herod: 'throne', mary: 'lap', ardavan: 'elbows', guard: 'hip', man_a: 'warm', man_b: 'hip', traveller_a: 'elbows', traveller_b: 'warm' } as Record<string, string>)[id] ?? ['elbows', 'hip', 'warm'][Math.floor(seed * 31) % 3]!;
  const foot = (l: number[], r: number[]) => { s.footL = [l[0]! * k, d.ankle, s.footL[2]! + l[1]!, l[2] ?? 0, l[3] ?? .2]; s.footR = [-r[0]! * k, d.ankle, s.footR[2]! + r[1]!, r[2] ?? 0, -(r[3] ?? .2)]; };
  switch (kind) {
    case 'warm': {                                     // bent to the fire, the palms held out to it, one a little nearer, turned now and then
      foot([.15, -.05], [.11, .10]); s.spine = [.30 + br * .012, 0, sg * .03]; s.chest = [.20, 0, sg * .04]; s.hipR[0] = .06; s.head = [-.30, 0, -sg * .06]; const turn = Math.max(0, Math.sin(t * .29 + seed * 3)) ** 3;
      s.L = hand(2, [.13, .66 + br * .008, .60], [1, -.7, -.5], [-.55, .05, -.5 + turn * 1.6], .16); s.R = hand(2, [.09, .61 - br * .006, .53], [1, -.7, -.5], [-.35, .12, -.25 + turn * .4], .3); s.talk = .5; turnBody(s, to * .85, .3); break;
    }
    case 'hip': {                                      // sat to one side, a leg out, one hand on the seat behind, the other loose over the knee
      foot(sg > 0 ? [.20, .20, -.05, .42] : [.11, -.12, .1, .1], sg > 0 ? [.11, -.12, .1, .1] : [.20, .20, -.05, .42]); s.hipR = [-.10, 0, -sg * .09]; s.spine = [.10, 0, sg * .10 + br * .008]; s.chest = [.06, 0, sg * .06]; s.head = [-.02, 0, -sg * .07]; s.clav = sg > 0 ? [0, .12] : [.12, 0];
      const prop = hand(0, [.20, -.80, -.14], [.4, -.1, -1], [-.9, -.3, 0], .12), knee = hand(1, [.0, .10, .035], [1, -.35, -.5], [.55, -.15 * sg, .15], .5); if (sg > 0) { s.R = prop; s.L = knee; } else { s.L = prop; s.R = knee; } s.talk = .8; turnBody(s, to * .75 + sg * .16, .4); break;
    }
    case 'elbows': {                                   // forearms on the thighs, hands hanging together between the knees
      foot([.17, .03, 0, .32], [.14, -.10, .05, .22]); s.hipR[0] = .05; s.spine = [.33 + br * .01, 0, -.03]; s.chest = [.22, 0, .03]; s.head = [-.32, 0, .05 + slow * .03];
      s.L = hand(2, [.045, .50, .43], [1, .1, -.45], [.25, -.35, .35], .55); s.R = hand(2, [.035, .475, .45], [1, .1, -.45], [.3, -.2, .3], .7); s.talk = .7; turnBody(s, to * .8, .3); break;
    }
    case 'throne': {                                   // back in the seat, weight on one arm of it, a hand near the beard
      foot([.18, .12, 0, .34], [.13, -.09, .06, .12]); s.hipR = [-.14, 0, .05]; s.spine = [.06, .03, .07 + br * .006]; s.chest = [.05, .02, .05]; s.head = [.02, 0, -.09]; s.clav = [.05, 0];
      const rub = Math.max(0, Math.sin(t * .45 + seed)) * Math.sin(t * 3.1) * .008; s.R = hand(0, [-.22, -.20 + rub, .42], [.9, -1, .1], [-.5, .2, .9], 1.0); s.L = hand(2, [.30, .66, .20], [.9, -.2, -.8], [.3, -.1, .1], .45); s.talk = .8; turnBody(s, .17, .5); break;
    }
    case 'lap': {                                      // a child in her lap: one arm round, one hand under
      foot([.12, .06, 0, .2], [.10, -.05, .05, .1]); s.spine = [.13 + br * .01, 0, .03]; s.chest = [.10, 0, .04]; s.head = [.02, 0, .09]; s.L = hand(2, [.15, .68 + br * .004, .27], [1, -.5, -.5], [.05, -.5, .5], .4); s.R = hand(2, [.062, .627, .285], [1, -.4, -.6], [.1, -.55, -.8], .3); s.talk = .3; turnBody(s, -.10, .4); break;
    }
  }
}
export function shape(pose: Pose, d: Dims, t: number, seed: number, id = '', womb = 0, warm: number | null = null): Shape {
  const k = d.k, out = Math.max(.12, (d.robe * .62 + .05 - d.shoulder) / d.arm), a = d.ankle;
  const w = Math.sin(t * .23 + seed * 7) * .7 + Math.sin(t * .11 + seed * 3) * .3, sh = Math.tanh(w * 2.2);   // slow shift from one leg to the other
  const hang = (s: number) => hand(0, [out, -.95, .1 + .02 * Math.sin(t * .5 + s + seed)], [.3, -.1, -1], [.05, 0, 0], .3);
  const s: Shape = {
    root: [0, 0, 0], hips: [sh * .026 * k, d.hip - .012 * k - Math.abs(sh) * .004, d.hipZ], hipR: [0, 0, -sh * .035], spine: [.01, 0, sh * .03], chest: [.02, 0, sh * .02], head: [0, 0, 0], clav: [0, 0],
    footL: [d.hipX * 1.05, a, .02 + (sh < 0 ? .015 : 0), 0, .16], footR: [-d.hipX * 1.05, a, .02 + (sh > 0 ? .015 : 0), 0, -.16], kneeL: [.18, 0, 1], kneeR: [-.18, 0, 1],
    look: [1, 1], L: hang(0), R: hang(1.4), plant: true, talk: 1,
  };
  const seat = .44, thighs = d.thigh, shin = d.shin;
  const p = pose as Pose | Heaven | Carry;
  switch (p) {
    case 'stand': if (id) atEase(s, d, t, seed, id, sh, out, womb); if (womb) { s.L.at[2]! += womb * .19; s.L.at[1]! += womb * .03; s.spine[0]! -= womb * .07; s.chest[0]! -= womb * .03; } break;
    case 'sit': {
      s.plant = false; s.hips = [0, seat + d.robeHip * .55, -.04]; s.hipR = [-.06, 0, 0]; s.spine = [.14, 0, sh * .02]; s.chest = [.1, 0, 0]; s.head = [-.12, 0, 0];
      const z = thighs + d.hipZ - .02; s.footL = [.13 * k, a, z, 0, .2]; s.footR = [-.12 * k, a, z - .07, 0, -.16]; s.kneeL = [.32, .6, 1]; s.kneeR = [-.32, .6, 1];
      // turned a little on the seat, as people sit when they talk: the knees go one way, the shoulders come back to you
      { const y = (seed * 7.3 % 1 > .5 ? 1 : -1) * .17, c = Math.cos(y), n = Math.sin(y); s.hipR[1] = y; s.spine[1] = -y * .4; s.chest[1] = -y * .4; for (const f of [s.footL, s.footR, s.kneeL, s.kneeR]) { const x = f[0]!, q = f[2]!; f[0] = x * c + q * n; f[2] = q * c - x * n; } s.footL[4]! += y; s.footR[4]! += y; }
      s.L = hand(1, [.0, .085, -.07], [1, -.3, -.6], [.25, -.1, .1], .35); s.R = hand(1, [.0, .085, -.05], [1, -.3, -.6], [.25, .1, 0], .35); if (id) { for (const f of [s.footL, s.footR]) f[4] = 0; s.hipR = [-.06, 0, 0]; s.spine = [.14, 0, 0]; s.chest = [.1, 0, 0]; s.footL = [0, a, z, 0, 0]; s.footR = [0, a, z - .03, 0, 0]; s.kneeL = [.32, .6, 1]; s.kneeR = [-.32, .6, 1]; sitAs(s, d, t, seed, id, warm); } break;
    }
    case 'sit_ground': {                               // back on the heels, knees apart under the robe, hands at rest on the lap: the cloth lies over the thighs and hides the feet
      const br = Math.sin(t * .37 + seed * 5), y = (seed * 5.1 % 1 > .5 ? 1 : -1) * .10; s.plant = false; s.hips = [sh * .012, .215 * k, -.13 * k]; s.hipR = [.04, y, sh * .02]; s.spine = [.10 + br * .010, -y * .5, -sh * .02]; s.chest = [.07 + br * .012, -y * .3, 0]; s.head = [.02, 0, sh * .03];
      s.footL = [.085 * k, .07 * k, -.22 * k, 1.5, .25]; s.footR = [-.085 * k, .07 * k, -.22 * k, 1.5, -.25]; s.kneeL = [.42, .1, 1]; s.kneeR = [-.42, .1, 1];
      s.kneeL = [.30, .1, 1]; s.kneeR = [-.30, .1, 1]; s.L = hand(2, [.055, .335 * k + br * .002, .185], [1, -.5, -.5], [.2, -.55, .1], .4); s.R = hand(2, [.035, .365 * k + br * .002, .205], [1, -.5, -.5], [.2, .55, .1], .42); if (id === 'mary') { s.spine[0]! += .05; s.head = [.05, 0, .06]; s.look = [.9, .7]; } break;
    }
    case 'work': case 'kneel': {
      const w1 = p === 'work'; s.plant = false; s.hips = [0, .30 * k, -.095 * k]; s.hipR = [.1 + (w1 ? .22 : 0), 0, 0]; const at = id === 'mary' && !w1; s.spine = [.08 + (w1 ? .2 : 0), 0, 0]; s.chest = [.06 + (w1 ? .15 : 0), 0, 0]; s.head = [w1 ? .1 : .04, 0, 0];
      s.footL = [.1 * k, .075 * k, -.17 * k, 1.45, .12]; s.footR = [-.1 * k, .075 * k, -.17 * k, 1.45, -.12]; s.kneeL = [.24, .1, 1]; s.kneeR = [-.24, .1, 1];
      if (w1) {                                        // turning, pushing and drawing back, never quite even
        const q = t * 2.6 + seed, z = Math.sin(q + .35 * Math.sin(q)); s.chest[0] += z * .05; s.chest[1] = z * .05; s.hipR[0] += z * .04;
        s.R = hand(2, [.05 + .03 * Math.cos(q), .3 * k, .52 + z * .075], [.8, .3, -1], [.35, .2, 0], .75); s.L = hand(2, [.1 - .02 * Math.cos(q), .27 * k, .47 + z * .03], [.8, .2, -1], [.3, -.2, 0], .4); s.look = [.5, 1]; s.talk = .3;
      } else if (at) {                                  // Mary by the manger: leaning over him, one hand reaching in, the other at her breast
        const b = Math.sin(t * .5 + seed) * .01; s.hipR = [.16, .06, .03]; s.spine = [.22 + b, .05, .03]; s.chest = [.18, .05, .02]; s.head = [.20, 0, .09]; s.look = [.5, .4]; s.L = hand(2, [.17, .485, .42 + b], [1, -.5, -.5], [.25, -.1, .2], .5); s.R = hand(0, [-.26, -.40, .34], [.9, -.8, -.4], [0, -.1, .4], .6); s.talk = .3;
      } else if (id === 'joseph') {                      // Joseph by the manger: back on his heels, bent over the child, one hand on the rim, the other at rest on his thigh
        const b = Math.sin(t * .45 + seed) * .008; s.hips = [0, .265 * k, -.12 * k]; s.hipR = [.17, -.05, 0]; s.spine = [.25 + b, -.04, .02]; s.chest = [.22, -.03, .02]; s.head = [-.10, 0, .06]; s.look = [.35, .4]; s.footL = [.12 * k, .075 * k, -.17 * k, 1.45, .16]; s.footR = [-.12 * k, .075 * k, -.17 * k, 1.45, -.16]; s.kneeL = [.36, .1, 1]; s.kneeR = [-.36, .1, 1];
        s.R = hand(2, [.15, .50, .47 + b], [1, -.6, -.4], [.25, .1, -.15], .45); s.L = hand(1, [-.03, .095, -.12], [1, -.2, -.6], [.25, -.3, .1], .35); s.talk = .4;
      } else { s.L = hand(1, [-.02, .085, -.17], [1, -.3, -.7], [.2, -.35, .1], .35); s.R = hand(1, [-.03, .085, -.15], [1, -.3, -.7], [.2, .35, 0], .35); }
      break;
    }
    case 'bow': {
      s.plant = false; s.hips = [0, .42 * k, -.06 * k]; s.hipR = [1.16, 0, 0]; s.spine = [.46, 0, 0]; s.chest = [.34, 0, 0]; s.head = [.12, 0, 0];
      s.footL = [.1 * k, .075 * k, -.2 * k, 1.45, .12]; s.footR = [-.1 * k, .075 * k, -.2 * k, 1.45, -.12]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1];
      s.L = hand(2, [.17, .055, .62 * k], [1, .5, -.3], [-.15, 0, 0], .1); s.R = hand(2, [.15, .055, .65 * k], [1, .5, -.3], [-.15, 0, 0], .1); s.look = [.1, .2]; s.talk = 0; break;
    }
    case 'lie': {
      s.plant = false; s.root = [-1.5, .12, .13]; s.hips = [0, d.hip - .01, d.hipZ]; s.spine = [.04, 0, 0]; s.chest = [.08, 0, 0]; s.head = [.2, .35, 0]; s.footL = [d.hipX, a, .02, .5, .25]; s.footR = [-d.hipX, a + .01, .03, .55, -.3]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1];
      s.L = hand(0, [-.28, -.62, .36], [1, -.2, -.2], [0, 0, 0], .35); s.R = hand(0, [-.18, -.7, .34], [1, -.2, -.2], [0, 0, 0], .35); s.look = [.25, .15]; s.talk = 0; break;
    }
    case 'awe': {
      const b = Math.sin(t * .9 + seed) * .015; s.hips[2] -= .03; s.hips[1] -= .02 * k; s.hipR = [-.06, 0, 0]; s.spine = [-.07, 0, 0]; s.chest = [-.12 + b, 0, 0]; s.head = [-.36, 0, 0]; s.clav = [.06, .06]; s.footR[2] -= .14; s.footR[4] = -.4;
      s.L = hand(0, [.22, -.32 + b, .56], [.7, -.8, -.5], [-.5, 0, .2], .12); s.R = hand(0, [.1, -.44 + b, .5], [.7, -.8, -.5], [-.45, 0, -.1], .15); s.look = [.6, .6]; s.talk = .4; break;
    }
    case 'shield': {
      const b = Math.sin(t * 7 + seed) * .004; s.plant = false; s.hips = [-.03, .4 * k, -.16]; s.hipR = [-.05, -.35, .05]; s.spine = [.22, -.12, .06]; s.chest = [.2 + b, -.12, .06]; s.head = [.3, -.35, 0]; s.clav = [.12, .1];
      s.footL = [.16 * k, a, .28 * k, 0, .25]; s.footR = [-.12 * k, .08 * k, -.27 * k, 1.35, -.1]; s.kneeL = [.3, .4, 1]; s.kneeR = [-.25, -.3, 1];
      s.L = hand(0, [-.2, .3 + b * 3, .5], [.9, .1, .3], [0, 0, .5], .15); s.R = hand(0, [-.02, .2, .52], [.9, -.4, .3], [0, 0, -.3], .2); s.look = [.1, .2]; s.talk = 0; break;
    }
    case 'lean_staff': {
      s.hips = [-.03 * k, d.hip - .02 * k, d.hipZ]; s.hipR = [.05, .06, .045]; s.spine = [.05, 0, -.04]; s.chest = [.08, -.05, -.03]; s.head = [-.06, 0, 0]; s.footL[2] += .1; s.footL[0] += .03; s.footL[4] = .35;
      const y = d.hip * 1.33; s.R = hand(2, [.17, y, .33], [.8, -.7, -.5], [0, 0, 0], .95); s.L = hand(2, [-.12, y + .09, .35], [.8, -.7, -.4], [0, 0, 0], .95); s.talk = .25; break;
    }
    case 'praise': s.chest = [-.16, 0, 0]; s.head = [-.32, 0, 0]; s.clav = [.25, .25]; s.L = hand(0, [.42, .82, .22], [.8, -.2, -.6], [-.2, 0, .2], .1); s.R = hand(0, [.36, .86, .28], [.8, -.2, -.6], [-.2, 0, -.2], .1); break;
    case 'hail': s.chest = [-.1, .15, .05]; s.head = [-.22, .1, 0]; s.clav = [.25, 0]; s.L = hand(0, [.30, .88, .25], [.8, -.2, -.6], [-.2, 0, .2], .1); s.R = hand(0, [.45, -.62, .35], [.6, -.6, -.6], [-.6, 0, -.2], .15); break;
    case 'heart': s.head = [.16, 0, .06]; s.L = hand(0, [-.42, -.26, .36], [.8, -.9, -.1], [0, 0, -.6], .2); s.R = hand(0, [-.40, -.34, .40], [.8, -.9, -.1], [0, 0, .6], .2); break;
    case 'sing': s.chest = [-.1, 0, 0]; s.head = [-.2, 0, 0]; s.L = hand(0, [.62, -.18, .52], [.6, -.8, -.5], [-.7, 0, .1], .1); s.R = hand(0, [.58, -.30, .56], [.6, -.8, -.5], [-.7, 0, -.1], .1); break;
    case 'low': s.hipR = [.22, 0, 0]; s.spine = [.3, 0, 0]; s.chest = [.26, 0, 0]; s.head = [.3, 0, 0]; s.hips[2] -= .1; s.L = hand(0, [-.34, -.5, .5], [.8, -.9, -.1], [0, 0, -.5], .3); s.R = hand(0, [-.36, -.58, .48], [.8, -.9, -.1], [0, 0, .5], .3); break;
    case 'gaze': s.head = [-.05, .5, .05]; s.chest = [-.04, .2, 0]; s.L = hand(0, [.5, .28, .55], [.7, -.7, -.5], [-.4, 0, .1], .1); break;
    case 'cradle': case 'sit_cradle': {                  // he lies along the left forearm, his head in the bend of the elbow, the other hand under him; the weight goes slowly from foot to foot
      const o = p === 'cradle' ? shape('stand', d, t, seed, id) : shape('sit', d, t, seed, 'mary'), r = Math.sin(t * .9 + seed) * (p === 'cradle' ? 1 : .4); Object.assign(s, o);
      if (p === 'cradle') { s.hips = [s.hips[0]! + r * .012, s.hips[1]!, s.hips[2]!]; s.hipR = [s.hipR[0]!, s.hipR[1]! * .5, s.hipR[2]! + r * .015]; s.spine = [-.02, s.spine[1]!, s.spine[2]! - r * .012]; s.chest = [.02, s.chest[1]!, s.chest[2]! * .5]; } else { s.spine[0] = .08; s.chest[0] = .06; }
      s.head = [.24, .16, .07]; s.clav = [.03, .02]; s.look = [.75, .5]; s.talk = 0; const b = Math.sin(t * 1.55 + seed * 9) * .004;
      s.L = hand(0, [-.27, -.53 + b, .42], [.7, -.7, -.45], [-.5, -.1, .9], .55); s.R = hand(0, [-.13, -.62 + b, .44], [.7, -.6, -.5], [-.5, -.1, .9], .45); break;
    }
    case 'write': {                                      // the tablet on the left forearm; the right hand goes along the wax, from his right to his left, and lifts to begin again
      Object.assign(s, shape('stand', d, t, seed, id)); const u = (t * .27 + seed) % 1, go = Math.min(1, u / .86), back = u > .86 ? (u - .86) / .14 : 0, e = back * back * (3 - 2 * back), x = -.055 + .11 * go * (1 - e), up = Math.sin(Math.PI * back) * .03, j = t * 13, line = Math.floor(t * .27 + seed) % 3;
      s.spine[0] = .10; s.chest[0] = .10; s.chest[1] = s.chest[1]! * .5; s.head = [.26, .05, .03]; s.look = [.35, .2]; s.talk = 0;
      s.L = hand(0, [-.22, -.56, .44], [.6, -.8, -.5], [-.5, 0, .9], .5); s.R = hand(0, [-.17 - (x + Math.sin(j) * .004) / d.arm, -.27 + (up - line * .012 + Math.sin(j * 1.31) * .004) / d.arm, .60 - line * .008 / d.arm], [.9, -.6, -.4], [.25, .1, .55], .95); break;
    }
    case 'hold': {
      const b = Math.sin(t * .8 + seed) * .012; s.chest = [.03, 0, b]; s.head = [.12, 0, 0]; s.hips[0] = sh * .02;
      s.L = hand(0, [-.3, -.42, .5], [.8, -.9, -.1], [0, 0, -.5], .45); s.R = hand(0, [-.34, -.58, .48], [.8, -.9, -.1], [0, 0, .5], .5); s.talk = 0; if (id) { const q = STANDS[id]?.turn ?? .3; s.hips = [Math.sign(q) * .035 * k, d.hip - .014 * k, d.hipZ]; s.hipR = [0, 0, Math.sign(q) * .06]; s.spine = [.04, 0, -Math.sign(q) * .07]; turnBody(s, q * .7); } break;
    }
  }
  MORE[p]?.(s, d, t, seed); void shin; return s;
}
