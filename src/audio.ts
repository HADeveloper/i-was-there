// Voices, music, places and sounds. One AudioContext, four buses, and music that ducks under speech.

import { small } from './lite';

type Bus = 'voice' | 'music' | 'amb' | 'sfx';
const LEVEL: Record<Bus, number> = { voice: 1, music: 0.5, amb: 0.55, sfx: 0.8 };

type Loop = { id: string; g: GainNode; stop: () => void };

export class Sound {
  ctx: AudioContext; private master: GainNode; private bus = {} as Record<Bus, GainNode>; private duck: GainNode; private hall: ConvolverNode;
  private raw = new Map<string, Promise<ArrayBuffer | null>>(); private kept = new Map<string, Promise<AudioBuffer | null>>(); private away = false; private musicNow: Loop | null = null; private ambNow = new Map<string, Loop>();
  private an: AnalyserNode; private anBuf: Float32Array<ArrayBuffer>; private voiceSrc: AudioBufferSourceNode | null = null; private want = '';
  private _vol = 1;

  constructor() {
    const c = this.ctx = new AudioContext({ latencyHint: 'interactive' });
    const lim = c.createDynamicsCompressor(); lim.threshold.value = -6; lim.ratio.value = 8; lim.connect(c.destination);
    this.master = c.createGain(); this.master.connect(lim); this.duck = c.createGain(); this.duck.connect(this.master);
    for (const b of Object.keys(LEVEL) as Bus[]) { const g = c.createGain(); g.gain.value = LEVEL[b]; g.connect(b === 'music' || b === 'amb' ? this.duck : this.master); this.bus[b] = g; }
    this.an = c.createAnalyser(); this.an.fftSize = 1024; this.anBuf = new Float32Array(1024); this.an.connect(this.bus.voice);
    this.hall = c.createConvolver(); this.hall.buffer = this.impulse(2.8); const hg = c.createGain(); hg.gain.value = .9; this.hall.connect(hg); hg.connect(this.master);
    // Quiet while you are in another app, and back when you return; an iPhone may only allow that at your next touch.
    const back = () => { c.resume().then(() => { this.away = false; }).catch(() => {}); };
    document.addEventListener('visibilitychange', () => { if (!document.hidden) { if (this.away) back(); } else if (this.away || c.state !== 'suspended') { this.away = true; c.suspend().catch(() => {}); } });
    addEventListener('pointerup', () => { if (this.away || (c.state as string) === 'interrupted') back(); }, true);
  }
  private impulse(s: number) {
    const n = Math.floor(this.ctx.sampleRate * s), b = this.ctx.createBuffer(2, n, this.ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) { const d = b.getChannelData(ch); let lp = 0; for (let i = 0; i < n; i++) { const t = i / n; lp += ((Math.random() * 2 - 1) - lp) * (.5 - .4 * t); d[i] = lp * Math.pow(1 - t, 3.2) * .5; } }
    return b;
  }
  unlock() {
    // An iPhone's silent switch mutes web sound unless the page says it is there to be listened to, as a video is.
    const n = navigator as unknown as { audioSession?: { type: string } }; try { if (n.audioSession) n.audioSession.type = 'playback'; } catch { /* older phones */ }
    return this.ctx.resume().catch(() => {});
  }
  set volume(v: number) { this._vol = v; this.master.gain.setTargetAtTime(v, this.ctx.currentTime, .05); }
  get volume() { return this._vol; }

  // Unpacked sound is some twenty times its file, and a phone that runs out of memory drops the page. So only the next few
  // lines are unpacked ahead; a line is let go when it ends, and so is a tune or a place on a phone; a computer keeps those, to start them at once.
  /** Fetches a sound ahead of time. */
  load(url: string): Promise<ArrayBuffer | null> {
    let p = this.raw.get(url);
    if (!p) { p = fetch(url).then(r => { if (!r.ok || !/audio|octet|mpeg/.test(r.headers.get('content-type') || 'audio')) throw 0; return r.arrayBuffer(); }).catch(() => { this.raw.delete(url); return null; }); this.raw.set(url, p); }
    return p;
  }
  private soon = new Map<string, Promise<AudioBuffer | null>>();
  /** Unpacks a line that is about to be spoken, so it starts at once. */
  ready(url: string) { const p = this.soon.get(url) ?? this.unpack(url); this.soon.delete(url); this.soon.set(url, p); for (const k of this.soon.keys()) { if (this.soon.size <= 5) break; this.soon.delete(k); } }
  private open(url: string) { const p = this.soon.get(url); this.soon.delete(url); return p ?? this.unpack(url); }
  private async unpack(url: string, again = true): Promise<AudioBuffer | null> { const b = await this.load(url); this.raw.delete(url); return b && !b.byteLength && again ? this.unpack(url, false) : b && this.ctx.decodeAudioData(b).catch(() => null); }   // unpacking empties the file's copy, so a second asker fetches its own

