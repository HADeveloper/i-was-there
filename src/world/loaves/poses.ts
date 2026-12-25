import { MORE, shape, type Dims, type Hand, type Shape } from '../people/poses';
import type { Pose } from '../types';

// What hands do on the hillside: hold bread out, take it, break it, eat it, carry a basket, count on fingers. Each is laid over an ordinary attitude (sitting on a rock, sitting in the grass, standing), so robes and feet stay as they are everywhere else.
const hand = (sp: 0 | 1 | 2, at: number[], pole = [.35, -.4, -1], rot = [0, 0, 0], curl = .25): Hand => ({ sp, at, pole, rot, curl });
type Way = (s: Shape, d: Dims, t: number, q: number) => void;
const mix = (a: number[], b: number[], k: number) => a.map((v, i) => v + ((b[i] ?? v) - v) * k), mixH = (a: Hand, b: Hand, k: number): Hand => a.sp === b.sp ? { sp: b.sp, at: mix(a.at, b.at, k), pole: mix(a.pole, b.pole, k), rot: mix(a.rot, b.rot, k), curl: a.curl + (b.curl - a.curl) * k } : k < .5 ? a : b;
const on = new WeakMap<Dims, { way: string; was: string; k: number }>();
/** Gives someone something to do with their hands; '' lets them rest. */
export function does(d: Dims, way: string, now = false) { const o = on.get(d); if (o?.way === way) return; /* changing one's mind half way goes back from there */ on.set(d, { way, was: o?.way ?? '', k: now ? 1 : o?.was === way ? 1 - o.k : 0 }); }
export const doing = (d: Dims) => on.get(d)?.way ?? '';
/** moves everyone's hands on by `dt` */
export function tick(ds: Iterable<Dims>, dt: number) { for (const d of ds) { const o = on.get(d); if (o && o.k < 1) o.k = Math.min(1, o.k + dt / .9); } }
const lay: Way = (s, d, t, q) => {
  const o = on.get(d); if (!o || (!o.way && o.k >= 1)) return; const copy = (): Shape => structuredClone(s), k = o.k * o.k * (3 - 2 * o.k), A = copy(), B = copy(); if (o.was) WAYS[o.was]?.(A, d, t, q); if (o.way) WAYS[o.way]?.(B, d, t, q);
  for (const n of ['hips', 'hipR', 'spine', 'chest', 'head', 'clav', 'look'] as const) s[n] = mix(A[n], B[n], k); s.L = mixH(A.L, B.L, k); s.R = mixH(A.R, B.R, k); s.talk = A.talk + (B.talk - A.talk) * k; if (B.plant) { s.footL = mix(A.footL, B.footL, k); s.footR = mix(A.footR, B.footR, k); }
};
for (const p of ['sit', 'sit_ground', 'stand', 'kneel']) { const was = MORE[p]; MORE[p] = (s, d, t, q) => { was?.(s, d, t, q); lay(s, d, t, q); }; }
/** up and down once in a while: 0 most of the time, 1 while it lasts */
const now_ = (t: number, q: number, every: number, part: number) => { const u = (t / every + q * 7.3) % 1, k = Math.min(1, Math.min(u, part - u) / (part * .3)); return u < part ? k * k * (3 - 2 * k) : 0; };
export const WAYS: Record<string, Way> = {
  // on a rock ------------------------------------------------------------------------------------------------
  /** both hands held out, open, to a child */
  take(s, d, t, q) { const b = Math.sin(t * .9 + q * 9) * .006; s.spine = [.26, 0, 0]; s.chest = [.17, 0, 0]; s.head = [-.10, 0, 0]; s.L = hand(2, [.105, .70 + b, .60], [1, -.7, -.5], [-.05, -.25, -1.35], .22); s.R = hand(2, [.105, .70 - b, .60], [1, -.7, -.5], [-.05, .25, -1.35], .22); s.talk = .1; },
  /** a loaf in both hands before him, his face to the sky */
  bless(s, d, t, q) { const b = Math.sin(t * .7 + q * 9) * .006; s.spine = [.0, 0, 0]; s.chest = [-.08 + b, 0, 0]; s.head = [-.40, 0, 0]; s.L = hand(2, [.065, .90 + b, .40], [1, -.7, -.4], [-.15, -.35, -1.0], .5); s.R = hand(2, [.065, .90 + b, .40], [1, -.7, -.4], [-.15, .35, -1.0], .5); s.look = [0, 0]; s.talk = .05; },
  /** breaking it: the hands draw apart, and come together again */
  break(s, d, t, q) { const u = (t % 3.4) / 3.4, a = Math.min(1, Math.max(0, (u - .25) / .22)), c = Math.min(1, Math.max(0, (u - .72) / .22)), k = a * a * (3 - 2 * a) * (1 - c * c * (3 - 2 * c)); s.spine = [.16, 0, 0]; s.chest = [.12, 0, 0]; s.head = [.10, 0, 0]; s.L = hand(2, [.05 + k * .10, .80, .38], [1, -.7, -.4], [-.1, -.35, -.8 - k * .25], .55); s.R = hand(2, [.05 + k * .10, .80, .38], [1, -.7, -.4], [-.1, .35, -.8 - k * .25], .55); s.look = [.25, .4]; s.talk = .1; },
  /** talking to many: one hand open before him */
  teach(s, d, t, q) { const a = now_(t, q, 7, .55); s.spine[0] = .10; s.chest[0] = .06; const r = hand(2, [.24, .92 + .05 * Math.sin(t * 1.3), .46], [.9, -.8, -.5], [-.35, .1, -.9], .25); s.R = a > .02 ? mixH(hand(2, [.13, .62, .42], [1, -.4, -.6], [.2, 0, -.2], .35), r, a) : hand(2, [.13, .62, .42], [1, -.4, -.6], [.2, 0, -.2], .35); s.talk = .4; },
  // in the grass ---------------------------------------------------------------------------------------------
  eat(s, d, t, q) { const a = now_(t, q, 5.2, .46), k = d.k; s.spine[0]! += .05; s.head[0]! += .10 * a; s.L = hand(2, [.05, .46 * k, .25], [1, -.5, -.5], [.05, -.5, -.6], .5); s.R = mixH(hand(2, [.05, .48 * k, .27], [1, -.5, -.5], [.05, .5, -.5], .7), hand(2, [.005, .765 * k, .195], [1, -.9, -.2], [-.75, .25, -.35], .85), a); s.look = [1 - .5 * a, .8]; s.talk = .1; },
  /** a hand out for what is coming */
  reach(s, d, t, q) { const b = Math.sin(t * 1.0 + q * 9) * .01, k = d.k; s.spine[0]! += .13; s.chest[0]! += .10; s.head[0]! -= .16; s.R = hand(2, [.13, .74 * k + b, .50], [.9, -.8, -.5], [-.15, .1, -1.25], .18); s.L = hand(2, [.10, .62 * k - b, .42], [.9, -.8, -.5], [-.1, -.1, -1.2], .22); s.talk = .2; },
  /** a piece in the hand, in the lap */
  has(s, d, _t, _q) { const k = d.k; s.L = hand(2, [.05, .46 * k, .26], [1, -.5, -.5], [.05, -.5, -.6], .5); s.R = hand(2, [.05, .48 * k, .27], [1, -.5, -.5], [.05, .5, -.5], .7); },
  /** leaning back on one arm, a hand on the knee */
  lean(s, d, t, q) { const k = d.k, g = q * 13 % 1 > .5 ? 1 : -1, b = Math.sin(t * .4 + q * 9) * .01; s.hipR = [-.10, g * .16, -g * .07]; s.spine = [-.02 + b, -g * .06, g * .11]; s.chest = [.02, -g * .05, g * .07]; s.head = [.02, 0, -g * .10]; const prop = hand(2, [.36, .055, -.18 * k], [.5, -.1, -1], [-.9, -.3, 0], .12), knee = hand(2, [.11, .37 * k, .27], [1, -.4, -.5], [.25, -.3, .1], .45); if (g > 0) { s.R = prop; s.L = knee; } else { s.L = prop; s.R = knee; } s.talk = .7; },
  /** arms round his middle: he is hungry */
  hungry(s, d, t, q) { const k = d.k, b = Math.sin(t * .8 + q * 9) * .01; s.spine[0]! += .07; s.chest[0]! += .06; s.R = hand(2, [-.02, .50 * k + b, .235], [1, -.6, -.3], [.05, .75, .15], .35); s.L = hand(2, [.05, .37 * k, .24], [1, -.5, -.5], [.2, -.55, .1], .4); s.talk = .8; },
  // on their feet --------------------------------------------------------------------------------------------
  /** counting it up on his fingers */
  count(s, d, t, q) { const n = Math.floor(t * 1.15) % 5, u = t * 1.15 % 1, tap = Math.max(0, 1 - Math.abs(u - .5) * 4), y = d.hip * 1.27; s.spine[0]! += .03; s.head[0]! += .10; s.L = hand(2, [.10, y, .34], [1, -.8, -.4], [-.65, -.1, -1.05], .12); s.R = hand(2, [-.075 + n * .012, y + .115 - tap * .03, .365 + n * .012], [1, -.7, -.4], [.25, .55, .4], .8); s.look = [.8, .5]; s.talk = .3; void q; },
  /** stooped to a child's height, his hands on his knees */
  stoop(s, d, t, q) { const k = d.k, b = Math.sin(t * .8 + q * 9) * .006; s.hips = [0, d.hip - .11 * k, d.hipZ - .13 * k]; s.hipR = [.50, 0, 0]; s.spine = [.20 + b, 0, 0]; s.chest = [.12, 0, 0]; s.head = [-.62, 0, 0]; s.footL = [.15 * k, d.ankle, .05, 0, .25]; s.footR = [-.15 * k, d.ankle, -.04, 0, -.25]; s.kneeL = [.25, 0, 1]; s.kneeR = [-.25, 0, 1]; s.L = hand(2, [.17, .60 * k, .20], [1, -.1, -.6], [.35, -.35, .1], .3); s.R = hand(2, [.17, .60 * k, .20], [1, -.1, -.6], [.35, .35, .1], .3); s.look = [1, .5]; s.talk = .1; },
  /** a wide basket before him in both arms; it stands out of the way of the robe */
  basket(s, d, t, q) { const b = Math.sin(t * .8 + q * 9) * .005, y = d.hip * 1.04; s.spine = [-.03, 0, 0]; s.chest = [-.02, 0, 0]; s.head = [.02, 0, 0]; s.L = hand(2, [.235, y + b, .33], [1, -.3, -.7], [.1, -.35, -.2], .75); s.R = hand(2, [.235, y + b, .33], [1, -.3, -.7], [.1, .35, -.2], .75); s.talk = .1; },
  /** bent over a table, setting bread down */
  serve(s, d, t, q) { const b = Math.sin(t * .7 + q * 9) * .008, k = d.k; s.spine[0]! += .10; s.chest[0]! += .08; s.R = hand(2, [.10, .56 * k + b, .42], [1, -.4, -.6], [.25, .2, -.1], .45); s.L = hand(2, [.16, .53 * k, .36], [1, -.4, -.6], [.3, -.2, .1], .35); },
  /** a small lamp held up in the right hand */
  lamp(s, d, t, q) { const b = Math.sin(t * .8 + q * 9) * .005; s.R = hand(0, [-.02, -.24 + b, .56], [.8, -.9, -.35], [-.15, .05, -1.15], .4); s.talk = .6; },
  /** something offered in both hands, standing */
  hold(s, d, t, q) { const b = Math.sin(t * .8 + q * 9) * .005; s.spine[0]! += .05; s.L = hand(0, [-.12, -.56 + b, .52], [.9, -.6, -.5], [-.05, -.15, -1.1], .25); s.R = hand(0, [-.12, -.56 + b, .52], [.9, -.6, -.5], [-.05, .15, -1.1], .25); },
  /** pointing out where */
  there(s, d, t, q) { s.R = hand(0, [.35, -.12 + Math.sin(t * .9 + q) * .01, .88], [.7, -.6, -.4], [.0, 0, .1], .2); s.talk = .3; void d; },
};
/** for tools: the attitude and what it does, as one shape */
export const shown = (p: string, d: Dims, t: number, q: number, way: string) => { does(d, way, true); return shape(p as Pose, d, t, q); };
