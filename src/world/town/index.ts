import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { EARTH, shared } from '../land/ground';
import { atCap, blind, capFile, round, SAME, townFile } from '../ahead';
import { picture, take } from '../fetch';
import { DAYLIGHT, footing, lake, type Grid } from './lake';
import type { Ctx, Floor2, Land, Light, Solid, Time, Town } from '../types';

// The town is built and baked by tools/world/town (Python). Here it is loaded, lit and given its doors.
type Rec = { /** the pack it comes in, once tools/world/town/split.mjs has cut the town */ p?: string; chunk: string; mat: string; n: number; i: number; big: boolean; org: number[]; scale: number; uv: number; lamps: string[]; lod: number[]; box: number[][]; o: [number, number][] };
type Cut = { far: Rec[]; packs: Record<string, { bytes: number; v: string }> };
type Data = { cut?: Cut; v: string; bytes: number; indmax: number; parts: Rec[]; rooms: Record<string, number[]>; solids: Solid[]; floors: Floor2[]; places: Town['places']; /** Capernaum's own ground, as heights */ ground?: Grid; lamps: Record<string, { pos?: [number, number, number]; watts?: number; range?: number; fill?: number[]; group?: string[] }>;
  doors: Record<string, { pos: number[]; hinge: number[]; yaw: number; swing: number; start: number; solid: { x: number; z: number; w: number; d: number; yaw: number; y0: number; y1: number } }> };
const LOOK: Record<string, { rough?: number; metal?: number; bump?: number; side?: THREE.Side; color?: number }> = { straw: { side: THREE.DoubleSide, bump: .8 }, weave: { side: THREE.DoubleSide }, bronze: { metal: .85, rough: .40, bump: .25, color: 0xd9a55c }, ashlar: { bump: .8 }, limestone: { bump: .6 }, rubble: { bump: .55 }, fresco: { bump: .6 }, plaster: { bump: .8 } };
const GLOW: Record<Time, number> = { night: 1, glory: 1, predawn: .8, dawn: .25, day: 0, gold: 0, dusk: 1, dark: 1 };
/** Rooms you can only see from close by, and which house they are in. */
const NEAR: Record<string, number> = { r_guest: 34, r_upper: 34, r_star: 30, r_hills: 34, r_hall: 60, r_priv: 30, r_naz1: 30, r_naz2: 30, r_cap: 60 };

/** Shut, these doors hide the room behind them. */
const ROOM_DOOR: Record<string, string> = { r_guest: 'guest_door', r_upper: 'guest_upper', r_star: 'star_door', r_hills: 'hills_house' };

/** Plaster that has come away in patches, mud splashed at the foot of walls, soot over lamps, rain streaks. */
const WEAR_MAP = (wall: boolean, map: boolean, room: boolean) => map ? `vec4 tx = texture2D(map, vMapUv); vec3 base = tx.rgb;
  ${wall ? `{ vec4 p = texture2D(uPl, vMapUv * 1.92); float h = dot(tx.rgb, vec3(.33)), g = dot(p.rgb, vec3(.33)); float k = vWear.x + (.42 - h) * .55 + (g - .45) * .5; plas = smoothstep(.47, .53, k); float under = smoothstep(.36, .49, k) * (1. - plas); lip = (smoothstep(.44, .50, k) - smoothstep(.50, .56, k)) * .5; base = mix(base * (1. - .38 * under), p.rgb * 1.04, plas); }` : ''}
  base = mix(base, ${room ? `base * ${wall ? 'vec3(.34, .30, .26)' : 'vec3(.62, .57, .51)'}` : 'base * vec3(.40, .36, .31) + vec3(.105, .090, .071)'}, vWear.y * .88); base *= ${room ? 'mix(vec3(1.), vec3(.40, .355, .31), smoothstep(.0, 1.15, vWear.z * (1.25 - .75 * dot(tx.rgb, vec3(.33)))))' : '1. - .82 * vWear.z'}; diffuseColor.rgb *= base;` : '';

/** the hillside's own trodden earth (EARTH, the land's path), with flat worn stones showing through where vWear.x says */
const SOIL = 'varying vec3 vWp; vec3 eN = vec3(0., 1., 0.); float eCav = 1.;\n' + EARTH;
const EARTH_MAP = `{ vec3 N = normalize((vec4(normalize(vNormal), 0.) * viewMatrix).xyz), c, wn; float cav; earth(vWp, N, c, wn, cav); vec4 q = texture2D(normalMap, vNormalMapUv); vec3 f = texture2D(map, vMapUv).rgb; float th = 1. - vWear.x, nz = texture(uNoise, vWp.xz * .43).g * .6 + texture(uNoise, vWp.xz * 1.9).b * .4, s = smoothstep(th + .02, th + .16, q.b - .10 * (nz - .5));
    float dust = smoothstep(.36, .66, nz) * .62 + .10; f *= mix(.92, 1.08, texture(uNoise, vWp.xz * .11).g); float lip = smoothstep(th - .16, th + .02, q.b) * (1. - s) * step(.06, vWear.x); c = mix(c * (1. - .20 * lip), mix(f, c * 1.25, dust), s); cav = mix(cav, 1., s); q.xy = q.xy * 2. - 1.; eN = normalize(mix(wn, normalize(N + vec3(q.x, 0., -q.y) * .75), s * (1. - .5 * dust))); eCav = cav; diffuseColor.rgb *= c; }`;

/** some servers undo the gzip on the way, some do not */
const unzip = async (b: ArrayBuffer) => { const h = new Uint8Array(b, 0, 2); return h[0] === 0x1f && h[1] === 0x8b ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b; };
const casts = (r: Rec) => r.mat !== 'glow' && r.mat !== 'ground' && r.mat !== 'dark' && !(r.chunk.startsWith('lane_') && r.mat !== 'straw');

