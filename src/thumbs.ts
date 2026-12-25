// Touch controls: a joystick that starts where your left thumb lands and drags along with it, the right half turns your head,
// a round button jumps, a second one appears when there is something to do, and a quick still tap does whichever of the two fits.

const DEAD = .12, STILL = 14, QUICK = 280;
type Finger = { kind: 'stick' | 'look' | 'more'; x: number; y: number; x0: number; y0: number; t: number; far: number };
export class Thumbs {
  x = 0; z = 0; yaw = 0; pitch = 0; act = false; jump = false; held = false; drag = 0; stroke = 0; tap: { x: number; y: number } | null = null;
  /** Radians turned by a swipe as long as the screen's short side. */
  scale = 1; private F = new Map<number, Finger>(); private o = { x: 0, y: 0 }; private R = 60; private word = ''; private hold = 0;
  private root = document.createElement('div'); private stick: HTMLElement; private knob: HTMLElement; private bJump: HTMLElement; private bAct: HTMLElement; private ab: AbortController | null = null; private shown = false;
  constructor(private el: HTMLElement, private jumps = true) {
    this.root.className = 'thumbs'; this.root.hidden = true; this.root.innerHTML = '<div class="stick"><i></i></div><button class="act" tabindex="-1" hidden></button><button class="jump" tabindex="-1" aria-label="Jump"><svg viewBox="0 0 24 24"><path d="M6 15l6-7 6 7"/></svg></button>';
    const q = (s: string) => this.root.querySelector(s) as HTMLElement; this.stick = q('.stick'); this.knob = q('i'); this.bJump = q('.jump'); this.bAct = q('.act'); if (!jumps) this.bJump.remove(); document.getElementById('ui')!.prepend(this.root);
  }
  start() {
    if (this.ab) return; this.ab = new AbortController(); const o = { signal: this.ab.signal }, el = this.el; el.style.touchAction = 'none'; this.shown = matchMedia('(pointer:coarse)').matches; this.lay(); addEventListener('resize', () => this.lay(), o); addEventListener('blur', () => this.drop(), o); addEventListener('contextmenu', e => { if (this.shown) e.preventDefault(); }, o);
    el.addEventListener('pointerdown', e => {
      if (e.pointerType !== 'touch') return; if (!this.shown) { this.shown = true; this.lay(); } try { el.setPointerCapture(e.pointerId); } catch { /* synthetic */ } const has = (k: string) => [...this.F.values()].some(f => f.kind === k), left = e.clientX < innerWidth * .5, x = e.clientX, y = e.clientY;
      const kind = left && !has('stick') ? 'stick' : !left && !has('look') ? 'look' : 'more'; this.F.set(e.pointerId, { kind, x, y, x0: x, y0: y, t: performance.now(), far: 0 }); if (kind === 'stick') { this.o = { x, y }; this.draw(); }
    }, o);
    el.addEventListener('pointermove', e => { const f = this.F.get(e.pointerId); if (!f) return; const dx = e.clientX - f.x, dy = e.clientY - f.y; f.x = e.clientX; f.y = e.clientY; f.far = Math.max(f.far, Math.hypot(f.x - f.x0, f.y - f.y0)); if (f.kind === 'stick') this.push(f); else if (f.kind === 'look') this.turn(dx, dy); }, o);
    const up = (e: PointerEvent) => { const f = this.F.get(e.pointerId); if (!f) return; this.F.delete(e.pointerId); if (f.kind === 'stick') { this.x = this.z = 0; this.draw(); } if (e.type === 'pointerup' && f.far < STILL && performance.now() - f.t < QUICK) { this.tap = { x: f.x, y: f.y }; if (this.jumps) { if (this.word) this.act = true; else this.jump = true; } } };
    el.addEventListener('pointerup', up, o); el.addEventListener('pointercancel', up, o);
    // The buttons. A finger held on the action button can also pull and rub.
    this.bJump.addEventListener('pointerdown', e => { e.preventDefault(); this.jump = true; this.press(this.bJump, true); }, o); for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) this.bJump.addEventListener(t, () => this.press(this.bJump, false), o);
    let ax = 0, ay = 0; this.bAct.addEventListener('pointerdown', e => { e.preventDefault(); this.act = true; this.hold = 1; ax = e.clientX; ay = e.clientY; try { this.bAct.setPointerCapture(e.pointerId); } catch { /* synthetic */ } this.press(this.bAct, true); }, o);
    this.bAct.addEventListener('pointermove', e => { if (!this.hold) return; this.drag += (e.clientY - ay) / innerHeight; this.stroke += Math.hypot(e.clientX - ax, e.clientY - ay) / innerHeight; ax = e.clientX; ay = e.clientY; }, o); for (const t of ['pointerup', 'pointercancel']) this.bAct.addEventListener(t, () => { this.hold = 0; this.press(this.bAct, false); }, o);
  }
  stop() { this.ab?.abort(); this.ab = null; this.drop(); this.clear(); this.root.hidden = true; }
  /** Names the action button; an empty word hides it, and then a tap jumps. */
  say(word: string) { if (word === this.word) return; this.word = word; if (word) this.bAct.textContent = word; if (!this.hold) this.bAct.hidden = !word; else if (!word) { this.hold = 0; this.bAct.hidden = true; this.press(this.bAct, false); } }
  read() { let look = false; for (const f of this.F.values()) look ||= f.kind === 'look'; this.held = look || this.hold > 0; }
  clear() { this.yaw = this.pitch = 0; this.act = this.jump = false; this.drag = this.stroke = 0; this.tap = null; }
  get on() { return this.shown; }
  get busy() { return this.F.size > 0; }
  hide(v: boolean) { this.root.hidden = v || !this.shown || !this.ab; }
  private press(b: HTMLElement, v: boolean) { b.classList.toggle('on', v); }
  private drop() { this.F.clear(); this.hold = 0; this.x = this.z = 0; this.held = false; this.press(this.bAct, false); this.press(this.bJump, false); this.draw(); }
  private turn(dx: number, dy: number) { const k = 3.4 * this.scale / Math.min(innerWidth, innerHeight); this.yaw -= dx * k; this.pitch -= dy * k; this.drag += dy / innerHeight; this.stroke += Math.hypot(dx, dy) / innerHeight; }
  private push(f: Finger) { let dx = f.x - this.o.x, dy = f.y - this.o.y; const d = Math.hypot(dx, dy), R = this.R; if (d > R) { this.o = { x: f.x - dx / d * R, y: f.y - dy / d * R }; dx = dx / d * R; dy = dy / d * R; } const m = Math.hypot(dx, dy) / R; this.x = m > DEAD ? dx / R : 0; this.z = m > DEAD ? dy / R : 0; this.draw(dx, dy); }
  private lay() { const u = Math.max(.56, Math.min(.9, Math.min(innerWidth, innerHeight) / 720)); this.R = 110 * u; this.root.style.setProperty('--u', u + 'px'); this.root.hidden = !this.shown; this.draw(); }
  private draw(kx = 0, ky = 0) { const on = [...this.F.values()].some(f => f.kind === 'stick'); this.stick.classList.toggle('on', on); this.stick.style.transform = on ? `translate(${this.o.x}px,${this.o.y}px)` : ''; this.stick.classList.toggle('rest', !on); this.knob.style.transform = `translate(${kx}px,${ky}px)`; }
}
