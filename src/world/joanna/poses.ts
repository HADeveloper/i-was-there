import { MORE, type Dims, type Hand, type Shape } from '../people/poses';
import { WAYS } from '../loaves/poses';

// How they hold themselves in these three days (Luke 23-24). Laid over ordinary attitudes, as on the hillside (loaves/poses.ts).
// Where someone walks while they hold it, hands are given beside the shoulder (0), in arm lengths: the walk knows no other.
const hand = (sp: 0 | 1 | 2, at: number[], pole = [.35, -.4, -1], rot = [0, 0, 0], curl = .25): Hand => ({ sp, at, pole, rot, curl });
/** where her hand and yours are clasped, as she sees it: to her right, up from the ground, ahead */
export const CLASP = { at: [.42, 1.18, .02] };
/** 0 His hands hang open at His sides, 1 He holds them out for you to see; and 0 to 1, how near the fish is to His mouth */
export const HIM = { show: 0, eat: 0, give: 0 };
const mix = (a: number[], b: number[], k: number) => a.map((v, i) => v + (b[i]! - v) * k), ease = (t: number) => t * t * (3 - 2 * t), both = (a: Hand, b: Hand, k: number): Hand => ({ sp: b.sp, at: mix(a.at, b.at, k), pole: mix(a.pole, b.pole, k), rot: mix(a.rot, b.rot, k), curl: a.curl + (b.curl - a.curl) * k });
const up = (s: Shape) => { s.spine = [.02, 0, 0]; s.chest = [-.02, 0, 0]; s.head = [.02, 0, 0]; }, sat = (s: Shape, d: Dims) => { const k = d.k; s.plant = false; s.hips = [0, .13 * k, -.18 * k]; s.hipR = [-.08, 0, 0]; s.footL = [.12 * k, d.ankle, .30 * k, 0, .12]; s.footR = [-.11 * k, d.ankle, .26 * k, 0, -.12]; s.kneeL = [.14, .9, .7]; s.kneeR = [-.14, .9, .7]; };
Object.assign(WAYS, {
  /** she has your hand in hers, and holds on */
  jo_clasp(s, _d, t, q) { const b = Math.sin(t * 1.1 + q) * .003; up(s); s.spine[0]! += .04; s.head[0]! += .03; s.R = hand(2, [CLASP.at[0]!, CLASP.at[1]! + b, CLASP.at[2]!], [.9, -.8, -.5], [-.1, .5, .75], .75); s.L = hand(0, [-.22, -.48 + b, .34], [1, -.4, -.5], [-.05, -.35, .30], .55); s.talk = .1; },
  /** standing, hands folded, her head a little down */
  jo_sorrow(s, _d, t, q) { const b = Math.sin(t * .8 + q * 9) * .005; up(s); s.spine[0]! += .04; s.chest[0]! += .04; s.head[0] = .0; s.L = hand(0, [-.235, -.58 + b, .38], [1, -.4, -.5], [-.05, -.30, .30], .60); s.R = hand(0, [-.225, -.62 + b, .35], [1, -.4, -.5], [-.05, -.35, .20], .75); s.look = [.8, .6]; s.talk = .3; },
  /** seated, hands together in her lap */
  jo_lap(s, d, t, q) { const b = Math.sin(t * .5 + q) * .003; s.spine[0]! += .03; s.head[0]! += .06; s.L = hand(2, [.045, .60 * d.k + b, .33], [1, -.4, -.6], [.1, -.7, .1], .45); s.R = hand(2, [.035, .625 * d.k + b, .35], [1, -.4, -.6], [.1, .7, .1], .45); s.talk = .7; },
  /** one of the two men: quite still, one hand open toward the empty bench */
  jo_shine(s, _d, t, q) { const b = Math.sin(t * .7 + q * 9) * .006, open = q > .5; up(s); const rest = hand(0, [.06, -.95 + b, .14], [.25, -.1, -1], [.05, .05, .05], .22), shows = hand(0, [.20, -.62 + b, .48], [.5, -.7, -.6], [-.10, 0, -1.30], .12); s.L = open ? shows : rest; s.R = open ? rest : shows; s.talk = .5; },
  /** a covered jar held against her, both arms round it */
  jo_jar(s, _d, t, q) { const b = Math.sin(t * .8 + q * 9) * .004; s.spine[0] = .05; s.head[0]! += .03; s.R = hand(0, [-.26, -.50 + b, .36], [1, -.6, -.3], [-.05, .65, .25], .5); s.L = hand(0, [-.20, -.36 + b, .37], [1, -.6, -.3], [-.10, -.75, .15], .4); s.talk = .2; },
  /** one of those who carry: arms down, a pole in each hand */
  jo_bear(s, _d, _t, q) { s.spine = [.05, 0, 0]; s.chest = [.03, 0, 0]; s.head = [.05, 0, 0]; const z = q > .5 ? .06 : .04; s.L = hand(0, [.20, -.95, z], [.6, -.1, -1], [.15, 0, 0], 1.15); s.R = hand(0, [.20, -.95, z], [.6, -.1, -1], [.15, 0, 0], 1.15); s.talk = 0; s.look = [.3, .3]; },
  /** the same, stooping under the low door */
  jo_stoop(s, d, _t, _q) { s.hips = [0, d.hip - .24 * d.k, d.hipZ - .12]; s.hipR = [.42, 0, 0]; s.spine = [.48, 0, 0]; s.chest = [.34, 0, 0]; s.head = [-.55, 0, 0]; s.L = hand(0, [.20, -.30, .86], [.8, -.1, -1], [.25, 0, 0], 1.15); s.R = hand(0, [.20, -.30, .86], [.8, -.1, -1], [.25, 0, 0], 1.15); s.talk = 0; s.look = [.2, .2]; },
  /** a shoulder and both hands to the great stone */
  jo_push(s, d, t, q) { const b = Math.sin(t * 2.3 + q * 9) * .010, k = d.k; s.plant = true; s.hips = [0, d.hip - .11 * k, d.hipZ + .06]; s.hipR = [.24, 0, 0]; s.spine = [.26 + b, 0, 0]; s.chest = [.20 + b, 0, 0]; s.head = [-.22, 0, 0]; s.clav = [.10, .10]; s.footL = [.12 * k, d.ankle, .22 * k, 0, .15]; s.footR = [-.12 * k, d.ankle + .03, -.42 * k, .45, -.2]; s.L = hand(0, [.08, .50, .72], [.9, -.6, -.5], [-.6, 0, .1], .08); s.R = hand(0, [.08, .27, .80], [.9, -.6, -.5], [-.6, 0, .1], .08); s.look = [.2, .2]; s.talk = 0; },
  /** on her knees, her face lifted a little to those who speak */
  jo_lift(s, d, t, q) { const b = Math.sin(t * .9 + q * 9) * .006; s.spine = [.20 + b, 0, 0]; s.chest = [.14, 0, 0]; s.head = [-.06, 0, 0]; s.L = hand(2, [.04, .46 * d.k, .27], [1, -.5, -.5], [-.15, -.60, .25], .35); s.R = hand(2, [.02, .48 * d.k, .29], [1, -.5, -.5], [-.15, .60, .25], .35); s.talk = .1; },
  /** a hand up, to calm somebody down who will not be calmed */
  jo_calm(s, d, t, q) { const b = Math.sin(t * 1.3 + q * 9), k = d.k; s.spine[0] = .02; s.chest[0] = .0; s.head[2]! += .05; s.R = hand(2, [.20, (.80 + .025 * b) * k, .40], [.9, -.8, -.5], [-.95, .1, .1], .15); s.L = hand(2, [.10, .36 * k, .22], [1, -.4, -.5], [.2, -.4, .1], .4); s.talk = .7; },
  /** on his feet by the door, a hand on its post, ready to go */
  jo_ready(s, d, t, q) { const b = Math.sin(t * 1.6 + q) * .006; up(s); s.spine[0]! += .05; s.hips[2]! += .03; s.footL = [d.hipX * 1.2, d.ankle, .16, 0, .1]; s.footR = [-d.hipX * 1.2, d.ankle, -.12, .1, -.2]; s.R = hand(0, [.05, -.90 + b, .10], [.35, -.1, -1], [.1, .05, .1], .9); s.L = hand(0, [.05, -.88 + b, .16], [.35, -.1, -1], [.1, .05, .1], .9); s.talk = .1; },
  /** started back, a hand up before them */
  jo_start(s, d, t, q) { const b = Math.sin(t * 5 + q * 9) * .004, k = d.k, low = s.hips[1]! < .5; s.spine[0] = -.16; s.chest[0] = -.04; s.head[0] = low ? -.10 : 0; s.clav = [.12, .12]; if (low) { s.R = hand(2, [.13, (.70 + b) * k, .32], [.9, -.8, -.4], [-.85, .1, .1], .22); s.L = hand(2, [.30, .10 * k, -.12 * k], [.6, -.1, -1], [-.8, -.2, 0], .15); } else { s.R = hand(0, [-.02, -.24 + b, .46], [.9, -.8, -.3], [-.85, .1, .1], .2); s.L = hand(0, [-.24, -.34 + b, .30], [1, -.7, -.2], [-.1, -.5, .3], .3); } s.talk = .05; },
  /** wondering, and not believing for joy: both hands at the breast, or at the mouth */
  jo_wonder(s, d, t, q) { const b = Math.sin(t * .9 + q * 9) * .006, k = d.k, low = s.hips[1]! < .5, m = q * 7.7 % 1 > .5; s.spine[0] = .10; s.chest[0] = .05; s.head[0] = -.04; if (low) { s.R = m ? hand(2, [.01, (.735 + b) * k, .155], [1, -.8, -.2], [-.65, .55, .1], .35) : hand(2, [.02, (.60 + b) * k, .19], [1, -.7, -.3], [-.2, .65, .2], .3); s.L = hand(2, [.03, (.57 + b) * k, .21], [1, -.7, -.3], [-.2, -.65, .2], .35); } else { s.R = m ? hand(0, [-.29, .02 + b, .27], [1, -.8, -.2], [-.7, .55, .1], .35) : hand(0, [-.26, -.30 + b, .30], [1, -.7, -.2], [-.1, .5, .3], .3); s.L = hand(0, [-.24, -.36 + b, .33], [1, -.7, -.2], [-.1, -.5, .3], .35); } s.talk = .2; },
  /** Jesus among them: hands a little way out from His sides; held out to be seen; and a piece of fish, eaten */
  jo_among(s, d, t, q) {
    const b = Math.sin(t * .75 + q) * .005, k = ease(HIM.show), e = ease(HIM.eat), g = ease(HIM.give); up(s); s.head[0] = .05 * k + .06 * e; const side = (x: number): Hand => hand(0, [.08 + x, -.88 + b, .24], [.25, -.2, -1], [-.10, 0, -.80], .20), out = hand(0, [.10, -.34 + b, .62], [.8, -1, -.3], [.60, .10, -1.35], .0), take = hand(0, [-.10, -.42 + b, .60], [.9, -.8, -.4], [-.12, .10, -1.35], .35), mouth = hand(0, [-.345, -.085 + b, .335], [1, -.9, -.1], [-.95, .45, -.35], .85);
    s.L = both(both(side(0), out, k), hand(0, [-.16, -.46 + b, .44], [.9, -.8, -.4], [-.1, -.25, -1.2], .35), Math.max(g, e)); s.R = both(both(both(side(0), out, k), take, g), mouth, e); s.talk = .25 * (1 - k); s.look = [1, 1]; void d;
  },
} satisfies typeof WAYS);
/** knees drawn up, arms round them, on the longest day */
MORE.jo_knees = (s, d, t, q) => { sat(s, d); const k = d.k, b = Math.sin(t * .7 + q * 9) * .008; s.spine = [.22 + b, 0, 0]; s.chest = [.16, 0, 0]; s.head = [.08, 0, .04]; s.L = hand(2, [-.02, .33 * k, .33 * k], [1, -.2, -.4], [.1, -.75, .1], .5); s.R = hand(2, [.00, .29 * k, .34 * k], [1, -.2, -.4], [.1, .75, .1], .5); s.look = [.8, .6]; s.talk = .35; };
/** her face to the ground */
MORE.jo_bow = (s, d, t, q) => { const k = d.k, b = Math.sin(t * 1.2 + q * 9) * .008; s.plant = false; s.hips = [0, .27 * k, -.22 * k]; s.hipR = [1.02, 0, 0]; s.spine = [.50 + b, 0, 0]; s.chest = [.32 + b, 0, 0]; s.head = [.30, 0, 0]; s.clav = [.12, .12]; s.footL = [.1 * k, .075 * k, -.42 * k, 1.45, .12]; s.footR = [-.1 * k, .075 * k, -.42 * k, 1.45, -.12]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1]; s.L = hand(2, [.10, .05, .55 * k], [1, .4, -.3], [-.25, -.25, 0], .10); s.R = hand(2, [.10, .05, .57 * k], [1, .4, -.3], [-.25, .25, 0], .10); s.look = [0, 0]; s.talk = 0; };
