// Optional character parts: head shapes, animal ears, muzzles, beaks, beards, hats, tails. A card without them is drawn exactly as before.
import { mix, clamp, radians, wrapAngle } from './time.js';

const ellipse = (ctx, x, y, rx, ry, rot = 0) => { ctx.beginPath(); ctx.ellipse(x, y, Math.max(1e-4, rx), Math.max(1e-4, ry), rot, 0, 7); };
const paint = (ctx, color, g, thickness = g.thickness) => { if (thickness > 0) { ctx.lineWidth = thickness; ctx.strokeStyle = g.line; ctx.stroke(); } if (color) { ctx.fillStyle = color; ctx.fill(); } };
const path = (ctx, p, closed = true) => { ctx.beginPath(); p.forEach((q, i) => (i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y))); if (closed) ctx.closePath(); };

/**
 * The outline of a head as a smooth change of the unit circle. shape: {square 0..1, taper -0.4..0.4 (+ = wide top), point 0..0.6, chin 0..0.5}.
 * Everything on the face passes through the same change, so eyes, hair, and ears stay attached. Returns null for a plain oval.
 */
const CACHE = new WeakMap();
export function warpOf(shape) {
  if (!shape) return null; if (CACHE.has(shape)) return CACHE.get(shape);
  const { square = 0, taper = 0, point = 0, chin = 0 } = shape, n = 2 + square * 6;
  const f = !(square || taper || point || chin) ? null : (x, y) => {
    const r = Math.hypot(x, y); if (r < 1e-6) return { x, y };
    const c = Math.abs(x / r), s = Math.abs(y / r), rho = (c ** n + s ** n) ** (-1 / n) * (1 - square * 0.05), k = mix(1, rho, Math.min(1, r)); let u = x * k, v = y * k;
    const up = Math.max(0, v), down = Math.max(0, -v); u *= 1 + taper * clamp(v, -1.3, 1.3);
    u *= (1 - 0.5 * point * up * up) * (1 - 0.45 * chin * down * down); v += 0.42 * point * up ** 3 - 0.3 * chin * down ** 3;
    return { x: u, y: v };
  };
  CACHE.set(shape, f); return f;
}
export const warped = (p, W) => { if (W) Object.assign(p, W(p.x, p.y)); return p; };
/** Head outline at s times its size, as a path on ctx (or a Path2D). */
export function ball(ctx, s, W, dx = 0, dy = 0) {
  if (!W) { ctx.ellipse(dx, dy, s, s, 0, 0, 7); return; }
  for (let i = 0; i <= 72; i++) { const a = (i / 72) * 2 * Math.PI, q = W(Math.cos(a), Math.sin(a)); ctx[i ? 'lineTo' : 'moveTo'](q.x * s + dx, q.y * s + dy); } ctx.closePath();
}

