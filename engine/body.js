// 2D body computed from angles. Units are metres, point (0, 0) is on the floor between the feet, y up.
// Directions on the body: side (away from the body), up, forward. All are projected from the facing direction.
import { mix, clamp, wrapAngle } from './time.js';
import { drawHead, curve } from './head.js';

const DROP = 0.22; // things moving toward the camera look slightly lower

export const toScreen = (side, top, front, turn) => ({
  x: side * Math.cos(turn) + front * Math.sin(turn),
  y: top - front * Math.cos(turn) * DROP,
  z: front * Math.cos(turn) - side * Math.sin(turn),
});

/** Measures derived from the card and the pose; used by drawing, contacts, and the camera. */
export function skeleton(card, p) {
  const b = card.badan, d = clamp(p.duduk ?? 0);
  const squash = p.gepeng ?? 0;
  const hip = mix(b.kaki, p.tinggi_duduk ?? 0.46, d) * (1 - squash * 0.5) + (p.naik ?? 0) - (p.jongkok ?? 0) * b.kaki * 0.45;
  const tilt = p.miring_badan ?? 0, lean = Math.sin(p.condong ?? 0) * b.tinggi;
  const shift = p.geser ?? 0;
  const base = { x: shift, y: hip };
  const point = (side, top, front) => {
    const l = toScreen(side, top, front, p.putar_badan);
    return { x: base.x + l.x * Math.cos(tilt) + l.y * Math.sin(tilt), y: base.y + l.y * Math.cos(tilt) - l.x * Math.sin(tilt), z: l.z };
  };
  const T = b.tinggi * (1 - squash) * (1 + (p.napas ?? 0) * 0.012);
  const shoulders = [-1, 1].map((s) => point(s * b.lebar * 0.43, T * 0.84, lean * 0.85));
  const neck = point(0, T, lean);
  const R = card.kepala.jari;
  const head = { x: neck.x + Math.sin(tilt) * R * 0.5, y: neck.y + R * (card.kepala.tinggi ?? 1) * 0.9 };
  const hands = [-1, 1].map((s, i) => {
    const t = i ? p.tangan_kanan : p.tangan_kiri;
    const q = point(s * (b.lebar * 0.43 + t.samping), T * 0.84 + t.atas, lean * 0.85 + t.depan);
    const L = b.lengan * 2 * 0.97, dx = q.x - shoulders[i].x, dy = q.y - shoulders[i].y, j = Math.hypot(dx, dy);
    return j > L ? { x: shoulders[i].x + (dx * L) / j, y: shoulders[i].y + (dy * L) / j, z: q.z } : q;
  });
  const legs = [-1, 1].map((s, i) => {
    const k = i ? p.kaki_kanan : p.kaki_kiri;
    const hipPoint = { x: base.x + s * b.lebar * 0.2 * Math.abs(Math.cos(p.putar_badan)) + Math.sin(p.putar_badan) * s * 0.02, y: hip };
    const seatedFoot = toScreen(s * b.lebar * 0.24, 0, 0.36, p.putar_badan);
    const standingFoot = { x: hipPoint.x - shift + k.x, y: (k.y ?? 0) + (p.naik ?? 0) };
    return { hip: hipPoint, knee: mix(0, 1, d), foot: { x: mix(standingFoot.x, seatedFoot.x, d), y: mix(standingFoot.y, seatedFoot.y + 0.03, d) },
      kneeSeated: { x: base.x + toScreen(s * b.lebar * 0.24, 0, 0.36, p.putar_badan).x, y: hip + toScreen(0, 0, 0.36, p.putar_badan).y * 0.6 } };
  });
  return { base, hip, T, shoulders, neck, head, R, hands, legs, point, tilt, lean, top: head.y + R * 1.25 };
}

const roundStroke = (ctx, color, thickness) => { ctx.lineCap = ctx.lineJoin = 'round'; ctx.lineWidth = thickness; ctx.strokeStyle = color; ctx.stroke(); };

