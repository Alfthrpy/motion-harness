// 2D head computed from angles: all features sit on a virtual ball, so it can turn 360 degrees without swapping images.
// Units: head radius = 1, head centre (0, 0), y up. Angles on the ball: longitude (+ = screen right) and latitude (+ = up), degrees.
import { mix, radians, clamp, wrapAngle } from './time.js';
import { warpOf, warped, ball, drawTopEars, drawPatch, drawMarks, drawNose, drawBeard, drawMoreHats, HATS } from './parts.js';

export function project(longitude, latitude, { turn: turn, nod: nod }, r = 1) {
  const o = radians(longitude) + turn, a = radians(latitude);
  const x = Math.cos(a) * Math.sin(o), y = Math.sin(a), z = Math.cos(a) * Math.cos(o);
  return {
    x: x * r,
    y: (y * Math.cos(nod) + z * Math.sin(nod)) * r,
    z: z * Math.cos(nod) - y * Math.sin(nod),
    foreshorten: Math.abs(Math.cos(o)), // horizontal foreshortening
  };
}

/** project() on a reshaped head. raw = true keeps the plain ball, for callers that bend the points themselves. */
const placeOn = (W) => (longitude, latitude, angle, r = 1, raw = false) => { const p = project(longitude, latitude, angle, r); return raw ? p : warped(p, W); };

/** Hairline height at a given longitude, from control points [[longitude, latitude], ...]. */
const SORTED = new WeakMap();
export function hairline(original, longitude) {
  let points = SORTED.get(original); if (!points) SORTED.set(original, (points = [...original].sort((a, b) => a[0] - b[0]))); // cards made by agents are often out of order
  const b = (wrapAngle(radians(longitude)) * 180) / Math.PI;
  const t = [[points.at(-1)[0] - 360, points.at(-1)[1]], ...points, [points[0][0] + 360, points[0][1]]];
  const j = t.findIndex((p) => p[0] > b), i = j < 0 ? t.length - 1 : Math.max(1, j);
  const [a, c] = [t[i - 1], t[i]];
  return mix(a[1], c[1], (b - a[0]) / Math.max(1e-6, c[0] - a[0]));
}

const tracePath = (ctx, points, closed = true) => {
  ctx.beginPath();
  points.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
  if (closed) ctx.closePath();
};

/** Smooth curve through the points. */
export function curve(ctx, p, closed = false) {
  const n = p.length, pick = (i) => (closed ? p[(i + n) % n] : p[clamp(i, 0, n - 1)]);
  ctx.beginPath();
  ctx.moveTo(p[0].x, p[0].y);
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const [a, b, c, d] = [pick(i - 1), pick(i), pick(i + 1), pick(i + 2)];
    ctx.bezierCurveTo(b.x + (c.x - a.x) / 6, b.y + (c.y - a.y) / 6, c.x - (d.x - b.x) / 6, c.y - (d.y - b.y) / 6, c.x, c.y);
  }
  if (closed) ctx.closePath();
}

const ellipse = (ctx, x, y, rx, ry, rot = 0) => { ctx.beginPath(); ctx.ellipse(x, y, Math.max(1e-4, rx), Math.max(1e-4, ry), rot, 0, 7); };

function fillAndStroke(ctx, color, g, thickness = g.thickness) {
  if (thickness > 0) { ctx.lineWidth = thickness; ctx.strokeStyle = g.line; ctx.stroke(); }
  if (color) { ctx.fillStyle = color; ctx.fill(); }
}

