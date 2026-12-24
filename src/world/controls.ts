// Walking and looking, from mouse and keys, touch, gamepad, or (through xr.ts) a headset's controllers.

export class Controls {
  x = 0; z = 0; run = false; yaw = 0; pitch = 0;          // walk direction -1..1 (z: forward is -1); look change in radians since last read
  use = false; held = false; drag = 0; stroke = 0;        // pressed this frame; still down; downward and total movement while held, in screen heights
  locked = false; touch = matchMedia('(pointer:coarse)').matches; on = false; pick = 0;   // pick: number key pressed, or +10/-10 for next/previous
  private keys = new Set<string>(); private ab: AbortController | null = null; private stick: { id: number; x: number; y: number; nx: number; ny: number } | null = null;
  private look: { id: number; x: number; y: number; d: number; t: number } | null = null; private down = false; xr = { x: 0, z: 0, held: false, was: false };
  constructor(private el: HTMLElement) {}
  start() {
    if (this.on) return; this.on = true; this.ab = new AbortController(); const o = { signal: this.ab.signal }, el = this.el;
    addEventListener('keydown', e => {
      const t = e.target as HTMLElement; if (e.metaKey || e.ctrlKey || e.altKey || t?.matches?.('input,textarea,select')) return; const k = e.code;
      if (/^Digit[1-9]$/.test(k) && !e.repeat) { this.pick = +k[5]; return; }
      if (['KeyE', 'Space', 'Enter'].includes(k)) { if (t?.matches?.('button,a')) return; e.preventDefault(); if (!e.repeat) { this.use = true; this.down = true; } return; }
      if (/^Arrow|^Key[WASD]$|^Shift/.test(k)) { if (k === 'ArrowDown' || k === 'ArrowUp') { e.preventDefault(); if (!e.repeat) this.pick = k === 'ArrowDown' ? 10 : -10; } this.keys.add(k); }
    }, o);
    addEventListener('keyup', e => { this.keys.delete(e.code); if (['KeyE', 'Space', 'Enter'].includes(e.code)) this.down = false; }, o);
    addEventListener('blur', () => { this.keys.clear(); this.down = false; this.stick = this.look = null; }, o);
    document.addEventListener('pointerlockchange', () => { this.locked = document.pointerLockElement === el; if (!this.locked) this.down = false; }, o);
    el.addEventListener('pointerdown', e => {
      this.touch = e.pointerType === 'touch';
      if (e.pointerType === 'mouse') { if (e.button) return; if (!this.locked) { this.lock(); this.look = { id: e.pointerId, x: e.clientX, y: e.clientY, d: 0, t: performance.now() }; el.setPointerCapture(e.pointerId); } this.use = true; this.down = true; return; }
      if (e.clientX < innerWidth * .42 && !this.stick) this.stick = { id: e.pointerId, x: e.clientX, y: e.clientY, nx: 0, ny: 0 };
      else if (!this.look) { this.look = { id: e.pointerId, x: e.clientX, y: e.clientY, d: 0, t: performance.now() }; this.down = true; } el.setPointerCapture(e.pointerId);
    }, o);
    addEventListener('mousemove', e => { if (!this.locked) return; this.turn(e.movementX, e.movementY, .0021); }, o);
    el.addEventListener('pointermove', e => {
      const s = this.stick; if (s?.id === e.pointerId) { const R = 56; s.nx = Math.max(-1, Math.min(1, (e.clientX - s.x) / R)); s.ny = Math.max(-1, Math.min(1, (e.clientY - s.y) / R)); return; }
      const l = this.look; if (!l || l.id !== e.pointerId || this.locked) return; const dx = e.clientX - l.x, dy = e.clientY - l.y; l.x = e.clientX; l.y = e.clientY; l.d += Math.abs(dx) + Math.abs(dy); this.turn(dx, dy, e.pointerType === 'touch' ? .0052 : .0034);
    }, o);
    const up = (e: PointerEvent) => {
      if (this.stick?.id === e.pointerId) { this.stick = null; return; } const l = this.look; if (l?.id === e.pointerId) { if (e.pointerType !== 'mouse' && l.d < 14 && performance.now() - l.t < 400) this.use = true; this.look = null; } this.down = false;
    };
    el.addEventListener('pointerup', up, o); el.addEventListener('pointercancel', up, o); el.addEventListener('contextmenu', e => e.preventDefault(), o);
  }
  private turn(dx: number, dy: number, k: number) { if (Math.abs(dx) > 400 || Math.abs(dy) > 400) return; this.yaw -= dx * k; this.pitch -= dy * k; if (this.down) { this.drag += dy / innerHeight; this.stroke += Math.hypot(dx, dy) / innerHeight; } }
  lock() { if (this.touch || this.locked || !this.el.requestPointerLock) return; try { const p = this.el.requestPointerLock() as unknown as Promise<void> | undefined; p?.catch?.(() => {}); } catch { /* dragging still works */ } }
  unlock() { if (this.locked) document.exitPointerLock(); }
  stop() { this.ab?.abort(); this.ab = null; this.on = false; this.unlock(); this.clear(); this.keys.clear(); this.stick = this.look = null; this.down = false; }
  /** Call once a frame before reading. */
  read(dt: number) {
    const k = this.keys, a = (p: string, q: string) => (k.has(p) || k.has(q) ? 1 : 0); let x = a('KeyD', 'ArrowRight') - a('KeyA', 'ArrowLeft'), z = a('KeyS', 'ArrowDown') - a('KeyW', 'ArrowUp'); let run = k.has('ShiftLeft') || k.has('ShiftRight');
    if (this.stick) { x += this.stick.nx; z += this.stick.ny; run ||= Math.hypot(this.stick.nx, this.stick.ny) > 1.2; }
    let pad = false; for (const g of navigator.getGamepads?.() || []) if (g?.connected && g.mapping === 'standard') { const d = (v: number) => Math.abs(v) < .14 ? 0 : v; x += d(g.axes[0]); z += d(g.axes[1]); this.yaw -= d(g.axes[2]) * dt * 2.4; this.pitch -= d(g.axes[3]) * dt * 1.7; pad ||= g.buttons[0].pressed || g.buttons[7].pressed; run ||= g.buttons[10].pressed || g.buttons[6].pressed; }
    x += this.xr.x; z += this.xr.z; pad ||= this.xr.held; if (pad && !this.xr.was) this.use = true; this.xr.was = pad;
    const l = Math.hypot(x, z); if (l > 1) { x /= l; z /= l; } this.x = x; this.z = z; this.run = run; this.held = this.down || pad;
  }
  /** Call once a frame after reading. */
  clear() { this.use = false; this.yaw = this.pitch = 0; this.drag = this.stroke = 0; this.pick = 0; }
  get stickAt() { return this.stick; }
}