/** Elbow position from two segments of equal length. The elbow prefers outward and down; when it switches sides the arm straightens first so it does not jump. */
function elbow(a, b, L, turn, s) {
  const dx = b.x - a.x, dy = b.y - a.y, j = Math.max(1e-4, Math.hypot(dx, dy)), bend = clamp((1 - j / (2 * L) - 0.06) / 0.2), h = Math.sqrt(Math.max(0, L * L - (j * j) / 4)) * bend * bend * (3 - 2 * bend); // an almost outstretched arm bends backward, so it looks straight from the front
  const nx = -dy / j, ny = dx / j, preferred = nx * (s * Math.cos(turn) * 0.62 - Math.sin(turn) * 0.75) - ny, k = clamp(preferred * 3.5, -1, 1);
  return { x: (a.x + b.x) / 2 + nx * h * k, y: (a.y + b.y) / 2 + ny * h * k };
}
export const elbowForTest = elbow;
const between = (a, b, u) => ({ x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u });

/** Palm with four fingers and a thumb. open: 0 hanging, 1 spread wide. The wrist ends at (h), the heading follows the forearm. */
function drawPalm(ctx, h, heading, t, g, color, s, open, pointing) {
  const thumbSide = clamp((Math.sin(heading) * s + Math.cos(heading) * 0.7) * 2.2, -1, 1), side = thumbSide < 0 ? -1 : 1, outline = g.tebalM * 1.7;
  const fingers = [0, 1, 2, 3].map((n) => { const v = (1.5 - n) / 1.5, a = side * v * mix(0.1, 0.5, open) * (1 - pointing), p = mix(mix(0.5, 0.98, open) * (n === 0 || n === 3 ? 0.84 : 1), n === 0 ? 1.45 : 0.12, pointing), q = { x: t * 0.72, y: side * v * t * 0.42 }; return { a: q, b: { x: q.x + Math.cos(a) * t * p, y: q.y + Math.sin(a) * t * p } }; });
  const thumb = { a: { x: t * 0.35, y: thumbSide * t * 0.3 }, b: { x: t * mix(0.98, 0.82, open), y: thumbSide * t * mix(0.66, 1.18, open) } };
  ctx.save(); ctx.translate(h.x, h.y); ctx.rotate(heading);
  const segment = (r) => { ctx.beginPath(); ctx.moveTo(r.a.x, r.a.y); ctx.lineTo(r.b.x, r.b.y); }, drawFoot = () => { ctx.beginPath(); ctx.ellipse(t * 0.5, 0, t * 0.62, t * 0.6, 0, 0, 7); };
  const wj = t * 0.35, wi = t * 0.4;
  segment(thumb); roundStroke(ctx, g.garis, wi + outline); for (const r of fingers) { segment(r); roundStroke(ctx, g.garis, wj + outline); } drawFoot(); ctx.lineWidth = outline; ctx.strokeStyle = g.garis; ctx.stroke();
  for (const r of fingers) { segment(r); roundStroke(ctx, color, wj); } drawFoot(); ctx.fillStyle = color; ctx.fill();
  ctx.lineCap = 'round'; ctx.lineWidth = g.tebalM * 0.5; ctx.strokeStyle = g.garisKulit; ctx.globalAlpha = 1 - pointing;
  for (let n = 0; n < 3; n++) { const a = between(fingers[n].a, fingers[n + 1].a, 0.5), b = between(fingers[n].b, fingers[n + 1].b, 0.5); ctx.beginPath(); ctx.moveTo(a.x + t * 0.05, a.y); ctx.lineTo(mix(a.x, b.x, 0.82 * (1 - open * 0.75)), mix(a.y, b.y, 0.82 * (1 - open * 0.75))); ctx.stroke(); }
  ctx.globalAlpha = 1;
  if (Math.abs(thumbSide) > 0.25) { segment({ a: between(thumb.a, thumb.b, 0.55), b: thumb.b }); roundStroke(ctx, g.garis, wi + outline * 0.9); }
  segment(thumb); roundStroke(ctx, color, wi); ctx.restore();
}


