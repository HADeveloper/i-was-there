import { MORE, type Hand } from '../people/poses';

// How men stand on the night of the three hundred: the torch in the left hand and the horn in the right, as it is written (Judges 7:20); and how they drink, lap and creep.
const hand = (sp: 0 | 1 | 2, at: number[], pole = [.35, -.4, -1], rot = [0, 0, 0], curl = .25): Hand => ({ sp, at, pole, rot, curl });
const feet = (s: Parameters<(typeof MORE)[string]>[0], k: number, a: number, w = .17) => { s.footL = [w * k, a, .06, 0, .28]; s.footR = [-w * k, a, -.07, 0, -.30]; s.kneeL = [.25, 0, 1]; s.kneeR = [-.25, 0, 1]; };
MORE.torch = (s, d, t, q) => {                         // the light held as high as it will go, the horn low
  const b = Math.sin(t * .9 + q * 9) * .012; feet(s, d.k, d.ankle); s.hips[1]! -= .012; s.spine = [-.02, 0, -.03]; s.chest = [-.09, .10, .05 + b]; s.head = [-.10, .06, 0]; s.clav = [.24, 0];
  s.L = hand(0, [.20 + b, .84, .30], [.8, -.3, -.6], [-.1, 0, .1], 1); s.R = hand(0, [.10, -.72, .38], [.5, -.4, -1], [-.1, -.1, .2], .95); s.talk = 0; s.look = [.7, .7];
};
MORE.horn = (s, d, t, q) => {                          // leaning back into the blast, the horn at his lips
  const b = Math.sin(t * 1.3 + q * 9) * .01; feet(s, d.k, d.ankle, .2); s.hips[2]! += .02; s.hipR = [-.04, .06, 0]; s.spine = [-.07, 0, 0]; s.chest = [-.13 + b, .05, .03]; s.head = [-.16 + b, 0, 0]; s.clav = [.24, .14];
  s.L = hand(0, [.24 + b, .82, .28], [.8, -.3, -.6], [-.1, 0, .1], 1); s.R = hand(0, [-.24, .23, .62], [1, -.5, -.2], [-.2, .1, .5], .95); s.talk = 0; s.look = [.1, .1];
};
MORE.jar = (s, d, t, q) => {                           // the pot in the bend of the left arm, close against him, the horn hanging in the other hand
  const b = Math.sin(t * .7 + q * 9) * .008; feet(s, d.k, d.ankle, .13); s.spine = [.03, 0, .02]; s.chest = [.02 + b, 0, .02]; s.head = [.04, 0, 0]; s.L = hand(0, [-.16, -.60 + b, .52], [.9, -.6, -.5], [-.3, -.1, .9], .5); s.R = hand(0, [.10, -.86, .20], [.35, -.1, -1], [.1, .05, .1], .95); s.talk = .1;
};
MORE.offer = (s, d, t, q) => {                         // both hands out for what is coming
  const b = Math.sin(t * .8 + q * 9) * .01; feet(s, d.k, d.ankle, .13); s.spine = [.08, 0, 0]; s.chest = [.06, 0, 0]; s.head = [.02, 0, 0]; s.L = hand(0, [-.02, -.42 + b, .70], [.6, -.7, -.6], [-.2, 0, -1.1], .18); s.R = hand(0, [-.02, -.46 - b, .66], [.6, -.7, -.6], [-.2, 0, -1.1], .22); s.talk = .4;
};
MORE.drink = (s, d, t, q) => {                         // down on his knees with his face in the water, beard and all
  const k = d.k, b = Math.sin(t * 2.4 + q * 9) * .03; s.plant = false; s.hips = [0, .47 * k, -.10 * k]; s.hipR = [1.36, 0, 0]; s.spine = [.34 + b * .5, 0, 0]; s.chest = [.22 + b, 0, 0]; s.head = [-.30 + b, 0, 0]; s.footL = [.12 * k, .075 * k, -.24 * k, 1.45, .12]; s.footR = [-.12 * k, .075 * k, -.24 * k, 1.45, -.12]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1];
  s.L = hand(2, [.26, .05, .50 * k], [1, .6, -.5], [-.3, 0, 0], .1); s.R = hand(2, [.25, .05, .54 * k], [1, .6, -.5], [-.3, 0, 0], .1); s.look = [0, 0]; s.talk = 0;
};
MORE.lap = (s, d, t, q) => {                           // on his heels; the hand goes down to the water and up to his mouth
  const k = d.k, u = .5 + .5 * Math.sin(t * 2.3 + q * 9), e = u * u * (3 - 2 * u); s.plant = false; s.hips = [0, .25 * k, -.14 * k]; s.hipR = [.34, 0, 0]; s.spine = [.36 + .10 * (1 - e), 0, 0]; s.chest = [.24 + .10 * (1 - e), -.08, 0]; s.head = [-.18 - .12 * e, 0, 0]; s.footL = [.17 * k, d.ankle, .10 * k, 0, .35]; s.footR = [-.17 * k, d.ankle, .06 * k, 0, -.35]; s.kneeL = [.5, .5, 1]; s.kneeR = [-.5, .5, 1];
  s.R = hand(2, [.14 * (1 - e) + .02 * e, .06 * (1 - e) + .80 * k * e, .66 * (1 - e) + .42 * e], [1, -.7, -.3], [-.35, 0, -1.2], .5); s.L = hand(1, [-.02, .07, .02], [1, -.3, -.5], [.4, -.2, .1], .4); s.look = [.3, .3]; s.talk = 0;
};
MORE.creep = (s, d, t, q) => {                         // on hands and knees through the grass, head up
  const k = d.k, w = Math.sin(t * 1.1 + q * 9) * .03; s.plant = false; s.hips = [0, .43 * k, -.12 * k]; s.hipR = [1.30, 0, 0]; s.spine = [.12, 0, 0]; s.chest = [.06, 0, w]; s.head = [-.85, 0, 0]; s.footL = [.12 * k, .075 * k, (-.26 + w) * k, 1.45, .12]; s.footR = [-.12 * k, .075 * k, (-.26 - w) * k, 1.45, -.12]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1];
  s.L = hand(2, [.20, .06, (.52 + w) * k], [1, .2, -.6], [-.5, 0, 0], .1); s.R = hand(2, [.20, .06, (.46 - w) * k], [1, .2, -.6], [-.5, 0, 0], .1); s.look = [.5, .3]; s.talk = .1;
};
