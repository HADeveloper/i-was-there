import { small } from '../lite';
import * as THREE from 'three';
import titleFont from '@fontsource/im-fell-double-pica/files/im-fell-double-pica-latin-400-normal.woff2?url';
import titleItalic from '@fontsource/im-fell-double-pica/files/im-fell-double-pica-latin-400-italic.woff2?url';
import type { LibraryBook } from './index';

export const PW = 1024, PH = 1170;              // page canvas
export const PIC = { x: 78, y: 104, w: 868 };   // picture box on the right page, px
const F = 'LibraryFell';
let fonts: Promise<unknown> | null = null;
export const loadFonts = () => fonts ??= Promise.all([new FontFace(F, `url(${titleFont})`).load(), new FontFace(F, `url(${titleItalic})`, { style: 'italic' }).load()]).then(fs => fs.forEach(f => document.fonts.add(f)));

const ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI'];
const INK = '#2a1a10', RED = '#8a2c20';
export function canvasTex(w: number, h: number) { const c = document.createElement('canvas'); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, x: c.getContext('2d')!, t }; }
export type Leaf = ReturnType<typeof canvasTex>;

function wrap(x: CanvasRenderingContext2D, text: string, w: number) { const out: string[] = []; let l = ''; for (const k of text.split(/\s+/)) { const n = l ? l + ' ' + k : k; if (x.measureText(n).width > w && l) { out.push(l); l = k; } else l = n; } if (l) out.push(l); return out; }
function ground(l: Leaf, vellum: CanvasImageSource, gutterRight: boolean, tone = 1) {
  const { x } = l; x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.save(); if (gutterRight) { x.translate(PW, 0); x.scale(-1, 1); } x.drawImage(vellum, 0, 0, PW, PH); x.restore();
  const g = x.createLinearGradient(gutterRight ? PW : 0, 0, gutterRight ? PW - 230 : 230, 0); g.addColorStop(0, `rgba(48,24,8,${.62 * tone})`); g.addColorStop(.25, `rgba(60,32,12,${.26 * tone})`); g.addColorStop(1, 'rgba(60,32,12,0)'); x.fillStyle = g; x.fillRect(0, 0, PW, PH);
}
/** ink that has soaked in a little: draw soft, then sharp */
function ink(x: CanvasRenderingContext2D, f: () => void) { x.save(); x.globalCompositeOperation = 'multiply'; x.globalAlpha = .25; x.filter = 'blur(1.6px)'; f(); x.filter = 'none'; x.globalAlpha = .93; f(); x.restore(); }
function rule(x: CanvasRenderingContext2D, cx: number, y: number, w: number, col: string) {
  x.fillStyle = col; x.beginPath(); x.moveTo(cx - w, y); x.quadraticCurveTo(cx - w * .4, y - 2.4, cx - 26, y); x.quadraticCurveTo(cx - w * .4, y + 2.4, cx - w, y); x.fill(); x.beginPath(); x.moveTo(cx + w, y); x.quadraticCurveTo(cx + w * .4, y - 2.4, cx + 26, y); x.quadraticCurveTo(cx + w * .4, y + 2.4, cx + w, y); x.fill();
  x.save(); x.translate(cx, y); x.rotate(Math.PI / 4); x.fillRect(-7, -7, 14, 14); x.restore();
}

