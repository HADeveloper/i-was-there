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

/** Attitudes only the heavenly host takes. */
export type Heaven = 'praise' | 'hail' | 'heart' | 'sing' | 'low' | 'gaze';
export function shape(pose: Pose, d: Dims, t: number, seed: number): Shape {
  const k = d.k, out = Math.max(.12, (d.robe * .62 + .05 - d.shoulder) / d.arm), a = d.ankle;
  const w = Math.sin(t * .23 + seed * 7) * .7 + Math.sin(t * .11 + seed * 3) * .3, sh = Math.tanh(w * 2.2);   // slow shift from one leg to the other
  const hang = (s: number) => hand(0, [out, -.95, .1 + .02 * Math.sin(t * .5 + s + seed)], [.3, -.1, -1], [.05, 0, 0], .3);
  const s: Shape = {
    root: [0, 0, 0], hips: [sh * .026 * k, d.hip - .012 * k - Math.abs(sh) * .004, d.hipZ], hipR: [0, 0, -sh * .035], spine: [.01, 0, sh * .03], chest: [.02, 0, sh * .02], head: [0, 0, 0], clav: [0, 0],
    footL: [d.hipX * 1.05, a, .02 + (sh < 0 ? .015 : 0), 0, .16], footR: [-d.hipX * 1.05, a, .02 + (sh > 0 ? .015 : 0), 0, -.16], kneeL: [.18, 0, 1], kneeR: [-.18, 0, 1],
    look: [1, 1], L: hang(0), R: hang(1.4), plant: true, talk: 1,
  };
  const seat = .44, thighs = d.thigh, shin = d.shin;
  const p = pose as Pose | Heaven;
  switch (p) {
    case 'sit': {
      s.plant = false; s.hips = [0, seat + d.robeHip * .55, -.04]; s.hipR = [-.06, 0, 0]; s.spine = [.14, 0, sh * .02]; s.chest = [.1, 0, 0]; s.head = [-.12, 0, 0];
      const z = thighs + d.hipZ - .02; s.footL = [.13 * k, a, z, 0, .2]; s.footR = [-.12 * k, a, z - .07, 0, -.16]; s.kneeL = [.32, .6, 1]; s.kneeR = [-.32, .6, 1];
      // turned a little on the seat, as people sit when they talk: the knees go one way, the shoulders come back to you
      { const y = (seed * 7.3 % 1 > .5 ? 1 : -1) * .17, c = Math.cos(y), n = Math.sin(y); s.hipR[1] = y; s.spine[1] = -y * .4; s.chest[1] = -y * .4; for (const f of [s.footL, s.footR, s.kneeL, s.kneeR]) { const x = f[0]!, q = f[2]!; f[0] = x * c + q * n; f[2] = q * c - x * n; } s.footL[4]! += y; s.footR[4]! += y; }
      s.L = hand(1, [.0, .085, -.07], [1, -.3, -.6], [.25, -.1, .1], .35); s.R = hand(1, [.0, .085, -.05], [1, -.3, -.6], [.25, .1, 0], .35); break;
    }
    case 'sit_ground': {
      s.plant = false; s.hips = [0, .10 * k, -.1]; s.hipR = [-.12, 0, 0]; s.spine = [.26, 0, sh * .02]; s.chest = [.2, 0, 0]; s.head = [-.22, 0, 0];
      s.footL = [-.05 * k, a, .36 * k, .25, -.5]; s.footR = [.1 * k, a, .24 * k, .3, .7]; s.kneeL = [1, .75, .3]; s.kneeR = [-1, .6, .3];
      s.L = hand(1, [-.05, .07, .03], [1, -.4, -.5], [.4, -.3, .1], .4); s.R = hand(1, [-.06, .07, .0], [1, -.4, -.5], [.4, .3, 0], .4); break;
    }
    case 'work': case 'kneel': {
      const w1 = p === 'work'; s.plant = false; s.hips = [0, .29 * k, -.13 * k]; s.hipR = [.1 + (w1 ? .22 : 0), 0, 0]; s.spine = [.08 + (w1 ? .2 : 0), 0, 0]; s.chest = [.06 + (w1 ? .15 : 0), 0, 0]; s.head = [w1 ? .1 : .04, 0, 0];
      s.footL = [.1 * k, .075 * k, -.17 * k, 1.45, .12]; s.footR = [-.1 * k, .075 * k, -.17 * k, 1.45, -.12]; s.kneeL = [.24, .1, 1]; s.kneeR = [-.24, .1, 1];
      if (w1) {                                        // turning, pushing and drawing back, never quite even
        const q = t * 2.6 + seed, z = Math.sin(q + .35 * Math.sin(q)); s.chest[0] += z * .05; s.chest[1] = z * .05; s.hipR[0] += z * .04;
        s.R = hand(2, [.05 + .03 * Math.cos(q), .3 * k, .52 + z * .075], [.8, .3, -1], [.35, .2, 0], .75); s.L = hand(2, [.1 - .02 * Math.cos(q), .27 * k, .47 + z * .03], [.8, .2, -1], [.3, -.2, 0], .4); s.look = [.5, 1]; s.talk = .3;
      } else { s.L = hand(1, [-.02, .085, -.17], [1, -.3, -.7], [.2, -.35, .1], .35); s.R = hand(1, [-.03, .085, -.15], [1, -.3, -.7], [.2, .35, 0], .35); }
      break;
    }
    case 'bow': {
      s.plant = false; s.hips = [0, .33 * k, -.2 * k]; s.hipR = [1.16, 0, 0]; s.spine = [.46, 0, 0]; s.chest = [.34, 0, 0]; s.head = [.12, 0, 0];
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
    case 'hold': {
      const b = Math.sin(t * .8 + seed) * .012; s.chest = [.03, 0, b]; s.head = [.12, 0, 0]; s.hips[0] = sh * .02;
      s.L = hand(0, [-.3, -.42, .5], [.8, -.9, -.1], [0, 0, -.5], .45); s.R = hand(0, [-.34, -.58, .48], [.8, -.9, -.1], [0, 0, .5], .5); s.talk = 0; break;
    }
  }
  void shin; return s;
}
