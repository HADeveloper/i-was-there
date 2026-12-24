import type * as THREE from 'three';
import type { World } from './engine';

// A headset: left stick walks, right stick turns in steps, a trigger is your hand. Words float on a panel ahead of you (hud.ts).
export const canXR = { yes: false };
navigator.xr?.isSessionSupported?.('immersive-vr').then(v => { canXR.yes = v; }).catch(() => {});
export async function enterXR(r: THREE.WebGLRenderer) { const s = await navigator.xr!.requestSession('immersive-vr', { optionalFeatures: ['local-floor', 'hand-tracking'] }); r.xr.setReferenceSpaceType('local-floor'); r.xr.setFoveation(1); await r.xr.setSession(s); }
let turned = false, moved = false;
export function readXR(r: THREE.WebGLRenderer, w: World, _dt: number) {
  const x = w.ctl.xr; x.x = x.z = 0; x.held = false; const s = r.xr.isPresenting ? r.xr.getSession() : null; if (!s) return; const d = (v = 0) => Math.abs(v) < .18 ? 0 : v;
  for (const i of s.inputSources) { const g = i.gamepad; if (!g) { continue; } if (g.buttons[0]?.pressed) x.held = true; const ax = d(g.axes[2] ?? g.axes[0]), ay = d(g.axes[3] ?? g.axes[1]);
    if (i.handedness === 'left') { x.x = ax; x.z = ay; if (g.buttons[1]?.pressed) w.ctl.run = true; } else { if (Math.abs(ax) > .6 && !turned) { turned = true; w.yaw -= Math.sign(ax) * Math.PI / 6; } if (Math.abs(ax) < .3) turned = false; if (Math.abs(ay) > .6 && !moved) { moved = true; w.ctl.pick = ay > 0 ? 10 : -10; } if (Math.abs(ay) < .3) moved = false; } }
}
