import { MORE, type Dims, type Hand, type Shape } from '../people/poses';
import { WAYS } from '../loaves/poses';

// What sailors do with their hands: haul, hang on, cry to their gods, row, cast lots, lift a man. Laid over ordinary attitudes the same way as on the hillside (loaves/poses.ts), which also moves them from one to the next.
const hand = (sp: 0 | 1 | 2, at: number[], pole = [.35, -.4, -1], rot = [0, 0, 0], curl = .25): Hand => ({ sp, at, pole, rot, curl });
/** the stroke everyone rows to: 1 reaching aft, -1 drawn up to the chest */
export const STROKE = { reach: 0 };
/** feet apart, knees giving, as one stands on a moving deck */
const sea = (s: Shape, d: Dims, t: number, q: number, low = 1) => { const k = d.k, b = Math.sin(t * .83 + q * 5); s.hips = [b * .03, d.hip - (.055 + .012 * Math.sin(t * 1.1 + q)) * k * low, d.hipZ - .03]; s.hipR = [.10, 0, 0]; s.footL = [d.hipX * 1.9, d.ankle, .10 * k, 0, .30]; s.footR = [-d.hipX * 1.9, d.ankle, -.07 * k, 0, -.34]; s.kneeL = [.42, 0, 1]; s.kneeR = [-.42, 0, 1]; s.spine = [.13, 0, -b * .05]; s.chest = [.06, 0, -b * .03]; s.head = [-.10, 0, b * .04]; };
Object.assign(WAYS, {
  /** nothing in the hands, only sea legs */
  deck(s, d, t, q) { sea(s, d, t, q); const b = Math.sin(t * .9 + q * 7) * .02; s.L = hand(0, [.20, -.78 + b, .20], [.5, -.2, -1], [.1, 0, .1], .45); s.R = hand(0, [.18, -.80 - b, .22], [.5, -.2, -1], [.1, 0, .1], .45); },
  /** one fist round a rope overhead */
  brace(s, d, t, q) { sea(s, d, t, q); s.clav = [.03, .12]; s.R = hand(0, [.16, .42 + Math.sin(t * .83 + q) * .02, .34], [.8, -.7, -.3], [-.2, 0, .1], 1.15); s.L = hand(0, [.16, -.70, .26], [.6, -.3, -.9], [.1, 0, .1], .5); s.talk = .4; },
  /** a hand beside the mouth, to be heard over the wind */
  shout(s, d, t, q) { sea(s, d, t, q); s.head[0]! -= .06; s.L = hand(0, [.06, .06, .30], [1, -.7, -.1], [-.55, -.75, .1], .22); s.R = hand(0, [.22, -.60, .34], [.6, -.4, -.8], [0, .1, -.3], .35); s.talk = .4; },
  /** both arms up to whoever may be listening */
  cry(s, d, t, q) { sea(s, d, t, q); const b = Math.sin(t * 1.7 + q * 9) * .04; s.head = [-.42, 0, 0]; s.chest = [-.08, 0, 0]; s.clav = [.12, .12]; s.L = hand(0, [.20, .62 + b, .42], [.9, -.5, -.3], [-.7, -.1, .1], .16); s.R = hand(0, [.24, .58 - b, .38], [.9, -.5, -.3], [-.7, .1, .1], .18); s.look = [.35, .3]; s.talk = .2; },
  /** both hands closed round what hangs at his neck */
  clutch(s, d, t, q) { sea(s, d, t, q, .7); const b = Math.sin(t * 2.3 + q) * .008; s.head[0]! += .04; s.L = hand(0, [-.27, -.38 + b, .30], [1, -.6, -.35], [-.35, -.55, .2], 1.0); s.R = hand(0, [-.22, -.42 - b, .33], [1, -.6, -.35], [-.35, .55, .2], 1.0); s.talk = .3; },
  /** the steering oar, held in both hands */
  helm(s, d, t, q) { sea(s, d, t, q, .8); const b = Math.sin(t * .6 + q) * .03; s.L = hand(0, [-.02 + b, -.44, .50], [.9, -.6, -.5], [-.1, -.2, .3], 1.1); s.R = hand(0, [.05 - b, -.30, .54], [.9, -.6, -.5], [-.1, .2, .3], 1.1); s.talk = .4; },
  /** hand over hand on a line */
  haul(s, d, t, q) { sea(s, d, t, q); const u = t * 2.4 + q * 6, a = Math.sin(u), c = Math.cos(u); s.spine[0]! += .10 - .10 * a; s.L = hand(0, [-.06, -.10 + .24 * a, .50 + .05 * c], [.9, -.6, -.3], [-.2, -.2, .1], 1.2); s.R = hand(0, [-.02, -.10 - .24 * a, .48 - .05 * c], [.9, -.6, -.3], [-.2, .2, .1], 1.2); s.head[0]! -= .12; s.talk = .1; },
  /** rowing, on a bench */
  row(s, d, t, q) { const r = STROKE.reach, k = d.k; s.spine = [.20 + .22 * r, 0, 0]; s.chest = [.10 + .14 * r, 0, 0]; s.head = [-.16 - .22 * r, 0, 0]; s.hipR[0]! += .06 * r; s.L = hand(2, [.10, (.70 - .03 * r) * k, .50 + .20 * r], [1, -.4, -.5], [.25, -.1, .1], 1.15); s.R = hand(2, [.10, (.70 - .03 * r) * k, .50 + .20 * r], [1, -.4, -.5], [.25, .1, .1], 1.15); s.talk = .1; void t; void q; },
  /** a small box of gods on his knees */
  box(s, d, t, q) { const b = Math.sin(t * .8 + q * 9) * .004; s.spine[0] = .16; s.chest[0] = .10; s.L = hand(2, [.165, .63 + b, .37], [1, -.4, -.6], [.0, -.35, -.35], .55); s.R = hand(2, [.165, .63 + b, .37], [1, -.4, -.6], [.0, .35, -.35], .55); s.talk = .3; },
  // on their knees, over the lots ----------------------------------------------------------------------------
  /** a closed hand held out over the cloth */
  fist(s, d, t, q) { const b = Math.sin(t * 1.3 + q * 9) * .008, k = d.k; s.spine[0]! += .14; s.chest[0]! += .08; s.R = hand(2, [.06, .60 * k + b, .47], [1, -.7, -.5], [-.05, .25, -1.35], 1.35); s.L = hand(1, [-.02, .085, -.15], [1, -.3, -.7], [.2, -.35, .1], .35); s.talk = .3; },
  /** the same hand, open */
  palm(s, d, t, q) { const b = Math.sin(t * .8 + q * 9) * .005, k = d.k; s.spine[0]! += .14; s.chest[0]! += .08; s.R = hand(2, [.06, .60 * k + b, .49], [1, -.7, -.5], [-.12, .22, -1.45], .10); s.L = hand(1, [-.02, .085, -.15], [1, -.3, -.7], [.2, -.35, .1], .35); s.talk = .3; },
  /** bowed, his hands open before him */
  vow(s, d, t, q) { const b = Math.sin(t * .6 + q * 9) * .006, k = d.k; s.spine[0]! += .16 + b; s.chest[0]! += .13; s.head = [.20, 0, 0]; s.L = hand(2, [.11, .52 * k, .42], [1, -.7, -.5], [-.05, -.2, -1.35], .22); s.R = hand(2, [.11, .52 * k, .42], [1, -.7, -.5], [-.05, .2, -1.35], .22); s.look = [.45, .4]; s.talk = .1; },
  // the man himself ------------------------------------------------------------------------------------------
  /** quite still, his hands folded */
  still(s, d, t, q) { const b = Math.sin(t * .5 + q) * .004; s.L = hand(0, [-.215, -.735 + b, .38], [1, -.35, -.55], [0, -.30, .35], .55); s.R = hand(0, [-.205, -.77 + b, .34], [1, -.35, -.55], [0, -.35, .25], .7); s.talk = .3; void d; },
  /** his arms folded over his breast */
  folded(s, _d, t, q) { const b = Math.sin(t * .8 + q) * .005; s.head[0]! -= .06; s.L = hand(0, [-.34, -.32 + b, .31], [1, -.7, -.2], [0, -.35, .35], .3); s.R = hand(0, [-.36, -.24 + b, .33], [1, -.7, -.2], [0, .35, .35], .3); s.talk = 0; },
  /** both arms out, to hold him or to lift him */
  lift(s, d, t, q) { sea(s, d, t, q); s.spine[0]! += .08; s.L = hand(0, [-.02, -.30, .80], [.8, -.7, -.4], [-.1, -.15, -.5], .5); s.R = hand(0, [.02, -.42, .78], [.8, -.7, -.4], [-.1, .15, -.7], .5); s.talk = .1; },
  /** on his back, one hand on his breast, one under his head */
  sleep(s, _d, t, q) { const b = Math.sin(t * 1.1 + q) * .012; s.chest[0]! += b; s.L = hand(0, [-.30, -.42 + b, .30], [1, -.2, -.2], [0, -.2, 0], .3); s.R = hand(0, [.13, .20, -.05], [1, .1, -.6], [-.4, 0, 0], .4); s.look = [0, 0]; s.talk = 0; },
} satisfies typeof WAYS);
// people lying down take a way too: the hillside had none of those
{ const was = MORE.lie, lay = MORE.sit!; if (!was) MORE.lie = lay; }
