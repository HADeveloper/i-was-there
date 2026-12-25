import { MORE, type Hand } from '../people/poses';
import './elah_poses';
import './poses';

// How they hold themselves in the house on the wall (Joshua 2 and 6): the one going down the rope, those who carry the ark, the priests with their horns, and a family close together while the wall falls.
const hand = (sp: 0 | 1 | 2, at: number[], pole = [.35, -.4, -1], rot = [0, 0, 0], curl = .25): Hand => ({ sp, at, pole, rot, curl });
MORE.climb = (s, d, t) => {                            // leaning out from the wall on the rope, feet against the brick, hand under hand
  const k = d.k, a = Math.sin(t * 2.1) * .05; s.plant = false; s.hips = [0, .72 * k, -.42 * k]; s.hipR = [-.30, 0, 0]; s.spine = [.16, 0, 0]; s.chest = [.12, a, 0]; s.head = [-.30, 0, 0]; s.footL = [.13 * k, .20 + a, .13 * k, -.9, .12]; s.footR = [-.13 * k, .06 - a, .11 * k, -.9, -.12]; s.kneeL = [.35, .5, 1]; s.kneeR = [-.35, .5, 1];
  s.L = hand(0, [-.16, .30 + a, .60], [.9, -.6, -.3], [-.2, 0, .1], 1); s.R = hand(0, [-.16, .02 - a, .62], [.9, -.6, -.3], [-.2, 0, .1], 1); s.look = [.5, .2]; s.talk = 0;
};
MORE.huddle = (s, d, t, q) => {                        // low on the heels, bent over, arms round whoever is next
  const k = d.k, b = Math.sin(t * 7 + q * 9) * .006; s.plant = false; s.hips = [0, .26 * k, -.12 * k]; s.hipR = [.20, 0, 0]; s.spine = [.26 + b, 0, 0]; s.chest = [.20, 0, 0]; s.head = [.16, .1, 0]; s.clav = [.10, .10]; s.footL = [.1 * k, .075 * k, -.17 * k, 1.45, .12]; s.footR = [-.1 * k, .075 * k, -.17 * k, 1.45, -.12]; s.kneeL = [.26, .1, 1]; s.kneeR = [-.26, .1, 1];
  s.L = hand(0, [.22, -.38, .62], [.9, -.5, -.4], [-.2, 0, .5], .3); s.R = hand(0, [.20, -.30, .64], [.9, -.5, -.4], [-.2, 0, .5], .3); s.look = [.4, .3]; s.talk = 0;
};
MORE.hug = (s, d, t, q) => {                           // on her feet, stooped a little, both arms out round a child
  const b = Math.sin(t * 7 + q * 9) * .005, k = d.k; s.footL = [.13 * k, d.ankle, .10 * k, 0, .2]; s.footR = [-.13 * k, d.ankle, -.08 * k, 0, -.25]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1]; s.hips[1]! -= .06 * k; s.hipR = [.08, 0, 0]; s.spine = [.12 + b, 0, 0]; s.chest = [.10, 0, 0]; s.head = [.10, 0, .04]; s.clav = [.08, .08]; s.L = hand(0, [.16, -.30, .72], [.9, -.6, -.3], [-.2, 0, .6], .25); s.R = hand(0, [.10, -.42, .70], [.9, -.6, -.3], [-.2, 0, .6], .25); s.look = [.6, .3]; s.talk = .1;
};
MORE.tie = (s, d, t, q) => {                           // both hands up at the beam over the window
  const b = Math.sin(t * 3.1 + q) * .03; s.hips[1]! += .0; s.spine = [-.03, 0, 0]; s.chest = [-.08, 0, 0]; s.head = [-.22, 0, 0]; s.clav = [.12, .12]; s.L = hand(0, [-.10, .38 + b, .62], [.9, -.4, -.4], [-.3, 0, .3], .7); s.R = hand(0, [-.10, .34 - b, .64], [.9, -.4, -.4], [-.3, 0, .3], .7); s.look = [.3, .2]; s.talk = .3; void d;
};
MORE.fold = (s, d, t, q) => {                          // a cloth held before her, folded and folded again
  const b = Math.sin(t * 1.3 + q * 9), k = d.k; s.footL = [.10 * k, d.ankle, .03 * k, 0, .2]; s.footR = [-.10 * k, d.ankle, -.03 * k, 0, -.25]; s.spine = [.03, 0, 0]; s.chest = [.04, 0, 0]; s.head = [.20, 0, 0]; s.L = hand(0, [-.02 + b * .05, -.50, .56], [.8, -.6, -.4], [-.3, 0, .5], .5); s.R = hand(0, [-.02 + b * .05, -.48 + b * .03, .56], [.8, -.6, -.4], [-.3, 0, .5], .5); s.look = [.4, .3]; s.talk = .3;
};
MORE.arm = (s, d, t, q) => { const b = Math.sin(t * .8 + q * 9) * .008, k = d.k; s.footL = [.11 * k, d.ankle, .05 * k, 0, .2]; s.footR = [-.11 * k, d.ankle, -.05 * k, 0, -.25]; s.spine = [.04, 0, .03]; s.chest = [.02 + b, 0, 0]; s.head = [.05, .2, .04]; s.L = hand(0, [.10, -.52, .40], [.9, -.5, -.5], [-.2, 0, .6], .4); s.look = [.8, .5]; s.talk = .4; };
/** walking on the spot, a whole pair of steps as `t` goes from 0 to 1: feet, hips and the sway of the shoulders */
const walk = (s: Parameters<(typeof MORE)[string]>[0], d: Parameters<(typeof MORE)[string]>[1], t: number, A = .25) => {
  const k = d.k, foot = (p: number, side: number) => { p = ((p % 1) + 1) % 1; if (p < .6) { const z = A * (1 - p / .3), off = Math.max(0, p - .42) / .18; return [side * .085 * k, d.ankle + off * .045, z * k, off * .55, side * .12]; } const u = (p - .6) / .4, e = u * u * (3 - 2 * u); return [side * .085 * k, d.ankle + .045 * (1 - u) + .085 * Math.sin(u * Math.PI), (-A + 2 * A * e) * k, .55 * (1 - u) - .25 * u * (1 - u) * 4, side * .12]; };
  s.plant = false; s.footL = foot(t, 1); s.footR = foot(t + .5, -1); s.kneeL = [.12, 0, 1]; s.kneeR = [-.12, 0, 1]; const c = Math.cos(t * Math.PI * 4); s.hips = [Math.sin(t * Math.PI * 2) * .02, d.hip - .035 * k + c * .012, d.hipZ + .01]; s.hipR = [.03, Math.cos(t * Math.PI * 2) * .10, 0]; s.spine = [.01, -Math.cos(t * Math.PI * 2) * .07, 0]; s.chest = [.01, -Math.cos(t * Math.PI * 2) * .06, 0]; s.talk = 0; s.look = [0, 0];
};
MORE.marching = (s, d, t) => { walk(s, d, t); s.head = [.02, 0, 0]; s.R = hand(0, [.16, -.46, .52], [.7, -.6, -.6], [0, 0, 0], 1); s.L = hand(0, [-.02, -.54, .48], [.9, -.5, -.5], [0, -.1, .4], .9); };
MORE.blowing = (s, d, t, q) => { MORE.horn!(s, d, 0, q); const { chest, head, L, R, clav } = s; walk(s, d, t, .20); s.chest = [chest[0]! * .7, 0, 0]; s.head = head; s.L = L; s.R = R; s.clav = clav; };
MORE.bearling = (s, d, t) => { walk(s, d, t, .22); s.spine = [.03, 0, .03]; s.chest = [.02, 0, .03]; s.head = [.0, 0, .05]; s.clav = [.04, 0]; s.R = hand(0, [-.02, .16, .24], [.9, -.6, .1], [-.3, 0, 0], .9); s.L = hand(0, [.12, -.88, .10 + .10 * Math.cos(t * Math.PI * 2)], [.35, -.1, -1], [.1, 0, .1], .4); };
MORE.bearring = (s, d, t) => { walk(s, d, t, .22); s.spine = [.03, 0, -.03]; s.chest = [.02, 0, -.03]; s.head = [.0, 0, -.05]; s.clav = [0, .04]; s.L = hand(0, [-.02, .16, .24], [.9, -.6, .1], [-.3, 0, 0], .9); s.R = hand(0, [.12, -.88, .10 - .10 * Math.cos(t * Math.PI * 2)], [.35, -.1, -1], [.1, 0, .1], .4); };
