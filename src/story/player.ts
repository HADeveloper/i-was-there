import type { Sound } from '../audio';
import type { Stage } from './stage';
import type { Beat, Spot, Story } from './types';

// Plays a story's beats: pictures, voices, choices, and what your hands do.

export type Settings = { subs: boolean; motion: boolean; assist: boolean; vol: number; look?: number };
const $ = <T extends HTMLElement>(s: string, r: ParentNode = document) => r.querySelector(s) as T;
const el = (tag: string, cls = '', text = '') => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
class Stop extends Error {}

const HINT: Record<string, [string, string]> = {
  hold: ['Press and hold', 'Hold Space'], pour: ['Press and hold to pour', 'Hold Space'], blow: ['Press and hold to blow', 'Hold Space'],
  pull: ['Drag down, hand over hand', 'Press ↓ again and again'], rub: ['Drag back and forth across it', 'Press the arrow keys'],
  strike: ['Press once, sharply', 'Press Space'], steady: ['Keep the ring on it', 'Arrow keys, or hold Space'], row: ['Press in rhythm', 'Press Space in rhythm'], give: ['Drag it to them', 'Press Space']
};

export class Player {
  private stopped = false; private skipLine: (() => void) | null = null; private clean: (() => void)[] = []; private key = 0; private total = 1; private paused = false;
  private ui: HTMLElement; private sub: HTMLElement; private ask: HTMLElement; private layer: HTMLElement; private bar: HTMLElement; private last = '';

  constructor(private S: Story, private stage: Stage, private snd: Sound, private set: Settings, root: HTMLElement) {
    this.ui = el('div', 'story'); this.ui.innerHTML = '<div class="layer"></div><div class="ask" role="status"></div><div class="sub" aria-live="polite"></div><div class="bar"><i></i></div>';
    root.append(this.ui); this.sub = $('.sub', this.ui); this.ask = $('.ask', this.ui); this.layer = $('.layer', this.ui); this.bar = $('.bar i', this.ui);
    const adv = (e: Event) => { if (this.paused || this.stopped) return; if (e instanceof KeyboardEvent && !['Space', 'Enter', 'ArrowRight'].includes(e.code)) return; if ((e.target as HTMLElement).closest?.('button,.panel')) return; this.skipLine?.(); };
    addEventListener('keydown', adv); this.ui.addEventListener('pointerup', adv); this.clean.push(() => removeEventListener('keydown', adv));
    this.total = S.beats.length;
  }
  stop() { this.stopped = true; this.snd.stopVoice(); this.skipLine?.(); this.clean.forEach(f => f()); this.ui.remove(); this.cancel?.(); }
  pause(p: boolean) { this.paused = p; if (p) this.snd.ctx.suspend(); else this.snd.ctx.resume(); }
  private cancel: (() => void) | null = null;
  private guard() { if (this.stopped) throw new Stop(); }
  private async until<T>(p: (ok: (v: T) => void) => void): Promise<T> { return new Promise<T>((ok, no) => { this.cancel = () => no(new Stop()); p(ok); }).finally(() => { this.cancel = null; }); }
  private sleep(s: number) { return this.until<void>(ok => { let t = 0, last = performance.now(); const f = () => { const n = performance.now(); if (!this.paused) t += (n - last) / 1000; last = n; if (t >= s) ok(); else setTimeout(f, 30); }; f(); }); }