function clump(ctx, k, p, angle, g) {
  const color = k.color ?? g.hair;
  const s = k.size;
  if (k.shape === 'duri') {
    const heading = Math.atan2(p.y, p.x), n = { x: -Math.sin(heading), y: Math.cos(heading) };
    const inner = 0.8, outer = 1 + s * 1.5;
    const q = { x: p.x / Math.hypot(p.x, p.y, 1e-6), y: p.y / Math.hypot(p.x, p.y, 1e-6) };
    const length = Math.hypot(p.x, p.y);
    tracePath(ctx, [{ x: q.x * inner * length - n.x * s * 0.62, y: q.y * inner * length - n.y * s * 0.62 },
      { x: q.x * outer * length + n.x * s * (k.lean ?? 0), y: q.y * outer * length + n.y * s * (k.lean ?? 0) },
      { x: q.x * inner * length + n.x * s * 0.62, y: q.y * inner * length + n.y * s * 0.62 }]);
  } else if (k.shape === 'ekor') { // a ponytail falls down; its tip lags behind the head
    const a = angle.follow_through ?? 0, L = k.length ?? 0.9;
    curve(ctx, [{ x: p.x - s * 0.5, y: p.y + s * 0.3 }, { x: p.x + s * 0.5, y: p.y + s * 0.3 },
      { x: p.x + s * 0.62 + a * 0.3, y: p.y - L * 0.5 }, { x: p.x + a * 0.75, y: p.y - L },
      { x: p.x - s * 0.62 + a * 0.3, y: p.y - L * 0.5 }], true);
  } else ellipse(ctx, p.x, p.y, s, s * (k.squash ?? 1));
  fillAndStroke(ctx, color, g);
}