export const EARS = ['cat', 'round', 'long', 'floppy', 'horn', 'antenna'];
/** Ears and horns of animals and robots. front = false before the head is drawn, true after it. */
export function drawTopEars(ctx, a, angle, g, place, front) {
  const u = a.size ?? 0.45, color = a.color ?? g.skin, inner = a.inner, spread = a.spread ?? { cat: 42, round: 48, long: 20, floppy: 68, horn: 34, antenna: 24 }[a.kind], lat = { cat: 42, round: 44, long: 66, floppy: 40, horn: 52, antenna: 62 }[a.kind];
  for (const s of [-1, 1]) {
    const p = place(s * spread, lat, { ...angle, turn: angle.turn + (angle.follow_through ?? 0) * 0.2 }, 0.94); if ((a.kind === 'floppy' && p.z > -0.1) !== front) continue;
    const h = Math.atan2(p.y, p.x) - Math.PI / 2, w = mix(0.62, 1, p.foreshorten), lag = (angle.follow_through ?? 0);
    ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(a.kind === 'floppy' ? 0 : h * (a.kind === 'long' ? 0.5 : 0.75) + lag * 0.25);
    const shape = (k) => { ctx.beginPath();
      if (a.kind === 'cat') { ctx.moveTo(-u * 0.56 * w * k, -u * 0.3); ctx.quadraticCurveTo(-u * 0.36 * w * k, u * 0.5 * k, 0, u * 0.86 * k); ctx.quadraticCurveTo(u * 0.36 * w * k, u * 0.5 * k, u * 0.56 * w * k, -u * 0.3); ctx.closePath(); }
      else if (a.kind === 'round') ctx.ellipse(0, u * 0.25, u * 0.55 * w * k, u * 0.55 * k, 0, 0, 7);
      else if (a.kind === 'long') ctx.ellipse(0, u * 0.9, u * 0.3 * w * k, u * 1.15 * k, 0, 0, 7);
      else if (a.kind === 'floppy') { const d = s * Math.cos(angle.turn) >= 0 ? 1 : -1; ctx.moveTo(-d * u * 0.15 * k, u * 0.2 * k); ctx.bezierCurveTo(d * u * 0.7 * k, u * 0.3 * k, d * u * 0.75 * k + lag * 0.3, -u * 1.1 * k, d * u * 0.28 * k + lag * 0.4, -u * 1.25 * k); ctx.bezierCurveTo(-d * u * 0.25 * k, -u * 1.2 * k, -d * u * 0.2 * k, -u * 0.3 * k, -d * u * 0.15 * k, u * 0.2 * k); ctx.closePath(); }
      else if (a.kind === 'horn') { const d = p.x >= 0 ? 1 : -1; ctx.moveTo(-d * u * 0.24 * w, -u * 0.2); ctx.quadraticCurveTo(d * u * (0.1 - 0.1 * w), u * 0.5, d * u * 0.42, u * 0.85); ctx.quadraticCurveTo(d * u * (0.25 + 0.1 * w), u * 0.3, d * u * 0.24 * w, -u * 0.2); ctx.closePath(); } };
    if (a.kind === 'antenna') { ctx.beginPath(); ctx.moveTo(0, -u * 0.2); ctx.quadraticCurveTo(lag * 0.1, u * 0.4, lag * 0.25, u * 0.8); ctx.lineWidth = g.thickness * 0.9; ctx.strokeStyle = g.line; ctx.stroke(); ellipse(ctx, lag * 0.25, u * 0.85, u * 0.2, u * 0.2); paint(ctx, color, g); }
    else { shape(1); paint(ctx, color, g); if (inner && p.z > -0.2) { ctx.translate(0, a.kind === 'cat' ? -u * 0.02 : a.kind === 'round' ? u * 0.08 : a.kind === 'long' ? u * 0.3 : 0); shape(0.6); ctx.fillStyle = inner; if (a.kind !== 'floppy' && a.kind !== 'horn') ctx.fill(); } }
    ctx.restore();
  }
}

/** A region of another colour on the ball: a light face on an ape, a mask on a fox. */
export function drawPatch(ctx, a, angle, place, W) {
  if (Math.cos(wrapAngle(angle.turn)) < -0.35) return; const p = [];
  for (let i = 0; i < 360; i += 10) { const q = place(Math.cos(radians(i)) * a.width, a.latitude + Math.sin(radians(i)) * a.height, angle, 1, true); if (q.z < 0) { const n = Math.hypot(q.x, q.y) || 1; q.x /= n; q.y /= n; } p.push(warped(q, W)); }
  path(ctx, p); ctx.fillStyle = a.color; ctx.fill();
}
export function drawMarks(ctx, marks, angle, g, place) {
  for (const m of marks) { const p = place(m.longitude, m.latitude, angle, 1); if (p.z <= 0.05) continue; const w = mix(0.3, 1, p.foreshorten); ctx.globalAlpha = clamp(p.z * 5);
    if (m.kind === 'stripe') { ctx.beginPath(); ctx.moveTo(p.x, p.y + m.size); ctx.quadraticCurveTo(p.x + m.size * 0.3 * w, p.y, p.x, p.y - m.size); ctx.lineWidth = m.size * 0.5; ctx.lineCap = 'round'; ctx.strokeStyle = m.color; ctx.stroke(); }
    else if (m.kind === 'freckles') for (const [x, y] of [[0, 0], [0.9, 0.5], [-0.9, 0.4], [0.5, -0.7], [-0.6, -0.6]]) { ellipse(ctx, p.x + x * m.size * w, p.y + y * m.size, m.size * 0.2 * w, m.size * 0.2); ctx.fillStyle = m.color; ctx.fill(); }
    else { ellipse(ctx, p.x, p.y, m.size * w, m.size); ctx.fillStyle = m.color; ctx.fill(); } }
  ctx.globalAlpha = 1;
}

/** A muzzle or beak past the edge of the head is drawn behind it (front = false), so it never turns transparent in profile.
 * Nose kinds other than the plain profile line. Returns how far the mouth is pushed forward (0 = on the face), or null when the nose replaces the mouth. */
