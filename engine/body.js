// 2D body computed from angles. Units are metres, point (0, 0) is on the floor between the feet, y up.
// Directions on the body: side (away from the body), up, forward. All are projected from the facing direction.
import { drawOwn } from './drawn.js';
import { mix, clamp, wrapAngle } from './time.js';
import { drawHead, curve } from './head.js';
import { drawTail } from './parts.js';

const DROP = 0.22; // things moving toward the camera look slightly lower

export const toScreen = (side, top, front, turn) => ({
  x: side * Math.cos(turn) + front * Math.sin(turn),
  y: top - front * Math.cos(turn) * DROP,
  z: front * Math.cos(turn) - side * Math.sin(turn),
});

/** Measures derived from the card and the pose; used by drawing, contacts, and the camera. */
export function skeleton(card, p) {
  const b = card.body, d = clamp(p.sit ?? 0);
  const squash = p.squash ?? 0;
  const hip = mix(b.legs, p.seat_height ?? 0.46, d) * (1 - squash * 0.5) + (p.rise ?? 0) - (p.crouch ?? 0) * b.legs * 0.45;
  const tilt = p.body_tilt ?? 0, lean = Math.sin(p.lean ?? 0) * b.height;
  const shift = p.shift ?? 0;
  const base = { x: shift, y: hip };
  const point = (side, top, front) => {
    const l = toScreen(side, top, front, p.body_turn);
    return { x: base.x + l.x * Math.cos(tilt) + l.y * Math.sin(tilt), y: base.y + l.y * Math.cos(tilt) - l.x * Math.sin(tilt), z: l.z };
  };
  const T = b.height * (1 - squash) * (1 + (p.breath ?? 0) * 0.012);
  const shoulders = [-1, 1].map((s) => point(s * b.width * 0.43, T * 0.84, lean * 0.85));
  const neck = point(0, T, lean);
  const R = card.head.radius;
  const head = { x: neck.x + Math.sin(tilt) * R * 0.5, y: neck.y + R * (card.head.height ?? 1) * 0.9 };
  const hands = [-1, 1].map((s, i) => {
    const t = i ? p.hand_right : p.hand_left;
    const q = point(s * (b.width * 0.43 + t.side), T * 0.84 + t.top, lean * 0.85 + t.front);
    const L = b.arm * 2 * 0.97, dx = q.x - shoulders[i].x, dy = q.y - shoulders[i].y, j = Math.hypot(dx, dy);
    return j > L ? { x: shoulders[i].x + (dx * L) / j, y: shoulders[i].y + (dy * L) / j, z: q.z } : q;
  });
  const legs = [-1, 1].map((s, i) => {
    const k = i ? p.leg_right : p.leg_left;
    const hipPoint = { x: base.x + s * b.width * 0.2 * Math.abs(Math.cos(p.body_turn)) + Math.sin(p.body_turn) * s * 0.02, y: hip };
    const seatedFoot = toScreen(s * b.width * 0.24, 0, 0.36, p.body_turn);
    const standingFoot = { x: hipPoint.x - shift + k.x, y: (k.y ?? 0) + (p.rise ?? 0) };
    return { hip: hipPoint, knee: mix(0, 1, d), foot: { x: mix(standingFoot.x, seatedFoot.x, d), y: mix(standingFoot.y, seatedFoot.y + 0.03, d) },
      kneeSeated: { x: base.x + toScreen(s * b.width * 0.24, 0, 0.36, p.body_turn).x, y: hip + toScreen(0, 0, 0.36, p.body_turn).y * 0.6 } };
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
/** Middle of the fist: the hand point is the wrist, and the palm continues along the forearm. */
export function palmAt(card, r, i, turn) { const a = r.shoulders[i], h = r.hands[i], e = elbow(a, h, card.body.arm, turn, i ? 1 : -1), d = Math.hypot(h.x - e.x, h.y - e.y) || 1, k = (card.body.arm_thickness * 0.6) / d; return { x: h.x + (h.x - e.x) * k, y: h.y + (h.y - e.y) * k }; }
const between = (a, b, u) => ({ x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u });

/** Palm with four fingers and a thumb. open: 0 hanging, 1 spread wide. The wrist ends at (h), the heading follows the forearm. */
function drawPalm(ctx, h, heading, t, g, color, s, open, pointing) {
  const thumbSide = clamp((Math.sin(heading) * s + Math.cos(heading) * 0.7) * 2.2, -1, 1), side = thumbSide < 0 ? -1 : 1, outline = g.thickness_m * 1.7;
  const fingers = [0, 1, 2, 3].map((n) => { const v = (1.5 - n) / 1.5, a = side * v * mix(0.1, 0.5, open) * (1 - pointing), p = mix(mix(0.5, 0.98, open) * (n === 0 || n === 3 ? 0.84 : 1), n === 0 ? 1.45 : 0.12, pointing), q = { x: t * 0.72, y: side * v * t * 0.42 }; return { a: q, b: { x: q.x + Math.cos(a) * t * p, y: q.y + Math.sin(a) * t * p } }; });
  const thumb = { a: { x: t * 0.35, y: thumbSide * t * 0.3 }, b: { x: t * mix(0.98, 0.82, open), y: thumbSide * t * mix(0.66, 1.18, open) } };
  ctx.save(); ctx.translate(h.x, h.y); ctx.rotate(heading);
  if (g.hand === 'mitten' || g.hand === 'claw') { // paw or glove without fingers; or a two-pronged gripper
    const two = g.hand === 'claw', T = two ? t * 0.42 : t * 0.5, trace = (k) => { ctx.beginPath(); if (two) for (const q of [-1, 1]) { ctx.moveTo(t * 0.1, 0); ctx.lineTo(t * 0.55, q * t * mix(0.4, 0.75, open) * (1 - pointing * 0.7)); ctx.lineTo(t * 1.15, q * t * mix(0.16, 0.62, open) * (1 - pointing)); } else { ctx.ellipse(t * 0.55, 0, t * 0.78, t * 0.68, 0, 0, 7); ctx.moveTo(t * 0.4, side * t * 0.3); ctx.lineTo(t * 0.85, side * t * mix(0.75, 1.1, open)); if (pointing > 0.3) { ctx.moveTo(t * 0.8, 0); ctx.lineTo(t * 1.9 * pointing, 0); } } };
    trace(); roundStroke(ctx, g.line, T * (two ? 1 : 0.9) + outline); trace(); roundStroke(ctx, color, T * (two ? 1 : 0.9)); if (!two) { ctx.fillStyle = color; ctx.fill(); } ctx.restore(); return;
  }
  const segment = (r) => { ctx.beginPath(); ctx.moveTo(r.a.x, r.a.y); ctx.lineTo(r.b.x, r.b.y); }, drawFoot = () => { ctx.beginPath(); ctx.ellipse(t * 0.5, 0, t * 0.62, t * 0.6, 0, 0, 7); };
  const wj = t * 0.35, wi = t * 0.4;
  segment(thumb); roundStroke(ctx, g.line, wi + outline); for (const r of fingers) { segment(r); roundStroke(ctx, g.line, wj + outline); } drawFoot(); ctx.lineWidth = outline; ctx.strokeStyle = g.line; ctx.stroke();
  for (const r of fingers) { segment(r); roundStroke(ctx, color, wj); } drawFoot(); ctx.fillStyle = color; ctx.fill();
  ctx.lineCap = 'round'; ctx.lineWidth = g.thickness_m * 0.5; ctx.strokeStyle = g.skin_line; ctx.globalAlpha = 1 - pointing;
  for (let n = 0; n < 3; n++) { const a = between(fingers[n].a, fingers[n + 1].a, 0.5), b = between(fingers[n].b, fingers[n + 1].b, 0.5); ctx.beginPath(); ctx.moveTo(a.x + t * 0.05, a.y); ctx.lineTo(mix(a.x, b.x, 0.82 * (1 - open * 0.75)), mix(a.y, b.y, 0.82 * (1 - open * 0.75))); ctx.stroke(); }
  ctx.globalAlpha = 1;
  if (Math.abs(thumbSide) > 0.25) { segment({ a: between(thumb.a, thumb.b, 0.55), b: thumb.b }); roundStroke(ctx, g.line, wi + outline * 0.9); }
  segment(thumb); roundStroke(ctx, color, wi); ctx.restore();
}


/** phase "belakang" draws the shoulder edge before the body; the arm in front then merges with the shirt without a closing line at the shoulder. */
function drawArm(ctx, card, r, i, p, g, phase = 'utuh') {
  const b = card.body, s = i ? 1 : -1, a = r.shoulders[i], h = r.hands[i], thickness = b.arm_thickness, shirt = card.clothes.top, short = shirt.arm === 'pendek';
  const e = elbow(a, h, b.arm, p.body_turn, s), outline = g.thickness_m * 2, heading = Math.atan2(h.y - e.y, h.x - e.x), W = short ? thickness * 1.34 : thickness * 1.12;
  const trace = (from = a) => { const q = between(e, a, 0.3), w = between(e, h, 0.3); ctx.beginPath(); ctx.moveTo(from.x, from.y); ctx.lineTo(q.x, q.y); ctx.quadraticCurveTo(e.x, e.y, w.x, w.y); ctx.lineTo(h.x, h.y); };
  const strokeWith = (color, width, tip) => { ctx.lineCap = tip; ctx.lineJoin = 'round'; ctx.lineWidth = width; ctx.strokeStyle = color; ctx.stroke(); };
  const dot = (color, width) => { ctx.beginPath(); ctx.arc(a.x, a.y, width / 2, 0, 7); ctx.fillStyle = color; ctx.fill(); };
  if (phase === 'back') { const q = between(a, e, Math.min(0.66, (W * 0.8) / b.arm)); dot(g.line, W + outline); ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(q.x, q.y); strokeWith(g.line, W + outline, 'butt'); return; }
  const whole = phase === 'utuh', begin = whole ? a : between(a, e, Math.min(0.6, (W * 0.62) / b.arm)), pointing = clamp((i ? p.point_right : p.point_left) ?? 0);
  const open = Math.max(clamp((h.y - a.y + 0.1) / 0.16), clamp((Math.abs(h.x - a.x) / b.arm - 1.05) / 0.35)) * (1 - pointing) * (1 - clamp((i ? p.hold_right : p.hold_left) ?? 0));
  const clearOfFace = clamp((Math.abs(h.x - r.head.x) / r.R - 0.6) / 0.25); // in front of the face the hand makes a fist so the mouth stays visible
  drawPalm(ctx, h, heading, thickness * 0.98, g, g.skin, s, open * clearOfFace, pointing);
  if (whole) dot(g.line, W + outline);
  if (short) {
    const q = between(a, e, 0.66), fold = between(a, e, 0.66 + g.thickness_m / b.arm);
    trace(between(a, e, 0.5)); strokeWith(g.line, thickness + outline, 'butt'); trace(between(a, e, 0.45)); strokeWith(g.skin, thickness, 'butt');
    ctx.beginPath(); ctx.moveTo(begin.x, begin.y); ctx.lineTo(fold.x, fold.y); strokeWith(g.line, W + outline, 'butt');
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(q.x, q.y); strokeWith(shirt.color, W, 'butt'); dot(shirt.color, W);
  } else {
    trace(begin); strokeWith(g.line, W + outline, 'butt'); trace(); strokeWith(shirt.color, W, 'butt'); dot(shirt.color, W);
    const m = { x: Math.cos(heading), y: Math.sin(heading) }, c = (u, v) => [h.x + m.x * u - m.y * v, h.y + m.y * u + m.x * v]; // cuff
    ctx.beginPath(); ctx.moveTo(...c(0, -W / 2)); ctx.quadraticCurveTo(...c(thickness * 0.16, 0), ...c(0, W / 2)); strokeWith(g.line, g.thickness_m * 0.9, 'round');
  }
  if (!whole) return; // an arm behind the body keeps its full outline
}


function drawLeg(ctx, card, r, i, p, g, d) {
  const k = r.legs[i], b = card.body, trousers = card.clothes.bottom, thickness = b.leg_thickness;
  const straight = { x: (k.hip.x + k.foot.x) / 2 + Math.sin(p.body_turn) * Math.max(0, b.legs - (k.hip.y - k.foot.y)) * 0.6, y: (k.hip.y + k.foot.y) / 2 };
  const knee = { x: mix(straight.x, k.kneeSeated.x, d), y: mix(straight.y, k.kneeSeated.y, d) };
  const trace = () => { ctx.beginPath(); ctx.moveTo(k.hip.x, k.hip.y); d > 0.4 ? (ctx.lineTo(knee.x, knee.y), ctx.lineTo(k.foot.x, k.foot.y + 0.05)) : ctx.quadraticCurveTo(knee.x, knee.y, k.foot.x, k.foot.y + 0.05); };
  const heading = Math.sin(p.body_turn), sx = 0.072 + Math.abs(heading) * 0.03;
  trace(); roundStroke(ctx, g.line, thickness + g.thickness_m * 2);
  trace(); roundStroke(ctx, trousers.kind === 'celana' ? trousers.color : (trousers.legs ?? g.skin), thickness);
  if (trousers.kind === 'celana_pendek') { const q = d > 0.4 ? knee : between(k.hip, k.foot, 0.48), half = () => { ctx.beginPath(); ctx.moveTo(k.hip.x, k.hip.y); d > 0.4 ? ctx.lineTo(q.x, q.y) : ctx.quadraticCurveTo(mix(k.hip.x, knee.x, 0.5), mix(k.hip.y, knee.y, 0.5), q.x, q.y); ctx.lineCap = 'butt'; }; half(); ctx.lineWidth = thickness * 1.3 + g.thickness_m * 2; ctx.strokeStyle = g.line; ctx.stroke(); half(); ctx.lineWidth = thickness * 1.3; ctx.strokeStyle = trousers.color; ctx.stroke(); ctx.beginPath(); const a = Math.atan2(q.y - k.hip.y, q.x - k.hip.x) + Math.PI / 2, w = thickness * 0.65; ctx.moveTo(q.x - Math.cos(a) * w, q.y - Math.sin(a) * w); ctx.lineTo(q.x + Math.cos(a) * w, q.y + Math.sin(a) * w); roundStroke(ctx, g.line, g.thickness_m); }
  if (card.clothes.feet === 'boot') { const q = between(k.foot, d > 0.4 ? knee : k.hip, 0.3), shaft = () => { ctx.beginPath(); ctx.moveTo(k.foot.x, k.foot.y + 0.04); ctx.lineTo(q.x, q.y); ctx.lineCap = 'butt'; }; shaft(); ctx.lineWidth = thickness * 1.25 + g.thickness_m * 2; ctx.strokeStyle = g.line; ctx.stroke(); shaft(); ctx.lineWidth = thickness * 1.25; ctx.strokeStyle = card.clothes.shoes; ctx.stroke(); }
  ctx.beginPath(); ctx.ellipse(k.foot.x + heading * 0.05, k.foot.y + 0.03, sx * (b.foot ?? 1), 0.038 * (0.6 + 0.4 * (b.foot ?? 1)), 0, 0, 7);
  ctx.lineWidth = g.thickness_m * 1.6; ctx.strokeStyle = g.line; ctx.stroke(); ctx.fillStyle = card.clothes.feet === 'bare' ? (card.color.feet ?? g.skin) : card.clothes.shoes; ctx.fill();
}

const R0 = (card) => card.head.radius;

/** Fabric pattern attached to the body cylinder, so it turns along. */
function drawPattern(ctx, card, r, p, g, width) {
  const a = card.clothes.top, T = r.T, y0 = 0;
  const place = (longitude, y) => { const o = longitude + p.body_turn; return { x: Math.sin(o) * width * 0.5, y: y0 + y * T, z: Math.cos(o), s: Math.abs(Math.cos(o)) }; };
  if (a.pattern === 'garis') for (let y = 0.1; y < 1; y += 0.16) { ctx.beginPath(); ctx.moveTo(-width, y * T); ctx.quadraticCurveTo(0, y * T - 0.02, width, y * T); ctx.lineWidth = 0.028; ctx.strokeStyle = a.color2; ctx.stroke(); }
  if (a.pattern === 'batik') for (let i = 0; i < 14; i++) for (let j = 0; j < 7; j++) {
    const q = place((i / 14) * 2 * Math.PI + (j % 2) * 0.22, 0.06 + j * 0.15);
    if (q.z < 0.08) continue;
    ctx.save(); ctx.translate(q.x, q.y); ctx.scale(q.s, 1); ctx.rotate(Math.PI / 4);
    ctx.fillStyle = a.color2; ctx.fillRect(-0.02, -0.02, 0.04, 0.04); ctx.fillStyle = a.color3 ?? a.color; ctx.fillRect(-0.009, -0.009, 0.018, 0.018); ctx.restore();
  }
  if (a.pattern === 'kotak') { for (let i = 0; i < 16; i++) { const q = place((i / 16) * 2 * Math.PI, 0); if (q.z < 0.05) continue; ctx.fillStyle = a.color2; ctx.globalAlpha = 0.55; ctx.fillRect(q.x - 0.012 * q.s, 0, 0.024 * q.s, T); }
    for (let y = 0.08; y < 1; y += 0.17) ctx.fillRect(-width, y * T, width * 2, 0.022); ctx.globalAlpha = 1; }
  if (a.pattern === 'polkadot') for (let i = 0; i < 12; i++) for (let j = 0; j < 6; j++) { const q = place((i / 12) * 2 * Math.PI + (j % 2) * 0.26, 0.1 + j * 0.17); if (q.z < 0.08) continue; ctx.beginPath(); ctx.ellipse(q.x, q.y, 0.02 * q.s, 0.02, 0, 0, 7); ctx.fillStyle = a.color2; ctx.fill(); }
  if (a.pattern === 'zigzag') for (let y = 0.14; y < 1; y += 0.24) { ctx.beginPath(); for (let i = 0; i <= 16; i++) ctx.lineTo(-width + (i / 16) * width * 2, y * T + (i % 2 ? 0.022 : -0.022)); ctx.lineWidth = 0.02; ctx.strokeStyle = a.color2; ctx.stroke(); }
  const middle = place(0, 0);
  if (card.body.patch && a.kind === 'tanpa' && middle.z > -0.2) { ctx.beginPath(); ctx.ellipse(middle.x, T * 0.42, width * 0.33 * Math.max(0.25, middle.s), T * 0.42, 0, 0, 7); ctx.fillStyle = card.body.patch; ctx.fill(); }
  if (middle.z > -0.05) { const x = middle.x, m = middle.s, line = (w = 0.6) => { ctx.lineWidth = g.thickness_m * w; ctx.strokeStyle = g.line; ctx.stroke(); };
    if (a.kind === 'hoodie') { ctx.beginPath(); ctx.moveTo(x - width * 0.3 * m, T * 0.1); ctx.lineTo(x - width * 0.2 * m, T * 0.34); ctx.lineTo(x + width * 0.2 * m, T * 0.34); ctx.lineTo(x + width * 0.3 * m, T * 0.1); ctx.closePath(); line(0.8); for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(x + s * 0.03 * m, T * 0.92); ctx.lineTo(x + s * 0.035 * m, T * 0.66); ctx.lineWidth = 0.012; ctx.strokeStyle = a.inner ?? '#f4efe4'; ctx.stroke(); } }
    if (a.kind === 'rompi') { ctx.beginPath(); ctx.moveTo(x - width * 0.16 * m, T * 1.05); ctx.lineTo(x - width * 0.1 * m, -0.1); ctx.lineTo(x + width * 0.1 * m, -0.1); ctx.lineTo(x + width * 0.16 * m, T * 1.05); ctx.closePath(); ctx.fillStyle = a.inner ?? '#f4efe4'; ctx.fill(); line(0.8); if (a.color2) for (const y of [0.3, 0.55]) { ctx.fillStyle = a.color2; ctx.fillRect(-width, y * T, width + x - width * 0.14 * m, T * 0.08); ctx.fillRect(x + width * 0.14 * m, y * T, width * 2, T * 0.08); } }
    if (a.kind === 'singlet') { ctx.beginPath(); ctx.ellipse(x, T * 1.02, width * 0.24 * Math.max(0.4, m), T * 0.24, 0, 0, 7); ctx.fillStyle = g.skin; ctx.fill(); line(); }
    if (a.kind === 'overall') { const c = a.color2 ?? card.clothes.bottom.color; ctx.beginPath(); ctx.roundRect(x - width * 0.27 * m, -0.12, width * 0.54 * m, T * 0.72 + 0.12, 0.02); ctx.fillStyle = c; ctx.fill(); line(0.8); ctx.lineWidth = 0.035; ctx.strokeStyle = c; for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(x + s * width * 0.22 * m, T * 0.58); ctx.lineTo(place(s * 0.75, 1).x, T * 1.02); ctx.stroke(); ctx.beginPath(); ctx.arc(x + s * width * 0.2 * m, T * 0.53, 0.013, 0, 7); ctx.fillStyle = '#f2c94c'; ctx.fill(); } ctx.beginPath(); ctx.roundRect(x - width * 0.12 * m, T * 0.24, width * 0.24 * m, T * 0.2, 0.01); line(0.6); } }
  if (middle.z > -0.05 && ['kemeja', 'jas', 'jaket', 'batik'].includes(a.kind)) {
    const x = middle.x;
    if (a.kind === 'jas' || a.kind === 'jaket') { // V-shaped undershirt
      const w = 0.085 * middle.s + 0.01;
      ctx.beginPath(); ctx.moveTo(x - w, T * 1.02); ctx.lineTo(x, T * (a.kind === 'jas' ? 0.42 : 0.1)); ctx.lineTo(x + w, T * 1.02); ctx.closePath();
      ctx.fillStyle = a.inner ?? '#f4efe4'; ctx.fill(); ctx.lineWidth = g.thickness_m * 0.7; ctx.strokeStyle = g.line; ctx.stroke();
      if (a.dasi) { ctx.beginPath(); ctx.moveTo(x - 0.018 * middle.s, T * 0.93); ctx.lineTo(x + 0.018 * middle.s, T * 0.93); ctx.lineTo(x + 0.024 * middle.s, T * 0.58); ctx.lineTo(x, T * 0.5); ctx.lineTo(x - 0.024 * middle.s, T * 0.58); ctx.closePath(); ctx.fillStyle = a.dasi; ctx.fill(); ctx.stroke(); }
    }
    ctx.beginPath(); ctx.moveTo(x, a.kind === 'jas' ? T * 0.42 : T); ctx.lineTo(x, 0); ctx.lineWidth = g.thickness_m * 0.6; ctx.strokeStyle = g.line; ctx.globalAlpha = 0.75; ctx.stroke(); ctx.globalAlpha = 1;
    if (a.kind !== 'jaket') for (const y of a.kind === 'jas' ? [0.3, 0.16] : [0.78, 0.6, 0.42, 0.24]) { ctx.beginPath(); ctx.arc(x + 0.014 * middle.s, y * T, 0.008, 0, 7); ctx.fillStyle = g.line; ctx.fill(); }
    if (a.kind === 'kemeja' || a.kind === 'batik') for (const s of [-1, 1]) { const c = place(s * 0.5, 0.96); if (c.z < 0) continue; ctx.beginPath(); ctx.moveTo(x, T * 0.97); ctx.lineTo(c.x, T * 1.04); ctx.lineTo(c.x * 0.9 + x * 0.1, T * 0.84); ctx.closePath(); ctx.fillStyle = a.collar ?? a.color; ctx.fill(); ctx.lineWidth = g.thickness_m * 0.6; ctx.strokeStyle = g.line; ctx.stroke(); }
  }
  for (const h of card.clothes.decorations ?? []) {
    const q = place(h.longitude ?? 0, h.height ?? 0.5); if (q.z < 0.05) continue;
    if (h.kind === 'kartu') { // lanyard and name card
      ctx.lineWidth = 0.014; ctx.strokeStyle = h.color; for (const s of [-1, 1]) { const c = place(s * 0.6, 1); ctx.beginPath(); ctx.moveTo(c.x, T); ctx.lineTo(q.x, q.y + 0.03); ctx.stroke(); }
      ctx.fillStyle = '#fbf6ea'; ctx.fillRect(q.x - 0.036 * q.s, q.y - 0.06, 0.072 * q.s, 0.09); ctx.lineWidth = g.thickness_m * 0.5; ctx.strokeStyle = g.line; ctx.strokeRect(q.x - 0.036 * q.s, q.y - 0.06, 0.072 * q.s, 0.09);
      ctx.fillStyle = h.color; ctx.fillRect(q.x - 0.036 * q.s, q.y + 0.012, 0.072 * q.s, 0.018); ctx.fillStyle = g.line; ctx.beginPath(); ctx.arc(q.x, q.y - 0.014, 0.016 * q.s, 0, 7); ctx.fill();
    } else if (h.kind === 'saku') { ctx.beginPath(); ctx.roundRect(q.x - 0.04 * q.s, q.y - 0.045, 0.08 * q.s, 0.085, 0.012); ctx.lineWidth = g.thickness_m * 0.55; ctx.strokeStyle = g.line; ctx.globalAlpha = 0.7; ctx.stroke(); ctx.globalAlpha = 1;
    } else if (h.kind === 'gambar') { ctx.beginPath(); for (let i = 0; i < 10; i++) { const A = (i / 10) * 2 * Math.PI + Math.PI / 2, R = (i % 2 ? 0.5 : 1) * (h.size ?? 0.07); ctx.lineTo(q.x + Math.cos(A) * R * q.s, q.y + Math.sin(A) * R); } ctx.closePath(); ctx.fillStyle = h.color; ctx.fill();
    } else if (h.kind === 'celemek') { // bib with straps over the shoulders, tied at the waist, and a pocket; a bare rectangle looks like a sheet of paper
      const w = width * 0.46 * q.s, bib = w * 0.62, top = T * 0.74, waist = T * 0.34;
      ctx.lineCap = 'round'; for (const [c, t] of [[g.line, 0.03 + g.thickness_m * 1.4], [h.color, 0.03]]) { ctx.lineWidth = t; ctx.strokeStyle = c; ctx.beginPath(); for (const k of [-1, 1]) { ctx.moveTo(q.x + k * bib * 0.86, top - 0.01); ctx.lineTo(q.x * 0.6 + k * width * 0.24, T * 1.02); ctx.moveTo(q.x + k * w * 0.9, waist - 0.01); ctx.lineTo(q.x + k * width * 0.7, waist + 0.012); } ctx.stroke(); }
      ctx.beginPath(); ctx.moveTo(q.x - bib, top); ctx.quadraticCurveTo(q.x, top - 0.015, q.x + bib, top); ctx.quadraticCurveTo(q.x + bib * 1.02, waist + 0.05, q.x + w, waist); ctx.lineTo(q.x + w * 1.08, -0.2); ctx.lineTo(q.x - w * 1.08, -0.2); ctx.lineTo(q.x - w, waist); ctx.quadraticCurveTo(q.x - bib * 1.02, waist + 0.05, q.x - bib, top); ctx.closePath();
      ctx.fillStyle = h.color; ctx.fill(); ctx.lineWidth = g.thickness_m * 0.8; ctx.strokeStyle = g.line; ctx.stroke();
      ctx.beginPath(); ctx.roundRect(q.x - w * 0.42, T * 0.06, w * 0.84, T * 0.2, 0.012); ctx.lineWidth = g.thickness_m * 0.55; ctx.globalAlpha = 0.65; ctx.stroke(); ctx.globalAlpha = 1; }
  }
}

function drawTorso(ctx, card, r, p, g) {
  const b = card.body, T = r.T, thickness = b.thickness ?? 0.8; // the body is thinner from the side
  const width = b.width * mix(thickness, 1, Math.abs(Math.cos(p.body_turn)));
  const leanX = r.neck.x - r.base.x - T * Math.sin(r.tilt);
  ctx.save(); ctx.translate(r.base.x, r.base.y); ctx.rotate(-r.tilt); ctx.transform(1, 0, leanX / T, 1, 0, 0);
  const isSkirt = ['rok', 'sarung', 'gamis'].includes(card.clothes.bottom.kind), a = b.shoulder ?? 0.84, hipWidth = b.hips ?? 1;
  const belly = 1 + (b.belly ?? 0), box = b.box ?? 0;
  const outline = () => { ctx.beginPath(); ctx.moveTo(-width * 0.5 * hipWidth, 0.04);
    if (box || belly !== 1) { // square shoulders for robots and lockers; a belly for eggs and uncles
      const h = width * 0.5 * hipWidth, s = width * mix(0.44, 0.52, box) * a, n = mix(width * 0.16, s * 0.9, box), m = h * belly * 1.06;
      ctx.bezierCurveTo(-m, T * 0.12, mix(-m, -s, box), T * mix(0.62, 0.9, box), -s * mix(0.92, 1, box), T * mix(0.84, 0.94, box)); ctx.quadraticCurveTo(-s * mix(0.7, 1, box), T, -n, T); ctx.lineTo(n, T); ctx.quadraticCurveTo(s * mix(0.7, 1, box), T, s * mix(0.92, 1, box), T * mix(0.84, 0.94, box)); ctx.bezierCurveTo(mix(m, s, box), T * mix(0.62, 0.9, box), m, T * 0.12, h, 0.04);
    } else {    ctx.bezierCurveTo(-width * 0.56 * hipWidth, T * 0.5, -width * 0.52 * a, T * 0.98, -width * 0.16, T * 1.0);
    ctx.lineTo(width * 0.16, T * 1.0); ctx.bezierCurveTo(width * 0.52 * a, T * 0.98, width * 0.56 * hipWidth, T * 0.5, width * 0.5 * hipWidth, 0.04); }
    if (isSkirt) return; // skirts and robes continue from the waist, without a belly line
    ctx.quadraticCurveTo(width * 0.48 * hipWidth, -0.07, 0, -0.08); ctx.quadraticCurveTo(-width * 0.48 * hipWidth, -0.07, -width * 0.5 * hipWidth, 0.04); ctx.closePath(); };
  outline(); ctx.lineWidth = g.thickness_m * 2; ctx.strokeStyle = g.line; ctx.lineJoin = 'round'; ctx.stroke();
  ctx.fillStyle = card.clothes.top.color; ctx.fill();
  ctx.save(); outline(); ctx.clip();
  const bw = card.clothes.bottom;
  if (bw.waist !== false) { ctx.fillStyle = bw.color; ctx.fillRect(-1, -0.2, 2, 0.2 + T * 0.06); }
  drawPattern(ctx, card, r, p, g, width);
  if (bw.waist !== false) { ctx.fillStyle = card.clothes.belt ?? g.line; ctx.fillRect(-1, T * 0.045, 2, T * 0.045); }
  const lightFromLeft = g.light[0] < 0; ctx.fillStyle = g.shade; ctx.beginPath(); // hard shadow on the side away from the light
  const tx = (v) => (lightFromLeft ? v : -v) * width;
  ctx.moveTo(tx(0.2), T * 1.1); ctx.quadraticCurveTo(tx(0.36), T * 0.5, tx(0.2), -0.2); ctx.lineTo(tx(1), -0.2); ctx.lineTo(tx(1), T * 1.1); ctx.closePath(); ctx.fill();
  ctx.beginPath(); ctx.ellipse(leanX * 0, T * 1.1, R0(card) * 0.95, T * 0.24, 0, 0, 7); ctx.fill(); // head shadow
  ctx.restore(); ctx.restore();
}

function drawSkirt(ctx, card, r, p, g, d) {
  const bw = card.clothes.bottom, b = card.body; if (!['rok', 'sarung', 'gamis'].includes(bw.kind)) return;
  const hem = mix(bw.length ?? 0.3, 0.16, d * 0.5), y = r.hip, L = b.width * 0.5 * (b.hips ?? 1), m = bw.flare ?? 1.25;
  const k = r.legs.map((q) => q.foot.x), left = Math.min(...k) - 0.07, right = Math.max(...k) + 0.07, x = r.base.x;
  const dp = toScreen(0, 0, 0.3 * d, p.body_turn).x;
  const leftX = Math.min(x - L * m + dp, left), rightX = Math.max(x + L * m + dp, right);
  ctx.beginPath(); ctx.moveTo(x - L * 0.98, y + 0.05); ctx.bezierCurveTo(x - L * 1.1, y - 0.1, leftX, hem + 0.15, leftX, hem);
  ctx.quadraticCurveTo((leftX + rightX) / 2, hem - 0.04, rightX, hem); ctx.bezierCurveTo(rightX, hem + 0.15, x + L * 1.1, y - 0.1, x + L * 0.98, y + 0.05); ctx.closePath();
  ctx.lineWidth = g.thickness_m * 2; ctx.strokeStyle = g.line; ctx.stroke(); ctx.fillStyle = bw.color; ctx.fill();
  ctx.save(); ctx.clip();
  if (bw.pattern === 'kotak') { ctx.fillStyle = bw.color2; ctx.globalAlpha = 0.6; for (let i = -6; i < 7; i++) ctx.fillRect(x + i * 0.07, hem - 0.1, 0.018, 1); for (let yy = hem; yy < y + 0.1; yy += 0.08) ctx.fillRect(x - 1, yy, 2, 0.018); ctx.globalAlpha = 1; }
  ctx.globalAlpha = 0.35; ctx.lineWidth = g.thickness_m * 0.7; for (const s of [-0.5, 0.1, 0.6]) { ctx.beginPath(); ctx.moveTo(x + s * L * 0.7, y); ctx.lineTo(mix(leftX, rightX, (s + 1) / 2), hem); ctx.stroke(); } ctx.globalAlpha = 1;
  ctx.restore();
}

/** A blanket from the feet to the chest, for somebody in bed. Raised hands come out above it. */
function drawBlanket(ctx, card, r, cover, g) {
  const top = r.hip + r.T * 0.66, w = Math.max(0.33, card.body.width * 0.95), x = r.base.x;
  ctx.save(); ctx.globalAlpha = cover.amount; ctx.lineJoin = 'round';
  ctx.beginPath(); ctx.moveTo(x - w, top - 0.02); ctx.bezierCurveTo(x - w * 0.5, top + 0.05, x + w * 0.4, top - 0.03, x + w, top + 0.01); ctx.bezierCurveTo(x + w * 1.12, top * 0.6, x + w * 0.95, 0.2, x + w * 0.9, -0.08); ctx.lineTo(x - w * 0.9, -0.08); ctx.bezierCurveTo(x - w * 0.95, 0.2, x - w * 1.12, top * 0.6, x - w, top - 0.02); ctx.closePath();
  ctx.lineWidth = g.thickness_m * 2; ctx.strokeStyle = g.line; ctx.stroke(); ctx.fillStyle = cover.color; ctx.fill(); ctx.clip();
  ctx.fillStyle = 'rgba(255,255,255,.34)'; ctx.fillRect(x - w * 1.3, top - 0.13, w * 2.6, 0.3);
  ctx.globalAlpha = cover.amount * 0.4; ctx.lineWidth = g.thickness_m * 0.8; ctx.beginPath(); ctx.moveTo(x - w, top - 0.14); ctx.quadraticCurveTo(x, top - 0.1, x + w, top - 0.13); for (const [a, b] of [[-0.45, 0.5], [0.2, 0.62], [0.55, 0.4]]) { ctx.moveTo(x + a * w, top * b + 0.1); ctx.quadraticCurveTo(x + (a + 0.12) * w, top * b * 0.7, x + (a - 0.05) * w, top * b * 0.45); } ctx.stroke();
  ctx.restore();
}

/** "tanpa" means no clothes: an animal or a robot shows its own colour there. */
const DRESSED = new WeakMap();
function dressed(card) {
  const { top, bottom } = card.clothes; if (top.kind !== 'tanpa' && bottom.kind !== 'tanpa') return card; if (DRESSED.has(card)) return DRESSED.get(card); const skin = card.color.skin;
  const d = { ...card, clothes: { ...card.clothes, top: top.kind === 'tanpa' ? { ...top, color: skin } : top, bottom: bottom.kind === 'tanpa' ? { ...bottom, color: skin, waist: false } : bottom } }; DRESSED.set(card, d); return d;
}

/** Draw one complete character. Returns the skeleton for contacts and the camera. */
export function drawCharacter(ctx, original, p, style) {
  const card = dressed(original);
  const r = skeleton(card, p), R = r.R, d = clamp(p.sit ?? 0);
  const g = { ...style, thickness_m: style.thickness * R * 0.5, skin: card.color.skin, skin_line: card.color.skin_line, hair: card.color.hair, feature: style.feature ?? style.line, hand: card.body.hand };
  const front = Math.cos(wrapAngle(p.body_turn)) >= 0;
  const order = [0, 1].sort((a, b) => (b ? -1 : 1) * Math.sin(p.body_turn) - (a ? -1 : 1) * Math.sin(p.body_turn));
  const behind = [0, 1].filter((i) => { const s = i ? 1 : -1; return -s * Math.sin(p.body_turn) * 0.5 + r.hands[i].z < -0.1 && !((i ? p.hold_right : p.hold_left) > 0.5); }); // props are always in front of the body, so the hand holding one is too
  const drawHeadPart = () => {
    ctx.save(); ctx.translate(r.head.x, r.head.y); ctx.rotate(-(p.head_tilt ?? 0) - r.tilt * 0.6); ctx.scale(R, R);
    drawHead(ctx, card, p, { turn: p.head_turn, nod: p.nod ?? 0, follow_through: p.follow_through ?? 0 }, g); ctx.restore();
  };
  const longHair = card.head.hair.length;
  const drawBackHair = () => { if (!longHair) return; const L = longHair.length * R, w = longHair.width * R, s = (p.follow_through ?? 0) * 0.25 * R;
    const q = r.head, c = Math.sin(p.head_turn) * -0.28 * R;
    curve(ctx, [{ x: q.x - w, y: q.y + R * 0.3 }, { x: q.x + w, y: q.y + R * 0.3 }, { x: q.x + w * 1.05 + c + s * 0.6, y: q.y - L * 0.6 }, { x: q.x + w * 0.5 + c + s, y: q.y - L }, { x: q.x - w * 0.5 + c + s, y: q.y - L }, { x: q.x - w * 1.05 + c + s * 0.6, y: q.y - L * 0.6 }], true);
    ctx.lineWidth = g.thickness * R; ctx.strokeStyle = g.line; ctx.stroke(); ctx.fillStyle = longHair.color ?? g.hair; ctx.fill(); };
  const headFacesFront = Math.cos(wrapAngle(p.head_turn)) > -0.1;

  if (card.drawn) drawOwn(ctx, card, r, p, g, 'body', false);
  const tail = card.body.tail, tailBehind = Math.cos(p.body_turn) > -0.3; if (tail && tailBehind) drawTail(ctx, tail, r, p, g);
  if (headFacesFront) drawBackHair();
  for (const i of behind) drawArm(ctx, card, r, i, p, g);
  for (const i of order) if (!(d > 0.5 && front)) drawLeg(ctx, card, r, i, p, g, d);
  if (!(d > 0.5 && front)) drawSkirt(ctx, card, r, p, g, d);
  for (const i of [0, 1]) if (!behind.includes(i)) drawArm(ctx, card, r, i, p, g, 'back');
  drawTorso(ctx, card, r, p, g); if (tail && !tailBehind) drawTail(ctx, tail, r, p, g);
  if (d > 0.5 && front) { for (const i of order) drawLeg(ctx, card, r, i, p, g, d); drawSkirt(ctx, card, r, p, g, d); }
  if (card.drawn) drawOwn(ctx, card, r, p, g, 'body', true);
  const near = [0, 1].filter((i) => !behind.includes(i)), aboveHead = near.filter((i) => r.hands[i].y > r.neck.y - 0.13);
  for (const i of near) if (!aboveHead.includes(i)) drawArm(ctx, card, r, i, p, g, 'front');
  if (p.cover?.amount > 0) drawBlanket(ctx, card, r, p.cover, g);
  if (card.drawn) drawOwn(ctx, card, r, p, g, 'head', false);
  drawHeadPart();
  if (card.drawn) drawOwn(ctx, card, r, p, g, 'head', true);
  if (!headFacesFront) drawBackHair();
  for (const i of aboveHead) drawArm(ctx, card, r, i, p, g, 'front');
  return r;
}
