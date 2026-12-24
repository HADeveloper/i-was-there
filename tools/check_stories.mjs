// Validates every story: structure, references between beats/shots/cast, and that every line with a
// verse is quoted word for word from content/scripture (BSB). Exits 1 on any problem.
import fs from 'node:fs';
const root = new URL('..', import.meta.url).pathname;
const BOOKS = { Joshua: 'JOS', Judges: 'JDG', '1 Samuel': '1SA', '1 Kings': '1KI', Esther: 'EST', Jonah: 'JON', Matthew: 'MAT', Mark: 'MRK', Luke: 'LUK', John: 'JHN', Acts: 'ACT', Exodus: 'EXO' };
const norm = s => s.normalize('NFKD').replace(/[“”"‘’']/g, '').replace(/[—–-]/g, ' ').replace(/[^\p{L}\p{N}\s]/gu, ' ').toLowerCase().replace(/\s+/g, ' ').trim();
const KINDS = new Set(['hold', 'pull', 'rub', 'strike', 'steady', 'pour', 'row', 'give', 'blow']);
const HOW = new Set(['cut', 'fade', 'walk', 'turn', 'flash', undefined]);
const DIVINE = new Set(['jesus', 'god', 'lord', 'angel', 'angel1', 'angel2', 'angels']);
const only = process.argv[2];
let bad = 0;
for (const f of fs.readdirSync(root + 'content/stories').filter(f => f.endsWith('.json') && (!only || f.includes(only))).sort()) {
  const errs = [], S = JSON.parse(fs.readFileSync(root + 'content/stories/' + f, 'utf8'));
  const E = m => errs.push(m), used = new Set(), count = { spoken: 0, acts: 0, choices: 0, words: 0 };
  let sinceAct = 0, longest = 0;
  const quote = (b) => {
    const m = /^(.+?) (\d+):(\d+)(?:-(\d+))?$/.exec(b.src);
    if (!m || !BOOKS[m[1]]) return E(`bad src "${b.src}"`);
    const p = `${root}content/scripture/${BOOKS[m[1]]}_${m[2]}.txt`;
    if (!fs.existsSync(p)) return E(`no scripture file for ${b.src}`);
    const v = Object.fromEntries(fs.readFileSync(p, 'utf8').split('\n').map(l => [l.split(' ')[0], l.slice(l.indexOf(' ') + 1)]));
    let t = ''; for (let i = +m[3]; i <= +(m[4] || m[3]); i++) t += ' ' + (v[i] || '');
    if (!(' ' + norm(t) + ' ').includes(' ' + norm(b.text) + ' ')) E(`not in ${b.src}: "${b.text}"\n      verse:${t}`);
  };
  const walk = (beats, where) => beats.forEach((b, i) => {
    const w = `${where}[${i}]`;
    if (b.shot) S.shots[b.shot] ? used.add(b.shot) : E(`${w} unknown shot ${b.shot}`);
    if (b.t === 'shot' || b.t === 'walk' || b.to) S.shots[b.to] ? used.add(b.to) : E(`${w} unknown shot ${b.to}`);
    if (['say', 'narr', 'think'].includes(b.t)) {
      if (!b.text) E(`${w} no text`);
      count.spoken++; const n = (b.text || '').split(/\s+/).length; count.words += n; sinceAct += n; longest = Math.max(longest, sinceAct);
      const who = b.t === 'say' ? b.who : b.t === 'narr' ? 'narr' : 'you';
      if (!S.cast[who]) E(`${w} unknown speaker ${who}`); else if (!S.cast[who].voice) E(`${w} ${who} has no voice`);
      if (DIVINE.has(who) && !b.src) E(`${w} ${who} may speak only quoted words: "${b.text}"`);
      if (b.src) quote(b);
    } else if (b.t === 'choice') { count.choices++; sinceAct = 0; if (!(b.options?.length >= 2)) E(`${w} needs 2+ options`); b.options?.forEach((o, j) => walk(o.beats || [], `${w}.${j}`)); }
    else if (b.t === 'look') { count.acts++; sinceAct = 0; if (!b.spots?.length || b.need > b.spots.length) E(`${w} spots/need`); b.spots?.forEach(s => { if (!s.at) E(`${w} spot without at`); walk(s.beats || [], w + '.' + s.id); }); }
    else if (b.t === 'act') { count.acts++; sinceAct = 0; if (!KINDS.has(b.kind)) E(`${w} unknown act ${b.kind}`); if (!b.ask) E(`${w} act without ask`); if (b.kind === 'rub' && !b.to) E(`${w} rub needs to`); }
    else if (b.t === 'walk') { count.acts++; sinceAct = 0; if (!b.ask || !b.at) E(`${w} walk needs ask, at`); }
    else if (b.t === 'shot') { if (!HOW.has(b.how)) E(`${w} how ${b.how}`); }
    else if (!['music', 'sfx', 'fx', 'wait'].includes(b.t)) E(`${w} unknown beat ${b.t}`);
  });
  for (const k of ['id', 'title', 'ref', 'read', 'role', 'blurb', 'cast', 'shots', 'beats', 'end']) if (!S[k]) E(`missing ${k}`);
  walk(S.beats, 'beats');
  for (const [k, s] of Object.entries(S.shots)) {
    if (!used.has(k)) E(`shot ${k} is never used`);
    if (!s.prompt && !(s.from && s.edit)) E(`shot ${k} needs prompt or from+edit`);
    if (s.from && !S.shots[s.from]) E(`shot ${k} from unknown ${s.from}`);
    s.cast?.forEach(c => S.cast[c] || E(`shot ${k} unknown cast ${c}`));
  }
  if (!S.end?.scripture?.length || !S.end?.imagined?.length || !S.end?.ask) E('end needs scripture, imagined, ask');
  console.log(`${errs.length ? 'FAIL' : 'ok  '} ${f}  ${Object.keys(S.shots).length} shots, ${count.spoken} lines, ${count.words} words, ${count.acts} acts, ${count.choices} choices, longest listen ${longest} words`);
  errs.forEach(e => console.log('   - ' + e)); bad += errs.length;
}
process.exit(bad ? 1 : 0);
