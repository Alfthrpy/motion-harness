// 2D cards on top of the image: a phone screen showing a product, and the closing card. Everything is computed from t.
import { clamp } from './time.js';

const INK = '#161a2c', GRAY = '#d9dbe6';
const easeIn = (t, duration = 0.45) => { const x = clamp(t / duration); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2; }; // overshoot a little, then settle
const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
export const CHARS_PER_SECOND = 17; // characters per second while typing

/** Images and font used by these cards; loaded once before drawing. */
export async function loadCards(cards) {
  const images = new Map();
  if (!cards.length) return images;
  const f = new FontFace('Bricolage', 'url(/assets/fonts/bricolage-grotesque-latin-wght-normal.woff2)', { weight: '200 800' }); document.fonts.add(await f.load());
  for (const j of new Set(cards.flatMap((k) => [k.logo, k.image]).filter(Boolean))) {
    const g = new Image(); g.src = `/${j}`; await g.decode().catch(() => { throw new Error(`Aset tidak ditemukan: ${j}`); }); images.set(j, g);
  }
  return images;
}

const box = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
function drawText(c, text, x, y, size, { thickness: weight = 700, color: color = INK, align: align = 'left', max: max } = {}) {
  c.font = `${weight} ${size}px Bricolage`; c.fillStyle = color; c.textAlign = align; c.textBaseline = 'alphabetic';
  const w = c.measureText(text).width; if (max && w > max) c.font = `${weight} ${size * max / w}px Bricolage`; c.fillText(text, x, y);
}
/** Split text into lines that fit. */
function wrapLines(c, text, width) { const B = ['']; for (const k of text.split(' ')) { const s = B.at(-1) ? `${B.at(-1)} ${k}` : k; if (c.measureText(s).width > width && B.at(-1)) B.push(k); else B[B.length - 1] = s; } return B; }

function drawPhone(c, K, t, G) {
  const u = t - K.t, remaining = K.until - t, rise = easeIn(u) - smooth(1 - remaining / 0.28);
  const w = 660, h = 1080, color = K.color ?? '#2c3a9e', highlight = K.highlight ?? '#ffe55c';
  c.fillStyle = `rgba(20,16,32,${0.34 * clamp(u / 0.3) * clamp(remaining / 0.25)})`; c.fillRect(0, 0, 1080, 1920);
  c.translate(540, 700 + (1 - rise) * 1500); c.rotate(-0.035 + 0.06 * (1 - clamp(u / 0.5))); c.translate(-w / 2, -h / 2);
  c.fillStyle = 'rgba(0,0,0,.28)'; box(c, 14, 22, w, h, 78); c.fill();
  c.fillStyle = INK; box(c, 0, 0, w, h, 78); c.fill();
  c.save(); box(c, 20, 20, w - 40, h - 40, 60); c.clip(); c.fillStyle = '#f6f7fd'; c.fillRect(0, 0, w, h);
  c.fillStyle = color; c.fillRect(0, 0, w, 190); c.fillStyle = INK; box(c, w / 2 - 70, 36, 140, 30, 15); c.fill();
  const logo = G.get(K.logo); if (logo) { c.fillStyle = '#fff'; box(c, 56, 92, 72, 72, 18); c.fill(); c.drawImage(logo, 60, 96, 64, 64); }
  drawText(c, K.brand ?? '', logo ? 148 : 56, 145, 50, { thickness: 800, color: '#fff' }); if (K.address) drawText(c, K.address, w - 52, 143, 27, { thickness: 500, color: '#dfe3ff', align: 'right', max: 290 });
  const h1 = K.result_t != null ? smooth((t - K.result_t) / 0.4) : 0; // 0 = filling in, 1 = result
  // form
  c.save(); c.translate(-w * h1, 0);
  drawText(c, K.label ?? '', 56, 280, 36, { thickness: 700 });
  c.fillStyle = '#fff'; c.strokeStyle = color; c.lineWidth = 6; box(c, 54, 306, w - 108, 300, 26); c.fill(); c.stroke();
  // typing finishes before the result appears
  const typed = K.typed ?? '', rate = K.result_t != null ? Math.max(CHARS_PER_SECOND, typed.length / Math.max(0.3, K.result_t - K.t - 0.85)) : CHARS_PER_SECOND, n = Math.max(0, Math.floor((u - 0.45) * rate)); c.font = '700 50px Bricolage'; const B = wrapLines(c, typed, w - 170); let s = n;
  B.forEach((b, i) => { const x = b.slice(0, Math.max(0, s)), active = s >= 0 && (s <= b.length || i === B.length - 1); drawText(c, x, 84, 378 + i * 64, 50); if (active && (n < typed.length || u % 0.9 < 0.5)) { c.fillStyle = color; c.fillRect(88 + c.measureText(x).width, 336 + i * 64, 5, 52); } s -= b.length + 1; });
  const ready = n >= typed.length, press = K.result_t != null ? smooth(1 - Math.abs(t - K.result_t + 0.05) / 0.16) : 0;
  c.save(); c.translate(w / 2, 700); c.scale(1 - 0.06 * press, 1 - 0.06 * press); c.globalAlpha = ready ? 1 : 0.45; c.fillStyle = color; box(c, -w / 2 + 54, -54, w - 108, 108, 30); c.fill(); drawText(c, K.button ?? '', 0, 16, 44, { thickness: 800, color: '#fff', align: 'center' }); c.restore(); c.restore();
  // result: a draft sheet whose lines appear one by one
  if (h1 > 0) {
    c.save(); c.translate(w * (1 - h1), 0); const v = t - K.result_t; c.fillStyle = '#fff'; c.strokeStyle = INK; c.lineWidth = 5; box(c, 54, 226, w - 108, 790, 18); c.fill(); c.stroke();
    c.fillStyle = highlight; c.strokeStyle = INK; c.lineWidth = 4; box(c, w - 218, 252, 132, 54, 12); c.fill(); c.stroke(); drawText(c, K.cap ?? 'DRAF', w - 152, 291, 33, { thickness: 800, align: 'center' });
    const H = K.result ?? [], gap = 680 / H.length;
    H.forEach((b, i) => { const a = clamp((v - 0.35 - i * (K.each ?? 0.34)) / 0.22); if (!a) return; const y = 300 + i * gap; c.globalAlpha = a; drawText(c, b, 92 + 24 * (1 - a), y + 16, 40, { thickness: 800, max: i ? w - 190 : 300 }); const g = clamp((v - 0.45 - i * (K.each ?? 0.34)) / 0.5);
      for (let j = 0; j < Math.max(1, Math.floor((gap - 66) / 30)); j++) { c.fillStyle = i === H.length - 1 && j === 0 ? highlight : GRAY; box(c, 92, y + 42 + j * 30, (w - 190) * g * [1, 0.86, 0.94, 0.62][j % 4], 14, 7); c.fill(); } });
    c.restore();
  }
  c.restore();
}

