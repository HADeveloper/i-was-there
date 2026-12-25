import * as THREE from 'three';
import type { Light, Lights } from './types';

type Src = Light & { colour: THREE.Color; watts: number; flicker: number; range: number; level: number; seed: number; now: number; gone: boolean };
/** A few real point lights, lent to the nearest fires and lamps, so the shader cost never changes. */
// Flames here are close to faces and tables. A real flame has some size, so its light levels off instead of burning out whatever is within arm's reach.
THREE.ShaderChunk.lights_pars_begin = THREE.ShaderChunk.lights_pars_begin.replace('1.0 / max( pow( lightDistance, decayExponent ), 0.01 )', '1.0 / ( pow( lightDistance, decayExponent ) + 0.45 )');

// Most of the picture is out of reach of most lamps, so a lamp that adds nothing at a point is skipped there: the same picture, less work.
{ const c = THREE.ShaderChunk, re = 'RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );', on = 'directLight.color != vec3( 0.0 )'; c.lights_fragment_begin = c.lights_fragment_begin.replaceAll(re, `if ( ${on} ) { ${re} }`).replaceAll('( directLight.visible && receiveShadow )', `( ${on} && receiveShadow )`); }

export class LightPool implements Lights {
  group = new THREE.Group(); private src = new Set<Src>(); private lamps: { l: THREE.PointLight; s: Src | null; g: number }[] = [];
  constructor(n = 6, shadow = false) { for (let i = 0; i < n; i++) { const l = new THREE.PointLight(0xffffff, 0, 20, 2); if (!i && shadow) { l.castShadow = true; l.shadow.mapSize.set(1024, 1024); l.shadow.bias = -.004; l.shadow.normalBias = .04; l.shadow.camera.near = .12; } this.group.add(l); this.lamps.push({ l, s: null, g: 0 }); } }
  add(pos: THREE.Vector3, colour: number, watts: number, flicker = .2, range = 18): Light { const s: Src = { pos: pos.clone(), colour: new THREE.Color(colour), watts, flicker, range, level: 1, seed: Math.random() * 99, now: 1, gone: false, set(v) { s.level = v; }, remove: () => { s.gone = true; } }; this.src.add(s); return s; }
  update(dt: number, t: number, at: THREE.Vector3) {
    for (const s of this.src) { if (s.gone) this.src.delete(s); const n = Math.sin(t * 7.3 + s.seed) * .4 + Math.sin(t * 12.7 + s.seed * 2) * .35 + Math.sin(t * 23 + s.seed * 5) * .25; s.now = s.level * (1 + n * s.flicker); }
    const best = [...this.src].filter(s => s.level > .002).map(s => ({ s, w: s.watts * s.level / (4 + s.pos.distanceToSquared(at)) })).sort((a, b) => b.w - a.w).slice(0, this.lamps.length).map(x => x.s);
    for (const p of this.lamps) if (p.s && !best.includes(p.s)) { p.g = Math.max(0, p.g - dt * 4); if (p.g === 0) p.s = null; }
    for (const s of best) if (!this.lamps.some(p => p.s === s)) { const p = this.lamps.find(p => !p.s); if (p) { p.s = s; p.g = 0; } }
    for (const p of this.lamps) { if (!p.s) { p.l.intensity = 0; continue; } if (best.includes(p.s)) p.g = Math.min(1, p.g + dt * 4); const s = p.s; p.l.position.copy(s.pos); if (s.flicker > .1) { p.l.position.x += Math.sin(t * 9 + s.seed) * .015; p.l.position.y += Math.sin(t * 11 + s.seed) * .02; } p.l.color.copy(s.colour); p.l.intensity = s.watts * s.now * p.g; p.l.distance = s.range; }
  }
}