/** Bethlehem and the rooms, and Capernaum: a village of its own at the map's west edge, fetched only when a story goes there and drawn only while you are there. */
export async function createTown(ctx: Ctx, land: Land): Promise<Town> {
  const tex: Tex = new Map(), far = !!ctx.first && atCap(ctx.first.at), main = await raise(ctx, 'town', tex), group = new THREE.Group(), cam = new THREE.Vector3(), mid = new THREE.Vector3(-440, 44, -315), set: Record<string, number> = {}; group.name = 'towns'; group.add(main.group);
  let cap: Town | null = null, sea: ReturnType<typeof lake> | null = null, going: Promise<void> | null = null, time: Time = 'night', there = far;
  // its doors and lamps can be set before it has arrived
  const later = (k: string) => ({ set(v: number) { set[k] = v; (cap?.doors[k] ?? cap?.lamps[k])?.set(v); } }), hole = new THREE.Vector3(), doors = { ...main.doors }, lamps: Town['lamps'] = { ...main.lamps, cap: later('cap') }; for (const k of ROOF) doors[k] = { ...later(k), pos: hole };
  const visit = () => going ??= (async () => {
    const D = await capFile() as unknown as Data, t = await raise(ctx, 'capernaum', tex, !!town.grow), foot = footing(D.ground!, land.height.bind(land)), ss = [...D.solids, ...foot.solids], fs = [...D.floors, ...foot.floors]; hole.fromArray(D.places.cap_hole.pos); Object.assign(town.places, D.places); if (town.grow) town.grow(ss, fs); else { town.solids.push(...ss); town.floors.push(...fs); }
    sea = lake(D.ground!, land.height.bind(land), (land as unknown as { sky?: never }).sky); t.group.add(sea.group); t.group.visible = false; group.add(t.group); t.setTime(time); for (const [k, v] of Object.entries(set)) (t.doors[k] ?? t.lamps[k])?.set(v); cap = t;
  })().catch(e => { console.error('Capernaum did not load', e); going = null; });
  const town: Town = { group, solids: [...main.solids], floors: [...main.floors], places: { ...main.places }, doors, lamps, async visit(p) { if (p === 'capernaum' || p.startsWith('cap_')) await visit(); },
    async need(x, z) { there = atCap([[x, z]]); if (there) return visit(); if (far) await main.rest!(true); await main.need!(x, z); }, async rest(f) { await (there ? visit() : main.rest!(f)); },
    setTime(t) { time = t; main.setTime(t); cap?.setTime(t); },
    update(dt, t, c) { c.getWorldPosition(cam); const d = cam.distanceTo(mid), here = d < 205; if (d < 230) void visit(); main.group.visible = !(here && cap); if (main.group.visible) main.update(dt, t, c); if (cap) { cap.group.visible = here; if (here) { cap.update(dt, t, c); sea!.update(t); } } },
    dispose() { main.dispose?.(); cap?.dispose?.(); sea?.dispose(); } };
  if (far) await visit(); return town;
}
type Tex = Map<string, { t: THREE.Texture; here: Promise<unknown> }>;
/** The roof that is dug open, worked like doors: the mud (0 whole, 1 dug away), the sticks and reeds under it (the same), and the mended patch (1 there). */
const ROOF = ['roof_mud', 'roof_sticks', 'roof_new'];
async function raise(ctx: Ctx, file: 'town' | 'capernaum', tex: Tex, playing = false): Promise<Town> {
  const cape = file === 'capernaum', base = `${ctx.base}world/town/`; let D!: Data, first: ArrayBuffer | null = null; const get = (n: string) => take(`${base}${n}.bin.gz?v=${D.cut ? D.cut.packs[n].v : D.v}`).then(unzip);
  for (let n = 0; ; n++) {      // the list and its files belong together; if a new build landed between the two reads, read again
    D = await (cape ? capFile : townFile)(n > 0) as unknown as Data; if (D.cut && ctx.first && blind(D as never, ctx.first, ctx.quality === 'low')) break; first = await get(D.cut ? 'far' : file); if (first.byteLength === (D.cut ? D.cut.packs.far.bytes : D.bytes) || n > 3) break; await new Promise(r => setTimeout(r, 500));
  }
  const low = ctx.quality === 'low', group = new THREE.Group(); group.name = 'town'; const wait: Promise<unknown>[] = [];
  const load = (f: string, srgb: boolean) => { let q = tex.get(f); if (!q) { const T = new THREE.Texture(), here = picture(base + f).then(q => { T.image = q.image; T.needsUpdate = true; }); T.wrapS = T.wrapT = THREE.RepeatWrapping; T.anisotropy = low ? 2 : 8; if (srgb) T.colorSpace = THREE.SRGBColorSpace; tex.set(f, q = { t: T, here }); } wait.push(q.here); return q.t; };

  // ---- light: real lamps share the game's pool; their shadows on walls are baked (one byte per lamp per vertex)
  const lights: Record<string, Light> = {}, lampPos: Record<string, THREE.Vector3> = {}, fillPos: Record<string, THREE.Vector3> = {}, level: Record<string, number> = {}, lampSet: Record<string, (v: number) => void> = {}, flames: { m: THREE.Mesh; id: string; seed: number }[] = [];
  const flameMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(9, 5.2, 1.9), toneMapped: true }), flameGeo = new THREE.SphereGeometry(.011, 10, 10); { const p = flameGeo.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); if (y > 0) { const k = 1 - Math.min(1, y / .011) * .75; p.setXYZ(i, p.getX(i) * k, y * 3.1, p.getZ(i) * k); } } }
  for (const [id, l] of Object.entries(D.lamps)) {
    if (!l.pos) continue; const p = new THREE.Vector3(...l.pos); lampPos[id] = p; level[id] = 1; const big = id.startsWith('hall'), L = ctx.lights.add(p, 0xffd2a2, l.watts!, .10, l.range); lights[id] = L; const F = l.fill ? ctx.lights.add(fillPos[id] = new THREE.Vector3(...(l.fill as [number, number, number])), 0xffc79a, l.fill[3], .06, 3.6) : null; if (F) lights[id + ':fill'] = F;
    const m = new THREE.Mesh(flameGeo, flameMat); m.position.copy(p); if (big) m.scale.setScalar(2.6); group.add(m); flames.push({ m, id, seed: id.length * 3.7 + p.x }); lampSet[id] = v => { level[id] = v; L.set(v); F?.set(v); m.visible = v > .02; };
  }
  const farT = { value: 0 }, farK = { value: 1.25 }, uGlow = { value: 1 }, gates: Record<string, { value: number }> = {}, gateOf: Record<string, string> = { guest: 'guest_door', guest_upper: 'guest_upper', star: 'star_door', hills: 'hills_house', manger: 'guest_door' };
  for (const id of Object.keys(D.doors)) gates[id] = { value: D.doors[id].start }; const one = { value: 1 };
  const uOwn = { value: new Array<number>(12).fill(1) }, pool = (ctx.lights as unknown as { group?: THREE.Group }).group?.children ?? [], ours = [...Object.values(lampPos), ...Object.values(fillPos)];      // 0 for a pool light that is one of the town's lamps just now
  const cuts: Record<string, { value: number }> = { x_mud: { value: 0 }, x_sticks: { value: 0 }, x_new: { value: 0 }, x_clods: { value: 0 } }, uHole = { value: 0 }, uDoor = { value: 0 }, cutM: Record<string, THREE.Mesh[]> = {};
  const mats = new Map<string, THREE.Material>();
  function material(r: Rec) {
    if (r.mat === 'glow') { const k = 'glow'; let m = mats.get(k) as THREE.MeshBasicMaterial; if (!m) { m = new THREE.MeshBasicMaterial({ color: 0xffffff }); m.onBeforeCompile = s => { s.uniforms.uGlow = uGlow; s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec2 vW; varying vec3 vH;\nvoid main() { vW = uv;').replace('#include <project_vertex>', '#include <project_vertex>\nvH = (modelMatrix * vec4(transformed, 1.)).xyz;'); s.fragmentShader = s.fragmentShader.replace('void main() {', 'varying vec2 vW; varying vec3 vH; uniform float uGlow;\nvoid main() {').replace('#include <opaque_fragment>', 'float s = sin(vH.x * 1.7 + vH.z * 2.3 + vH.y); vec2 q = vW - vec2(.5 + .34 * s, .08); float g = 1. - smoothstep(.0, .95, length(q * vec2(1., .85))); g *= g * (.75 + .25 * sin(vW.x * 5. + s * 9.) * sin(vW.y * 4. + s * 5.));\noutgoingLight = mix(vec3(.004, .003, .002), vec3(.36, .145, .036) * (.05 + g * (.85 + .5 * s)), uGlow);\n#include <opaque_fragment>'); }; mats.set(k, m); } return m; }
    const room = r.chunk.startsWith('r_'), cut = cuts[r.chunk], holed = r.lamps[0] === 'hole', key = r.mat + '|' + (room || cut ? r.chunk : '') + '|' + r.lamps.join(','); let m = mats.get(key) as THREE.MeshStandardMaterial; if (m) return m;
    const under = r.mat === 'mudroof' && cape && !room;      // its houses are hollow: through a window you see the roof from below
    const o = LOOK[r.mat] || {}; m = new THREE.MeshStandardMaterial({ roughness: o.rough ?? 1, metalness: o.metal ?? 0, color: o.color ?? 0xffffff, vertexColors: true, side: o.side ?? (!room && (under || /rubble|limestone|plaster|basalt/.test(r.mat)) ? THREE.DoubleSide : THREE.FrontSide) });      // outside, a crack between corner stones shows the back of the far wall, not the sky
    m.shadowSide = THREE.DoubleSide;
    const stone = cape && !room && r.mat === 'basalt', sky = room ? 'vSky' : stone ? '(1. + 2.1 * vSky)' : '(.16 + .84 * vSky)';      // the lake and the pale ground throw light back on black walls
    if (cape && r.mat === 'basalt') m.color.setRGB(1.38, 1.31, 1.24);      // black stone, but dusty: what stands in the shade must still read as a wall
    if (r.mat === 'dark') m.color.set(0x0a0806); else { const f = SAME[r.mat] || r.mat; m.map = load(f + '.webp', true); m.normalMap = load(f + '_n.webp', false); m.normalScale.setScalar(o.bump ?? 1); }
    const wall = r.mat === 'rubble', soil = r.mat === 'ground'; if (wall) { load('plaster.webp', true); load('plaster_n.webp', false); }
    const L = [0, 1, 2].map(i => r.lamps[i]), none = new THREE.Vector3(0, -999, 0), fills = L.map(k => (k && fillPos[k]) || none), pos = L.map(k => (k && lampPos[k]) || none), gate = L.map(k => !room && k && gateOf[k] && gates[gateOf[k]] || one);
    m.onBeforeCompile = s => {
      if (wall) { s.uniforms.uPl = { value: load('plaster.webp', true) }; s.uniforms.uPlN = { value: load('plaster_n.webp', false) }; }
      if (soil) Object.assign(s.uniforms, { tC: shared.tC, tN: shared.tN, uNoise: shared.uNoise });
      Object.assign(s.uniforms, { uOwn: r.chunk === 'r_hall' ? { value: new Array<number>(12).fill(1) } : uOwn, uLamp: { value: pos }, uFill: { value: fills }, uG0: gate[0], uG1: gate[1], uG2: gate[2], uGlow, uNight: { value: r.chunk === 'r_guest' ? new THREE.Vector2(1.0, .32) : new THREE.Vector2(0, 1) } });      // one small lamp at night: the walls fall away fast from it
      if (cut) s.uniforms.uCut = cut; if (holed) { s.uniforms.uHole = uHole; s.uniforms.uDoor = uDoor; }
      s.vertexShader = s.vertexShader.replace('void main() {', 'attribute vec4 lamp; attribute vec4 wear; varying vec4 vWear0; varying vec4 vLamp0; varying float vSky0; uniform vec3 uLamp[3], uFill[3]; flat varying vec3 vF0; flat varying vec3 vF1; flat varying vec3 vF2; flat varying vec3 vLP0; flat varying vec3 vLP1; flat varying vec3 vLP2;\nvoid main() {').replace('#include <project_vertex>', '#include <project_vertex>\nvLamp0 = lamp; vWear0 = wear; vSky0 = color.a * color.a; vLP0 = (viewMatrix * vec4(uLamp[0], 1.)).xyz; vLP1 = (viewMatrix * vec4(uLamp[1], 1.)).xyz; vLP2 = (viewMatrix * vec4(uLamp[2], 1.)).xyz; vF0 = (viewMatrix * vec4(uFill[0], 1.)).xyz; vF1 = (viewMatrix * vec4(uFill[1], 1.)).xyz; vF2 = (viewMatrix * vec4(uFill[2], 1.)).xyz;')
        .replace('#include <color_vertex>', 'vColor = vec4(color.rgb * 1.6, 1.);');
      if (soil) s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec3 vWp;\nvoid main() {').replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 q = vec4(transformed, 1.);\n#ifdef USE_BATCHING\n q = batchingMatrix * q;\n#endif\n vWp = (modelMatrix * q).xyz; }');
      s.fragmentShader = s.fragmentShader.replace('void main() {', `varying vec4 vWear0; vec4 vWear; uniform float uOwn[12]; ${cut ? 'uniform float uCut;' : ''} ${holed ? 'uniform float uHole, uDoor;' : ''} ${soil ? SOIL : ''} ${wall ? 'uniform sampler2D uPl, uPlN; float plas = 0., lip = 0.;' : ''} varying vec4 vLamp0; varying float vSky0; vec4 vLamp; float vSky; uniform float uG0, uG1, uG2, uGlow; uniform vec2 uNight; flat varying vec3 vF0; flat varying vec3 vF1; flat varying vec3 vF2; flat varying vec3 vLP0; flat varying vec3 vLP1; flat varying vec3 vLP2;\nvoid main() { vLamp = clamp(vLamp0, 0., 1.); vSky = clamp(vSky0, 0., 1.);${under ? ' if (!gl_FrontFacing) vSky *= .08;' : ''} vWear = clamp(vWear0, 0., 1.); vec3 bounced = vec3(0.); ${cut && r.chunk !== 'x_new' && r.chunk !== 'x_clods' ? 'if (vWear.w < uCut * 1.02) discard;' : ''}`)
        .replace('#include <color_fragment>', 'diffuseColor.rgb *= max(vColor.rgb, 0.);').replace('#include <opaque_fragment>', 'outgoingLight = max(outgoingLight, vec3(0.));\n#include <opaque_fragment>')
        .replace('#include <map_fragment>', (soil ? EARTH_MAP : WEAR_MAP(wall, !!m.map, room)) + (r.chunk === 'x_new' ? '\ndiffuseColor.rgb *= vec3(.50, .45, .40);' : ''))
        .replace('#include <roughnessmap_fragment>', `float roughnessFactor = roughness${soil ? ' * .85' : m.normalMap ? ' * texture2D(normalMap, vNormalMapUv).b' : ''}; ${wall ? 'roughnessFactor = mix(roughnessFactor, .95, plas);' : ''}`)
        .replace('#include <normal_fragment_maps>', soil ? 'normal = normalize((viewMatrix * vec4(eN, 0.)).xyz);' : THREE.ShaderChunk.normal_fragment_maps.replace('mapN.xy *= normalScale;', (wall ? 'mapN = mix(mapN, texture2D(uPlN, vNormalMapUv * 1.92).xyz * 2. - 1., plas); mapN.y += lip;' : '') + 'mapN.z = sqrt(max(.05, 1. - dot(mapN.xy, mapN.xy))); mapN.xy *= normalScale;'))
        .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>' + (r.mat === 'bronze' || r.mat === 'marble' || r.mat === 'mosaic' ? '' : '\nmaterial.specularF90 = .25; material.specularColor *= .5; material.specularColorBlended *= .5;'))      // chalk, straw and cloth have no sheen
        .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('directionalLightShadow.shadowIntensity', room ? '1.' : 'directionalLightShadow.shadowIntensity').replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight );' + (low && cape && room ? ' directLight.color *= smoothstep(.35, .8, vSky);' : '')).replace('getPointLightInfo( pointLight, geometryPosition, directLight );', `getPointLightInfo( pointLight, geometryPosition, directLight );
          { vec3 q = pointLight.position; float v = 1., wash = 1.; bool mine = false; if (distance(q, vLP0) < .16) { v = vLamp.x * uG0; mine = true; wash = .55; } else if (distance(q, vLP1) < .16) { v = vLamp.y * uG1; wash = .55; } else if (distance(q, vLP2) < .16) { v = vLamp.z * uG2; wash = .55; } else if (min(distance(q, vF0), min(distance(q, vF1), distance(q, vF2))) < .1) v = 0.; else v = uOwn[i];
            directLight.color *= v * dot(q + vViewPosition, q + vViewPosition) / (dot(q + vViewPosition, q + vViewPosition) + .28)${room ? ' * wash / (wash < 1. ? 1. + uNight.x * dot(q + vViewPosition, q + vViewPosition) : 1.)' : ''};${room ? ' if (mine) bounced = pointLight.color * vec3(1.36, 1.30, 1.18) * vLamp.w * vLamp.w * uNight.y * ' + D.indmax.toFixed(2) + ';' : ''} }`))
        .replace('#include <lights_fragment_end>', `irradiance *= ${sky}; ${room ? '' : `bounced = vec3(1., .60, .28) * uGlow * vLamp.w * vLamp.w * ${(D.indmax * 6).toFixed(2)};`} ${holed ? `bounced += uHole * vec3(1., .92, .80) * (vLamp.x * vLamp.x + vLamp.w * vLamp.w * ${(D.indmax * 2.6).toFixed(2)}) + uDoor * vec3(1., .93, .84) * vLamp.z * vLamp.z;` : ''} irradiance += bounced;${soil ? ' irradiance *= eCav; iblIrradiance *= eCav;' : ''}
          #if defined(USE_ENVMAP) && defined(STANDARD)
          radiance *= vSky; iblIrradiance *= ${sky}; radiance += bounced * .12;
          #endif${soil ? '\nreflectedLight.directDiffuse *= mix(1., eCav, .35); material.specularColor *= .6;' : ''}
          #include <lights_fragment_end>`);
    };
    m.customProgramCacheKey = () => (cape ? 'cape17' : 'town13') + stone + holed + under + (cut ? r.chunk : '') + soil + wall + !!m.map + room + (r.mat === 'dark') + (r.mat === 'bronze' || r.mat === 'marble' || r.mat === 'mosaic'); mats.set(key, m); return m;
  }
  // ---- geometry. Streets are one batch per material with three levels of detail per house; rooms, doors and whatever a lamp shines on are meshes of their own.
  type Item = { /** never the finest copy: its shape is carried by the picture on it */ plain?: boolean; box: THREE.Box3; at: number; chunk: string; far: boolean; set(l: number, near: boolean): void }; let items: Item[] = []; const chunks = new Map<string, { g: THREE.Group; box: THREE.Box3 }>(), doorG: Record<string, THREE.Group> = {};
  const decode = (r: Rec, buf: ArrayBuffer): THREE.BufferGeometry[] => {
    const raw = (k: number, count: number, stride: number, mode = 'ATTRIBUTES') => { const out = new Uint8Array(count * stride); MeshoptDecoder.decodeGltfBuffer(out, count, stride, new Uint8Array(buf, r.o[k][0], r.o[k][1]), mode); return out.buffer; };
    const at = (T: any, k: number, n: number, norm: boolean) => new THREE.BufferAttribute(new T(raw(k, r.n, n * T.BYTES_PER_ELEMENT)), n, norm), uv = new THREE.BufferAttribute(new Float32Array(r.n * 2), 2), u16 = new Uint16Array(raw(2, r.n, 4)); for (let i = 0; i < u16.length; i++) uv.array[i] = u16[i] / 65532 * r.uv;
    const A = { position: at(Int16Array, 0, 4, true), normal: at(Int8Array, 1, 4, true), uv, color: at(Uint8Array, 3, 4, true), lamp: at(Uint8Array, 4, 4, true), wear: at(Uint8Array, 5, 4, true) };
    return r.lod.map((n, l) => { const g = new THREE.BufferGeometry(); for (const [k, v] of Object.entries(A)) g.setAttribute(k, v); g.setIndex(new THREE.BufferAttribute(new (r.big ? Uint32Array : Uint16Array)(raw(6 + l, n, r.big ? 4 : 2, 'TRIANGLES')), 1)); return g; });
  };
  /** only the points a coarser copy uses */
  const compact = (g: THREE.BufferGeometry) => { const ix = g.index!.array, map = new Map<number, number>(), out = new Uint32Array(ix.length); for (let i = 0; i < ix.length; i++) { let v = map.get(ix[i]); if (v === undefined) map.set(ix[i], v = map.size); out[i] = v; } const n = new THREE.BufferGeometry(), src = [...map.keys()]; for (const [k, a] of Object.entries(g.attributes) as [string, THREE.BufferAttribute][]) { const T = a.array.constructor as any, d = new T(src.length * a.itemSize); src.forEach((s, i) => { for (let c = 0; c < a.itemSize; c++) d[i * a.itemSize + c] = a.array[s * a.itemSize + c]; }); n.setAttribute(k, new THREE.BufferAttribute(d, a.itemSize, a.normalized)); } n.setIndex(new THREE.BufferAttribute(out, 1)); return n; };
  for (const r of D.parts) if (r.chunk.startsWith('d_')) { const id = r.chunk.slice(2); if (!doorG[id]) { doorG[id] = new THREE.Group(); doorG[id].position.set(...(r.org as [number, number, number])); group.add(doorG[id]); } }
  const full = new Set<string>(); let seen = () => {}; const frame = () => new Promise<void>(r => setTimeout(r, 20));
  /** Makes these parts. While somebody plays it works in small slices, sends each batch to the graphics card unseen, and only then puts it in the place of the distant copy. */
  async function build(recs: Rec[], buf: ArrayBuffer, far: boolean) {
  const batches = new Map<string, { r: Rec; lods: THREE.BufferGeometry[]; m: THREE.Matrix4; box: THREE.Box3 }[]>(), fresh: Item[] = []; let t0 = performance.now(); const breathe = async () => { if (playing && performance.now() - t0 > 4) { await frame(); t0 = performance.now(); } };
  for (const r of recs) {
    if (far && full.has(r.chunk)) continue; await breathe(); const lods = decode(r, buf), g = lods[0], box = new THREE.Box3(new THREE.Vector3(...r.box[0]), new THREE.Vector3(...r.box[1])), org = new THREE.Vector3(...r.org), room = r.chunk.startsWith('r_'), door = r.chunk.startsWith('d_'), cut = !!cuts[r.chunk]; const bb = new THREE.Box3(box.min.clone().sub(org).divideScalar(r.scale), box.max.clone().sub(org).divideScalar(r.scale)); for (const q of lods) { q.boundingBox = bb; q.boundingSphere = bb.getBoundingSphere(new THREE.Sphere()); }
    if (!room && !door && !cut && !r.lamps.length) { (batches.get(r.mat) || batches.set(r.mat, []).get(r.mat)!).push({ r, lods, box, m: new THREE.Matrix4().makeScale(r.scale, r.scale, r.scale).setPosition(org) }); continue; }
    const m = new THREE.Mesh(low && room && lods[1] || g, material(r)); m.scale.setScalar(r.scale); m.castShadow = casts(r) && (!room || r.mat === 'mudroof'); m.receiveShadow = true; m.name = r.chunk + ':' + r.mat; m.userData.far = far;
    if (door) { doorG[r.chunk.slice(2)].add(m); continue; }
    m.position.copy(org); if (cut) { m.castShadow = r.chunk !== 'x_new'; (cutM[r.chunk] ||= []).push(m); group.add(m); continue; } if (!room) { m.visible = false; group.add(m); let cast: THREE.Mesh | null = m.castShadow ? m : null;
      if (cast && lods.length > 1) {      // a coarser twin throws the shadow and is never drawn itself
        m.castShadow = false; const s = new THREE.Mesh(lods[1], m.material), draw = lods[1].drawRange; cast = s; s.scale.copy(m.scale); s.position.copy(org); s.castShadow = true; s.name = m.name + ':shadow'; s.onBeforeRender = () => { draw.count = 0; }; s.onAfterRender = () => { draw.count = Infinity; }; s.visible = false; group.add(s);
      }
      fresh.push({ plain: low && cape && r.mat === 'basalt', box, at: 0, chunk: r.chunk, far, set(l, near) { m.visible = l < 3; if (cast) { cast.castShadow = l < 2 && near; if (cast !== m) cast.visible = l < 2 && near; } if (l < 3) m.geometry = lods[Math.min(l, lods.length - 1)]; } }); continue; }
    let c = chunks.get(r.chunk); if (!c) { c = { g: new THREE.Group(), box: new THREE.Box3() }; c.g.name = r.chunk; chunks.set(r.chunk, c); group.add(c.g); } c.g.add(m); c.box.union(box);
  }
  for (const [mat, L] of batches) {
    await breathe(); const G = L.map(p => p.lods.map((g, i) => { const q = i ? compact(g) : g; q.boundingBox = g.boundingBox; q.boundingSphere = g.boundingSphere; if (q.index!.array instanceof Uint16Array) q.setIndex(new THREE.BufferAttribute(new Uint32Array(q.index!.array), 1)); return q; })), all = G.flat();
    const b = new THREE.BatchedMesh(L.length, all.reduce((a, g) => a + g.attributes.position.count, 0), all.reduce((a, g) => a + g.index!.count, 0), material(L[0].r)); b.name = 'streets:' + mat; b.userData.far = far; b.castShadow = casts(L[0].r); b.receiveShadow = true; b.frustumCulled = false; b.sortObjects = false;
    // shadows: only what is near throws one, and always from the coarser copy
    const lod: number[] = [], near: number[][] = [], show = (v: boolean) => { for (let i = 0; i < L.length; i++) if (lod[i] === 2) b.setVisibleAt(i, v); else if (lod[i] === 0 && near[i].length > 1) b.setGeometryIdAt(i, near[i][v ? 0 : 1]); }, before = b.onBeforeShadow; b.onBeforeShadow = function (this: any, ...a: any[]) { show(false); (before as any).apply(this, a); }; b.onAfterShadow = () => show(true); group.add(b); G.flat().forEach(g => g.dispose());
    L.forEach((p, i) => { const ids = G[i].map(g => b.addGeometry(g)), id = b.addInstance(ids[0]); b.setMatrixAt(id, p.m); b.setVisibleAt(id, false); fresh.push({ plain: low && cape && p.r.mat === 'basalt', box: p.box, at: 0, chunk: p.r.chunk, far, set(l, near_) { b.setVisibleAt(id, l < 3); if (l < 3) b.setGeometryIdAt(id, ids[Math.min(l, ids.length - 1)]); lod[id] = near_ ? l : Math.max(2, l); if (l < 3) near[id] = ids; } }); }); if (playing) { await frame(); t0 = performance.now(); }
  }
  await Promise.all(wait); const now = new Set(recs.map(r => r.chunk)); if (!far) for (const k of now) full.add(k); if (!far) items = items.filter(i => { if (!i.far || !now.has(i.chunk)) return true; i.set(3, false); return false; }); items.push(...fresh); if (!cape && (far || !D.cut)) farLamps(recs, buf); seen();
  if (!far && !items.some(i => i.far)) for (const o of [...group.children]) if (o.userData.far) { o.removeFromParent(); (o as THREE.BatchedMesh).isBatchedMesh ? (o as THREE.BatchedMesh).dispose() : (o as THREE.Mesh).geometry.dispose(); }
  }
  group.traverse(o => { if (o.parent && !(o as THREE.Mesh).isMesh) o.updateMatrix(); });
  /** Lamps seen from the hills. A lit window is a pixel or two out there, so it gets a small soft speck instead: only some
   *  of the real windows, only from the side they face, each with its own strength and colour, and hidden by whatever stands before it. */
  function farLamps(recs: Rec[], buf: ArrayBuffer) {
    const P: number[] = [], N: number[] = [], A: number[] = [], rnd = (x: number, y: number, z: number) => { const v = Math.sin(x * 12.9898 + y * 78.233 + z * 37.719) * 43758.5453; return v - Math.floor(v); }, add = (x: number, y: number, z: number, nx: number, nz: number, k: number, size: number, low: number) => { P.push(x, y, z); N.push(nx, 0, nz); A.push(k, size, low, rnd(z, x, y)); };
    for (const r of recs) if (r.mat === 'glow' && !r.chunk.startsWith('r_') && r.chunk !== 'h_hills') {
      const g = decode(r, buf)[0], q = g.attributes.position, n = g.attributes.normal; for (let i = 0; i + 3 < q.count; i += 4) { let x = 0, y = 0, z = 0; for (let j = 0; j < 4; j++) { x += q.getX(i + j) / 4; y += q.getY(i + j) / 4; z += q.getZ(i + j) / 4; } x = x * r.scale + r.org[0]; y = y * r.scale + r.org[1]; z = z * r.scale + r.org[2]; const u = rnd(x, y, z), inn = r.chunk === 'h_guest'; if (u < .34 && !inn) continue; add(x, y, z, n.getX(i), n.getZ(i), inn ? .62 : .17 + .62 * Math.pow((u - .34) / .66, 2.2), .5, 0); }
      g.dispose();
    }
    // light that finds its way out: under and beside doors, up a yard wall from behind
    for (const [x, y, z, nx, nz, k, size] of [[21.6, 40.5, 13.3, .96, .28, .50, 1.5], [35.2, 38.2, 11.6, -.31, .95, .16, 1.3], [37.4, 38.0, 16.9, .3, -.95, .20, 1.3], [-44.2, 38.7, -27.8, .63, .78, .30, 1.4], [7.5, 42.6, 6.5, 0, 0, .13, 3.4], [-21, 42.4, 6.8, 0, 0, .10, 3.8], [47.8, 36.9, 17.6, 0, 0, .12, 3.0], [-7.5, 40.4, -24.5, 0, 0, .09, 3.4]]) add(x, y, z, nx, nz, k, size, 1);
    // and on the roofs, where people sleep and talk on a full night: a clay lamp on the parapet, or only its light on the wall behind
    for (const [x, y, z, k, low] of [[47.6, 41.6, 13.1, .46, 0], [50.1, 40.6, 21.4, .17, 1], [53.4, 38.5, 26.6, .24, 0], [27.0, 45.8, .4, .74, 0], [25.1, 45.3, -2.6, .20, 1], [-2.6, 45.1, 22.6, .30, 0], [-9.1, 41.2, 36.2, .60, 0], [-12.9, 40.8, 34.1, .20, 1], [21.3, 44.6, 24.6, .22, 0], [-16.2, 42.0, 26.4, .15, 0], [2.0, 45.5, -20.2, .52, 0], [-12.6, 42.0, -28.7, .20, 0], [6.2, 44.6, -9.9, .34, 0], [-4.2, 41.0, -42.1, .18, 0], [-37.6, 45.4, 7.0, .40, 0], [-13.2, 45.2, 19.6, .26, 0], [-34.0, 42.1, -26.8, .28, 0]]) add(x, y + (low ? .25 : .45), z, 0, 0, k, low ? 2.0 : .4, low);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('face', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('a', new THREE.Float32BufferAttribute(A, 4));
    const vp = new THREE.Vector4(), m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uGlow, uK: farK, uT: farT, uH: { value: 1080 } },
      vertexShader: `attribute vec3 face; attribute vec4 a; uniform float uGlow, uK, uT, uH; varying vec4 vA; varying vec3 vC;
void main() { vec4 v = viewMatrix * vec4(position, 1.); vec3 to = cameraPosition - position; float d = length(to), s = a.w * 60., side = dot(face, face) < .1 ? 1. : smoothstep(.08, .55, dot(face, to / d));
 float air = sin(uT * (1.1 + a.w) + s) * .5 + sin(uT * (2.7 + a.w * 2.) + s * 2.3) * .3 + sin(uT * 7.1 + s * 3.7) * .2;      // a flame in a draught: slow, small, never in step
 float px = a.y * projectionMatrix[1][1] * uH * .5 / d, least = 2.6 * uH / 1080.; float size = max(px * 2.2, least * (a.z > .5 ? 1.7 : 1.)); vA = vec4(a.x * uGlow * uK * side * smoothstep(60., 115., d) * (1. + .16 * air) * exp(-d * .0005), a.z, a.w, 0.);
 vC = mix(vec3(1., .27, .045), vec3(1., .43, .125), fract(a.w * 7.3) * .7 + a.x * .3); v.xyz *= 1. - .8 / d; gl_Position = projectionMatrix * v; gl_PointSize = vA.x < .004 ? 0. : size; if (vA.x < .004) gl_Position = vec4(2., 2., 2., 1.); }`,
      fragmentShader: `varying vec4 vA; varying vec3 vC; void main() { vec2 q = gl_PointCoord * 2. - 1.; if (vA.y > .5) q = vec2(q.x * (1.1 + vA.z * .7), q.y < .0 ? q.y : q.y * 1.7) ; float r = dot(q, q); gl_FragColor = vec4(vC * exp(-r * (vA.y > .5 ? 2.6 : 2.)) * max(0., 1. - r) * vA.x * 1.25, 1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` });
    const o = new THREE.Points(g, m); o.name = 'far lamps'; o.frustumCulled = false; o.renderOrder = 4; o.onBeforeRender = r => { m.uniforms.uH.value = r.getCurrentViewport(vp).w; }; mats.set('far', m); group.add(o);
  }
  // ---- doors
  const solids: Solid[] = [...D.solids], doors: Town['doors'] = {};
  for (const [id, d] of Object.entries(D.doors)) {
    const s = { ...d.solid }, y1 = s.y1, g = doorG[id], up = new THREE.Vector3(0, 1, 0); solids.push(s);
    const set = (o: number) => { gates[id].value = .03 + .97 * Math.min(1, o); g.quaternion.setFromAxisAngle(up, o * d.swing); s.y1 = o < .5 ? y1 : -9999; s.y0 = o < .5 ? d.solid.y0 : -10000; }; set(d.start); doors[id] = { set, pos: new THREE.Vector3(...(d.pos as [number, number, number])) };
  }
  // while a room is not drawn, a lit sheet stands behind its door so the cracks still show light, not sky
  const sheets: Record<string, THREE.Mesh> = {}; for (const [room, id] of Object.entries(ROOM_DOOR)) { const s = D.doors[id]?.solid, g = D.parts.find(p => p.mat === 'glow'); if (!s || !g) continue; const m = new THREE.Mesh(new THREE.PlaneGeometry(s.w + .06, s.y1 - s.y0), material(g)); m.position.set(s.x - Math.sin(s.yaw) * .16, (s.y0 + s.y1) / 2, s.z - Math.cos(s.yaw) * .16); m.rotation.y = s.yaw; m.name = 'sheet:' + room; group.add(m); sheets[room] = m; }
  // the joints round a door frame are open cracks to a low sun: a frame nobody sees keeps it out
  { const none = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }); none.shadowSide = THREE.DoubleSide; mats.set('none', none);
    for (const id of new Set(Object.values(ROOM_DOOR))) { const s = D.doors[id]?.solid; if (!s) continue; const h = s.y1 - s.y0, bars = [[0, h + .5, s.w + 1.6, 1], [-s.w / 2 - .42, h / 2, .8, h], [s.w / 2 + .42, h / 2, .8, h]];
      const m = new THREE.Mesh(mergeGeometries(bars.map(([x, y, w, t]) => new THREE.BoxGeometry(w, t, .12).translate(x, y, -.1))), none); m.position.set(s.x, s.y0, s.z); m.rotation.y = s.yaw; m.castShadow = true; m.name = 'frame:' + id; group.add(m); } }
  const lamps: Town['lamps'] = {}; for (const [id, l] of Object.entries(D.lamps)) lamps[id] = { set: v => (l.group || [id]).forEach(k => lampSet[k]?.(v)) };
  // What is here, and what is still to come. An uncut town (as tools/world/town leaves it) is all one pack.
  const cut = D.cut, made = new Map<string, Promise<void>>(); let line: Promise<void> = MeshoptDecoder.ready;
  const bring = (n: string) => { let p = made.get(n); if (!p) { const recs = n === 'far' ? cut!.far : D.parts.filter(p => p.p === n), b = get(n); b.catch(() => {}); for (const r of recs) if (r.mat !== 'glow') material(r); const q: Promise<void> = line.catch(() => {}).then(async () => { const q = await b; if (q.byteLength !== cut!.packs[n].bytes) throw new Error(`town: ${n} is from another build`); await build(recs, q, n === 'far'); }); made.set(n, p = q); line = q; q.catch(() => made.delete(n)); } return p; };
  const need = async (x: number, z: number) => { if (cut) await Promise.all(round(D as never, [x, z]).map(bring)); }, rest = async (far = false) => { if (cut) { await bring('far'); if (!far) for (const n of Object.keys(cut.packs)) await bring(n); } };
  const within = (id: string, box: THREE.Box3) => { const r = D.rooms[id]; if (!r) return box.containsPoint(cam); const x = cam.x - r[0], z = cam.z - r[2], c = Math.cos(r[3]), s = Math.sin(r[3]); return Math.abs(cam.y - r[1]) < r[5] / 2 && Math.abs(x * c - z * s) < r[4] / 2 && Math.abs(x * s + z * c) < r[6] / 2; };
  const cam = new THREE.Vector3(), seenAt = new THREE.Vector3(0, 1e6, 0), K = low ? [7, 26, 260] : cape ? [8, 26, 500] : ctx.quality === 'mid' ? [10, 34, 700] : [13, 42, 1200], IN = [1, 16, 70]; let time: Time = 'night', want = 1, inside = ''; seen = () => { seenAt.set(0, 1e6, 0); };
  if (first) { const b = first; first = null; made.set('far', line = MeshoptDecoder.ready.then(() => build(cut ? cut.far : D.parts, b, !!cut))); await line; } if (ctx.first) await Promise.all(ctx.first.at.map(a => need(...a))); else await rest(); playing = true;
  const tops = low && cape ? group.children.filter(o => o.name === 'h_cap:mudroof') : [], DOORWAY = new THREE.Vector3(...(D.places.cap_threshold?.pos ?? [0, -999, 0])), HOLE = new THREE.Vector3(...(D.places.cap_hole?.pos ?? [0, -999, 0])); let beam: THREE.Mesh | null = null, holeLight: Light | null = null;
  // the roof that opens, and the day that falls in
  let open = 0, hideRoof = false, roofSeen = () => {}; if (cutM.x_mud) { const see = roofSeen = () => { const a = cuts.x_mud.value, b = cuts.x_sticks.value, n = cuts.x_new.value > .5; for (const m of cutM.x_mud) { m.visible = a < .975 && !hideRoof; m.castShadow = a < .5; } for (const m of cutM.x_sticks) { m.visible = b < .99 && !hideRoof; m.castShadow = b < .6; } for (const m of cutM.x_new) m.visible = n && !hideRoof; for (const m of cutM.x_clods) m.visible = a > .12 && !n; open = n ? 0 : a * (.22 + .78 * b); beam!.visible = open > .02; };
    beam = shaft(D.places.cap_hole.pos); group.add(beam); for (const k of ROOF) doors[k] = { pos: new THREE.Vector3(...D.places.cap_hole.pos), set(v) { cuts['x_' + k.slice(5)].value = Math.max(0, Math.min(1, v)); see(); } }; see();
    const P = new THREE.Vector3(...D.places.cap_hole.pos); P.y -= .55; holeLight = ctx.lights.add(P, 0xfff0d8, 7, 0, 6); holeLight.set(0); ours.push(P); lights.hole = holeLight; }
  return {
    need, rest,
    group, solids, floors: D.floors, places: D.places, doors, lamps,
    setTime(t) { time = t; want = GLOW[t]; void time; },
    update(dt, t, c) {
      farT.value = t; farK.value += ((time === 'dusk' ? 3.2 : 1.25) - farK.value) * Math.min(1, dt * .8);      // against an evening sky only the brighter part of a flame carries
      uGlow.value += (want - uGlow.value) * Math.min(1, dt * 1.5); c.getWorldPosition(cam); for (let i = 0, k = 0; i < pool.length && k < 12; i++) if ((pool[i] as THREE.PointLight).isPointLight) uOwn.value[k++] = ours.some(p => p.distanceToSquared(pool[i].position) < .02) ? 0 : 1;
      if (beam) { const v = open * DAYLIGHT[time]; uHole.value += (v * 9 - uHole.value) * Math.min(1, dt * 3); c.getWorldPosition(cam); holeLight!.set(cam.distanceToSquared(HOLE) < 256 ? uHole.value / 9 : 0); uDoor.value += (DAYLIGHT[time] * 5.5 - uDoor.value) * Math.min(1, dt * 3); const u = (beam.material as THREE.ShaderMaterial).uniforms; u.uK.value = uHole.value / 9; u.uT.value = t; }
      let now = ''; for (const [id, k] of chunks) if (within(id, k.box)) now = id;
      if (low && cape) { const h = !now && cam.y < HOLE.y + .4 && cam.distanceToSquared(DOORWAY) > 6; if (h !== hideRoof) { hideRoof = h; roofSeen(); } for (const m of tops) m.visible = !now && !h; }      // from the street nobody sees the top of the roof
      for (const [id, k] of chunks) { const d = k.box.distanceToPoint(cam), door = ROOM_DOOR[id]; k.g.visible = !(low && id === 'r_cap' && cam.y > HOLE.y - .9 && open < .02) && d < (NEAR[id] ?? 420) * (low ? .7 : 1) && (d < 7 || !door || gates[door].value > .05) && (now === '' || now === id || d < 1.5 && !!door && gates[door].value > .05); if (sheets[id]) sheets[id].visible = !k.g.visible && gates[door].value < .05; }
      // indoors you see the street only through a doorway: a few metres of it are enough
      if (now !== inside || cam.distanceToSquared(seenAt) > 1) { const J = now ? IN : K; inside = now; seenAt.copy(cam); for (const i of items) { const d = i.box.distanceToPoint(cam), e = i.at, l = d < J[0] + (e < 1 ? 2 : 0) && !i.plain ? 0 : d < J[1] + (e < 2 ? 4 : 0) ? 1 : d < J[2] ? 2 : 3; const n = !now || d < 7; if (l !== i.at || (i as any).on !== n) { i.at = l; (i as any).on = n; i.set(l, n); } } }
      for (const f of flames) { const l = level[f.id]; if (l <= .02) continue; const n = Math.sin(t * 9 + f.seed) * .5 + Math.sin(t * 17.3 + f.seed * 2) * .3; f.m.scale.y = (f.id.startsWith('hall') ? 2.6 : 1) * (1 + .16 * n) * (.4 + .6 * l); f.m.rotation.z = n * .06; f.m.visible = cam.distanceToSquared(f.m.position) < 2500; }
    },
    dispose() { group.traverse(o => (o as THREE.Mesh).geometry?.dispose()); for (const m of mats.values()) m.dispose(); for (const q of tex.values()) q.t.dispose(); for (const l of Object.values(lights)) l.remove(); },
  };
}