/** phase "belakang" draws the shoulder edge before the body; the arm in front then merges with the shirt without a closing line at the shoulder. */
function drawArm(ctx, card, r, i, p, g, phase = 'utuh') {
  const b = card.badan, s = i ? 1 : -1, a = r.shoulders[i], h = r.hands[i], thickness = b.tebalLengan, shirt = card.pakaian.atas, short = shirt.lengan === 'pendek';
  const e = elbow(a, h, b.lengan, p.putar_badan, s), outline = g.tebalM * 2, heading = Math.atan2(h.y - e.y, h.x - e.x), W = short ? thickness * 1.34 : thickness * 1.12;
  const trace = (from = a) => { const q = between(e, a, 0.3), w = between(e, h, 0.3); ctx.beginPath(); ctx.moveTo(from.x, from.y); ctx.lineTo(q.x, q.y); ctx.quadraticCurveTo(e.x, e.y, w.x, w.y); ctx.lineTo(h.x, h.y); };
  const strokeWith = (color, width, tip) => { ctx.lineCap = tip; ctx.lineJoin = 'round'; ctx.lineWidth = width; ctx.strokeStyle = color; ctx.stroke(); };
  const dot = (color, width) => { ctx.beginPath(); ctx.arc(a.x, a.y, width / 2, 0, 7); ctx.fillStyle = color; ctx.fill(); };
  if (phase === 'belakang') { const q = between(a, e, Math.min(0.66, (W * 0.8) / b.lengan)); dot(g.garis, W + outline); ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(q.x, q.y); strokeWith(g.garis, W + outline, 'butt'); return; }
  const whole = phase === 'utuh', begin = whole ? a : between(a, e, Math.min(0.6, (W * 0.62) / b.lengan)), pointing = clamp((i ? p.tunjuk_kanan : p.tunjuk_kiri) ?? 0);
  const open = Math.max(clamp((h.y - a.y + 0.1) / 0.16), clamp((Math.abs(h.x - a.x) / b.lengan - 1.05) / 0.35)) * (1 - pointing) * (1 - clamp((i ? p.pegang_kanan : p.pegang_kiri) ?? 0));
  const clearOfFace = clamp((Math.abs(h.x - r.head.x) / r.R - 0.6) / 0.25); // in front of the face the hand makes a fist so the mouth stays visible
  drawPalm(ctx, h, heading, thickness * 0.98, g, g.kulit, s, open * clearOfFace, pointing);
  if (whole) dot(g.garis, W + outline);
  if (short) {
    const q = between(a, e, 0.66), fold = between(a, e, 0.66 + g.tebalM / b.lengan);
    trace(between(a, e, 0.5)); strokeWith(g.garis, thickness + outline, 'butt'); trace(between(a, e, 0.45)); strokeWith(g.kulit, thickness, 'butt');
    ctx.beginPath(); ctx.moveTo(begin.x, begin.y); ctx.lineTo(fold.x, fold.y); strokeWith(g.garis, W + outline, 'butt');
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(q.x, q.y); strokeWith(shirt.warna, W, 'butt'); dot(shirt.warna, W);
  } else {
    trace(begin); strokeWith(g.garis, W + outline, 'butt'); trace(); strokeWith(shirt.warna, W, 'butt'); dot(shirt.warna, W);
    const m = { x: Math.cos(heading), y: Math.sin(heading) }, c = (u, v) => [h.x + m.x * u - m.y * v, h.y + m.y * u + m.x * v]; // cuff
    ctx.beginPath(); ctx.moveTo(...c(0, -W / 2)); ctx.quadraticCurveTo(...c(thickness * 0.16, 0), ...c(0, W / 2)); strokeWith(g.garis, g.tebalM * 0.9, 'round');
  }
  if (!whole) return; // an arm behind the body keeps its full outline
}


function drawLeg(ctx, card, r, i, p, g, d) {
  const k = r.legs[i], b = card.badan, trousers = card.pakaian.bawah, thickness = b.tebalKaki;
  const straight = { x: (k.hip.x + k.foot.x) / 2 + Math.sin(p.putar_badan) * Math.max(0, b.kaki - (k.hip.y - k.foot.y)) * 0.6, y: (k.hip.y + k.foot.y) / 2 };
  const knee = { x: mix(straight.x, k.kneeSeated.x, d), y: mix(straight.y, k.kneeSeated.y, d) };
  const trace = () => { ctx.beginPath(); ctx.moveTo(k.hip.x, k.hip.y); d > 0.4 ? (ctx.lineTo(knee.x, knee.y), ctx.lineTo(k.foot.x, k.foot.y + 0.05)) : ctx.quadraticCurveTo(knee.x, knee.y, k.foot.x, k.foot.y + 0.05); };
  const heading = Math.sin(p.putar_badan), sx = 0.072 + Math.abs(heading) * 0.03;
  trace(); roundStroke(ctx, g.garis, thickness + g.tebalM * 2);
  trace(); roundStroke(ctx, trousers.jenis === 'celana' ? trousers.warna : (trousers.kaki ?? g.kulit), thickness);
  ctx.beginPath(); ctx.ellipse(k.foot.x + heading * 0.05, k.foot.y + 0.03, sx, 0.038, 0, 0, 7);
  ctx.lineWidth = g.tebalM * 1.6; ctx.strokeStyle = g.garis; ctx.stroke(); ctx.fillStyle = card.pakaian.sepatu; ctx.fill();
}