export function drawNose(ctx, f, w, angle, g, place, front) {
  const n = f.nose, kind = n.kind, out = n.forward, fade = (z) => clamp(z * 5);
  if (kind === 'button' || kind === 'round') { const p = place(0, n.latitude, angle, 1 + out * 0.7); if (p.z > 0) { ctx.globalAlpha = fade(p.z); ellipse(ctx, p.x, p.y, n.width * mix(0.8, 1, p.foreshorten), n.width * 0.86); paint(ctx, n.color ?? g.skin, g, g.thin * 1.2); } return 0; }
  if (kind === 'snout') {
    const p = place(0, (n.latitude + f.mouth.latitude) / 2, angle, 1 + out * 0.5), rx = n.snout_width ?? 0.42, ry = n.snout_height ?? 0.3;
    if ((p.z > 0) === front && p.z > -0.7) { ctx.globalAlpha = 1; ellipse(ctx, p.x, p.y, rx * mix(0.7, 1, p.foreshorten), ry); paint(ctx, n.snout_color ?? g.skin, g, g.thin * 1.1);
      const t = place(0, n.latitude + 3, angle, 1 + out); ellipse(ctx, t.x, t.y, n.width * mix(0.75, 1, t.foreshorten), n.width * 0.7); paint(ctx, n.color ?? g.feature, g, 0); }
    return 1 + out * 0.5;
  }
  if (kind === 'beak') {
    const b = place(0, n.latitude - 6, angle, 1), t = place(0, n.latitude - 12, angle, 1 + out * 1.6), open = clamp(w.open ?? 0), W = (n.snout_width ?? 0.3) * mix(0.45, 1, b.foreshorten), H = n.snout_height ?? 0.2; if ((b.z > 0) !== front || b.z < -0.7) return null;
    const smile = (w.smile ?? 0) * H * 0.35,  color = n.snout_color ?? '#f0a030';
    ctx.beginPath(); ctx.moveTo(b.x - W * 0.8, b.y - H * 0.1); ctx.quadraticCurveTo(t.x, t.y - H * (0.9 + open * 2.2), b.x + W * 0.8, b.y - H * 0.1); ctx.closePath(); paint(ctx, open > 0.1 ? '#4a1720' : color, g, g.thin * 1.1);
    if (open > 0.1) { ctx.beginPath(); ctx.moveTo(b.x - W * 0.7, b.y - H * (0.3 + open * 0.5)); ctx.quadraticCurveTo(t.x * 0.95 + b.x * 0.05, t.y - H * (1 + open * 2.2), b.x + W * 0.7, b.y - H * (0.3 + open * 0.5)); ctx.quadraticCurveTo(mix(b.x, t.x, 0.5), b.y - H * (0.55 + open * 0.9), b.x - W * 0.7, b.y - H * (0.3 + open * 0.5)); ctx.closePath(); paint(ctx, color, g, g.thin); }
    ctx.beginPath(); ctx.moveTo(b.x - W, b.y + smile); ctx.quadraticCurveTo(b.x + (t.x - b.x) * 0.3, b.y + H * 1.3, b.x + W, b.y + smile); ctx.quadraticCurveTo(mix(b.x, t.x, 1.1) + W * 0.15, t.y + H * 0.2, t.x, t.y - H * 0.7); ctx.quadraticCurveTo(mix(b.x, t.x, 1.1) - W * 0.15, t.y + H * 0.2, b.x - W, b.y + smile); ctx.closePath(); paint(ctx, color, g, g.thin * 1.1);
    return null;
  }
  return undefined;
}

/** Beard below the mouth, following the jaw. kind: full, goatee. */
export function drawBeard(ctx, a, f, angle, g, place, W) {
  if (Math.cos(wrapAngle(angle.turn)) < -0.2) return; const m = f.mouth.latitude, goat = a.kind === 'goatee', L = goat ? [[-24, m - 16], [-12, m - 11], [0, m - 10], [12, m - 11], [24, m - 16]] : [[-88, 4], [-70, -10], [-48, m + 4], [-28, m - 4], [-12, m - 9], [0, m - 10], [12, m - 9], [28, m - 4], [48, m + 4], [70, -10], [88, 4]];
  const top = L.map(([b, l]) => { const q = place(b, Math.max(l, -70), angle, 1, true); if (q.z < 0) { const n = Math.hypot(q.x, q.y) || 1; q.x /= n; q.y /= n; } return q; }), a0 = Math.atan2(top.at(-1).y, top.at(-1).x), a1 = Math.atan2(top[0].y, top[0].x), turn = (x) => (x > Math.PI / 2 ? x - 2 * Math.PI : x), from = turn(a0), until = turn(a1), all = top.map((q) => warped({ ...q }, W));
  for (let i = 0; i <= 16; i++) { const u = i / 16, h = mix(from, until, u), swell = Math.sin(u * Math.PI), k = 1 + (a.size ?? 0.15) * (goat ? swell * 1.6 : 0.3 + swell), q = { x: Math.cos(h) * k, y: Math.sin(h) * k }; all.push(warped(q, W)); }
  path(ctx, all); ctx.lineJoin = 'round'; paint(ctx, a.color ?? g.hair, g, g.thickness * 0.9);
}