/** the slant of dusty light that stands in the room once the roof is open */
function shaft(top: [number, number, number]) {
  const N = 40, M = 10, p: number[] = [], n: number[] = [], q: number[] = [], ix: number[] = []; for (let j = 0; j <= M; j++) for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), k = j / M, r = Math.pow(Math.pow(Math.abs(c / .5), 2.2) + Math.pow(Math.abs(s / .95), 2.2), -1 / 2.2) * (1 + .06 * k), d = (.05 + k * 2.72); p.push(top[0] + r * c + d * .2, top[1] - d, top[2] + r * s - d * .13); const e = (v: number, w: number) => Math.sign(v) * Math.pow(Math.abs(r * v / w), 1.2) / w, nx = e(c, .5), nz = e(s, .95); n.push(nx, nx * .2 - nz * .13, nz); q.push(k); if (i < N && j < M) { const o = j * (N + 1) + i; ix.push(o, o + N + 1, o + 1, o + 1, o + N + 1, o + N + 2); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('k', new THREE.Float32BufferAttribute(q, 1)); g.setIndex(ix);
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uK: { value: 0 }, uT: { value: 0 }, uNoise: shared.uNoise }, vertexShader: 'attribute float k; varying float vK; varying vec3 vP, vN; void main() { vK = k; vP = position; vN = normal; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform float uK, uT; uniform sampler2D uNoise; varying float vK; varying vec3 vP, vN; void main() { vec3 V = normalize(cameraPosition - vP); float side = 1. - abs(V.y), f = 1.25 * pow(min(1., abs(dot(normalize(vN), V)) / max(.25, sqrt(1. - V.y * V.y))), 5.); float d = texture2D(uNoise, vec2(atan(vN.z, vN.x) * .21, vK * .16 - uT * .006)).r * .7 + texture2D(uNoise, vP.xy * .35 + uT * vec2(.004, -.009)).g * .5; gl_FragColor = vec4(vec3(1., .90, .74) * f * side * d * uK * mix(.17, .07, vK) * smoothstep(.15, 1.2, distance(cameraPosition, vP)), 1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` })); m.frustumCulled = false; m.renderOrder = 5; m.name = 'shaft'; return m;
}