const R0 = (card) => card.kepala.jari;

/** Fabric pattern attached to the body cylinder, so it turns along. */
function drawPattern(ctx, card, r, p, g, width) {
  const a = card.pakaian.atas, T = r.T, y0 = 0;
  const place = (longitude, y) => { const o = longitude + p.putar_badan; return { x: Math.sin(o) * width * 0.5, y: y0 + y * T, z: Math.cos(o), s: Math.abs(Math.cos(o)) }; };
  if (a.pola === 'garis') for (let y = 0.1; y < 1; y += 0.16) { ctx.beginPath(); ctx.moveTo(-width, y * T); ctx.quadraticCurveTo(0, y * T - 0.02, width, y * T); ctx.lineWidth = 0.028; ctx.strokeStyle = a.warna2; ctx.stroke(); }
  if (a.pola === 'batik') for (let i = 0; i < 14; i++) for (let j = 0; j < 7; j++) {
    const q = place((i / 14) * 2 * Math.PI + (j % 2) * 0.22, 0.06 + j * 0.15);
    if (q.z < 0.08) continue;
    ctx.save(); ctx.translate(q.x, q.y); ctx.scale(q.s, 1); ctx.rotate(Math.PI / 4);
    ctx.fillStyle = a.warna2; ctx.fillRect(-0.02, -0.02, 0.04, 0.04); ctx.fillStyle = a.warna3 ?? a.warna; ctx.fillRect(-0.009, -0.009, 0.018, 0.018); ctx.restore();
  }
  if (a.pola === 'kotak') { for (let i = 0; i < 16; i++) { const q = place((i / 16) * 2 * Math.PI, 0); if (q.z < 0.05) continue; ctx.fillStyle = a.warna2; ctx.globalAlpha = 0.55; ctx.fillRect(q.x - 0.012 * q.s, 0, 0.024 * q.s, T); }
    for (let y = 0.08; y < 1; y += 0.17) ctx.fillRect(-width, y * T, width * 2, 0.022); ctx.globalAlpha = 1; }
  const middle = place(0, 0);
  if (middle.z > -0.05 && ['kemeja', 'jas', 'jaket', 'batik'].includes(a.jenis)) {
    const x = middle.x;
    if (a.jenis === 'jas' || a.jenis === 'jaket') { // V-shaped undershirt
      const w = 0.085 * middle.s + 0.01;
      ctx.beginPath(); ctx.moveTo(x - w, T * 1.02); ctx.lineTo(x, T * (a.jenis === 'jas' ? 0.42 : 0.1)); ctx.lineTo(x + w, T * 1.02); ctx.closePath();
      ctx.fillStyle = a.dalam ?? '#f4efe4'; ctx.fill(); ctx.lineWidth = g.tebalM * 0.7; ctx.strokeStyle = g.garis; ctx.stroke();
      if (a.dasi) { ctx.beginPath(); ctx.moveTo(x - 0.018 * middle.s, T * 0.93); ctx.lineTo(x + 0.018 * middle.s, T * 0.93); ctx.lineTo(x + 0.024 * middle.s, T * 0.58); ctx.lineTo(x, T * 0.5); ctx.lineTo(x - 0.024 * middle.s, T * 0.58); ctx.closePath(); ctx.fillStyle = a.dasi; ctx.fill(); ctx.stroke(); }
    }
    ctx.beginPath(); ctx.moveTo(x, a.jenis === 'jas' ? T * 0.42 : T); ctx.lineTo(x, 0); ctx.lineWidth = g.tebalM * 0.6; ctx.strokeStyle = g.garis; ctx.globalAlpha = 0.75; ctx.stroke(); ctx.globalAlpha = 1;
    if (a.jenis !== 'jaket') for (const y of a.jenis === 'jas' ? [0.3, 0.16] : [0.78, 0.6, 0.42, 0.24]) { ctx.beginPath(); ctx.arc(x + 0.014 * middle.s, y * T, 0.008, 0, 7); ctx.fillStyle = g.garis; ctx.fill(); }
    if (a.jenis === 'kemeja' || a.jenis === 'batik') for (const s of [-1, 1]) { const c = place(s * 0.5, 0.96); if (c.z < 0) continue; ctx.beginPath(); ctx.moveTo(x, T * 0.97); ctx.lineTo(c.x, T * 1.04); ctx.lineTo(c.x * 0.9 + x * 0.1, T * 0.84); ctx.closePath(); ctx.fillStyle = a.kerah ?? a.warna; ctx.fill(); ctx.lineWidth = g.tebalM * 0.6; ctx.strokeStyle = g.garis; ctx.stroke(); }
  }
  for (const h of card.pakaian.hiasan ?? []) {
    const q = place(h.bujur ?? 0, h.tinggi ?? 0.5); if (q.z < 0.05) continue;
    if (h.jenis === 'kartu') { // lanyard and name card
      ctx.lineWidth = 0.014; ctx.strokeStyle = h.warna; for (const s of [-1, 1]) { const c = place(s * 0.6, 1); ctx.beginPath(); ctx.moveTo(c.x, T); ctx.lineTo(q.x, q.y + 0.03); ctx.stroke(); }
      ctx.fillStyle = '#fbf6ea'; ctx.fillRect(q.x - 0.036 * q.s, q.y - 0.06, 0.072 * q.s, 0.09); ctx.lineWidth = g.tebalM * 0.5; ctx.strokeStyle = g.garis; ctx.strokeRect(q.x - 0.036 * q.s, q.y - 0.06, 0.072 * q.s, 0.09);
      ctx.fillStyle = h.warna; ctx.fillRect(q.x - 0.036 * q.s, q.y + 0.012, 0.072 * q.s, 0.018); ctx.fillStyle = g.garis; ctx.beginPath(); ctx.arc(q.x, q.y - 0.014, 0.016 * q.s, 0, 7); ctx.fill();
    } else if (h.jenis === 'saku') { ctx.beginPath(); ctx.roundRect(q.x - 0.04 * q.s, q.y - 0.045, 0.08 * q.s, 0.085, 0.012); ctx.lineWidth = g.tebalM * 0.55; ctx.strokeStyle = g.garis; ctx.globalAlpha = 0.7; ctx.stroke(); ctx.globalAlpha = 1;
    } else if (h.jenis === 'gambar') { ctx.beginPath(); for (let i = 0; i < 10; i++) { const A = (i / 10) * 2 * Math.PI + Math.PI / 2, R = (i % 2 ? 0.5 : 1) * (h.ukuran ?? 0.07); ctx.lineTo(q.x + Math.cos(A) * R * q.s, q.y + Math.sin(A) * R); } ctx.closePath(); ctx.fillStyle = h.warna; ctx.fill();
    } else if (h.jenis === 'celemek') { ctx.beginPath(); ctx.roundRect(q.x - width * 0.36 * q.s, -0.1, width * 0.72 * q.s, T * 0.78, 0.03); ctx.fillStyle = h.warna; ctx.fill(); ctx.lineWidth = g.tebalM * 0.7; ctx.strokeStyle = g.garis; ctx.stroke(); }
  }
}