  /** Runs from beat `from`; `mark` is called as each top-level beat starts so a story can be resumed. */
  async run(from = 0, mark?: (i: number) => void): Promise<boolean> {
    try {
      let shot = '', mus = this.S.music || 'none';
      for (let i = 0; i < from; i++) { const b = this.S.beats[i]; if (b.to && (b.t === 'shot' || b.t === 'act' || b.t === 'walk')) shot = b.to; if (b.t === 'music') mus = b.id!; }
      this.snd.music(mus); if (shot) { this.snd.ambience(this.S.shots[shot].amb); await this.stage.show(shot, 'fade'); }
      for (let i = from; i < this.S.beats.length; i++) { this.guard(); mark?.(i); this.bar.style.width = (100 * i / this.total) + '%'; this.preload(i); await this.beat(this.S.beats[i]); }
      this.bar.style.width = '100%'; return true;
    } catch (e) { if (e instanceof Stop) return false; throw e; }
  }
  private preload(i: number) {
    const ks = new Set<string>(); let seen = 0;
    const eat = (bs: Beat[]) => bs.forEach(b => { if (seen > 26) return; seen++; if (b.shot) ks.add(b.shot); if (b.to) ks.add(b.to); if (b.a) this.snd.load(b.a); b.options?.forEach(o => eat(o.beats)); b.spots?.forEach(s => eat(s.beats || [])); });
    eat(this.S.beats.slice(i, i + 16)); const some = [...ks].slice(0, 5); some.forEach(k => this.stage.tex(k).catch(() => {})); this.stage.keep(new Set(some));
  }
  private async all(bs?: Beat[]) { for (const b of bs || []) { this.guard(); await this.beat(b); } }
  private async go(k: string, how = 'cut') {
    if (how === 'walk') for (let i = 0; i < 4; i++) setTimeout(() => !this.stopped && this.snd.sfx('footstep', .5, .95 + Math.random() * .1), i * 420);
    if (this.S.shots[k].amb) this.snd.ambience(this.S.shots[k].amb); await this.stage.show(k, how);
  }

  private async beat(b: Beat): Promise<void> {
    switch (b.t) {
      case 'shot': await this.go(b.to!, b.how || 'cut'); await this.sleep(b.how === 'cut' || !b.how ? .15 : .7); return;
      case 'say': case 'narr': case 'think': return this.line(b);
      case 'wait': return this.sleep(b.s || 1);
      case 'music': this.snd.music(b.id!, b.id === 'none' ? .5 : 1); return;
      case 'sfx': this.snd.sfx(b.id!); if (/fall|thunder|shout|crash|splash_man|giant/.test(b.id!)) this.stage.jolt(b.id === 'wall_fall' ? 1.6 : .8); return;
      case 'fx': this.stage.setFx(b.set || []); return;
      case 'choice': return this.choice(b);
      case 'look': return this.look(b);
      case 'walk': { await this.spots(b.ask!, [{ id: 'go', at: b.at!, xy: b.xy, r: b.r }], 1, true); await this.go(b.to!, 'walk'); await this.sleep(.9); return; }
      case 'act': return this.act(b);
    }
  }

  private async line(b: Beat) {
    const you = b.t === 'think' || b.who === 'you', narr = b.t === 'narr';
    if (b.shot && b.shot !== this.stage.current) { this.last ||= this.stage.current; await this.go(b.shot, 'cut'); }
    else if (!b.shot && b.t === 'say' && this.stage.current && this.S.shots[this.stage.current]?.talk && this.S.shots[this.stage.current].talk !== b.who && this.last) { await this.go(this.last, 'cut'); }
    if (b.shot === undefined && this.stage.current === this.last) this.last = '';
    this.sub.className = 'sub on' + (this.set.subs ? '' : ' off') + (narr ? ' narr' : you && b.t === 'think' ? ' think' : ''); this.sub.replaceChildren();
    if (!narr && b.t !== 'think') this.sub.append(el('b', '', this.S.cast[b.who!]?.name || ''));
    this.sub.append(el('span', '', b.text)); if (b.src) this.sub.append(el('cite', '', b.src));
    const talking = this.S.shots[this.stage.current]?.talk === b.who && b.t === 'say';
    const tick = setInterval(() => { this.stage.open = talking ? this.snd.mouth() : 0; }, 16);
    const big = ['glory', 'host', 'tomb', 'great_hall'].some(k => this.S.shots[this.stage.current]?.amb?.includes(k)), t0 = performance.now(), min = 900 + (b.text || '').length * 48;
    try {
      await this.until<void>(ok => { this.skipLine = () => { if (performance.now() - t0 > 250) { this.snd.stopVoice(); ok(); } };
        const v = b.a ? this.snd.voice(b.a, { space: big && !you && !narr ? .5 : 0, many: b.many, far: b.mood === 'far' }) : Promise.resolve(0);
        v.then(async d => { if (this.stopped) return; if (!d) await this.sleepRaw(Math.max(0, min - (performance.now() - t0)) / 1000); else await this.sleepRaw(.28); ok(); }); });
    } finally { clearInterval(tick); this.stage.open = 0; this.skipLine = null; this.sub.classList.remove('on'); }
    this.guard();
  }
  private sleepRaw(s: number) { return new Promise<void>(r => { let t = 0, last = performance.now(); const f = () => { const n = performance.now(); if (!this.paused) t += (n - last) / 1000; last = n; if (t >= s || this.stopped) r(); else setTimeout(f, 30); }; f(); }); }