export function drawLeft(l: Leaf, b: LibraryBook, n0: number, vellum: CanvasImageSource) {
  ground(l, vellum, true); const { x } = l, cx = PW / 2 - 22; x.textAlign = 'center'; x.textBaseline = 'alphabetic';
  ink(x, () => {
    x.fillStyle = RED; x.font = `italic 50px ${F}`; x.fillText(b.ref, cx, 172);
    x.fillStyle = INK; let s = 112; x.font = `${s}px ${F}`; let ls = wrap(x, b.title, 780); while ((ls.length > 3 || ls.some(k => x.measureText(k).width > 800)) && s > 60) { s -= 6; x.font = `${s}px ${F}`; ls = wrap(x, b.title, 780); }
    let y = 316 + (ls.length === 1 ? 40 : 0); ls.forEach(k => { x.fillText(k, cx, y); y += s * 1.02; });
    y += 2; rule(x, cx, y, 250, RED); y += 104;
    // "You are ..." with a red capital
    const t = b.roleLine; x.textAlign = 'left'; const left = 112, right = PW - 156, fs = t.length > 130 ? 50 : 56, lh = fs * 1.3, cap = fs * 2.75; x.font = `${cap}px ${F}`; x.fillStyle = RED; const cw = x.measureText(t[0]).width + 16; x.fillText(t[0], left, y + lh * .98);
    x.fillStyle = INK; x.font = `${fs}px ${F}`; let line = '', n = 0; const words = t.slice(1).split(/\s+/); const put = () => { x.fillText(line, left + (n < 2 ? cw : 0), y + n * lh); n++; line = ''; };
    for (const k of words) { const q = line ? line + ' ' + k : k; if (x.measureText(q).width > right - left - (n < 2 ? cw : 0) && line) { put(); line = k; } else line = q; } put();
    x.textAlign = 'center'; x.fillStyle = b.done ? RED : INK; x.font = `italic 44px ${F}`; x.fillText(b.done ? 'You were there.' : ROMAN[n0] ?? String(n0), cx, PH - 84);
  }); l.t.needsUpdate = true;
}
export function drawRight(l: Leaf, b: LibraryBook, vellum: CanvasImageSource, picH: number) {
  ground(l, vellum, false); const { x } = l, cx = PIC.x + PIC.w / 2;
  ink(x, () => { x.strokeStyle = INK; x.lineWidth = 2.2; x.strokeRect(PIC.x - 15, PIC.y - 15, PIC.w + 30, picH + 30); x.fillStyle = INK; x.textAlign = 'center'; let s = 50; x.font = `italic ${s}px ${F}`; let ls = wrap(x, b.blurb, 780); if (ls.length > 4) { s = 42; x.font = `italic ${s}px ${F}`; ls = wrap(x, b.blurb, 800); }
    const top = PIC.y + picH + 30, free = PH - 90 - top; let y = top + free / 2 - (ls.length - 1) * s * .66 + s * .3; ls.forEach(k => { x.fillText(k, cx, y); y += s * 1.32; }); });
  l.t.needsUpdate = true;
}
/** a page of old handwriting, too small to read, for the leaves that turn */
export function drawPlain(l: Leaf, vellum: CanvasImageSource) {
  ground(l, vellum, false, .8); const { x } = l; let r = 12345; const R = () => (r = (r * 16807) % 2147483647) / 2147483647;
  ink(x, () => { x.strokeStyle = '#3b2415'; x.lineCap = 'round'; for (const [x0, x1] of [[110, 480], [560, 930]]) for (let y = 130; y < PH - 130; y += 27) { let u = x0; if (R() < .05) continue; const end = R() < .1 ? x0 + (x1 - x0) * R() : x1; while (u < end) { const w = 14 + R() * 46; x.lineWidth = 2.1; x.beginPath(); x.moveTo(u, y); for (let k = 0; k < w; k += 5) x.lineTo(u + k, y + (R() - .5) * 11 - (R() < .12 ? 9 : 0)); x.stroke(); u += w + 9; } } x.fillStyle = RED; x.font = `92px ${F}`; x.fillText('N', 108, 196); });
  l.t.needsUpdate = true;
}

