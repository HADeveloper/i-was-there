import type { World } from './engine';
/** Plays a story by itself, for testing: walks to rings of light, looks at marks, holds and presses, takes the first choice. */
export function robot(api: { w: World; fast: number; dir: unknown }, _S: unknown) {
  const w = api.w, c = w.ctl as unknown as { read(dt: number): void; x: number; z: number; run: boolean; yaw: number; pitch: number; use: boolean; held: boolean; stroke: number; drag: number }, read = c.read.bind(w.ctl); let t = 0, press = 0;
  c.read = (dt: number) => { read(dt); t += dt; const d = api.dir as { marker: { on: boolean; pos: { x: number; y: number; z: number } }; aim: { on: boolean; kind: string; pos: { x: number; y: number; z: number } }; hud: { choosing: boolean } } | null; if (!d) return;
    const look = (p: { x: number; y: number; z: number }, k: number) => { const h = w.head, want = Math.atan2(h.x - p.x, h.z - p.z); let dy = want - w.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); c.yaw += dy * Math.min(1, dt * k); const pt = Math.atan2(p.y - h.y, Math.hypot(p.x - h.x, p.z - h.z)); c.pitch += (pt - w.pitch) * Math.min(1, dt * k); };
    if (d.marker.on || d.aim.on && d.aim.kind === 'go') { const p = d.marker.on ? d.marker.pos : d.aim.pos; look({ x: p.x, y: w.head.y, z: p.z }, 6); c.z = -1; c.run = true; if (w.speed < .4 && t % 3 < 1.2) c.x = t % 6 < 3 ? 1 : -1; }
    else if (d.aim.on) { look(d.aim.pos, 5); c.held = true; c.stroke = .02; c.drag = .01; if ((press += dt) > .4) { press = 0; c.use = true; } }
    else if (d.hud.choosing || api.fast) { if ((press += dt) > (api.fast ? .5 : 1.2)) { press = 0; c.use = true; } } };
}