function drawTorso(ctx, card, r, p, g) {
  const b = card.badan, T = r.T, thickness = b.tebal ?? 0.8; // the body is thinner from the side
  const width = b.lebar * mix(thickness, 1, Math.abs(Math.cos(p.putar_badan)));
  const leanX = r.neck.x - r.base.x - T * Math.sin(r.tilt);
  ctx.save(); ctx.translate(r.base.x, r.base.y); ctx.rotate(-r.tilt); ctx.transform(1, 0, leanX / T, 1, 0, 0);
  const isSkirt = ['rok', 'sarung', 'gamis'].includes(card.pakaian.bawah.jenis), a = b.bahu ?? 0.84, hipWidth = b.pinggul ?? 1;
  const outline = () => { ctx.beginPath(); ctx.moveTo(-width * 0.5 * hipWidth, 0.04);
    ctx.bezierCurveTo(-width * 0.56 * hipWidth, T * 0.5, -width * 0.52 * a, T * 0.98, -width * 0.16, T * 1.0);
    ctx.lineTo(width * 0.16, T * 1.0); ctx.bezierCurveTo(width * 0.52 * a, T * 0.98, width * 0.56 * hipWidth, T * 0.5, width * 0.5 * hipWidth, 0.04);
    if (isSkirt) return; // skirts and robes continue from the waist, without a belly line
    ctx.quadraticCurveTo(width * 0.48 * hipWidth, -0.07, 0, -0.08); ctx.quadraticCurveTo(-width * 0.48 * hipWidth, -0.07, -width * 0.5 * hipWidth, 0.04); ctx.closePath(); };
  outline(); ctx.lineWidth = g.tebalM * 2; ctx.strokeStyle = g.garis; ctx.lineJoin = 'round'; ctx.stroke();
  ctx.fillStyle = card.pakaian.atas.warna; ctx.fill();
  ctx.save(); outline(); ctx.clip();
  const bw = card.pakaian.bawah;
  if (bw.pinggang !== false) { ctx.fillStyle = bw.warna; ctx.fillRect(-1, -0.2, 2, 0.2 + T * 0.06); }
  drawPattern(ctx, card, r, p, g, width);
  if (bw.pinggang !== false) { ctx.fillStyle = card.pakaian.sabuk ?? g.garis; ctx.fillRect(-1, T * 0.045, 2, T * 0.045); }
  const lightFromLeft = g.cahaya[0] < 0; ctx.fillStyle = g.bayang; ctx.beginPath(); // hard shadow on the side away from the light
  const tx = (v) => (lightFromLeft ? v : -v) * width;
  ctx.moveTo(tx(0.2), T * 1.1); ctx.quadraticCurveTo(tx(0.36), T * 0.5, tx(0.2), -0.2); ctx.lineTo(tx(1), -0.2); ctx.lineTo(tx(1), T * 1.1); ctx.closePath(); ctx.fill();
  ctx.beginPath(); ctx.ellipse(leanX * 0, T * 1.1, R0(card) * 0.95, T * 0.24, 0, 0, 7); ctx.fill(); // head shadow
  ctx.restore(); ctx.restore();
}