/** Draw eyes, brows, nose, mouth, moustache, glasses. */
function drawFace(ctx, card, w, angle, g, W) {
  const f = card.face, at = placeOn(W), sides = f.eyes.count === 1 ? [0] : [-1, 1], eyeKind = f.eyes.kind ?? 'dot', iris = f.eyes.color;
  const fade = (z) => clamp(z * 5);
  const place = (b, l, r = 1) => { const p = at(b, l, angle, r); p.sx = mix(1, p.foreshorten, 0.75); return p; };
  ctx.lineCap = ctx.lineJoin = 'round';

  const blush = Math.max(w.cheeks ?? 0, f.blush ?? 0);
  if (blush > 0.01) for (const s of [-1, 1]) {
    const p = place(s * 40, f.eyes.latitude - 20);
    if (p.z <= 0) continue;
    ctx.globalAlpha = 0.5 * blush * fade(p.z); ctx.fillStyle = g.cheeks;
    ellipse(ctx, p.x, p.y, 0.17 * p.sx, 0.1); ctx.fill();
  }

  /** Eyelashes: a thick upper lid line widening toward the outer corner, with two strands (one when below 0.7, so they do not clump). n = -1 for a closed smiling eye. */
  const lashes = (p, s, rx, y, n = 1) => {
    if (!f.eyes.lashes) return;
    const u = f.eyes.size * f.eyes.lashes, X = p.x + s * rx * 1.05;
    ctx.strokeStyle = g.feature; ctx.lineWidth = g.thin * 1.05;
    ctx.beginPath(); ctx.moveTo(p.x - s * rx * 0.9, y - u * 0.05); ctx.quadraticCurveTo(p.x + s * rx * 0.3, y + u * 0.34 * Math.max(n, 0), X + s * u * 0.8 * p.sx, y + u * 0.42); ctx.stroke();
    ctx.lineWidth = g.thin * 0.75;
    for (const [a, b, c] of f.eyes.lashes < 0.7 ? [[-0.1, 0.75, 1.15]] : [[0.1, 0.62, 0.95], [-0.5, 0.05, 1.05]]) { ctx.beginPath(); ctx.moveTo(X + s * u * a * p.sx, y + u * 0.18); ctx.lineTo(X + s * u * b * p.sx, y + u * c); ctx.stroke(); }
  };
  // the gaze shifts the eyes across the face surface
  const gx = clamp(w.gaze_x ?? 0, -1, 1), gy = clamp(w.gaze_y ?? 0, -1, 1);
  const eyes = [];
  for (const s of sides) {
    const p = place(s * f.eyes.distance_apart + gx * 5, f.eyes.latitude + gy * 4);
    eyes.push(p);
    if (p.z <= 0.02) continue;
    ctx.globalAlpha = fade(p.z);
    const open = clamp((w.eyelids ?? 1) * (1 - (w.blink ?? 0)), 0, 1.3);
    const wide = clamp(w.wide_eyes ?? 0), widen = eyeKind === 'white' ? mix(0.68, 1.05, wide) : wide, u = f.eyes.size;
    const tall = eyeKind === 'tall', rx = u * (tall ? mix(0.95, 1.3, widen) : mix(0.62, 1.55, widen)) * p.sx, ry = u * (tall ? mix(1.55, 1.9, widen) : mix(1, 1.6, widen));
    const smile = clamp(w.squint ?? 0);
    if (open < 0.14 || smile > 0.75 || (eyeKind === 'line' && wide < 0.3)) { // closed: a line, or an arc when smiling
      const curl = smile > 0.75 ? u * 0.95 : -u * 0.12;
      ctx.beginPath(); ctx.moveTo(p.x - u * 1.25 * p.sx, p.y - curl * 0.3);
      ctx.quadraticCurveTo(p.x, p.y + curl, p.x + u * 1.25 * p.sx, p.y - curl * 0.3);
      ctx.lineWidth = g.thin * 1.25; ctx.strokeStyle = g.feature; ctx.stroke(); lashes(p, s, u * p.sx, p.y - curl * 0.1, -1);
      continue;
    }
    ctx.save();
    if (open < 1) { // the lid cuts the eye from above, tilted by the emotion
      const m = (w.brow_tilt ?? 0) * 0.35 * s, lid = p.y + ry * (open * 2 - 1);
      ctx.beginPath(); ctx.moveTo(p.x - 1, lid - m); ctx.lineTo(p.x + 1, lid + m);
      ctx.lineTo(p.x + 1, p.y - 1); ctx.lineTo(p.x - 1, p.y - 1); ctx.closePath(); ctx.clip();
    }
    if (eyeKind === 'square') { // robot display
      const q = 1 + wide * 0.35; ctx.beginPath(); ctx.roundRect(p.x - u * q * p.sx, p.y - u * q, 2 * u * q * p.sx, 2 * u * q, u * 0.25); ctx.fillStyle = iris ?? g.feature; ctx.fill(); ctx.lineWidth = g.thin * 0.8; ctx.strokeStyle = g.feature; ctx.stroke();
    } else if (tall) {
      ellipse(ctx, p.x, p.y, rx, ry); ctx.fillStyle = g.feature; ctx.fill();
      if (iris) { ellipse(ctx, p.x + gx * rx * 0.15, p.y - ry * 0.34, rx * 0.72, ry * 0.5); ctx.fillStyle = iris; ctx.fill(); }
      ellipse(ctx, p.x - rx * 0.25 + gx * rx * 0.1, p.y + ry * 0.45, rx * 0.36, ry * 0.26); ctx.fillStyle = '#fff'; ctx.fill();
    } else if (widen > 0.05) {
      ellipse(ctx, p.x, p.y, rx, ry); fillAndStroke(ctx, '#fffdf7', { line: g.feature }, g.thin * 0.9);
      const px = p.x + gx * rx * 0.4, py = p.y + gy * ry * 0.4, slit = f.eyes.pupil === 'slit';
      if (iris) { ellipse(ctx, px, py, u * 0.66 * p.sx, u * 0.7); ctx.fillStyle = iris; ctx.fill(); }
      ellipse(ctx, px, py, u * (slit ? 0.16 : 0.42) * p.sx, u * (slit ? 0.62 : 0.46));
      ctx.fillStyle = g.feature; ctx.fill();
    } else {
      ellipse(ctx, p.x, p.y, rx, ry); ctx.fillStyle = iris ?? g.feature; ctx.fill();
      ellipse(ctx, p.x - rx * 0.25, p.y + ry * 0.42, rx * 0.3, ry * 0.2); ctx.fillStyle = 'rgba(255,255,255,.8)'; ctx.fill();
    }
    ctx.restore();
    if (open < 0.9) {
      const m = (w.brow_tilt ?? 0) * 0.35 * s * u * 1.3, lid = p.y + ry * (open * 2 - 1);
      ctx.beginPath(); ctx.moveTo(p.x - u * 1.25 * p.sx, lid - m); ctx.lineTo(p.x + u * 1.25 * p.sx, lid + m);
      ctx.lineWidth = g.thin; ctx.strokeStyle = g.feature; ctx.stroke();
    }
    lashes(p, s, Math.max(rx, open < 0.9 ? u * 1.15 * p.sx : 0), open < 0.9 ? p.y + ry * (open * 2 - 1) : p.y + ry * 0.72);
  }

  for (const s of sides) {
    const tiltDiff = (w.brow_split ?? 0) * s;
    const p = place(s * (f.eyes.distance_apart + 1) + gx * 3, f.eyes.latitude + f.brows.height + 9 * ((w.brows ?? 0) + tiltDiff) + gy * 3);
    if (p.z <= 0.02) continue;
    ctx.globalAlpha = fade(p.z);
    const L = f.brows.length * p.sx, m = -(w.brow_tilt ?? 0) * 0.15 * -s;
    ctx.beginPath(); ctx.moveTo(p.x - L, p.y - m); ctx.quadraticCurveTo(p.x, p.y + f.brows.curve, p.x + L, p.y + m);
    ctx.lineWidth = f.brows.thickness; ctx.strokeStyle = f.brows.color ?? g.feature; ctx.stroke();
  }

  const pushed = f.nose?.kind ? drawNose(ctx, f, w, angle, g, at, true) : undefined; // undefined: the plain line below; null: a beak is the mouth
  if (f.nose?.kind) { ctx.globalAlpha = 1; ctx.lineCap = ctx.lineJoin = 'round'; }
  if (f.nose && pushed === undefined) { // gives a clear hint of direction while the head turns
    const a = place(0, f.nose.latitude + 5, 1), b = place(0, f.nose.latitude, 1 + f.nose.forward), c = place(0, f.nose.latitude - 7, 1);
    if (b.z > 0) {
      ctx.globalAlpha = fade(b.z);
      const side = Math.sin(wrapAngle(angle.turn)) >= 0 ? 1 : -1;
      ctx.beginPath(); ctx.moveTo(a.x, a.y);
      ctx.quadraticCurveTo(b.x + side * f.nose.width, b.y, c.x - side * f.nose.width * 0.2, c.y);
      ctx.lineWidth = g.thin; ctx.strokeStyle = g.skin_line; ctx.stroke();
    }
  }

  const m = place(0, f.mouth.latitude, pushed || 1);
  if (m.z > 0 && pushed !== null) {
    ctx.globalAlpha = fade(m.z);
    const open = clamp(w.open ?? 0), round = clamp(w.round ?? 0), smile = w.smile ?? 0;
    const L = f.mouth.width * (w.width ?? 1) * mix(1, 0.5, round) * m.sx, skew = (w.mouth_tilt ?? 0) * 0.07;
    if (open > 0.08) {
      const h = 0.03 + open * 0.2, l = smile * 0.1 * (1 - round);
      const cavity = new Path2D(), a = h * mix(0.25, 1, round);
      cavity.moveTo(m.x - L, m.y + l - skew);
      cavity.bezierCurveTo(m.x - L * 0.55, m.y + a, m.x + L * 0.55, m.y + a, m.x + L, m.y + l + skew);
      cavity.bezierCurveTo(m.x + L * 0.85, m.y - h * 1.15, m.x - L * 0.85, m.y - h * 1.15, m.x - L, m.y + l - skew);
      cavity.closePath(); if (f.mouth.color) { ctx.lineWidth = g.thin * 1.7; ctx.strokeStyle = f.mouth.color; ctx.stroke(cavity); }
      ctx.fillStyle = '#4a1720'; ctx.fill(cavity);
      ctx.save(); ctx.clip(cavity);
      ellipse(ctx, m.x, m.y - h * 0.95, L * 0.62, h * 0.5); ctx.fillStyle = '#d3606a'; ctx.fill();
      if (round < 0.5 && open > 0.2) { ctx.fillStyle = '#fffaf0'; ctx.fillRect(m.x - L, m.y + Math.max(l, 0) * 0.3 + h * 0.02, L * 2, h); }
      ctx.restore();
      ctx.lineWidth = g.thin * 0.9; ctx.strokeStyle = g.feature; ctx.stroke(cavity);
    } else {
      const l = smile * 0.13, wave = (w.waver ?? 0) * 0.05;
      if (f.mouth.color) { // lips: two arcs above and one below the mouth line
        const A = L * 0.74, y = m.y + l * 0.1, h = 0.05;
        ctx.beginPath(); ctx.moveTo(m.x - A, y); ctx.quadraticCurveTo(m.x - A * 0.45, y + h * 1.5, m.x, y + h * 0.75); ctx.quadraticCurveTo(m.x + A * 0.45, y + h * 1.5, m.x + A, y);
        ctx.quadraticCurveTo(m.x, y - h * 2.6 - l * 0.6, m.x - A, y); ctx.closePath(); ctx.fillStyle = f.mouth.color; ctx.fill();
      }
      ctx.beginPath(); ctx.moveTo(m.x - L, m.y + l - skew);
      ctx.bezierCurveTo(m.x - L * 0.4, m.y - l + wave, m.x + L * 0.4, m.y - l - wave, m.x + L, m.y + l + skew);
      ctx.lineWidth = g.thin; ctx.strokeStyle = g.feature; ctx.stroke();
    }
  }

  if (f.mustache) {
    const p = place(0, f.mouth.latitude + 9.5, 1.01);
    if (p.z > 0) {
      ctx.globalAlpha = fade(p.z);
      const L = f.mustache.width * p.sx, h = f.mustache.thickness, n = (w.open ?? 0) * 0.025;
      ctx.beginPath(); ctx.moveTo(p.x, p.y + h * 0.5 + n);
      for (const s of [1, -1]) {
        if (s < 0) ctx.moveTo(p.x, p.y + h * 0.5 + n);
        ctx.bezierCurveTo(p.x + s * L * 0.4, p.y + h * 1.1 + n, p.x + s * L * 0.8, p.y + h * 0.3 + n, p.x + s * L, p.y - h * (f.mustache.tip ?? 0.4) + n);
        ctx.bezierCurveTo(p.x + s * L * 0.7, p.y - h * 0.8 + n, p.x + s * L * 0.3, p.y - h * 0.5 + n, p.x, p.y - h * 0.2 + n);
      }
      ctx.fillStyle = f.mustache.color ?? g.hair; ctx.fill();
    }
  }

  if (f.glasses) {
    const r = f.glasses.size;
    ctx.lineWidth = g.thin * 1.1; ctx.strokeStyle = f.glasses.color;
    const lenses = [-1, 1].map((s) => place(s * f.eyes.distance_apart, f.eyes.latitude, 1.04));
    lenses.forEach((p, i) => {
      if (p.z <= 0.02) return;
      ctx.globalAlpha = fade(p.z);
      if (f.glasses.shape === 'kotak') { ctx.beginPath(); ctx.roundRect(p.x - r * p.sx, p.y - r * 0.72, 2 * r * p.sx, r * 1.44, r * 0.3); } else ellipse(ctx, p.x, p.y, r * p.sx, r);
      ctx.fillStyle = 'rgba(255,255,255,.16)'; ctx.fill(); ctx.stroke();
      const s = i ? 1 : -1, t = place(s * 84, f.eyes.latitude + 2, 1.02);
      if (t.z > -0.15) { ctx.beginPath(); ctx.moveTo(p.x + s * r * p.sx, p.y); ctx.lineTo(t.x, t.y); ctx.stroke(); }
    });
    if (lenses[0].z > 0 && lenses[1].z > 0) {
      ctx.globalAlpha = 1; ctx.beginPath(); ctx.moveTo(lenses[0].x + r * lenses[0].sx, lenses[0].y + 0.02);
      ctx.quadraticCurveTo((lenses[0].x + lenses[1].x) / 2, lenses[0].y + 0.07, lenses[1].x - r * lenses[1].sx, lenses[1].y + 0.02); ctx.stroke();
    }
  }
  ctx.globalAlpha = 1;
}