  /** Speaks a line; resolves when it ends or is stopped. `space` sends it to a large hall (0..1). */
  async voice(url: string, o: { space?: number; many?: boolean; far?: boolean; from?: () => { x: number; y: number; z: number } } = {}): Promise<number> {
    this.want = url; const b = await this.open(url); if (!b || this.want !== url) return 0;
    this.stopVoice(); this.want = url;
    const c = this.ctx, src = c.createBufferSource(); src.buffer = b; const g = c.createGain(); g.gain.value = o.far ? .5 : 1;
    if (o.far) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 1700; src.connect(f); f.connect(g); } else src.connect(g);
    let follow = 0; if (o.from) { const p = c.createPanner(); p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = 2.6; p.rolloffFactor = .55; const mv = () => { const q = o.from!(); p.positionX.value = q.x; p.positionY.value = q.y; p.positionZ.value = q.z; }; mv(); follow = window.setInterval(mv, 60); const m = c.createGain(); m.gain.value = 0; g.connect(this.an); this.an.disconnect(); this.an.connect(m); m.connect(this.bus.voice); g.connect(p); p.connect(this.bus.voice); } else { g.connect(this.an); this.an.disconnect(); this.an.connect(this.bus.voice); }
    src.addEventListener('ended', () => { clearInterval(follow); g.disconnect(); });
    if (o.space || o.far) { const s = c.createGain(); s.gain.value = o.space || .5; g.connect(s); s.connect(this.hall); }
    if (o.many) for (let i = 0; i < 7; i++) { const e = c.createBufferSource(); e.buffer = b; e.playbackRate.value = .93 + i * .023; const eg = c.createGain(), p = c.createStereoPanner(); eg.gain.value = .22; p.pan.value = i / 3 - 1; e.connect(eg); eg.connect(p); p.connect(this.master); p.connect(this.hall); e.start(c.currentTime + .02 + Math.random() * .11); src.addEventListener('ended', () => { try { e.stop(c.currentTime + .6); } catch { /* already over */ } }); }
    this.voiceSrc = src; this.duck.gain.setTargetAtTime(.42, c.currentTime, .12); src.start();
    return new Promise(res => { src.onended = () => { if (this.voiceSrc === src) { this.voiceSrc = null; this.duck.gain.setTargetAtTime(1, c.currentTime, .5); } res(b.duration); }; });
  }
  stopVoice() { this.want = ''; const s = this.voiceSrc; this.voiceSrc = null; if (s) { try { s.stop(); } catch { /* not started */ } this.duck.gain.setTargetAtTime(1, this.ctx.currentTime, .4); } }
  /** Where you are and which way you face, for voices that come from someone. */
  listen(p: { x: number; y: number; z: number }, f: { x: number; y: number; z: number }) { const l = this.ctx.listener, t = this.ctx.currentTime; if (!l.positionX) { l.setPosition(p.x, p.y, p.z); l.setOrientation(f.x, f.y, f.z, 0, 1, 0); return; } l.positionX.setTargetAtTime(p.x, t, .03); l.positionY.setTargetAtTime(p.y, t, .03); l.positionZ.setTargetAtTime(p.z, t, .03); l.forwardX.setTargetAtTime(f.x, t, .03); l.forwardY.setTargetAtTime(f.y, t, .03); l.forwardZ.setTargetAtTime(f.z, t, .03); }
  /** How open the speaker's mouth is, from the sound itself. */
  mouth() { if (!this.voiceSrc) return 0; this.an.getFloatTimeDomainData(this.anBuf); let s = 0; for (const v of this.anBuf) s += v * v; return Math.min(1, Math.max(0, Math.sqrt(s / this.anBuf.length) * 6.5 - .06)); }

  /** Unpacks a sound once and keeps it. */
  private async hold(url: string) { let p = this.kept.get(url); if (!p) this.kept.set(url, p = this.open(url)); const b = await p; if (!b) this.kept.delete(url); return b; }
  async sfx(id: string, gain = 1, rate = 1) {
    const url = `audio/sfx/${id}.mp3`; const b = await this.hold(url); if (!b) return; const s = this.ctx.createBufferSource(); s.buffer = b; s.playbackRate.value = rate * (.97 + Math.random() * .06);
    const g = this.ctx.createGain(); g.gain.value = gain; s.connect(g); g.connect(this.bus.sfx); s.start(); return b.duration;
  }
  /** A bed that loops without a seam: each pass overlaps the last by `x` seconds. */
  private async loop(url: string, id: string, bus: Bus, gain: number, fade: number): Promise<Loop | null> {
    const b = await (small ? this.open(url) : this.hold(url)); if (!b) return null; const c = this.ctx, g = c.createGain(); g.gain.value = 0; g.connect(this.bus[bus]); g.gain.setTargetAtTime(gain, c.currentTime, fade);
    const x = Math.min(3, b.duration / 4); let next = c.currentTime + .03, on = true, first = true; const live = new Set<AudioBufferSourceNode>();
    const tick = () => { if (!on) return; while (next < c.currentTime + 2) { const s = c.createBufferSource(), e = c.createGain(); s.buffer = b; s.connect(e); e.connect(g); e.gain.setValueAtTime(first ? 1 : 0, next); e.gain.linearRampToValueAtTime(1, next + (first ? .01 : x)); e.gain.setValueAtTime(1, next + b.duration - x); e.gain.linearRampToValueAtTime(0, next + b.duration); s.start(next); live.add(s); s.onended = () => live.delete(s); next += b.duration - x; first = false; } };
    tick(); const h = setInterval(tick, 500);
    return { id, g, stop: () => { on = false; clearInterval(h); g.gain.setTargetAtTime(0, c.currentTime, fade); setTimeout(() => { live.forEach(s => { try { s.stop(); } catch { /* done */ } }); g.disconnect(); }, fade * 5000 + 200); } };
  }
  /** A page turning into somewhere else: leaves running faster and faster, the air drawn in, then nothing at all. */
  turn() {
    const c = this.ctx, t = c.currentTime, n = Math.floor(c.sampleRate * 1.7), b = c.createBuffer(1, n, c.sampleRate), d = b.getChannelData(0); let k = .07, next = .02; for (let i = 0; i < n; i++) { const s = i / c.sampleRate; if (s > next + .045) { next += k; k = Math.max(.026, k * .93); } const u = s - next; d[i] = (Math.random() * 2 - 1) * ((u > 0 && u < .045 ? Math.exp(-u * 70) * .55 : 0) + .5 * (s / 1.5) ** 3) * (s < 1.5 ? 1 : Math.max(0, 1 - (s - 1.5) / .06)); }
    const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = b; f.type = 'bandpass'; f.Q.value = .5; f.frequency.setValueAtTime(3200, t); f.frequency.exponentialRampToValueAtTime(700, t + 1.45); g.gain.value = .55; s.connect(f); f.connect(g); g.connect(this.bus.sfx); s.start();
    const o = c.createOscillator(), h = c.createGain(); o.frequency.setValueAtTime(46, t); o.frequency.exponentialRampToValueAtTime(110, t + 1.5); h.gain.setValueAtTime(0, t); h.gain.linearRampToValueAtTime(.32, t + 1.4); h.gain.linearRampToValueAtTime(0, t + 1.54); o.connect(h); h.connect(this.bus.sfx); o.start(); o.stop(t + 1.6);
  }
  private musicWant = '';
  async music(id: string, fade = 1) {
    if (this.musicWant === id) return; this.musicWant = id; this.musicNow?.stop(); this.musicNow = null; if (id === 'none' || !id) return;
    const l = await this.loop(`audio/music/${id}.mp3`, id, 'music', 1, fade); if (this.musicWant !== id) l?.stop(); else this.musicNow = l;
  }
  private ambWant = new Set<string>();
  ambience(ids: string[] | undefined) {
    if (!ids) return; this.ambWant = new Set(ids); for (const [k, l] of this.ambNow) if (!this.ambWant.has(k)) { l.stop(); this.ambNow.delete(k); }
    for (const id of ids) if (!this.ambNow.has(id)) this.loop(`audio/amb/${id}.mp3`, id, 'amb', 1, .7).then(l => { if (!l) return; if (!this.ambWant.has(id) || this.ambNow.has(id)) l.stop(); else this.ambNow.set(id, l); });
  }
  hush() { this.stopVoice(); this.music('none'); this.ambience([]); }
}