function drawSkirt(ctx, card, r, p, g, d) {
  const bw = card.pakaian.bawah, b = card.badan; if (!['rok', 'sarung', 'gamis'].includes(bw.jenis)) return;
  const hem = mix(bw.panjang ?? 0.3, 0.16, d * 0.5), y = r.hip, L = b.lebar * 0.5 * (b.pinggul ?? 1), m = bw.mekar ?? 1.25;
  const k = r.legs.map((q) => q.foot.x), left = Math.min(...k) - 0.07, right = Math.max(...k) + 0.07, x = r.base.x;
  const dp = toScreen(0, 0, 0.3 * d, p.putar_badan).x;
  const leftX = Math.min(x - L * m + dp, left), rightX = Math.max(x + L * m + dp, right);
  ctx.beginPath(); ctx.moveTo(x - L * 0.98, y + 0.05); ctx.bezierCurveTo(x - L * 1.1, y - 0.1, leftX, hem + 0.15, leftX, hem);
  ctx.quadraticCurveTo((leftX + rightX) / 2, hem - 0.04, rightX, hem); ctx.bezierCurveTo(rightX, hem + 0.15, x + L * 1.1, y - 0.1, x + L * 0.98, y + 0.05); ctx.closePath();
  ctx.lineWidth = g.tebalM * 2; ctx.strokeStyle = g.garis; ctx.stroke(); ctx.fillStyle = bw.warna; ctx.fill();
  ctx.save(); ctx.clip();
  if (bw.pola === 'kotak') { ctx.fillStyle = bw.warna2; ctx.globalAlpha = 0.6; for (let i = -6; i < 7; i++) ctx.fillRect(x + i * 0.07, hem - 0.1, 0.018, 1); for (let yy = hem; yy < y + 0.1; yy += 0.08) ctx.fillRect(x - 1, yy, 2, 0.018); ctx.globalAlpha = 1; }
  ctx.globalAlpha = 0.35; ctx.lineWidth = g.tebalM * 0.7; for (const s of [-0.5, 0.1, 0.6]) { ctx.beginPath(); ctx.moveTo(x + s * L * 0.7, y); ctx.lineTo(mix(leftX, rightX, (s + 1) / 2), hem); ctx.stroke(); } ctx.globalAlpha = 1;
  ctx.restore();
}

