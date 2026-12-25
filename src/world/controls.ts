// Walking and looking, from mouse and keys, touch (thumbs.ts), gamepad, or (through xr.ts) a headset's controllers.
import { Thumbs } from '../thumbs';

export class Controls {
  x = 0; z = 0; run = false; /** on a journey: a full push of the thumb runs */ brisk = false; yaw = 0; pitch = 0;          // walk direction -1..1 (z: forward is -1); look change in radians since last read
  use = false; jump = false; held = false; drag = 0; stroke = 0;        // pressed this frame; still down; downward and total movement while held, in screen heights
  locked = false; touch = matchMedia('(pointer:coarse)').matches; on = false; pick = 0;   // pick: number key pressed, or +10/-10 for next/previous
  private keys = new Set<string>(); private ab: AbortController | null = null; thumbs: Thumbs; scale = 1; lookedAt = -9e9; private wasA = false; private wasX = false;
  private look: { id: number; x: number; y: number; d: number; t: number } | null = null; private down = false; xr = { x: 0, z: 0, held: false, was: false };
  /** What pressing would do now ("Next", "Use"); empty when nothing waits, and then Space and a tap jump. */
  private word = ''; label(w: string) { this.word = w; this.thumbs.say(w); }
  constructor(private el: HTMLElement) { this.thumbs = new Thumbs(el); }
  start() {
    if (this.on) return; this.on = true; this.thumbs.start(); this.ab = new AbortController(); const o = { signal: this.ab.signal }, el = this.el;
    addEventListener('keydown', e => {
      const t = e.target as HTMLElement; if (e.metaKey || e.ctrlKey || e.altKey || t?.matches?.('input,textarea,select')) return; const k = e.code;
      if (/^Digit[1-9]$/.test(k) && !e.repeat) { this.pick = +k[5]; return; }
      if (['KeyE', 'Space', 'Enter'].includes(k)) { if (t?.matches?.('button,a')) return; e.preventDefault(); if (k === 'Space' && !this.word) { if (!e.repeat) this.jump = true; return; } if (!e.repeat) { this.use = true; this.down = true; } return; }
      if (/^Arrow|^Key[WASD]$|^Shift/.test(k)) { if (k === 'ArrowDown' || k === 'ArrowUp') { e.preventDefault(); if (!e.repeat) this.pick = k === 'ArrowDown' ? 10 : -10; } this.keys.add(k); }
    }, o);
    addEventListener('keyup', e => { this.keys.delete(e.code); if (['KeyE', 'Space', 'Enter'].includes(e.code)) this.down = false; }, o);
    addEventListener('blur', () => { this.keys.clear(); this.down = false; this.look = null; }, o);
    document.addEventListener('pointerlockchange', () => { this.locked = document.pointerLockElement === el; if (!this.locked) this.down = false; }, o);
    el.addEventListener('pointerdown', e => {
      this.touch = e.pointerType === 'touch';
      if (!this.touch) { if (e.button) return; if (!this.locked) { this.lock(); this.look = { id: e.pointerId, x: e.clientX, y: e.clientY, d: 0, t: performance.now() }; el.setPointerCapture(e.pointerId); } this.use = true; this.down = true; }
    }, o);
    addEventListener('mousemove', e => { if (!this.locked) return; this.turn(e.movementX, e.movementY, .0025); }, o);
    el.addEventListener('pointermove', e => {
      const l = this.look; if (!l || l.id !== e.pointerId || this.locked) return; const dx = e.clientX - l.x, dy = e.clientY - l.y; l.x = e.clientX; l.y = e.clientY; l.d += Math.abs(dx) + Math.abs(dy); this.turn(dx, dy, .0034);
    }, o);
    const up = (e: PointerEvent) => {
      if (e.pointerType === 'touch') return; if (this.look?.id === e.pointerId) this.look = null; this.down = false;
    };
    el.addEventListener('pointerup', up, o); el.addEventListener('pointercancel', up, o); el.addEventListener('contextmenu', e => e.preventDefault(), o);
  }
  private turn(dx: number, dy: number, k: number) { if (Math.abs(dx) > 400 || Math.abs(dy) > 400) return; k *= this.scale; this.yaw -= dx * k; this.pitch -= dy * k; if (this.down) { this.drag += dy / innerHeight; this.stroke += Math.hypot(dx, dy) / innerHeight; } }
  lock() { if (this.touch || this.locked || !this.el.requestPointerLock) return; try { const p = this.el.requestPointerLock() as unknown as Promise<void> | undefined; p?.catch?.(() => {}); } catch { /* dragging still works */ } }
  unlock() { if (this.locked) document.exitPointerLock(); }
  stop() { this.thumbs.stop(); this.ab?.abort(); this.ab = null; this.on = false; this.unlock(); this.clear(); this.keys.clear(); this.look = null; this.down = false; }
  /** Call once a frame before reading. */
  read(dt: number) {
    const k = this.keys, a = (p: string, q: string) => (k.has(p) || k.has(q) ? 1 : 0); let x = a('KeyD', 'ArrowRight') - a('KeyA', 'ArrowLeft'), z = a('KeyS', 'ArrowDown') - a('KeyW', 'ArrowUp'); let run = k.has('ShiftLeft') || k.has('ShiftRight');
    const T = this.thumbs; T.scale = this.scale; T.read(); x += T.x; z += T.z; run ||= this.brisk && Math.hypot(T.x, T.z) > .95; this.yaw += T.yaw; this.pitch += T.pitch; this.drag += T.drag; this.stroke += T.stroke; this.use ||= T.act; this.jump ||= T.jump; T.clear(); if (T.busy) this.touch = true;
    let pad = false; for (const g of navigator.getGamepads?.() || []) if (g?.connected && g.mapping === 'standard') { const d = (v: number) => Math.abs(v) < .16 ? 0 : v, A = g.buttons[0].pressed, X = g.buttons[2].pressed || g.buttons[7].pressed; x += d(g.axes[0]); z += d(g.axes[1]); this.yaw -= d(g.axes[2]) * dt * 2.8 * this.scale; this.pitch -= d(g.axes[3]) * dt * 2 * this.scale; if (A && !this.wasA && !this.word) this.jump = true; if (A && !this.wasA) this.wasX = !!this.word; this.wasA = A; pad ||= X || (A && this.wasX); run ||= g.buttons[10].pressed || g.buttons[6].pressed; }
    x += this.xr.x; z += this.xr.z; pad ||= this.xr.held; if (pad && !this.xr.was) this.use = true; this.xr.was = pad;
    const l = Math.hypot(x, z); if (l > 1) { x /= l; z /= l; } this.x = x; this.z = z; this.run = run; this.held = this.down || pad || T.held; if (this.yaw || this.pitch) this.lookedAt = performance.now();
  }
  /** Call once a frame after reading. */
  clear() { this.use = this.jump = false; this.yaw = this.pitch = 0; this.drag = this.stroke = 0; this.pick = 0; }
}