export const HATS = ['caping', 'bucket', 'beanie', 'helmet', 'chef', 'crown', 'bow'];
/** How far ears and hats stick out above the head, in metres. Zero for cards without the newer parts. */
export const topOf = (card) => { const { top_ears: a, hat, radius } = card.head; return radius * Math.max(0, a ? ({ long: 1.9, horn: 0.5, antenna: 0.9, cat: 0.35, round: 0.4 }[a.kind] ?? 0) * (a.size ?? 0.45) : 0, { chef: 0.6, caping: 0.35, crown: 0.35, bucket: 0.15, beanie: 0.25, helmet: 0.1 }[hat?.kind] ?? 0, ...(card.drawn ?? []).filter((d) => (d.on ?? 'head') === 'head').map((d) => Math.sin(((d.at?.[1] ?? 0) * Math.PI) / 180) * 0.94 + Math.max(...d.points.map((q) => q[1])) - 1)); };
/** Hats that look the same from every side. y = brim height, L = half width of the head there. */
export function drawMoreHats(ctx, t, angle, g, y, L) {
  const h = t.height, c = t.color, side = Math.sin(angle.turn);
  if (t.kind === 'caping') { ctx.beginPath(); ctx.moveTo(-L * 1.75, y - 0.06); ctx.quadraticCurveTo(-L * 0.6, y + h * 0.75, 0, y + h * 1.5); ctx.quadraticCurveTo(L * 0.6, y + h * 0.75, L * 1.75, y - 0.06); ctx.quadraticCurveTo(0, y - 0.3, -L * 1.75, y - 0.06); ctx.closePath(); paint(ctx, c, g);
    ctx.lineWidth = g.thin * 0.6; ctx.strokeStyle = g.line; ctx.globalAlpha = 0.5; for (const s of [-0.9, -0.3, 0.3, 0.9]) { ctx.beginPath(); ctx.moveTo(0, y + h * 1.45); ctx.lineTo(s * L * 1.3, y - 0.12 + Math.abs(s) * 0.05); ctx.stroke(); } ctx.globalAlpha = 1; }
  else if (t.kind === 'bucket') { ctx.beginPath(); ctx.moveTo(-L * 0.92, y); ctx.lineTo(-L * 0.74, y + h); ctx.quadraticCurveTo(0, y + h * 1.18, L * 0.74, y + h); ctx.lineTo(L * 0.92, y); ctx.closePath(); paint(ctx, c, g); ctx.beginPath(); ctx.moveTo(-L * 0.94, y + 0.1); ctx.quadraticCurveTo(0, y, L * 0.94, y + 0.1); ctx.lineTo(L * 1.4, y - 0.16); ctx.quadraticCurveTo(0, y - 0.34, -L * 1.4, y - 0.16); ctx.closePath(); paint(ctx, t.brim ?? c, g); }
  else if (t.kind === 'beanie') { ctx.beginPath(); ctx.moveTo(-L * 1.02, y); ctx.bezierCurveTo(-L * 1.05, y + h * 1.5, L * 1.05, y + h * 1.5, L * 1.02, y); ctx.closePath(); paint(ctx, c, g); ctx.beginPath(); ctx.roundRect(-L * 1.1, y - 0.1, L * 2.2, 0.2, 0.09); paint(ctx, t.brim ?? c, g); ellipse(ctx, 0, y + h * 1.18, 0.13, 0.13); paint(ctx, t.brim ?? c, g); }
  else if (t.kind === 'helmet') { ctx.beginPath(); ctx.moveTo(-L * 1.08, y); ctx.bezierCurveTo(-L * 1.1, y + h * 1.5, L * 1.1, y + h * 1.5, L * 1.08, y); ctx.closePath(); paint(ctx, c, g); ctx.beginPath(); ctx.moveTo(side * L * 0.5 - 0.1, y + 0.05); ctx.quadraticCurveTo(side * L * 0.3 - 0.05, y + h * 1.2, side * L * 0.1, y + h * 1.13); ctx.lineWidth = g.thin; ctx.strokeStyle = g.line; ctx.stroke(); ctx.beginPath(); ctx.roundRect(-L * 1.22 + side * 0.12, y - 0.08, L * 2.44, 0.13, 0.06); paint(ctx, t.brim ?? c, g); }
  else if (t.kind === 'chef') { for (const [x, r] of [[-0.5, 0.3], [0.5, 0.3], [0, 0.38]]) { ellipse(ctx, x * L, y + h * 1.05, r * (h + 0.3), r * (h + 0.2)); paint(ctx, c, g); } ctx.beginPath(); ctx.roundRect(-L * 0.88, y - 0.04, L * 1.76, h * 0.85, 0.05); paint(ctx, c, g); }
  else if (t.kind === 'crown') { ctx.beginPath(); ctx.moveTo(-L * 0.9, y); for (let i = 0; i <= 6; i++) ctx.lineTo(-L * 0.95 + (i / 6) * L * 1.9, y + (i % 2 ? h * 0.45 : h)); ctx.lineTo(L * 0.9, y); ctx.quadraticCurveTo(0, y - 0.12, -L * 0.9, y); ctx.closePath(); ctx.lineJoin = 'round'; paint(ctx, c, g); }
  else if (t.kind === 'bow') { const x = Math.sin(angle.turn + 0.5) * L * 0.8, z = Math.cos(angle.turn + 0.5), w = h * mix(0.5, 1, Math.abs(z)), Y = y + 0.1; for (const s of [-1, 1]) { ctx.beginPath(); ctx.moveTo(x, Y); ctx.quadraticCurveTo(x + s * w * 0.5, Y + h * 0.6, x + s * w, Y + h * 0.42); ctx.quadraticCurveTo(x + s * w * 1.05, Y, x + s * w, Y - h * 0.36); ctx.quadraticCurveTo(x + s * w * 0.5, Y - h * 0.4, x, Y); ctx.closePath(); paint(ctx, c, g); } ellipse(ctx, x, Y, h * 0.2, h * 0.22); paint(ctx, t.brim ?? c, g); }
}