/** Draw one complete character. Returns the skeleton for contacts and the camera. */
export function drawCharacter(ctx, card, p, style) {
  const r = skeleton(card, p), R = r.R, d = clamp(p.duduk ?? 0);
  const g = { ...style, tebalM: style.tebal * R * 0.5, kulit: card.warna.kulit, garisKulit: card.warna.garisKulit, rambut: card.warna.rambut, fitur: style.fitur ?? style.garis };
  const front = Math.cos(wrapAngle(p.putar_badan)) >= 0;
  const order = [0, 1].sort((a, b) => (b ? -1 : 1) * Math.sin(p.putar_badan) - (a ? -1 : 1) * Math.sin(p.putar_badan));
  const behind = [0, 1].filter((i) => { const s = i ? 1 : -1; return -s * Math.sin(p.putar_badan) * 0.5 + r.hands[i].z < -0.1 && !((i ? p.pegang_kanan : p.pegang_kiri) > 0.5); }); // props are always in front of the body, so the hand holding one is too
  const drawHeadPart = () => {
    ctx.save(); ctx.translate(r.head.x, r.head.y); ctx.rotate(-(p.miring_kepala ?? 0) - r.tilt * 0.6); ctx.scale(R, R);
    drawHead(ctx, card, p, { putar: p.putar_kepala, angguk: p.angguk ?? 0, susul: p.susul ?? 0 }, g); ctx.restore();
  };
  const longHair = card.kepala.rambut.panjang;
  const drawBackHair = () => { if (!longHair) return; const L = longHair.panjang * R, w = longHair.lebar * R, s = (p.susul ?? 0) * 0.25 * R;
    const q = r.head, c = Math.sin(p.putar_kepala) * -0.28 * R;
    curve(ctx, [{ x: q.x - w, y: q.y + R * 0.3 }, { x: q.x + w, y: q.y + R * 0.3 }, { x: q.x + w * 1.05 + c + s * 0.6, y: q.y - L * 0.6 }, { x: q.x + w * 0.5 + c + s, y: q.y - L }, { x: q.x - w * 0.5 + c + s, y: q.y - L }, { x: q.x - w * 1.05 + c + s * 0.6, y: q.y - L * 0.6 }], true);
    ctx.lineWidth = g.tebal * R; ctx.strokeStyle = g.garis; ctx.stroke(); ctx.fillStyle = longHair.warna ?? g.rambut; ctx.fill(); };
  const headFacesFront = Math.cos(wrapAngle(p.putar_kepala)) > -0.1;

  if (headFacesFront) drawBackHair();
  for (const i of behind) drawArm(ctx, card, r, i, p, g);
  for (const i of order) if (!(d > 0.5 && front)) drawLeg(ctx, card, r, i, p, g, d);
  if (!(d > 0.5 && front)) drawSkirt(ctx, card, r, p, g, d);
  for (const i of [0, 1]) if (!behind.includes(i)) drawArm(ctx, card, r, i, p, g, 'belakang');
  drawTorso(ctx, card, r, p, g);
  if (d > 0.5 && front) { for (const i of order) drawLeg(ctx, card, r, i, p, g, d); drawSkirt(ctx, card, r, p, g, d); }
  const near = [0, 1].filter((i) => !behind.includes(i)), aboveHead = near.filter((i) => r.hands[i].y > r.neck.y - 0.13);
  for (const i of near) if (!aboveHead.includes(i)) drawArm(ctx, card, r, i, p, g, 'depan');
  drawHeadPart();
  if (!headFacesFront) drawBackHair();
  for (const i of aboveHead) drawArm(ctx, card, r, i, p, g, 'depan');
  return r;
}