/** gilt title for the closed cover; returns colour and (normal.xy, rough, gilt) */
export function drawCover(b: LibraryBook, n0: number, leather: CanvasImageSource, tint: string) {
  const W = 640, H = 736, k = small ? .5 : 1, c = canvasTex(W * k, H * k), x = c.x; x.scale(k, k); x.drawImage(leather, 0, 0, W, H); x.globalCompositeOperation = 'multiply'; x.fillStyle = tint; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'source-over';
  const g = x.createRadialGradient(W / 2, H / 2, W * .25, W / 2, H / 2, W * .78); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(10,4,0,.45)'); x.fillStyle = g; x.fillRect(0, 0, W, H);
  // blind-tooled frame: a dark line and a light one
  const line = (i: number, w: number, a: string, q: string) => { x.lineWidth = w; x.strokeStyle = a; x.strokeRect(i, i, W - 2 * i, H - 2 * i); x.lineWidth = w * .5; x.strokeStyle = q; x.strokeRect(i + w * .7, i + w * .7, W - 2 * i - w * 1.4, H - 2 * i - w * 1.4); };
  line(34, 5, 'rgba(12,5,0,.65)', 'rgba(255,214,160,.10)'); line(76, 3, 'rgba(12,5,0,.6)', 'rgba(255,214,160,.10)');
  const m = document.createElement('canvas'); m.width = W * k; m.height = H * k; const y = m.getContext('2d')!; y.scale(k, k); y.fillStyle = y.strokeStyle = '#fff'; y.lineWidth = 2.2; y.strokeRect(52, 52, W - 104, H - 104);
  for (const [px, py, sx, sy] of [[94, 94, 1, 1], [W - 94, 94, -1, 1], [94, H - 94, 1, -1], [W - 94, H - 94, -1, -1]]) { y.save(); y.translate(px, py); y.scale(sx, sy); y.beginPath(); y.moveTo(0, 58); y.quadraticCurveTo(4, 4, 58, 0); y.moveTo(0, 34); y.quadraticCurveTo(24, 24, 34, 0); y.stroke(); y.beginPath(); y.arc(12, 12, 4.5, 0, 7); y.fill(); y.restore(); }
  y.textAlign = 'center'; let s = 78; y.font = `${s}px ${F}`; let ls = wrap(y, b.title, 420); while ((ls.length > 4 || ls.some(k => y.measureText(k).width > 440)) && s > 44) { s -= 4; y.font = `${s}px ${F}`; ls = wrap(y, b.title, 420); }
  let ty = H / 2 - (ls.length - 1) * s * .54 + s * .08; ls.forEach(k => { y.fillText(k, W / 2, ty); ty += s * 1.08; }); y.font = `40px ${F}`; y.fillText(ROMAN[n0] ?? '', W / 2, H - 116); rule(y, W / 2, H - 180, 90, '#fff');
  // rubbed gilt: leather shows through
  y.globalCompositeOperation = 'destination-out'; let r = n0 * 7919 + 13; const R = () => (r = (r * 16807) % 2147483647) / 2147483647; for (let i = 0; i < 1500; i++) { y.globalAlpha = R() * .8; y.beginPath(); y.arc(R() * W, R() * H, .5 + R() * 2.1, 0, 7); y.fill(); }
  y.globalCompositeOperation = 'source-over'; y.globalAlpha = 1;
  const sh = document.createElement('canvas'); sh.width = W * k; sh.height = H * k; const z = sh.getContext('2d')!; z.drawImage(m, 0, 0); z.globalCompositeOperation = 'source-in'; z.fillStyle = 'rgba(8,3,0,.75)'; z.fillRect(0, 0, W, H); x.drawImage(sh, -1.5, -1.8, W, H);
  z.fillStyle = '#d9a04a'; z.fillRect(0, 0, W, H); x.drawImage(sh, 0, 0, W, H);
  c.t.needsUpdate = true; const gm = new THREE.CanvasTexture(m); gm.anisotropy = 4; return { map: c.t, gilt: gm };
}

/** the slip on a book that isn't written yet */
export function drawSlip(vellum: CanvasImageSource) {
  const c = canvasTex(512, 214), { x } = c; x.drawImage(vellum, 60, 60, 512, 214, 0, 0, 512, 214); const g = x.createRadialGradient(256, 107, 90, 256, 107, 290); g.addColorStop(0, 'rgba(70,36,10,0)'); g.addColorStop(1, 'rgba(70,36,10,.42)'); x.fillStyle = g; x.fillRect(0, 0, 512, 214);
  ink(x, () => { x.textAlign = 'center'; x.fillStyle = INK; x.font = `italic 104px ${F}`; x.fillText('Coming', 256, 138); }); c.t.needsUpdate = true; return c;
}

/** stands in until a story's own picture exists */
export function placeholder(k0: number) {
  const c = canvasTex(960, 600), x = c.x, W = 960, H = 600; const n = k0 * 37; const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, `hsl(${215 + n % 20},32%,13%)`); g.addColorStop(.55, `hsl(${28 + n % 14},42%,38%)`); g.addColorStop(.62, 'hsl(34,60%,62%)'); g.addColorStop(1, 'hsl(28,30%,22%)'); x.fillStyle = g; x.fillRect(0, 0, W, H);
  let r = k0 * 991 + 7; const R = () => (r = (r * 16807) % 2147483647) / 2147483647;
  for (let k = 0; k < 5; k++) { const y0 = H * (.58 + k * .07); x.fillStyle = `hsl(${28 - k * 2},${26 + k * 3}%,${30 - k * 5.5}%)`; x.beginPath(); x.moveTo(0, H); let y = y0; const a = R() * 9, q = 40 + R() * 50; for (let i = 0; i <= W; i += 8) { y = y0 - Math.sin(i / 190 + a) * q * (1 - k * .1) - Math.sin(i / 61 + a * 3) * 8 + R() * 2; x.lineTo(i, y); } x.lineTo(W, H); x.fill(); }
  x.globalAlpha = .06; for (let i = 0; i < 9000; i++) { x.fillStyle = R() > .5 ? '#fff' : '#000'; x.fillRect(R() * W, R() * H, 2, 2); } x.globalAlpha = 1; c.t.needsUpdate = true; return c.t;
}