  private say(t: string, h = '') { this.ask.replaceChildren(el('span', '', t)); if (h) this.ask.append(el('small', '', h)); this.ask.classList.add('on'); }
  private unsay() { this.ask.classList.remove('on'); }

  private async choice(b: Beat) {
    const p = el('div', 'panel choice'); if (b.ask) p.append(el('p', '', b.ask)); const bs = b.options!.map((o, i) => { const e = el('button', '', o.text) as HTMLButtonElement; e.dataset.i = '' + i; p.append(e); return e; });
    this.layer.append(p); requestAnimationFrame(() => p.classList.add('on')); setTimeout(() => bs[0].focus({ preventScroll: true }), 350);
    const i = await this.until<number>(ok => { bs.forEach((e, i) => e.onclick = () => ok(i)); p.onkeydown = e => { const n = +e.key; if (n >= 1 && n <= bs.length) ok(n - 1); const c = bs.indexOf(document.activeElement as HTMLButtonElement); if (e.code === 'ArrowDown') bs[(c + 1) % bs.length].focus(); if (e.code === 'ArrowUp') bs[(c - 1 + bs.length) % bs.length].focus(); }; });
    p.classList.remove('on'); setTimeout(() => p.remove(), 300); await this.all(b.options![i].beats);
  }

  /** Marks on the picture that follow the camera. Resolves with the one chosen. */
  private async spots(ask: string, ss: Spot[], need: number, walk = false, each?: (s: Spot) => Promise<void>) {
    const left = new Set(ss); let done = 0; const base = this.stage.current;
    while (done < need && left.size) {
      this.say(ask, need > 1 ? `${done} of ${need}` : '');
      const bs = [...left].map(s => { const e = el('button', 'spot' + (walk ? ' walk' : '')); e.setAttribute('aria-label', s.at); e.innerHTML = '<i></i>'; this.layer.append(e); return [s, e] as const; });
      let raf = 0; const t0 = performance.now(); const place = () => { raf = requestAnimationFrame(place); const slow = this.set.assist ? 0 : 5; for (const [s, e] of bs) { const [x, y] = this.stage.toScreen(...(s.xy || [.5, .5])); e.style.transform = `translate(${x}px,${y}px)`; e.classList.toggle('show', (performance.now() - t0) / 1000 > (walk ? .3 : slow)); } };
      place(); const kd = (e: KeyboardEvent) => { if (e.code === 'Space' || e.code === 'Enter') { if (document.activeElement?.classList.contains('spot')) return; bs[0][1].focus(); } }; addEventListener('keydown', kd);
      const s = await this.until<Spot>(ok => bs.forEach(([s, e]) => e.onclick = () => ok(s))).finally(() => { cancelAnimationFrame(raf); removeEventListener('keydown', kd); bs.forEach(([, e]) => e.remove()); });
      left.delete(s); done++; this.unsay(); this.stage.lean(s.xy || null, walk ? .6 : 1);
      if (each) { await each(s); if (this.stage.current !== base && left.size && done < need) await this.go(base, 'cut'); }
      if (!walk) this.stage.lean(null);
    }
  }
  private look(b: Beat) { return this.spots(b.ask!, b.spots!, b.need || b.spots!.length, false, async s => { this.snd.sfx('ui_find', .5); if (s.text) await this.line({ t: 'think', text: s.text }); await this.all(s.beats); }); }

