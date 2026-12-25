import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { picture } from '../fetch';
import { Mold } from '../jonah/mold';
import { shared } from '../land/ground';
import type { Solid } from '../types';
import { HILL, lerp, O, PI, rng, ss, TOP, WALL } from './plan';

// The north wall of Jerusalem with its gate, the temple standing over it, and far off, for one scene only, three crosses.
export async function stones(base: string, high: boolean) {
  const load = async (n: string, colour: boolean) => { const t = await picture(`${base}world/things/${n}.webp`); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = high ? 8 : 3; t.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace; return t; };
  const [map, normalMap] = await Promise.all([load('ashlar', true), load('ashlar_n', false)]);
  const m = new THREE.MeshStandardMaterial({ map, normalMap, roughness: .96, vertexColors: true, normalScale: new THREE.Vector2(1.2, 1.2) });
  m.onBeforeCompile = s => { s.uniforms.uNoise = shared.uNoise; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vW = (modelMatrix * vec4(position, 1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform sampler2D uNoise; float cav_ = 1.;').replace('#include <color_fragment>', `#include <color_fragment>
      { cav_ = texture2D(normalMap, vNormalMapUv).b; vec4 n = texture2D(uNoise, vec2(vW.x + vW.z, vW.y) * .035), q = texture2D(uNoise, vec2(vW.x + vW.z, vW.y * .35) * .21); float up = vW.y - ${TOP.toFixed(1)}; diffuseColor.rgb *= .78 + .30 * n.r + .16 * q.g; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.27, .20, .125) * (.6 + .8 * q.r), smoothstep(.9, -.1, up + (q.b - .5) * .9) * .75); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.50, .49, .47), smoothstep(.52, .74, q.r * .7 + n.g * .35) * .55); }`)
      .replace('#include <normal_fragment_maps>', THREE.ShaderChunk.normal_fragment_maps.replace('mapN.xy *= normalScale;', 'mapN.z = sqrt(max(.05, 1. - dot(mapN.xy, mapN.xy))); mapN.xy *= normalScale;'))
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularColor *= .4; material.specularF90 = .2;').replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= cav_; reflectedLight.directDiffuse *= mix(1., cav_, .5);'); }; m.customProgramCacheKey = () => 'ashlar-joanna';
  return { m, dispose() { m.dispose(); map.dispose(); normalMap.dispose(); } };
}
export type Stones = Awaited<ReturnType<typeof stones>>;
const per = 4.4;
/** one face of wall from `a` to `b` (as seen from outside: a on the left), darker at its foot */
function face(m: Mold, a: number[], b: number[], y0: number, y1: number, u0 = 0, step = 3) { const L = Math.hypot(b[0]! - a[0]!, b[1]! - a[1]!), n = Math.max(1, Math.round(L / step)), k = Math.max(1, Math.round((y1 - y0) / 2.4)); m.grid(n, k, (u, v) => [lerp(a[0]!, b[0]!, u), lerp(y0, y1, v), lerp(a[1]!, b[1]!, u)], (u, v) => [(u0 + u * L) / per, (v * (y1 - y0)) / per], true, (_u, v) => .70 + .30 * ss(v * (y1 - y0), 0, 1.6)); }
/** a squared tower or a piece of parapet, standing on y0 */
function block(m: Mold, x0: number, x1: number, z0: number, z1: number, y0: number, y1: number) { face(m, [x1, z0], [x0, z0], y0, y1, x0); face(m, [x0, z0], [x0, z1], y0, y1, x1); face(m, [x0, z1], [x1, z1], y0, y1, 1); face(m, [x1, z1], [x1, z0], y0, y1, 2); m.grid(1, 1, (u, v) => [lerp(x0, x1, u), y1, lerp(z1, z0, v)], (u, v) => [u * (x1 - x0) / per, v * (z1 - z0) / per], true); }
/** battlements along a line, one every 1.7 m */
function teeth(m: Mold, a: number[], b: number[], y: number, deep = .55) { const L = Math.hypot(b[0]! - a[0]!, b[1]! - a[1]!), n = Math.floor(L / 1.7), ux = (b[0]! - a[0]!) / L, uz = (b[1]! - a[1]!) / L; for (let i = 0; i < n; i++) { const s = (i + .5) * L / n, x = a[0]! + ux * s, z = a[1]! + uz * s, w = .52; block(m, x - (Math.abs(ux) * w + Math.abs(uz) * deep / 2), x + (Math.abs(ux) * w + Math.abs(uz) * deep / 2), z - (Math.abs(uz) * w + Math.abs(ux) * deep / 2), z + (Math.abs(uz) * w + Math.abs(ux) * deep / 2), y, y + .95); } }
export function wall(S: Stones) {
  const m = new Mold(5), y0 = TOP - 1.2, y1 = TOP + WALL.h, z = WALL.z, G = WALL.gate, solids: Solid[] = [], g = new THREE.Group(); g.name = 'wall'; m.tint = [1, 1, 1];
  const run = (a: number, b: number) => { face(m, [b, z], [a, z], y0, y1, -b); teeth(m, [a, z + .4], [b, z + .4], y1); solids.push({ x: O.x + (a + b) / 2, z: O.z + z + 1.4, w: b - a, d: 2.8, yaw: 0, y0: 0, y1: 60 }); };
  run(WALL.x0, G - 1.9); run(G + 1.9, WALL.x1); m.grid(1, 1, (u, v) => [lerp(G + 1.9, G - 1.9, u), lerp(TOP + 4.6, y1, v), z], (u, v) => [u * 3.8 / per, v * 4.9 / per], true); teeth(m, [G - 1.9, z + .4], [G + 1.9, z + .4], y1);
  // the arch of the gate, and its passage
  m.grid(12, 1, (u, v) => { const a = u * PI; return [G + Math.cos(a) * 1.9, TOP + 2.7 + Math.sin(a) * 1.9, z + v * 4]; }, (u, v) => [u * 6 / per, v * 4 / per], false, () => .55); for (const s of [1, -1]) m.grid(3, 2, (u, v) => [G + s * 1.9, lerp(TOP - .6, TOP + 2.7, v), z + (s > 0 ? u : 1 - u) * 4], (u, v) => [u * 4 / per, v * 3.3 / per], true, () => .6); for (const s of [1, -1]) m.grid(8, 1, (u, v) => { const a = u * PI / 2; return [G + s * Math.cos(a) * 1.9, lerp(TOP + 2.7 + Math.sin(a) * 1.9, TOP + 4.6, v), z]; }, (u, v) => [(G + s * Math.cos(u * PI / 2) * 1.9) / per, (4.2 + v) / per], s > 0);
  for (const [x, w, d, up] of [[-62, 7, 2.4, 3], [-8, 7.4, 2.3, 3.2], [G - 6.1, 6.6, 2.6, 4], [G + 6.1, 6.6, 2.6, 4], [WALL.x1 - 2.5, 7, 3, 4.6]] as const) { block(m, x - w / 2, x + w / 2, z - d, z + 4.5, y0, y1 + up); teeth(m, [x - w / 2, z - d + .28], [x + w / 2, z - d + .28], y1 + up); teeth(m, [x + w / 2 - .28, z - d], [x + w / 2 - .28, z + 4.5], y1 + up); teeth(m, [x - w / 2 + .28, z - d], [x - w / 2 + .28, z + 4.5], y1 + up); solids.push({ x: O.x + x, z: O.z + z + (4.5 - d) / 2, w, d: d + 4.5, yaw: 0, y0: 0, y1: 60 }); }
  face(m, [WALL.x1, z + 90], [WALL.x1, z], y0 - 6, y1, 3, 6);
  const o = m.mesh(S.m, 'wall'); o.geometry.deleteAttribute('sway'); g.add(o); const dark = new THREE.Mesh(new THREE.PlaneGeometry(3.8, 4.7).rotateY(PI).translate(G, TOP + 2.2, z + 4), new THREE.MeshBasicMaterial({ color: 0x050403 })); g.add(dark); solids.push({ x: O.x + G, z: O.z + z + 3, w: 4, d: 1, yaw: 0, y0: 0, y1: 60 });
  return { group: g, solids };
}
/** The house of the Lord as Herod built it: white stone, plates of gold, golden spikes along the roof, and the long porches of its court. Its middle at 0, its door to the east. */
export function temple(S: Stones, court = false) {
  const m = new Mold(11), gold = new Mold(12), g = new THREE.Group(); m.tint = [1.85, 1.82, 1.74]; const b = (w: number, h: number, d: number, x: number, y: number, z: number) => m.box(w, h, d, [x, y + h / 2, z]);
  b(16, 46, 48, 20, 0, 0); b(46, 46, 30, -10, 0, 0); b(50, 20, 40, -11, 0, 0); b(17, 2, 49.5, 20, 45, 0); b(47, 1.8, 31.5, -10, 45, 0); for (let i = -3; i <= 3; i++) b(1.4, 38, 2.2, 28.4, 1, i * 7.2 + (i ? 0 : 60));
  gold.tint = [1, 1, 1]; for (const [x0, x1, z] of [[-32, 27, 15], [-32, 27, -15]] as const) for (let x = x0; x <= x1; x += 2.6) gold.tube([[x, 46.6, z], [x, 48.4, z]], .16, .02, 4); for (let z = -23; z <= 23; z += 2.6) gold.tube([[27.4, 46.8, z], [27.4, 48.8, z]], .17, .02, 4); gold.box(.6, 24, 9, [28.3, 13, 0]); gold.box(.5, 1.6, 46, [28.2, 40, 0]); gold.box(58, .9, .5, [-6, 43.5, 15.2]); gold.box(58, .9, .5, [-6, 43.5, -15.2]);
  if (court) { b(300, 1.4, 14, 0, 11, 86); b(300, 1.4, 14, 0, 11, -86); b(14, 1.4, 186, 143, 11, 0); for (let i = 0; i < 40; i++) { const x = -146 + i * 7.5; for (const s of [80, 92, -80, -92]) m.tube([[x, 0, s], [x, 11, s]], .75, .68, 7); } for (let i = 0; i < 25; i++) for (const x of [137, 149]) m.tube([[x, 0, -90 + i * 7.5], [x, 11, -90 + i * 7.5]], .75, .68, 7); m.tint = [1.35, 1.28, 1.15]; b(304, 1, 190, 0, -1, 0); m.box(1, 34, 190, [151.5, -18, 0]); m.box(304, 34, 1, [0, -18, 95]); m.box(304, 34, 1, [0, -18, -95]); }
  const st = new THREE.MeshStandardMaterial({ roughness: .85, vertexColors: true, color: 0x9a958a }), au = new THREE.MeshStandardMaterial({ color: 0xffc261, metalness: .75, roughness: .32 }); const a = m.mesh(st, 'temple'), c = gold.mesh(au, 'gold'); a.castShadow = a.receiveShadow = c.castShadow = c.receiveShadow = false; for (const o of [a, c]) o.geometry.deleteAttribute('sway'); g.add(a, c); void S; return g;
}
/** Seen from far away and only for that hour: three upright beams with their crosspieces, black against the light, and a few people below. Nothing more can be made out from here, and nothing more is there. */
export function crosses(h: (x: number, z: number) => number) {
  const m = new Mold(21), g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: 0x0b0a0a, roughness: 1 }); m.tint = [1, 1, 1]; const post = (x: number, z: number, H: number, w: number, yaw: number) => { const y = h(x, z) - .3, c = Math.cos(yaw), s = Math.sin(yaw); m.box(.24, H, .20, [x, y + H / 2, z], [0, yaw, 0]); m.box(w, .20, .18, [x + s * 0, y + H - .62, z + c * 0], [0, yaw, 0]); };
  const [X, Z] = HILL; post(X, Z + 1, 4.3, 2.3, .06); post(X - 5.4, Z - .4, 3.9, 2.1, .22); post(X + 5.2, Z + .3, 3.95, 2.1, -.18); g.add(m.mesh(mat, 'crosses'));
  const R = rng(4), folk: THREE.BufferGeometry[] = []; for (let i = 0; i < 15; i++) { const a = -.7 + R() * 4.6, r = 7 + R() * 9, x = X + Math.cos(a) * r * 1.2, z = Z + 3 + Math.sin(a) * r * .6, k = .92 + R() * .12; folk.push(new THREE.CapsuleGeometry(.21, 1.05, 3, 7).scale(k, k, k).translate(x, h(x, z) + .72, z)); } g.add(new THREE.Mesh(mergeGeometries(folk)!, mat)); g.traverse(o => { o.castShadow = o.receiveShadow = false; }); return g;
}
