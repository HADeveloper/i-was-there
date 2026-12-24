import '@fontsource/gentium-book-plus/400.css'; import '@fontsource/gentium-book-plus/400-italic.css'; import '@fontsource/im-fell-double-pica/400.css'; import '../ui.css';
import * as THREE from 'three';
import { Sound } from '../audio';
import { Director, type Staging } from './director';
import { World } from './engine';
import { Hud } from './hud';
import type { Quality, Time } from './types';

// Work page. world.html?at=x,z,yaw,pitch or at=<mark or anchor>&time=night&q=high|mid|low&only=land,town&story=shepherd&from=0&auto&fast
const q = new URLSearchParams(location.search), canvas = document.getElementById('view') as HTMLCanvasElement, r = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: q.has('shot') });
r.setPixelRatio(q.has('shot') ? 1 : Math.min(devicePixelRatio, 1.5));
(async () => {
  const errors: string[] = []; addEventListener('error', e => errors.push(e.message)); addEventListener('unhandledrejection', e => errors.push(String(e.reason)));
  const w = await World.create(r, canvas, (q.get('q') || 'high') as Quality, () => {}, q.has('only') ? new Set(q.get('only')!.split(',')) : undefined); const size = () => { r.setSize(innerWidth, innerHeight, false); w.resize(innerWidth, innerHeight); }; addEventListener('resize', size); size(); w.enter(); if (q.has('plain')) w.lens = null;
  const goto = (x: number | string, z = 0, yaw?: number, pitch = 0) => { if (typeof x === 'string') { const p = w.at(x); w.put(p, yaw ?? w.placeYaw(x), pitch); } else w.put(new THREE.Vector3(x, w.land.height(x, z), z), (yaw ?? 0) * Math.PI / 180, pitch); };
  const at = q.get('at'); if (!at) goto('fold'); else if (/^-?[\d.]+,/.test(at)) { const a = at.split(',').map(Number); goto(a[0], a[1], a[2] || 0, a[3] || 0); } else goto(at); w.setTime((q.get('time') || 'night') as Time); w.fade(0, .01);
  let dir: Director | null = null; const snd = new Sound(); w.onStep = h => snd.sfx('footstep', h ? .5 : .3); const id = q.get('story');
  const api = { w, r, errors, goto, time: (t: Time) => w.setTime(t), ready: true, done: false, beat: -1, fast: q.has('fast') ? 1 : 0, get dir() { return dir; }, stats: () => ({ ...(w.lens?.last ?? { calls: r.info.render.calls, tris: r.info.render.triangles }), pos: w.feet.toArray().map(v => +v.toFixed(1)) }) }; (window as unknown as Record<string, unknown>).__world = api;
  let last = performance.now(); r.setAnimationLoop(() => { const n = performance.now(), dt = Math.min(.05, (n - last) / 1000); last = n; w.update(dt); dir?.update(dt); w.ctl.clear(); w.draw(); });
  if (id) { const [S, g] = await Promise.all([fetch(`stories/${id}/story.json`).then(x => x.json()), import(`../../content/world/${id}.json`).then(m => m.default as Staging)]); const hud = new Hud(document.getElementById('ui')!); dir = new Director(S, g, w, snd, hud, { subs: true, motion: true, assist: q.has('auto'), vol: 1 }); if (q.has('auto')) (await import('./robot')).robot(api as never, S); dir.run(+(q.get('from') || 0), i => { api.beat = i; }).then(v => { api.done = v; }); }
})();