function drawOutro(c, K, t, G) {
  const u = t - K.t, color = K.color ?? '#2c3a9e', highlight = K.highlight ?? '#ffe55c', reveal = smooth(u / 0.35);
  c.fillStyle = color; c.fillRect(0, 1920 * (1 - reveal), 1080, 1920); if (reveal < 1) { c.beginPath(); c.rect(0, 1920 * (1 - reveal), 1080, 1920); c.clip(); }
  const logo = G.get(K.logo); if (logo) { c.fillStyle = '#fff'; box(c, 84, 226, 104, 104, 28); c.fill(); c.drawImage(logo, 90, 232, 92, 92); }
  drawText(c, K.brand ?? '', logo ? 214 : 84, 303, 72, { thickness: 800, color: '#fff' }); if (K.by) { c.font = '800 72px Bricolage'; const x = (logo ? 238 : 108) + c.measureText(K.brand ?? '').width; drawText(c, K.by, x, 301, 40, { thickness: 500, color: '#dfe3ff', max: 1000 - x }); }
  // main sentence: lines appear in order; *words* get a highlighter
  (K.text ?? []).forEach((b, i) => { const v = u - 0.3 - (K.line_times?.[i] ?? i * 0.45); if (v <= 0) return; const a = easeIn(v, 0.38), y = 530 + i * 156; let size = 134; c.font = `800 ${size}px Bricolage`; const plain = b.replaceAll('*', ''), q = c.measureText(plain).width; if (q > 890) size *= 890 / q;
    c.save(); c.globalAlpha = clamp(v / 0.15); c.translate(84 - 60 * (1 - a), y); c.font = `800 ${size}px Bricolage`; let x = 0;
    b.split('*').forEach((p, j) => { if (!p) return; const w = c.measureText(p).width; if (j % 2) { c.fillStyle = highlight; box(c, x - 14, -size * 0.84, (w + 28) * smooth((v - 0.1) / 0.3), size * 1.12, 14); c.fill(); } drawText(c, p, x, 0, size, { thickness: 800, color: j % 2 ? '#1a1804' : '#fff' }); x += w; }); c.restore(); });
  const m = G.get(K.image); if (m) { const a = easeIn(u - 0.5, 0.5), w = 560, h = w * m.height / m.width, n = Math.sin(u * 2.1); c.save(); c.translate(540, 1400 + (1 - a) * 700); c.rotate(0.05); c.scale(1 - 0.008 * n, 1 + 0.014 * n); c.drawImage(m, -w / 2, -h, w, h); c.restore();
    if (K.asleep) for (let i = 0; i < 3; i++) { const v = ((u * 0.45 + i / 3) % 1), A = Math.sin(v * Math.PI) * clamp((u - 1) / 0.4); if (A <= 0) continue; c.save(); c.globalAlpha = A; c.translate(800 + v * 80 + 14 * Math.sin(v * 7), 1085 - v * 130); c.rotate(-0.15 + 0.3 * v); drawText(c, 'z', 0, 0, 62 + 46 * v, { thickness: 800, color: '#fff' }); c.restore(); } }
  const k = (x) => clamp((u - x) / 0.3);
  if (K.address) { c.save(); c.globalAlpha = k(1.1); c.fillStyle = '#fff'; box(c, 84, 1480, 912, 128, 34); c.fill(); drawText(c, K.address, 540, 1566, 66, { thickness: 800, color: color, align: 'center', max: 830 }); c.restore(); }
  if (K.notes) { c.globalAlpha = k(1.4); drawText(c, K.notes, 540, 1686, 44, { thickness: 500, color: '#dfe3ff', align: 'center', max: 912 }); }
}

const DRAWERS = { ponsel: drawPhone, outro: drawOutro };
/** Draw the cards currently shown. The working size is 1080 x 1920, centred on other screens. */
export function drawCards(c, cards, t, W, H, images) {
  for (const K of cards) {
    if (t < K.t || t >= K.until) continue;
    c.save(); const s = Math.min(W / 1080, H / 1920); if (K.kind === 'outro') { c.fillStyle = K.color ?? '#2c3a9e'; if (W / H > 0.5626 && t - K.t > 0.35) c.fillRect(0, 0, W, H); }
    c.translate((W - 1080 * s) / 2, (H - 1920 * s) / 2); c.scale(s, s); DRAWERS[K.kind](c, K, t, images); c.restore();
  }
}