/**
 * Draw the whole head. ctx is already scaled: 1 unit = head radius, y up.
 * angle: {putar, angguk, susul} in radians. g: colours and lines from the style sheet.
 */
export function drawHead(ctx, card, w, angle, g) {
  const k = card.head, r = k.hair;
  const W = warpOf(k.shape), at = placeOn(W), round = (s) => { ctx.beginPath(); ball(ctx, s, W); };
  const lx = k.width ?? 1, ly = k.height ?? 1;
  ctx.save(); ctx.scale(lx, ly);
  ctx.lineJoin = 'round';
  const shell = 1 + (r.thickness ?? 0.06);
  const lagged = { ...angle, turn: angle.turn + (angle.follow_through ?? 0) * 0.35 };
  const clumps = (r.clumps ?? []).filter((b) => !(k.hat && HATS.includes(k.hat.kind) && !['bow', 'crown'].includes(k.hat.kind) && b.latitude > 38)).map((b) => ({ b, p: at(b.longitude, b.latitude, lagged, b.r ?? 1) })).sort((a, b) => a.p.z - b.p.z);
  const top = k.top_ears, beard = card.face.beard, f = card.face, far = W || (f.nose?.kind && f.nose.forward > 0.1);
  const noseBehind = ['snout', 'beak'].includes(f.nose?.kind);
  const ears = top || k.no_ears || f.nose?.kind === 'beak' ? [] : [-1, 1].map((s) => at(s * 90, k.ears?.latitude ?? -6, angle, 1.0));
  const drawEar = (p, u = 1) => { ellipse(ctx, p.x, p.y, 0.15 * mix(0.75, 1, p.foreshorten) * u, 0.19 * u); fillAndStroke(ctx, g.skin, g);
    ctx.beginPath(); ctx.arc(p.x, p.y, 0.075 * u, -1.2, 1.6); ctx.lineWidth = g.thin * 0.7; ctx.strokeStyle = g.skin_line; ctx.stroke();
    const a = k.earrings; if (!a) return; const q = (a.size ?? 0.09) * u, y = p.y - 0.19 * u - q * 0.7, x = p.x - (angle.follow_through ?? 0) * 0.12;
    if (a.kind === 'cincin') { for (const [w, c] of [[g.thin * 1.9, g.line], [g.thin * 0.95, a.color]]) { ellipse(ctx, x, y - q * 0.4, q * 1.15, q * 1.35); ctx.lineWidth = w; ctx.strokeStyle = c; ctx.stroke(); } } else { ellipse(ctx, x, y, q, q); fillAndStroke(ctx, a.color, g, g.thin * 1.4); } };

  // behind the head
  for (const { b, p } of clumps) if (p.z < 0) clump(ctx, b, p, angle, g);
  if (!r.headscarf) for (const p of ears) if (p.z < 0 && Math.abs(p.x) > 0.8) drawEar(p);

  if (noseBehind) { drawNose(ctx, f, w, angle, g, at, false); ctx.globalAlpha = 1; }
  if (top) drawTopEars(ctx, top, angle, g, at, false);
  // hair shell and head
  round(1); fillAndStroke(ctx, g.skin, g, g.thickness * 1.0);
  const shade = () => { // a hard crescent-shaped shadow, not a ball highlight
    const [cx, cy] = g.light;
    const crescent = (shift, color) => { const q = new Path2D(); W ? q.rect(-3, -3, 6, 6) : q.rect(-2, -2, 4, 4); ball(q, 1.02, W, cx * shift, cy * shift); ctx.fillStyle = color; ctx.fill(q, 'evenodd'); };
    crescent(0.34, g.shade);
  };
  ctx.save(); round(1); ctx.clip(); if (k.patch) drawPatch(ctx, k.patch, angle, at, W); if (k.marks) drawMarks(ctx, k.marks, angle, g, at); shade(); ctx.restore();

  const hairEdge = [];
  if (r.line) for (let v = -90; v <= 90; v += 3) {
    const longitude = v - (angle.turn * 180) / Math.PI;
    hairEdge.push(at(longitude, r.headscarf ? 0 : hairline(r.line, longitude), angle, 1));
  }
  const faceVisible = Math.cos(wrapAngle(angle.turn)) > -0.35;
  if (r.headscarf) {
    round(shell); fillAndStroke(ctx, g.hair, g);
    if (faceVisible) {
      const opening = [];
      for (let a = 0; a < 360; a += 12) {
        const p = at(Math.cos(radians(a)) * r.headscarf.width, r.headscarf.latitude + Math.sin(radians(a)) * r.headscarf.height, angle, 1, true);
        if (p.z < 0) { const n = Math.hypot(p.x, p.y) || 1; p.x /= n; p.y /= n; }
        opening.push(warped(p, W));
      }
      curve(ctx, opening, true); fillAndStroke(ctx, g.skin, g, g.thin * 1.3);
      ctx.save(); curve(ctx, opening, true); ctx.clip(); shade(); ctx.restore();
    }
  } else if (r.line) {
    const band = new Path2D(), edge = W ? 1.8 : 1.3, far = W ? 2.4 : 1.5;
    hairEdge.forEach((p, i) => (i ? band.lineTo(p.x * (i === hairEdge.length - 1 ? edge : 1), p.y) : band.moveTo(p.x * edge, p.y)));
    band.lineTo(far, W ? 2.4 : 1.6); band.lineTo(-far, W ? 2.4 : 1.6); band.closePath();
    ctx.save(); ctx.clip(band);
    round(shell); fillAndStroke(ctx, g.hair, g);
    ctx.save(); round(shell); ctx.clip();
    for (const [b, thickness] of r.shine ?? []) { // the shine strand follows the ball shape
      const p = []; for (let l = 30; l <= 88; l += 8) p.push(at(b, l, angle, shell * 0.97));
      if (p[0].z > 0.05) { curve(ctx, p); ctx.lineWidth = thickness; ctx.strokeStyle = g.shine; ctx.stroke(); }
    }
    ctx.restore(); ctx.restore();
    ctx.save(); round(shell); ctx.clip();
    tracePath(ctx, hairEdge, false); ctx.lineWidth = g.thin * 1.15; ctx.strokeStyle = g.line; ctx.stroke(); ctx.restore();
  }

  if (!r.headscarf) for (const p of ears) if (p.z > 0.05) drawEar(p, clamp((p.z - 0.05) * 5 + 0.35)); // grows out from behind the hair, without transparency
  if (faceVisible) { if (beard) drawBeard(ctx, beard, f, angle, g, at, W); ctx.save(); if (far) { ctx.beginPath(); ctx.rect(-2.4, -2.4, 4.8, 4.8); } else ellipse(ctx, 0, 0, 1.16, 1.1); ctx.clip(); drawFace(ctx, card, w, angle, g, W); ctx.restore(); }
  for (const { b, p } of clumps) if (p.z >= 0) clump(ctx, b, p, angle, g);

  if (top) drawTopEars(ctx, top, angle, g, at, true);
  if (k.hat) drawHat(ctx, k.hat, angle, g, W);
  const sweat = w.sweat ?? 0;
  if (sweat > 0.02) {
    const p = at(52, 30, angle, 1.0), s = 0.12 * sweat;
    if (p.z > 0) { ctx.globalAlpha = clamp(sweat * 2); ctx.beginPath(); ctx.moveTo(p.x, p.y + s * 1.6);
      ctx.bezierCurveTo(p.x + s * 1.3, p.y, p.x + s * 0.7, p.y - s, p.x, p.y - s); ctx.bezierCurveTo(p.x - s * 0.7, p.y - s, p.x - s * 1.3, p.y, p.x, p.y + s * 1.6);
      fillAndStroke(ctx, '#9fdcf5', g, g.thin * 0.8); ctx.globalAlpha = 1; }
  }
  ctx.restore();
}

