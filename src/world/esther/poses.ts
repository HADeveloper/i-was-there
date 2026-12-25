import type { Dims, Hand, Shape } from '../people/poses';
import { WAYS } from '../loaves/poses';

// How the people of the palace hold themselves. Laid over ordinary attitudes, as on the hillside (loaves/poses.ts).
const hand = (sp: 0 | 1 | 2, at: number[], pole = [.35, -.4, -1], rot = [0, 0, 0], curl = .25): Hand => ({ sp, at, pole, rot, curl }), PI = Math.PI;
/** 0 the sceptre rests at his side, 1 it is held out; and the hand of hers that goes to meet it */
export const REACH = { out: 0, touch: 0 }; const mix = (a: number[], b: number[], k: number) => a.map((v, i) => v + (b[i]! - v) * k), ease = (t: number) => t * t * (3 - 2 * t);
const up = (s: Shape) => { s.spine = [.02, 0, 0]; s.chest = [-.03, 0, 0]; s.head = [.02, 0, 0]; };
Object.assign(WAYS, {
  /** on the throne: straight, one hand on his knee, one round the sceptre */
  su_throne(s, d, t, q) { const b = Math.sin(t * .5 + q) * .004, k = ease(REACH.out); up(s); s.spine[0]! += .10 * k; s.L = hand(1, [.02, .09, -.06], [1, -.3, -.7], [.15, -.2, .1], .35); s.R = hand(2, mix([.40, .80 * d.k + b, .36], [.16, 1.04 * d.k, .70], k), [1, -.5, -.6], mix([-.1, .1, -.1], [-.15, 0, -.2], k), 1.15); s.look = [.6, .4]; s.talk = .15 * (1 - k); },
  /** her hands held before her, and held still */
  su_still(s, _d, t, q) { const b = Math.sin(t * .9 + q) * .005; up(s); s.L = hand(0, [-.235, -.63 + b, .40], [1, -.4, -.5], [-.05, -.30, .30], .60); s.R = hand(0, [-.225, -.67 + b, .37], [1, -.4, -.5], [-.05, -.35, .20], .75); s.talk = .15; },
  /** she reaches out and touches the top of the sceptre */
  su_touch(s, d, t, q) { const k = ease(REACH.touch), b = Math.sin(t * .9 + q) * .004; up(s); s.spine[0]! += .07 * k; s.head[0]! += .06 * k; s.L = hand(0, [-.22, -.58 + b, .38], [1, -.4, -.5], [-.05, -.30, .30], .60); const a = [.05, 1.0 * d.k, .36], c = [.02, 1.40 * d.k, .62]; s.R = hand(2, mix(a, c, k), [.9, -.6, -.5], [-.35, .15, -.1], .30); s.talk = .1; },
  /** seated, hands folded in her lap */
  su_lap(s, d, t, q) { const b = Math.sin(t * .5 + q) * .003; up(s); s.L = hand(2, [.045, .60 * d.k + b, .33], [1, -.4, -.6], [.1, -.7, .1], .45); s.R = hand(2, [.035, .625 * d.k + b, .35], [1, -.4, -.6], [.1, .7, .1], .45); s.talk = .7; },
  /** in the ashes: bent over, his hands lying open on his knees */
  su_ashes(s, d, t, q) { const b = Math.sin(t * .42 + q) * .02; s.spine[0]! += .16 + b; s.chest[0]! += .10; s.head = [.10, 0, .02]; s.L = hand(1, [.02, .10, -.02], [1, -.3, -.7], [.1, -.2, -2.4], .30); s.R = hand(1, [.02, .10, -.02], [1, -.3, -.7], [.1, .2, -2.4], .30); s.look = [.8, .5]; s.talk = .6; void d; },
  /** the scroll held out to you */
  su_give(s, d, t, q) { const b = Math.sin(t * .8 + q) * .005; s.spine[0]! += .16; s.R = hand(2, [.05, .74 * d.k + b, .62], [1, -.6, -.5], [-.1, .2, -1.3], .55); s.L = hand(1, [.02, .10, -.04], [1, -.3, -.7], [.15, -.2, .1], .3); s.talk = .3; },
  /** on duty: a spear upright in one hand */
  su_spear(s, d, t, q) { up(s); s.footL = [d.hipX * 1.35, d.ankle, .03, 0, .22]; s.footR = [-d.hipX * 1.35, d.ankle, .0, 0, -.22]; s.R = hand(0, [.14, -.42, .46], [.9, -.6, -.4], [0, 0, 0], 1.2); s.L = hand(0, [.09, -.90, .12], [.35, -.1, -1], [.1, .05, .1], .6); s.talk = .3; void t; void q; },
  /** leading a horse he would rather not lead, crying aloud with one arm up */
  su_lead(s, _d, t, q) { const b = Math.sin(t * 1.3 + q) * .04; s.head = [-.04, 0, 0]; s.clav = [.08, .03]; s.L = hand(0, [.20, .34 + b, .52], [.9, -.6, -.3], [-.5, -.1, .1], .20); s.R = hand(0, [.36, -.30, -.10], [.9, -.4, -.6], [0, .3, .2], 1.15); s.talk = .2; },
  /** on a couch, well pleased: a hand on his own breast */
  su_proud(s, d, t, q) { const b = Math.sin(t * .6 + q) * .005; up(s); s.spine[0] = -.07; s.head[0]! -= .05; s.R = hand(0, [-.22, -.34 + b, .34], [1, -.7, -.3], [-.1, .4, .35], .3); s.L = hand(1, [.03, .09, -.05], [1, -.3, -.7], [.15, -.2, .1], .3); s.talk = .7; void d; },
  /** afraid: shrinking, his hands up before him */
  su_afraid(s, _d, t, q) { const b = Math.sin(t * 7 + q) * .006; s.spine[0]! += -.05; s.chest[0]! += .14; s.clav = [.16, .16]; s.head = [.04, .10, .06]; s.L = hand(0, [-.04, -.24 + b, .50], [.9, -.8, -.3], [-.9, -.2, .1], .18); s.R = hand(0, [.02, -.30 - b, .46], [.9, -.8, -.3], [-.9, .2, .1], .20); s.look = [.9, 1]; s.talk = .1; },
  /** a king who has stood up in his anger */
  su_wrath(s, d, t, q) { up(s); s.clav = [.05, .05]; s.footL = [d.hipX * 1.6, d.ankle, .05, 0, .25]; s.footR = [-d.hipX * 1.6, d.ankle, -.04, 0, -.25]; s.L = hand(0, [.10, -.86, .20], [.5, -.1, -1], [.1, .05, .1], 1.2); s.R = hand(0, [.10, -.86, .20], [.5, -.1, -1], [.1, .05, .1], 1.2); s.talk = .2; void t; void q; },
  /** a hand on another man's shoulder, to take him away */
  su_take(s, _d, t, q) { s.R = hand(0, [-.05, -.22, .62], [.9, -.7, -.3], [-.1, .1, .1], .75); s.L = hand(0, [.09, -.90, .12], [.35, -.1, -1], [.1, .05, .1], .6); s.talk = .1; void t; void q; },
  /** glad: both arms lifted a little */
  su_glad(s, _d, t, q) { const b = Math.abs(Math.sin(t * 2.1 + q * 9)) * .10; s.head[0]! -= .10; s.clav = [.08, .08]; s.L = hand(0, [.26, .02 + b, .46], [.9, -.8, -.3], [-.5, -.1, .1], .16); s.R = hand(0, [.26, -.06 + b, .48], [.9, -.8, -.3], [-.5, .1, .1], .16); s.talk = .4; },
  /** two who may meet at last: both hands held out to the other */
  su_meet(s, _d, t, q) { const b = Math.sin(t * .8 + q) * .004; up(s); s.spine[0]! += .06; s.L = hand(0, [-.08, -.40 + b, .46], [.9, -.8, -.4], [-.1, -.1, .9], .40); s.R = hand(0, [-.08, -.40 + b, .46], [.9, -.8, -.4], [-.1, .1, .9], .40); s.talk = .2; },
} satisfies typeof WAYS); void PI; export type { Dims };
