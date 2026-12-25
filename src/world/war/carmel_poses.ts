import { MORE, type Hand } from '../people/poses';
import './elah_poses';
import './jericho_poses';

// How they hold themselves on Mount Carmel (1 Kings 18): the prophets of Baal leaping and calling, a man setting stones, praying, and bowed to the ground with his face between his knees; and a whole people on their faces.
const hand = (sp: 0 | 1 | 2, at: number[], pole = [.35, -.4, -1], rot = [0, 0, 0], curl = .25): Hand => ({ sp, at, pole, rot, curl });
type F = (typeof MORE)[string];
const feet = (s: Parameters<F>[0], k: number, a: number, w = .12) => { s.footL = [w * k, a, .06 * k, 0, .2]; s.footR = [-w * k, a, -.05 * k, 0, -.25]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1]; };
MORE.bowed = (s, d, t, q) => {                         // cast down upon the earth, his face between his knees (18:42); only his breath moves
  const k = d.k, b = Math.sin(t * 1.15 + q * 9) * .012; s.plant = false; s.hips = [0, .245 * k, -.30 * k]; s.hipR = [1.02, 0, 0]; s.spine = [.56 + b, 0, 0]; s.chest = [.50 + b, 0, 0]; s.head = [.55, 0, 0]; s.clav = [.12, .12]; s.footL = [.12 * k, .075 * k, -.42 * k, 1.45, .12]; s.footR = [-.12 * k, .075 * k, -.42 * k, 1.45, -.12]; s.kneeL = [.62, 0, 1]; s.kneeR = [-.62, 0, 1];
  s.L = hand(2, [.17, .05, .36 * k], [1, .5, -.3], [-.3, 0, .15], .12); s.R = hand(2, [.17, .05, .34 * k], [1, .5, -.3], [-.3, 0, .15], .12); s.look = [0, 0]; s.talk = 0;
};
MORE.praying = (s, d, t, q) => {                       // on his feet before the altar, both hands open and lifted a little, his face up
  const b = Math.sin(t * .8 + q * 9) * .010; feet(s, d.k, d.ankle); s.spine = [-.01, 0, 0]; s.chest = [-.06 + b, 0, 0]; s.head = [-.24, 0, 0]; s.clav = [.06, .06]; s.L = hand(0, [.24, -.24 + b, .56], [.8, -.9, -.4], [-.5, 0, -1.2], .16); s.R = hand(0, [.24, -.26 - b, .55], [.8, -.9, -.4], [-.5, 0, -1.2], .18); s.look = [.1, .1]; s.talk = .15;
};
MORE.setting = (s, d, t, q) => {                       // on his knees, both hands on the stone he has just laid, trying whether it sits
  const k = d.k, b = Math.sin(t * 1.7 + q * 9), n = b * .02; s.plant = false; s.hips = [0, .46 * k, -.08 * k]; s.hipR = [.18, 0, 0]; s.spine = [.26, 0, n]; s.chest = [.18, 0, n]; s.head = [.02, 0, 0]; s.footL = [.12 * k, .075 * k, -.30 * k, 1.45, .12]; s.footR = [-.12 * k, .075 * k, -.30 * k, 1.45, -.12]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1];
  s.L = hand(2, [.19 + n, .46 + n, .52 * k], [1, -.3, -.5], [-.35, 0, .5], .2); s.R = hand(2, [.17 - n, .44 - n, .55 * k], [1, -.3, -.5], [-.35, 0, .5], .2); s.look = [.7, .4]; s.talk = .3;
};
MORE.mocking = (s, d, t, q) => {                       // weight on one leg, an open hand toward the hill where they leap
  const b = Math.sin(t * .7 + q * 9) * .012; feet(s, d.k, d.ankle, .13); s.hips[0] = .03; s.spine = [-.02, .1, -.04]; s.chest = [-.03 + b, .12, -.02]; s.head = [-.05, -.1, .05]; s.R = hand(0, [.34, -.34 + b, .58], [.7, -.8, -.4], [-.15, 0, -1.0], .2); s.L = hand(0, [-.10, -.58, .30], [1, -.35, -.55], [.15, -.35, .3], .8); s.look = [.7, .5]; s.talk = .8;
};
MORE.faces = (s, d, t, q) => {                         // on their faces (18:39): knees and forehead to the ground, arms out before them
  const k = d.k, b = Math.sin(t * 1.4 + q * 9) * .010; s.plant = false; s.hips = [0, .30 * k, -.30 * k]; s.hipR = [1.20, 0, 0]; s.spine = [.40 + b, 0, 0]; s.chest = [.20 + b, 0, 0]; s.head = [.10, (q - .5) * .4, 0]; s.clav = [.2, .2]; s.footL = [.11 * k, .075 * k, -.50 * k, 1.45, .12]; s.footR = [-.11 * k, .075 * k, -.50 * k, 1.45, -.12]; s.kneeL = [.2, 0, 1]; s.kneeR = [-.2, 0, 1];
  s.L = hand(2, [.18, .045, .74 * k], [1, .5, -.3], [-.3, 0, 0], .06); s.R = hand(2, [.18, .045, .70 * k], [1, .5, -.3], [-.3, 0, 0], .06); s.look = [0, 0]; s.talk = 0;
};
MORE.leaping = (s, d, t) => {                          // one leap a turn of t: down on bent knees, up off the ground with both arms flung high
  const k = d.k, a = t * Math.PI * 2, up = Math.max(0, Math.sin(a)), low = Math.max(0, -Math.sin(a)), h = .30 * up; s.plant = false; s.hips = [.03 * Math.cos(a), d.hip * (1 - .16 * low) + h * k, d.hipZ]; s.hipR = [.18 * low - .10 * up, .25 * Math.cos(a), 0]; s.spine = [.20 * low - .16 * up, 0, .06 * Math.cos(a)]; s.chest = [.12 * low - .16 * up, 0, 0]; s.head = [-.25 * up + .05, 0, 0]; s.clav = [.25 * up, .25 * up];
  s.footL = [.15 * k, d.ankle + h * k * 1.02 + .10 * up * k, (.10 - .22 * up) * k, .7 * up, .2]; s.footR = [-.15 * k, d.ankle + h * k * .92, (-.06 + .16 * up) * k, .45 * up, -.2]; s.kneeL = [.3, 0, 1]; s.kneeR = [-.3, 0, 1]; const y = -.35 + 1.15 * (.5 + .5 * Math.sin(a - .5)); s.L = hand(0, [.34, y, .42], [.9, -.3, -.5], [-.3, 0, -.3], .2); s.R = hand(0, [.30, y + .06, .45], [.9, -.3, -.5], [-.3, 0, -.3], .2); s.look = [0, 0]; s.talk = 0;
};
MORE.calling = (s, d, t, q) => {                       // swaying, arms and face to a sky that says nothing
  const b = Math.sin(t * 1.0 + q * 9); feet(s, d.k, d.ankle, .15); s.hips[0] = b * .05; s.spine = [-.05, 0, -b * .10]; s.chest = [-.12, 0, -b * .10]; s.head = [-.34, 0, b * .06]; s.clav = [.2, .2]; s.L = hand(0, [.36, .58 + b * .10, .30], [.9, -.3, -.5], [-.3, 0, -.3], .2); s.R = hand(0, [.36, .58 - b * .10, .30], [.9, -.3, -.5], [-.3, 0, -.3], .2); s.look = [0, 0]; s.talk = 0;
};
MORE.spent = (s, d, t, q) => {                         // sat down where they stopped, arms on their knees, heads hanging
  const k = d.k, b = Math.sin(t * 1.5 + q * 9) * .015; s.plant = false; s.hips = [0, .13 * k, -.16 * k]; s.hipR = [.0, 0, 0]; s.spine = [.34 + b, 0, .04]; s.chest = [.24, 0, 0]; s.head = [.42, .1, 0]; s.footL = [.17 * k, d.ankle, .30 * k, 0, .25]; s.footR = [-.17 * k, d.ankle, .24 * k, 0, -.25]; s.kneeL = [.35, .8, .8]; s.kneeR = [-.35, .8, .8]; s.L = hand(1, [.02, .05, .10], [1, -.3, -.4], [.3, 0, .1], .4); s.R = hand(1, [.02, .04, .12], [1, -.3, -.4], [.3, 0, .1], .4); s.look = [.1, .1]; s.talk = 0;
};
MORE.driving = (s, d, t, q) => {                       // in the king's chariot, knees giving, the reins in both hands
  const b = Math.sin(t * 5 + q * 9) * .008; feet(s, d.k, d.ankle, .16); s.hips[1]! -= .05 * d.k - b; s.spine = [.08, 0, 0]; s.chest = [.02 + b, 0, 0]; s.head = [-.04, 0, 0]; s.L = hand(0, [-.06, -.44 + b, .62], [.9, -.6, -.4], [0, -.1, .3], .95); s.R = hand(0, [-.06, -.46 - b, .62], [.9, -.6, -.4], [0, -.1, .3], .95); s.look = [.7, .5]; s.talk = .4;
};
MORE.rejoice = (s, d, t, q) => {                       // rain on an upturned face, palms out for it
  const b = Math.sin(t * 1.3 + q * 9) * .02; feet(s, d.k, d.ankle, .13); s.spine = [-.04, 0, b]; s.chest = [-.10, 0, b]; s.head = [-.36, b, 0]; s.clav = [.06, .06]; s.L = hand(0, [.38, -.18 + b, .52], [.8, -.9, -.4], [-.3, 0, -1.3], .12); s.R = hand(0, [.38, -.20 - b, .50], [.8, -.9, -.4], [-.3, 0, -1.3], .14); s.look = [.35, .3]; s.talk = .3;
};
