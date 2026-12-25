/** The people of the library. Before a book they bring you a trouble of their own; afterwards you come home to them. Heard more than seen: a picture of what lies on the table, their voices, and what you say. */
import type { Sound } from './audio';
import type { Settings } from './story/player';
type Line = { t: 'say' | 'wait' | 'sfx' | 'choice' | 'sign'; who?: string; text?: string; v?: string; s?: number; id?: string; options?: { text: string; beats?: Line[] }[] };
type Frame = { cast: Record<string, string>; scenes: Record<string, { pic: string; beats: Line[] }> };
let data: Promise<Frame> | null = null;
const el = (tag: string, cls = '', text = '') => { const e = document.createElement(tag); e.className = cls; e.textContent = text; return e; };
export const home = { on: false, skip: () => {} };
export const frame = () => data ??= fetch('frame/frame.json').then(r => { if (!r.ok) throw new Error('no frame'); return r.json() as Promise<Frame>; }).catch(e => { data = null; throw e; });
/** Plays one scene. Resolves when it is over or skipped; a scene that can't be fetched is simply not played. `name` and `sign`: the register. */
export async function scene(id: string, ui: HTMLElement, snd: Sound, set: Settings, sign?: { name: string; keep: (n: string) => void }): Promise<boolean> {
  const F = await frame().catch(() => null), S = F?.scenes[id]; if (!F || !S || home.on) return false;
  const box = el('div', 'home panel'), pic = new Image(), sub = el('div', 'sub'), skip = el('button', 'skip', 'Skip') as HTMLButtonElement; pic.alt = ''; pic.decoding = 'async'; pic.onerror = () => { pic.hidden = true; }; pic.src = `frame/${S.pic}.webp`; if (!set.motion) pic.className = 'still'; box.append(pic, sub, skip); ui.append(box); requestAnimationFrame(() => box.classList.add('on'));
  let over = false, next = () => {}; home.on = true; const end = () => { over = true; snd.stopVoice(); next(); }; home.skip = end; skip.onclick = e => { e.stopPropagation(); end(); };
  box.onclick = e => { if (!(e.target as HTMLElement).closest('button,form')) { snd.stopVoice(); next(); } };
  const until = (p: Promise<unknown>) => new Promise<void>(ok => { next = ok; p.then(() => ok(), () => ok()); }), rest = (s: number) => new Promise<void>(ok => setTimeout(ok, s * 1000));
  snd.ambience(['library', 'rain_hush']); snd.music('library');
  const run = async (bs: Line[]): Promise<void> => {
    for (const b of bs) {
      if (over) return;
      if (b.t === 'wait') await until(rest(b.s ?? 1));
      else if (b.t === 'sfx') void snd.sfx(b.id!, .5);
      else if (b.t === 'say') {
        if (set.subs) sub.replaceChildren(el('b', '', F.cast[b.who!]), el('span', '', b.text)); sub.classList.add('on'); const least = rest(b.v ? .35 : 1.2 + b.text!.length * .055);
        await until((async () => { const len = b.v ? await snd.voice(`frame/v/${b.v}.mp3`) : 0; await (len ? least : rest(1.2 + b.text!.length * .055)); await rest(.28); })()); sub.classList.remove('on');
      } else if (b.t === 'choice') {
        const c = el('div', 'panel choice'), bt = b.options!.map(o => { const x = el('button', '', o.text) as HTMLButtonElement; c.append(x); return x; }); box.append(c); requestAnimationFrame(() => c.classList.add('on')); bt[0].focus({ preventScroll: true });
        let got = -1; await new Promise<void>(ok => { bt.forEach((x, i) => x.onclick = () => { got = i; ok(); }); const was = home.skip; home.skip = () => { was(); ok(); }; skip.addEventListener('click', () => ok(), { once: true }); }); c.classList.remove('on'); setTimeout(() => c.remove(), 300); if (got >= 0) await run(b.options![got].beats ?? []);
      } else if (b.t === 'sign' && sign) {
        const f = el('form', 'sign') as HTMLFormElement, i = el('input') as HTMLInputElement, ok_ = el('button', 'btn', 'Sign the book') as HTMLButtonElement; i.maxLength = 28; i.value = sign.name; i.setAttribute('aria-label', 'Your name'); i.placeholder = 'Your name'; i.autocomplete = 'off'; f.append(i, el('span', '', 'I was there.'), ok_); box.append(f); requestAnimationFrame(() => f.classList.add('on'));
        await new Promise<void>(ok => { f.onsubmit = e => { e.preventDefault(); const n = i.value.trim(); if (!n) { i.focus(); return; } sign.keep(n); i.readOnly = true; ok_.remove(); f.classList.add('done'); i.blur(); void snd.sfx('scratch', .5); ok(); }; skip.addEventListener('click', () => ok(), { once: true }); });
      }
    }
  };
  try { if (!over) await until(rest(.9)); await run(S.beats); if (!over) await until(rest(.8)); } finally { home.on = false; home.skip = () => {}; box.classList.remove('on'); setTimeout(() => box.remove(), 900); }
  return true;
}
/** Your hand on the page: the light comes up out of the book, the room goes quiet, and you are somewhere else. */
export function into(ui: HTMLElement, snd: Sound, motion: boolean) { snd.turn(); const e = el('div', 'into' + (motion ? '' : ' still')); ui.append(e); setTimeout(() => e.remove(), 3400); return new Promise<void>(ok => setTimeout(ok, motion ? 1150 : 500)); }
