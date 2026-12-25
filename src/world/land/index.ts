import * as THREE from 'three';
import type { Ctx, Land, Solid, Time } from '../types';
import { Field, Ground, groundMap, img, layers, noiseTexture, pixels, shared, type Meta } from './ground';
import { Sky } from './sky';
import { FOLD, LAYERS, townFile } from '../ahead';
import { take } from '../fetch';
import { campfire, smokeSky } from './fire';
import { Life, loadLeaves } from './life';

export interface LandPlus extends Land { /** trees and bushes for one story's while; call what comes back to clear them */ grove: Life['grove']; /** the height grid itself, for shaders that stand things on the land */ field: Field; /** the wise men's star: a world position, or null to put it away */ star(pos: THREE.Vector3 | null, level?: number): void; /** where the glory light comes from (default: 9 m up, 22 m south-east of the shepherds' fire) */ angel: THREE.Vector3; /** in `glory`: how much the great company behind the angel lights the land, 0 to 1 */ rift(level: number, seconds?: number): void; sky: Sky; /** plants, stones and walls, for a story that brings its own land */ life: Life; /** the sheepfold: centre, size and turn, and the middle of its gate gap */ pen: Meta['pen']; gate: number[] }

export async function createLand(ctx: Ctx): Promise<LandPlus> {
  const { renderer: r, quality: q } = ctx, base = ctx.base.replace(/\/?$/, '/') + 'world/land/', group = new THREE.Group(); group.name = 'land'; const solids: Solid[] = [], aniso = Math.min(q === 'low' ? 2 : 8, r.capabilities.getMaxAnisotropy()), L = LAYERS;
  shared.uNoise.value ??= noiseTexture(256, aniso);
  const gz = async (u: string) => { const b = new Uint8Array(await take(u)); return b[0] === 31 && b[1] === 139 ? new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()) : b; };
  const caveFile = () => take(base + 'cave.bin'), [meta, raw, sb, leaves, cave, tc, tn] = await Promise.all([take(base + 'land.json').then(b => JSON.parse(new TextDecoder().decode(b)) as Meta), gz(base + 'height.bin.gz'), img(base + 'splat.webp'), loadLeaves(base + 'tex/leaves.webp', aniso), !ctx.first || ctx.first.at.some(([x, z]) => Math.hypot(x - FOLD[0], z - FOLD[1]) < 150) ? caveFile() : null, layers(L.map(k => `${base}tex/${k}_c.webp`), q === 'low' ? 512 : 1024, true, aniso), layers(L.map(k => `${base}tex/${k}_n.webp`), q === 'low' ? 512 : 1024, false, aniso)]);
  const f = new Field(meta, raw); f.sn = sb.width; f.splat = pixels(sb); const st = new THREE.DataTexture(new Uint8Array(f.splat.buffer), f.sn, f.sn, THREE.RGBAFormat); st.magFilter = THREE.LinearFilter; st.minFilter = THREE.LinearMipmapLinearFilter; st.generateMipmaps = true; st.needsUpdate = true; shared.tS.value = st; shared.tC.value = tc; shared.tN.value = tn; shared.tG.value = groundMap(f);
  const ground = new Ground(f, q === 'low' ? .7 : 1), sky = new Sky(r, q), life = new Life(r, f, leaves, cave, solids, q); sky.aim.set(215, f.height(215, 185) + .6, 185); sky.angel.set(232.2, f.height(232.2, 197) + 7.5, 197.05); group.add(ground.group, sky.group, life.group); const eye = new THREE.Vector3(), fires = new Set<ReturnType<typeof campfire>>();
  let rooms: number[][] = []; townFile().then(t => { rooms = Object.values(t.rooms ?? {}); }).catch(() => {});
  if (!cave) setTimeout(() => caveFile().then(b => life.rock(b)).catch(e => console.warn('cave', e)), 4000);      // it is on the shepherds' hill, far from here
  const lampsIndoors = () => { const l = (ctx.lights as unknown as { group?: THREE.Group }).group?.children ?? []; let i = 0; for (const o of l) { if (!(o as THREE.PointLight).isPointLight || i >= 12) continue; const p = o.position; shared.uShut.value[i++] = rooms.some(([x, y, z, yaw, w, h, d]) => { const a = p.x - x, b = p.z - z, c = Math.cos(yaw), s = Math.sin(yaw); return Math.abs(p.y - y) < h / 2 + .3 && Math.abs(a * c - b * s) < w / 2 + .15 && Math.abs(a * s + b * c) < d / 2 + .15; }) ? 0 : 1; } };
  const scene = () => { let o: THREE.Object3D = group; while (o.parent) o = o.parent; return (o as THREE.Scene).isScene ? o as THREE.Scene : null; };
  return {
    group, solids, life, height: f.height, field: f, grove: l => life.grove(l), sky, angel: sky.angel, pen: meta.pen, gate: meta.gate,
    setTime(t: Time, s = 0) { sky.setTime(t, s); },
    rift(l, s) { sky.rift(l, s); },
    star(p, l = 1) { sky.star(p, l); },
    fire(p, size = 1) { const c = campfire(ctx, p, size, f.height, solids); group.add(c.group); fires.add(c); return { set: c.set, remove() { fires.delete(c); c.remove(); } }; },
    update(dt, t, cam) { shared.uTime.value = t; cam.getWorldPosition(eye); const deep = eye.y < -100; ground.group.visible = life.group.visible = !deep; for (const c of fires) c.group.visible = !deep; if (!deep) { lampsIndoors(); ground.update(eye, cam); life.update(eye, cam); } sky.blaze = 0; for (const c of fires) { c.see(eye); sky.blaze = Math.max(sky.blaze, c.level() * THREE.MathUtils.smoothstep(14.5 - eye.distanceTo(c.group.position), 0, 6.5)); } sky.update(dt, cam, scene(), deep); smokeSky.value.set(sky.now.fog[0], sky.now.fog[1], sky.now.fog[2]).multiplyScalar(1.1); },
    dispose() { sky.dispose(); group.traverse(o => (o as THREE.Mesh).geometry?.dispose()); },
  };
}
