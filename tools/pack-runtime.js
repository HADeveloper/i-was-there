// Lets the game read its files from a few packs, as they stream in. ship.mjs puts the list of packs in PACKS.
(() => {
  window.packs = true;
  const PACKS = /*PACKS*/[], at = new Map(), blobs = new Map(), base = new URL('.', document.baseURI).href, real = window.fetch.bind(window);
  PACKS.forEach((p, i) => { let o = 0; for (const [path, size, type] of p.files) { at.set(path, { i, o, size, type }); o += size; } });
  const state = PACKS.map(() => null);
  const open = i => state[i] ??= (() => {
    const p = PACKS[i], total = p.files.reduce((a, f) => a + f[1], 0), buf = new Uint8Array(total), waits = []; let got = 0, dead = null;
    const wake = () => { for (let k = waits.length; k--;) if (dead || waits[k].end <= got) { const w = waits.splice(k, 1)[0]; dead ? w.no(dead) : w.ok(); } };
    (async () => { for (let tries = 0; ; tries++) try { const r = await real(p.url); if (!r.ok) throw Error(p.url + ' ' + r.status); const rd = r.body.getReader(); let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; buf.set(value, n); n += value.length; if (n > got) got = n; wake(); } if (n < total) throw Error(p.url + ' stopped early'); return; } catch (e) { if (tries > 2) { dead = e; wake(); state[i] = null; return; } await new Promise(ok => setTimeout(ok, 800 * (tries + 1))); } })();
    return { buf, until: end => new Promise((ok, no) => { waits.push({ end, ok, no }); wake(); }) };
  })();
  const bytes = async f => { const s = open(f.i); await s.until(f.o + f.size); return s.buf.subarray(f.o, f.o + f.size); };
  const find = u => { try { const h = new URL(u, base).href.split(/[?#]/)[0]; return h.startsWith(base) ? at.get(decodeURIComponent(h.slice(base.length))) : null; } catch { return null; } };
  const make = URL.createObjectURL.bind(URL), drop = URL.revokeObjectURL.bind(URL);
  URL.createObjectURL = b => { const u = make(b); if (b instanceof Blob) blobs.set(u, b); return u; }; URL.revokeObjectURL = u => { blobs.delete(u); drop(u); };
  window.fetch = async (q, o) => {
    const u = typeof q === 'string' ? q : q instanceof URL ? q.href : q.url; if (blobs.has(u)) { const b = blobs.get(u); return new Response(b, { headers: { 'content-type': b.type } }); }
    const f = find(u); if (!f) return real(q, o); return new Response(await bytes(f), { headers: { 'content-type': f.type, 'content-length': f.size } });
  };
  const d = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
  Object.defineProperty(HTMLImageElement.prototype, 'src', { ...d, set(u) { const f = find(u); if (!f) { d.set.call(this, u); return; } bytes(f).then(b => { const x = make(new Blob([b], { type: f.type })); this.addEventListener('load', () => drop(x), { once: true }); d.set.call(this, x); }, () => this.dispatchEvent(new Event('error'))); } });
})();
