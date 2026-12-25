import * as THREE from 'three';

// Words and marks. On a screen they are page elements; in a headset the same words are drawn on a panel that floats ahead of you.
const el = (tag: string, cls = '', text = '') => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
export type Line = { kind: 'say' | 'narr' | 'think'; who?: string; text: string; src?: string };

export class Hud {
  root: HTMLElement; private sub: HTMLElement; private ask: HTMLElement; private bar: HTMLElement; private box: HTMLElement; private dot: HTMLElement; private stick: HTMLElement; subs = true;
  private st: { ask: string; hint: string; line: Line | null; opts: string[]; sel: number } = { ask: '', hint: '', line: null, opts: [], sel: 0 }; private dirty = true;
  panel: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>; private cv = document.createElement('canvas'); private tex: THREE.CanvasTexture; private pickCb: ((i: number) => void) | null = null;
  constructor(parent: HTMLElement) {
    this.root = el('div', 'story world'); this.root.innerHTML = '<div class="layer"></div><div class="dot"></div><div class="stick"><i></i></div><div class="ask" role="status"></div><div class="sub" aria-live="polite"></div><div class="bar"><i></i></div>'; parent.append(this.root);
    const q = (s: string) => this.root.querySelector(s) as HTMLElement; this.sub = q('.sub'); this.ask = q('.ask'); this.bar = q('.bar i'); this.box = q('.layer'); this.dot = q('.dot'); this.stick = q('.stick');
    this.cv.width = 1024; this.cv.height = 640; this.tex = new THREE.CanvasTexture(this.cv); this.tex.colorSpace = THREE.SRGBColorSpace;
    this.panel = new THREE.Mesh(new THREE.PlaneGeometry(1.5, .9375), new THREE.MeshBasicMaterial({ map: this.tex, transparent: true, depthTest: false, toneMapped: false })); this.panel.renderOrder = 999; this.panel.visible = false;
  }
  line(l: Line | null) {
    this.st.line = l; this.dirty = true; if (!l) { this.sub.classList.remove('on'); return; }
    this.sub.className = 'sub on' + (this.subs ? '' : ' off') + (l.kind === 'narr' ? ' narr' : l.kind === 'think' ? ' think' : ''); this.sub.replaceChildren(); if (l.who) this.sub.append(el('b', '', l.who)); this.sub.append(el('span', '', l.text)); if (l.src) this.sub.append(el('cite', '', l.src));
  }
  say(ask = '', hint = '') { if (ask === this.st.ask && hint === this.st.hint) return; this.st.ask = ask; this.st.hint = hint; this.dirty = true; if (!ask) { this.ask.classList.remove('on'); return; } this.ask.replaceChildren(el('span', '', ask)); if (hint) this.ask.append(el('small', '', hint)); this.ask.classList.add('on'); }
  /** Where and when you are, for a few seconds. */
  card(text: string, sub = '') { const c = el('div', 'place'); c.append(el('b', '', text)); if (sub) c.append(el('span', '', sub)); this.root.querySelector('.place')?.remove(); this.root.append(c); requestAnimationFrame(() => c.classList.add('on')); setTimeout(() => c.classList.remove('on'), 5200); setTimeout(() => c.remove(), 6600); }
  progress(v: number) { this.bar.style.width = v * 100 + '%'; }
  aim(on: boolean, near = false) { this.dot.className = 'dot' + (on ? ' on' : '') + (near ? ' near' : ''); }
  thumb(s: { x: number; y: number; nx: number; ny: number } | null) { this.stick.classList.toggle('on', !!s); if (s) { this.stick.style.transform = `translate(${s.x}px,${s.y}px)`; (this.stick.firstChild as HTMLElement).style.transform = `translate(${s.nx * 44}px,${s.ny * 44}px)`; } }
  /** Shows the choices; the director moves the selection and confirms, or the player clicks one. */
  choose(ask: string, opts: string[], cb: (i: number) => void) {
    const p = el('div', 'panel choice'); if (ask) p.append(el('p', '', ask)); opts.forEach((o, i) => { const b = el('button', '', o); b.onclick = () => cb(i); p.append(b); }); this.box.append(p); requestAnimationFrame(() => p.classList.add('on')); this.st.opts = opts; this.st.sel = 0; this.st.ask = ask; this.dirty = true; this.pickCb = cb; this.mark();
    return () => { this.pickCb = null; this.st.opts = []; this.st.ask = ''; this.dirty = true; p.classList.remove('on'); setTimeout(() => p.remove(), 300); };
  }
  private mark() { this.box.querySelectorAll('.choice button').forEach((b, i) => b.classList.toggle('sel', i === this.st.sel)); }
  move(d: number) { const n = this.st.opts.length; if (!n) return; this.st.sel = (this.st.sel + d + n) % n; this.dirty = true; this.mark(); }
  confirm(i = this.st.sel) { if (i < this.st.opts.length) this.pickCb?.(i); }
  get choosing() { return this.st.opts.length > 0; }
  /** Draws the headset panel when something changed. */
  xr(on: boolean) {
    this.panel.visible = on && !!(this.st.line || this.st.ask || this.st.opts.length); if (!on || !this.dirty) return; this.dirty = false; const c = this.cv.getContext('2d')!, W = 1024; c.clearRect(0, 0, W, 640); c.textAlign = 'center'; c.shadowColor = '#000'; c.shadowBlur = 14;
    const wrap = (t: string, y: number, size: number, font: string, col: string) => { c.font = `${font.startsWith('i ') ? 'italic ' : ''}${size}px "Gentium Book Plus",serif`; c.fillStyle = col; let ln = ''; for (const w of t.split(' ')) { if (c.measureText(ln + w).width > W - 90) { c.fillText(ln, W / 2, y); y += size * 1.3; ln = ''; } ln += w + ' '; } c.fillText(ln, W / 2, y); return y + size * 1.35; };
    let y = 60; if (this.st.ask) y = wrap(this.st.ask, y, 46, '', '#fff'); if (this.st.hint) y = wrap(this.st.hint, y, 30, '', '#cbb99f');
    this.st.opts.forEach((o, i) => { c.fillStyle = i === this.st.sel ? '#8e3b2fe8' : '#17100bc0'; c.fillRect(110, y - 38, W - 220, 66); y = wrap(o, y + 6, 36, '', '#fff') + 26; });
    const l = this.st.line; if (l) { y = Math.max(y + 10, 330); if (l.who) y = wrap(l.who, y, 28, '', '#cbb99f'); y = wrap(l.text, y, 40, l.kind === 'think' ? 'i ' : '', '#f3e9d9'); if (l.src) wrap(l.src, y, 26, '', '#cbb99f'); } this.tex.needsUpdate = true;
  }
  remove() { this.root.remove(); this.panel.removeFromParent(); this.tex.dispose(); }
}