function drawHat(ctx, t, angle, g, W) {
  const a = project(0, t.latitude, { ...angle, turn: 0 }, 1), y0 = Math.max(0.2, a.y), L0 = Math.sqrt(Math.max(0.05, 1.08 - y0 * y0)) + 0.06, rim = W ? W(L0, y0) : { x: L0, y: y0 }, y = rim.y, L = rim.x;
  if (HATS.includes(t.kind)) return drawMoreHats(ctx, t, angle, g, y, L);
  if (t.kind === 'peci') {
    ctx.beginPath(); ctx.moveTo(-L, y); ctx.lineTo(-L * 0.86, y + t.height); ctx.quadraticCurveTo(0, y + t.height * 1.14, L * 0.86, y + t.height);
    ctx.lineTo(L, y); ctx.quadraticCurveTo(0, y - 0.12, -L, y); ctx.closePath();
    fillAndStroke(ctx, t.color, g);
  } else { // peaked cap; the visor follows the head direction
    const p = project(0, t.latitude, angle, 1.45);
    const visor = () => { ctx.beginPath(); ctx.moveTo(-L * 0.75 + p.x * 0.35, y + 0.02); ctx.quadraticCurveTo(p.x * 1.15, y - 0.2 * Math.max(0, p.z) - 0.05, L * 0.75 + p.x * 0.35, y + 0.02);
      ctx.quadraticCurveTo(p.x * 0.6, y + 0.18, -L * 0.75 + p.x * 0.35, y + 0.02); ctx.closePath(); fillAndStroke(ctx, t.brim ?? t.color, g); };
    if (p.z < 0) visor();
    ctx.beginPath(); ctx.moveTo(-L, y); ctx.bezierCurveTo(-L, y + t.height * 1.3, L, y + t.height * 1.3, L, y); ctx.quadraticCurveTo(0, y - 0.1, -L, y); ctx.closePath();
    fillAndStroke(ctx, t.color, g);
    if (p.z >= 0) visor();
  }
}