/** Tail behind the body. Units: metres. kind: thin, bushy, short, flat. */
export function drawTail(ctx, a, r, p, g) {
  const back = -Math.cos(p.body_turn), side = -Math.sin(p.body_turn), L = a.length ?? 0.45, wag = (p.follow_through ?? 0) * 0.3, x = r.base.x + side * 0.12, y = r.hip + 0.05, d = Math.abs(side) > 0.25 ? Math.sign(side) : 1, out = Math.max(Math.abs(side), 0.55) * d, T = a.thickness ?? 0.06;
  ctx.lineCap = ctx.lineJoin = 'round';
  if (a.kind === 'short') { ellipse(ctx, x + out * 0.12, y + 0.02, 0.085 * (L / 0.45), 0.08 * (L / 0.45)); ctx.lineWidth = g.thickness_m * 2; ctx.strokeStyle = g.line; ctx.stroke(); ctx.fillStyle = a.color ?? g.skin; ctx.fill(); return; }
  if (a.kind === 'bushy' || a.kind === 'flat') { const w = a.kind === 'bushy' ? 0.34 : 0.22, shape = () => { ctx.beginPath(); ctx.moveTo(x, y); ctx.bezierCurveTo(x + out * L * 0.5, y - L * 0.2, x + out * L * (0.9 + w) + wag * 0.2, y + L * 0.3, x + out * L * 0.75 + wag * 0.4, y + L * 0.95); ctx.bezierCurveTo(x + out * L * 0.5 + wag * 0.3, y + L * 0.75, x + out * L * (0.55 - w * 0.6), y + L * 0.3, x, y); ctx.closePath(); };
    shape(); ctx.lineWidth = g.thickness_m * 2; ctx.strokeStyle = g.line; ctx.stroke(); ctx.fillStyle = a.color ?? g.skin; ctx.fill(); if (a.tip) { ctx.save(); shape(); ctx.clip(); ctx.fillStyle = a.tip; ctx.fillRect(x - 2, y + L * 0.62, 4, 2); ctx.restore(); } return; }
  const line = () => { ctx.beginPath(); ctx.moveTo(x, y); ctx.bezierCurveTo(x + out * L * 0.7, y - L * 0.25, x + out * L * 0.9 + wag * 0.3, y + L * 0.35, x + out * L * 0.55 + wag * 0.5, y + L * 0.8); };
  line(); ctx.lineWidth = T + g.thickness_m * 2; ctx.strokeStyle = g.line; ctx.stroke(); line(); ctx.lineWidth = T; ctx.strokeStyle = a.color ?? g.skin; ctx.stroke();
}