  // Hands ------------------------------------------------------------------------------------------------------
  private async act(b: Beat) {
    const k = b.kind!, touch = matchMedia('(pointer:coarse)').matches, xy = b.xy || [.5, .55] as [number, number], to = b.to, sfx = (g = 1, r = 1) => b.sfx && this.snd.sfx(b.sfx, g, r);
    const same = !!to && (this.S.shots[to].from === this.stage.current || this.S.shots[this.stage.current]?.from === to);  // the same view, changed
    if (same) await this.stage.pair(to!, k === 'rub');
    this.say(b.ask!, HINT[k]?.[touch ? 0 : 0] + (touch ? '' : ` · ${HINT[k]?.[1]}`)); this.stage.lean(xy, .5);
    const n = b.n || { pull: 4, row: 8, strike: 1, give: 3 }[k as 'pull'] || 1, secs = b.s || 3.2;
    const ring = el('div', 'ring ' + k); ring.innerHTML = '<svg viewBox="-50 -50 100 100"><circle r="42"/><circle r="42" class="p" pathLength="1"/></svg><i></i>'; this.layer.append(ring);
    let p = 0, down = false, x = innerWidth / 2, y = innerHeight / 2, px = x, py = y, count = 0, acc = 0, lastHit = 0, sound: number | undefined, raf = 0, ax = 0, ay = 0; const held = new Set<string>();
    const show = () => { ring.style.setProperty('--p', '' + Math.min(1, p)); if (same && k !== 'rub') this.stage.mix(k === 'strike' ? (p >= 1 ? 1 : p * .25) : Math.min(1, p)); };
    const hit = () => { count++; p = count / n; lastHit = performance.now(); ring.classList.remove('hit'); void ring.offsetWidth; ring.classList.add('hit'); sfx(1, .94 + Math.random() * .12); if (k === 'row') this.stage.walkBob(); if (k === 'pull') this.stage.jolt(.18); if (k === 'strike') this.stage.jolt(.5); navigator.vibrate?.(k === 'strike' ? 40 : 15); show(); };
    const pd = (e: PointerEvent) => { if (this.paused || (e.target as HTMLElement).closest('.hud,.panel')) return; down = true; x = px = e.clientX; y = py = e.clientY; if (k === 'strike' || k === 'row') { if (performance.now() - lastHit > 160 && count < n) hit(); } if (k === 'give') { const [sx, sy] = [innerWidth / 2, innerHeight * .86]; if (Math.hypot(x - sx, y - sy) > 150) { ax = 0; } } };
    const pm = (e: PointerEvent) => { x = e.clientX; y = e.clientY; if (!down) return; const dy = y - py, d = Math.hypot(x - px, dy); if (k === 'pull') { if (dy > 0) acc += dy; if (acc > innerHeight * .16 && count < n) { acc = 0; hit(); } } if (k === 'rub') rub(x, y, d); px = x; py = y; };
    const pu = () => { if (k === 'give' && down) { const [tx, ty] = target(count); if (Math.hypot(x - tx, y - ty) < Math.max(90, innerWidth * .11) && count < n) hit(); } down = false; if (k === 'pull') acc = 0; };
    let lastRub = 0; const rub = (sx: number, sy: number, d: number) => { const [u, v] = this.stage.toPicture(sx, sy), near = Math.hypot((u - xy[0]) * 1.4, v - xy[1]) < .42; if (!near) return; p += d / (innerWidth * 2.6); this.stage.paint(u, v, .1 + p * .05); if (performance.now() - lastRub > 420) { lastRub = performance.now(); sfx(.8, .9 + Math.random() * .2); this.stage.jolt(.12); } show(); };
    const target = (i: number): [number, number] => { const sp = b.spots?.[i % (b.spots.length || 1)]; if (sp?.xy) return this.stage.toScreen(...sp.xy); const off = [[0, 0], [-.2, .03], [.2, .02], [-.1, -.03], [.11, -.03]][i % 5]; return this.stage.toScreen(Math.min(.9, Math.max(.1, xy[0] + off[0])), xy[1] + off[1]); };
    const kd = (e: KeyboardEvent) => { if (this.paused) return; const a = ['Space', 'Enter', 'ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight'].includes(e.code); if (!a) return; e.preventDefault(); held.add(e.code); if (e.repeat) return;
      if ((k === 'strike' || k === 'row' || k === 'give' || (k === 'pull' && e.code !== 'ArrowUp')) && count < n && performance.now() - lastHit > 140) hit(); if (k === 'rub') { const a2 = Math.random() * 6.28, r = Math.random() * .16; const [sx, sy] = this.stage.toScreen(xy[0] + Math.cos(a2) * r, xy[1] + Math.sin(a2) * r); rub(sx, sy, innerWidth * .22); } };
    const ku = (e: KeyboardEvent) => held.delete(e.code);
    addEventListener('pointerdown', pd); addEventListener('pointermove', pm); addEventListener('pointerup', pu); addEventListener('pointercancel', pu); addEventListener('keydown', kd); addEventListener('keyup', ku);
    let cx = innerWidth / 2, cy = innerHeight / 2;
    try {
      await this.until<void>(ok => { let last = performance.now(); const f = () => { raf = requestAnimationFrame(f); const now = performance.now(), dt = Math.min(.05, (now - last) / 1000); last = now; if (this.paused) return;
        const [tx, ty] = k === 'give' ? target(count) : this.stage.toScreen(...xy), press = down || held.has('Space') || held.has('Enter');
        if (k === 'hold' || k === 'pour' || k === 'blow') { if (press) { p += dt / secs; if (!sound) { sfx(); sound = window.setInterval(() => sfx(.8), 2600); } } else { p = Math.max(0, p - dt / secs * .35); if (sound) { clearInterval(sound); sound = undefined; } } if (k === 'blow' && press) this.stage.jolt(.2); show(); }
        if (k === 'steady') { const v = 520 * dt; if (held.size) { if (held.has('Space')) { cx += (tx - cx) * dt * 3; cy += (ty - cy) * dt * 3; } cx += ((held.has('ArrowRight') ? 1 : 0) - (held.has('ArrowLeft') ? 1 : 0)) * v; cy += ((held.has('ArrowDown') ? 1 : 0) - (held.has('ArrowUp') ? 1 : 0)) * v; } else if (x !== px || y !== py || touch || down) { cx += (x - cx) * dt * 9; cy += (y - cy) * dt * 9; }
          const T = now / 1000, dr = (1 - p) * (this.set.assist ? 14 : 34); cx += Math.sin(T * 1.7) * dr * dt * 3; cy += Math.cos(T * 1.3) * dr * dt * 3; px = x + 1e-3; ax = tx; ay = ty;
          const near = Math.hypot(cx - tx, cy - ty) < Math.min(innerWidth, innerHeight) * (this.set.assist ? .2 : .14); ring.classList.toggle('near', near); p = near ? p + dt / secs : Math.max(0, p - dt / secs * .3); ring.style.transform = `translate(${cx}px,${cy}px)`; show(); }
        else if (k === 'give') { const o = $('i', ring); ring.style.transform = `translate(${tx}px,${ty}px)`; o.style.transform = `translate(${(down ? x : innerWidth / 2) - tx}px,${(down ? y : innerHeight * .86) - ty}px)`; }
        else ring.style.transform = `translate(${tx}px,${ty}px)`;
        if (p >= 1) { cancelAnimationFrame(raf); ok(); } }; f(); });
    } finally {
      cancelAnimationFrame(raf); if (sound) clearInterval(sound); removeEventListener('pointerdown', pd); removeEventListener('pointermove', pm); removeEventListener('pointerup', pu); removeEventListener('pointercancel', pu); removeEventListener('keydown', kd); removeEventListener('keyup', ku);
      ring.classList.add('done'); setTimeout(() => ring.remove(), 400); this.unsay();
    }
    void ax; void ay;
    if (to) {
      if (same) { const s0 = k === 'rub' ? 0 : 1; for (let i = 1; i <= 14; i++) { if (k === 'rub') this.stage.paintAll(.12); else this.stage.mix(s0); await this.sleep(.025); } if (this.S.shots[to].amb) this.snd.ambience(this.S.shots[to].amb); await this.stage.show(to, 'keep'); }
      else await this.go(to, k === 'row' ? 'walk' : 'fade');
    }
    this.stage.lean(null); await this.sleep(.45);
  }
}
