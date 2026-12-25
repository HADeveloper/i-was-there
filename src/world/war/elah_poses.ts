import { MORE, type Hand } from '../people/poses';
import './poses';

// How they stand in the valley of Elah (1 Samuel 17): ranks with spear and shield, the giant, and the boy with his sling.
const hand = (sp: 0 | 1 | 2, at: number[], pole = [.35, -.4, -1], rot = [0, 0, 0], curl = .25): Hand => ({ sp, at, pole, rot, curl });
const feet = (s: Parameters<(typeof MORE)[string]>[0], k: number, a: number, w = .17, f = .06) => { s.footL = [w * k, a, f * k, 0, .28]; s.footR = [-w * k, a, -(f + .01) * k, 0, -.30]; s.kneeL = [.25, 0, 1]; s.kneeR = [-.25, 0, 1]; };
MORE.rank = (s, d, t, q) => {                          // spear upright in the right hand, the shield before him
  const b = Math.sin(t * .8 + q * 9) * .008; feet(s, d.k, d.ankle); s.hips[1]! -= .012; s.spine = [-.01, 0, 0]; s.chest = [-.03 + b, 0, 0]; s.head = [.02, 0, 0];
  s.R = hand(0, [.16, -.46 + b, .52], [.7, -.6, -.6], [0, 0, 0], 1); s.L = hand(0, [-.04, -.52 + b, .50], [.9, -.5, -.5], [0, -.1, .4], .9); s.talk = .1; s.look = [.6, .5];
};
MORE.cheer = (s, d, t, q) => {                         // the spear thrown up over his head, the shield out
  const b = Math.sin(t * 6 + q * 9); feet(s, d.k, d.ankle, .2); s.hips[1]! += b * .012 - .01; s.spine = [-.05, 0, 0]; s.chest = [-.14, .08, .03]; s.head = [-.18, 0, 0]; s.clav = [.12, .26];
  s.R = hand(0, [.18, .80 + b * .06, .14], [.8, -.3, -.6], [-.1, 0, .1], 1); s.L = hand(0, [.46, -.05 + b * .05, .42], [.7, -.7, -.4], [0, -.1, .4], .9); s.talk = 0; s.look = [.5, .5];
};
MORE.giant = (s, d, t, q) => {                         // planted like a tower, one hand on the spear, the other on his hip
  const b = Math.sin(t * .7 + q * 9) * .008; feet(s, d.k, d.ankle, .165, .05); s.hips[1]! -= .02 * d.k; s.spine = [-.04, 0, 0]; s.chest = [-.07 + b, .04, 0]; s.head = [.09, 0, 0]; s.clav = [.03, .05];
  s.R = hand(0, [.34, -.34 + b, .52], [.8, -.6, -.5], [0, 0, 0], 1); s.L = hand(0, [.16, -.62, .08], [1, -.1, -.45], [.5, -.5, .5], .7); s.talk = .1; s.look = [.7, .3];
};
MORE.taunt = (s, d, t, q) => {                         // the same, with an arm flung out toward the men who will not come
  const b = Math.sin(t * 1.5 + q * 9) * .03; MORE.giant!(s, d, t, q); s.chest = [-.09, -.10, .03]; s.clav = [.12, .05]; s.L = hand(0, [.30 + b, -.02 + b, .86], [.7, -.7, -.3], [-.35, .1, -1.1], .12);
};
MORE.stride = (s, d, t, q) => { MORE.giant!(s, d, t, q); s.R = hand(0, [.24, -.30, .56], [.8, -.6, -.5], [0, 0, 0], 1); s.L = hand(0, [.14, -.90, .16], [.35, -.1, -1], [.1, 0, .1], .7); };
MORE.buckle = (s, d) => {                              // the knees go; both hands come up a little
  const k = d.k; s.hips = [0, d.hip * .80, .04 * k]; s.hipR = [.10, 0, 0]; feet(s, k, d.ankle, .2, .02); s.root = [.12, .02, 0]; s.spine = [.05, 0, .04]; s.chest = [.02, 0, .05]; s.head = [-.22, .05, .05]; s.L = hand(0, [.34, -.55, .34], [.8, -.4, -.5], [0, 0, 0], .2); s.R = hand(0, [.40, -.50, .30], [.8, -.4, -.5], [0, 0, 0], .2); s.talk = 0; s.look = [0, 0]; s.plant = false;
};
MORE.fallen = (s, d) => {                              // upon his face to the earth
  const a = d.ankle; s.plant = false; s.root = [1.5, -.06, .13]; s.hips = [0, d.hip - .01, d.hipZ]; s.spine = [-.03, 0, 0]; s.chest = [-.05, 0, 0]; s.head = [.02, .5, 0]; s.footL = [d.hipX * 1.5, a, -.02, .9, .3]; s.footR = [-d.hipX * 1.3, a, -.03, .9, -.3]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1];
  s.L = hand(0, [.42, .55, .06], [1, -.3, -.2], [0, 0, 0], .2); s.R = hand(0, [.50, .30, .06], [1, -.3, -.2], [0, 0, 0], .2); s.talk = 0; s.look = [0, 0];
};
MORE.basket = (s, d, t, q) => {                        // a full basket held against him with both arms
  const b = Math.sin(t * .8 + q * 9) * .006; feet(s, d.k, d.ankle, .13); s.spine = [-.04, 0, 0]; s.chest = [-.05, 0, 0]; s.head = [.06, 0, 0]; s.L = hand(0, [-.02, -.66 + b, .58], [.8, -.6, -.5], [-.1, -.2, .9], .5); s.R = hand(0, [-.02, -.66 + b, .58], [.8, -.6, -.5], [-.1, -.2, .9], .5); s.talk = .1;
};
MORE.staff = (s, d, t, q) => {                         // the shepherd's staff beside him, the other hand easy
  const b = Math.sin(t * .7 + q * 9) * .008; feet(s, d.k, d.ankle, .12); s.spine = [-.01, 0, .02]; s.chest = [-.03 + b, 0, 0]; s.head = [.0, 0, 0]; s.L = hand(0, [.16, -.40 + b, .50], [.75, -.8, -.4], [0, 0, 0], .95); s.R = hand(0, [.10, -.92, .16], [.35, -.1, -1], [.12, .05, .1], .5); s.talk = .8;
};
MORE.mailed = (s, d, t, q) => {                        // arms held off his sides by a coat made for a far bigger man
  const b = Math.sin(t * .8 + q * 9) * .01; feet(s, d.k, d.ankle, .17); s.spine = [.03, 0, 0]; s.chest = [.05, 0, 0]; s.head = [-.04, 0, 0]; s.L = hand(0, [.40 + b, -.76, .20], [.8, -.2, -.6], [.2, 0, .2], .25); s.R = hand(0, [.40 - b, -.76, .20], [.8, -.2, -.6], [.2, 0, .2], .25); s.talk = .3;
};
MORE.stoop = (s, d, t, q) => {                         // on his heels at the water, a hand among the stones
  const k = d.k, b = Math.sin(t * 1.3 + q * 9) * .03; s.plant = false; s.hips = [0, .25 * k, -.14 * k]; s.hipR = [.34, 0, 0]; s.spine = [.40, 0, 0]; s.chest = [.26, -.08, 0]; s.head = [-.10, 0, 0]; s.footL = [.17 * k, d.ankle, .10 * k, 0, .35]; s.footR = [-.17 * k, d.ankle, .06 * k, 0, -.35]; s.kneeL = [.5, .5, 1]; s.kneeR = [-.5, .5, 1];
  s.R = hand(2, [.10 + b, -.02, .60], [1, -.7, -.3], [-.2, 0, .2], .5); s.L = hand(1, [-.02, .07, .02], [1, -.3, -.5], [.4, -.2, .1], .4); s.look = [.2, .3]; s.talk = 0;
};
MORE.weigh = (s, d, t, q) => {                         // still down there, the stone held up in front of him and turned over
  const k = d.k, b = Math.sin(t * 1.7 + q * 9) * .012; MORE.stoop!(s, d, t, q); s.spine = [.18, 0, 0]; s.chest = [.12, 0, 0]; s.head = [.12, 0, 0]; s.R = hand(2, [.06, .72 * k + b, .44 * k], [1, -.7, -.3], [-.5, .1, -.7 + b * 20], .75); s.look = [.1, .2];
};
MORE.whirl = (s, d, t) => {                            // the sling going round over his head
  const a = t * 12; feet(s, d.k, d.ankle, .22, .12); s.hips[1]! -= .03; s.spine = [-.04, .1, 0]; s.chest = [-.08, .22, .04]; s.head = [-.04, -.25, 0]; s.clav = [.05, .26]; s.R = hand(0, [.14 + .07 * Math.cos(a), .82, .06 + .07 * Math.sin(a)], [.8, -.3, -.6], [-.1, 0, .1], 1); s.L = hand(0, [.20, -.20, .72], [.8, -.6, -.4], [-.1, 0, 0], .4); s.talk = 0; s.look = [.3, 0];
};
MORE.loose = (s, d) => {                               // and let go
  feet(s, d.k, d.ankle, .16, .26); s.hips[1]! -= .06; s.hips[2]! += .10; s.hipR = [.10, .25, 0]; s.spine = [.14, .2, 0]; s.chest = [.14, .25, 0]; s.head = [-.2, -.4, 0]; s.clav = [0, .1]; s.R = hand(0, [-.10, .02, .95], [.8, -.6, -.4], [-.2, 0, .1], .5); s.L = hand(0, [.30, -.70, -.20], [.6, -.2, -.8], [.1, 0, .1], .4); s.talk = 0; s.look = [.2, 0];
};