/** A soft ring of light in the world: where to go, what to look at, and how far along you are. */
export class Marker {
  sprite: THREE.Sprite; private c = document.createElement('canvas'); private tex: THREE.CanvasTexture; private last = -1; on = false; hide = false; pos = new THREE.Vector3(); p = 0; kind: 'go' | 'do' | 'aim' = 'go'; private a = 0;
  constructor() { this.c.width = this.c.height = 128; this.tex = new THREE.CanvasTexture(this.c); this.sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.tex, transparent: true, depthTest: false, toneMapped: false, sizeAttenuation: true })); this.sprite.renderOrder = 900; this.sprite.visible = false; }
  private draw() { const q = Math.round(this.p * 60) + (this.kind === 'go' ? 1000 : 0); if (q === this.last) return; this.last = q; const c = this.c.getContext('2d')!; c.clearRect(0, 0, 128, 128); c.shadowColor = '#000b'; c.shadowBlur = 8; c.lineWidth = 5; c.strokeStyle = this.kind === 'go' ? '#ffe6b8' : '#ffffffa0'; c.beginPath(); if (this.kind === 'go') { c.arc(64, 52, 26, 0, 7); c.stroke(); c.beginPath(); c.moveTo(50, 92); c.lineTo(64, 106); c.lineTo(78, 92); c.stroke(); } else { c.arc(64, 64, 44, 0, 7); c.stroke(); if (this.p > 0) { c.lineWidth = 11; c.strokeStyle = '#fff'; c.beginPath(); c.arc(64, 64, 44, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * Math.min(1, this.p)); c.stroke(); } } this.tex.needsUpdate = true; }
  update(dt: number, t: number, cam: THREE.Vector3) { this.a += ((this.on && !this.hide ? 1 : 0) - this.a) * Math.min(1, dt * 6); this.sprite.visible = this.a > .01; if (!this.sprite.visible) return; this.draw(); const d = this.pos.distanceTo(cam); this.sprite.position.copy(this.pos); if (this.kind === 'go') this.sprite.position.y += Math.sin(t * 2) * .05; const s = Math.max(this.kind === 'go' ? .3 : .2, d * (this.kind === 'go' ? .05 : .085)); this.sprite.scale.setScalar(s * (1 + Math.sin(t * 3) * .03)); (this.sprite.material as THREE.SpriteMaterial).opacity = this.a * .92; }
}
