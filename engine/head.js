// 2D head computed from angles: all features sit on a virtual ball, so it can turn 360 degrees without swapping images.
// Units: head radius = 1, head centre (0, 0), y up. Angles on the ball: longitude (+ = screen right) and latitude (+ = up), degrees.
import { mix, radians, clamp, wrapAngle } from './time.js';

export function project(longitude, latitude, { putar: turn, angguk: nod }, r = 1) {
  const o = radians(longitude) + turn, a = radians(latitude);
  const x = Math.cos(a) * Math.sin(o), y = Math.sin(a), z = Math.cos(a) * Math.cos(o);
  return {
    x: x * r,
    y: (y * Math.cos(nod) + z * Math.sin(nod)) * r,
    z: z * Math.cos(nod) - y * Math.sin(nod),
    foreshorten: Math.abs(Math.cos(o)), // horizontal foreshortening
  };
}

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

function fillAndStroke(ctx, color, g, thickness = g.tebal) {
  if (thickness > 0) { ctx.lineWidth = thickness; ctx.strokeStyle = g.garis; ctx.stroke(); }
  if (color) { ctx.fillStyle = color; ctx.fill(); }
}

function clump(ctx, k, p, angle, g) {
  const color = k.warna ?? g.rambut;
  const s = k.ukuran;
  if (k.bentuk === 'duri') {
    const heading = Math.atan2(p.y, p.x), n = { x: -Math.sin(heading), y: Math.cos(heading) };
    const inner = 0.8, outer = 1 + s * 1.5;
    const q = { x: p.x / Math.hypot(p.x, p.y, 1e-6), y: p.y / Math.hypot(p.x, p.y, 1e-6) };
    const length = Math.hypot(p.x, p.y);
    tracePath(ctx, [{ x: q.x * inner * length - n.x * s * 0.62, y: q.y * inner * length - n.y * s * 0.62 },
      { x: q.x * outer * length + n.x * s * (k.condong ?? 0), y: q.y * outer * length + n.y * s * (k.condong ?? 0) },
      { x: q.x * inner * length + n.x * s * 0.62, y: q.y * inner * length + n.y * s * 0.62 }]);
  } else if (k.bentuk === 'ekor') { // a ponytail falls down; its tip lags behind the head
    const a = angle.susul ?? 0, L = k.panjang ?? 0.9;
    curve(ctx, [{ x: p.x - s * 0.5, y: p.y + s * 0.3 }, { x: p.x + s * 0.5, y: p.y + s * 0.3 },
      { x: p.x + s * 0.62 + a * 0.3, y: p.y - L * 0.5 }, { x: p.x + a * 0.75, y: p.y - L },
      { x: p.x - s * 0.62 + a * 0.3, y: p.y - L * 0.5 }], true);
  } else ellipse(ctx, p.x, p.y, s, s * (k.gepeng ?? 1));
  fillAndStroke(ctx, color, g);
}

/** Draw eyes, brows, nose, mouth, moustache, glasses. */
function drawFace(ctx, card, w, angle, g) {
  const f = card.wajah;
  const fade = (z) => clamp(z * 5);
  const place = (b, l, r = 1) => { const p = project(b, l, angle, r); p.sx = mix(1, p.foreshorten, 0.75); return p; };
  ctx.lineCap = ctx.lineJoin = 'round';

  const blush = Math.max(w.pipi ?? 0, f.rona ?? 0);
  if (blush > 0.01) for (const s of [-1, 1]) {
    const p = place(s * 40, f.mata.lintang - 20);
    if (p.z <= 0) continue;
    ctx.globalAlpha = 0.5 * blush * fade(p.z); ctx.fillStyle = g.pipi;
    ellipse(ctx, p.x, p.y, 0.17 * p.sx, 0.1); ctx.fill();
  }

  /** Eyelashes: a thick upper lid line widening toward the outer corner, with two strands (one when below 0.7, so they do not clump). n = -1 for a closed smiling eye. */
  const lashes = (p, s, rx, y, n = 1) => {
    if (!f.mata.bulu) return;
    const u = f.mata.ukuran * f.mata.bulu, X = p.x + s * rx * 1.05;
    ctx.strokeStyle = g.fitur; ctx.lineWidth = g.tipis * 1.05;
    ctx.beginPath(); ctx.moveTo(p.x - s * rx * 0.9, y - u * 0.05); ctx.quadraticCurveTo(p.x + s * rx * 0.3, y + u * 0.34 * Math.max(n, 0), X + s * u * 0.8 * p.sx, y + u * 0.42); ctx.stroke();
    ctx.lineWidth = g.tipis * 0.75;
    for (const [a, b, c] of f.mata.bulu < 0.7 ? [[-0.1, 0.75, 1.15]] : [[0.1, 0.62, 0.95], [-0.5, 0.05, 1.05]]) { ctx.beginPath(); ctx.moveTo(X + s * u * a * p.sx, y + u * 0.18); ctx.lineTo(X + s * u * b * p.sx, y + u * c); ctx.stroke(); }
  };
  // the gaze shifts the eyes across the face surface
  const gx = clamp(w.tatap_x ?? 0, -1, 1), gy = clamp(w.tatap_y ?? 0, -1, 1);
  const eyes = [];
  for (const s of [-1, 1]) {
    const p = place(s * f.mata.jarak + gx * 5, f.mata.lintang + gy * 4);
    eyes.push(p);
    if (p.z <= 0.02) continue;
    ctx.globalAlpha = fade(p.z);
    const open = clamp((w.kelopak ?? 1) * (1 - (w.kedip ?? 0)), 0, 1.3);
    const widen = clamp(w.belalak ?? 0), u = f.mata.ukuran;
    const rx = u * mix(0.62, 1.55, widen) * p.sx, ry = u * mix(1, 1.6, widen);
    const smile = clamp(w.sipit ?? 0);
    if (open < 0.14 || smile > 0.75) { // closed: a line, or an arc when smiling
      const curl = smile > 0.75 ? u * 0.95 : -u * 0.12;
      ctx.beginPath(); ctx.moveTo(p.x - u * 1.25 * p.sx, p.y - curl * 0.3);
      ctx.quadraticCurveTo(p.x, p.y + curl, p.x + u * 1.25 * p.sx, p.y - curl * 0.3);
      ctx.lineWidth = g.tipis * 1.25; ctx.strokeStyle = g.fitur; ctx.stroke(); lashes(p, s, u * p.sx, p.y - curl * 0.1, -1);
      continue;
    }
    ctx.save();
    if (open < 1) { // the lid cuts the eye from above, tilted by the emotion
      const m = (w.alis_miring ?? 0) * 0.35 * s, lid = p.y + ry * (open * 2 - 1);
      ctx.beginPath(); ctx.moveTo(p.x - 1, lid - m); ctx.lineTo(p.x + 1, lid + m);
      ctx.lineTo(p.x + 1, p.y - 1); ctx.lineTo(p.x - 1, p.y - 1); ctx.closePath(); ctx.clip();
    }
    if (widen > 0.05) {
      ellipse(ctx, p.x, p.y, rx, ry); fillAndStroke(ctx, '#fffdf7', { garis: g.fitur }, g.tipis * 0.9);
      ellipse(ctx, p.x + gx * rx * 0.4, p.y + gy * ry * 0.4, u * 0.42 * p.sx, u * 0.46);
      ctx.fillStyle = g.fitur; ctx.fill();
    } else {
      ellipse(ctx, p.x, p.y, rx, ry); ctx.fillStyle = g.fitur; ctx.fill();
      ellipse(ctx, p.x - rx * 0.25, p.y + ry * 0.42, rx * 0.3, ry * 0.2); ctx.fillStyle = 'rgba(255,255,255,.8)'; ctx.fill();
    }
    ctx.restore();
    if (open < 0.9) {
      const m = (w.alis_miring ?? 0) * 0.35 * s * u * 1.3, lid = p.y + ry * (open * 2 - 1);
      ctx.beginPath(); ctx.moveTo(p.x - u * 1.25 * p.sx, lid - m); ctx.lineTo(p.x + u * 1.25 * p.sx, lid + m);
      ctx.lineWidth = g.tipis; ctx.strokeStyle = g.fitur; ctx.stroke();
    }
    lashes(p, s, Math.max(rx, open < 0.9 ? u * 1.15 * p.sx : 0), open < 0.9 ? p.y + ry * (open * 2 - 1) : p.y + ry * 0.72);
  }

  for (const s of [-1, 1]) {
    const tiltDiff = (w.alis_beda ?? 0) * s;
    const p = place(s * (f.mata.jarak + 1) + gx * 3, f.mata.lintang + f.alis.tinggi + 9 * ((w.alis ?? 0) + tiltDiff) + gy * 3);
    if (p.z <= 0.02) continue;
    ctx.globalAlpha = fade(p.z);
    const L = f.alis.panjang * p.sx, m = -(w.alis_miring ?? 0) * 0.15 * -s;
    ctx.beginPath(); ctx.moveTo(p.x - L, p.y - m); ctx.quadraticCurveTo(p.x, p.y + f.alis.lengkung, p.x + L, p.y + m);
    ctx.lineWidth = f.alis.tebal; ctx.strokeStyle = f.alis.warna ?? g.fitur; ctx.stroke();
  }

  if (f.hidung) { // gives a clear hint of direction while the head turns
    const a = place(0, f.hidung.lintang + 5, 1), b = place(0, f.hidung.lintang, 1 + f.hidung.maju), c = place(0, f.hidung.lintang - 7, 1);
    if (b.z > 0) {
      ctx.globalAlpha = fade(b.z);
      const side = Math.sin(wrapAngle(angle.putar)) >= 0 ? 1 : -1;
      ctx.beginPath(); ctx.moveTo(a.x, a.y);
      ctx.quadraticCurveTo(b.x + side * f.hidung.lebar, b.y, c.x - side * f.hidung.lebar * 0.2, c.y);
      ctx.lineWidth = g.tipis; ctx.strokeStyle = g.garisKulit; ctx.stroke();
    }
  }

  const m = place(0, f.mulut.lintang);
  if (m.z > 0) {
    ctx.globalAlpha = fade(m.z);
    const open = clamp(w.buka ?? 0), round = clamp(w.bulat ?? 0), smile = w.senyum ?? 0;
    const L = f.mulut.lebar * (w.lebar ?? 1) * mix(1, 0.5, round) * m.sx, skew = (w.mulut_miring ?? 0) * 0.07;
    if (open > 0.08) {
      const h = 0.03 + open * 0.2, l = smile * 0.1 * (1 - round);
      const cavity = new Path2D(), a = h * mix(0.25, 1, round);
      cavity.moveTo(m.x - L, m.y + l - skew);
      cavity.bezierCurveTo(m.x - L * 0.55, m.y + a, m.x + L * 0.55, m.y + a, m.x + L, m.y + l + skew);
      cavity.bezierCurveTo(m.x + L * 0.85, m.y - h * 1.15, m.x - L * 0.85, m.y - h * 1.15, m.x - L, m.y + l - skew);
      cavity.closePath(); if (f.mulut.warna) { ctx.lineWidth = g.tipis * 1.7; ctx.strokeStyle = f.mulut.warna; ctx.stroke(cavity); }
      ctx.fillStyle = '#4a1720'; ctx.fill(cavity);
      ctx.save(); ctx.clip(cavity);
      ellipse(ctx, m.x, m.y - h * 0.95, L * 0.62, h * 0.5); ctx.fillStyle = '#d3606a'; ctx.fill();
      if (round < 0.5 && open > 0.2) { ctx.fillStyle = '#fffaf0'; ctx.fillRect(m.x - L, m.y + Math.max(l, 0) * 0.3 + h * 0.02, L * 2, h); }
      ctx.restore();
      ctx.lineWidth = g.tipis * 0.9; ctx.strokeStyle = g.fitur; ctx.stroke(cavity);
    } else {
      const l = smile * 0.13, wave = (w.gelombang ?? 0) * 0.05;
      if (f.mulut.warna) { // lips: two arcs above and one below the mouth line
        const A = L * 0.74, y = m.y + l * 0.1, h = 0.05;
        ctx.beginPath(); ctx.moveTo(m.x - A, y); ctx.quadraticCurveTo(m.x - A * 0.45, y + h * 1.5, m.x, y + h * 0.75); ctx.quadraticCurveTo(m.x + A * 0.45, y + h * 1.5, m.x + A, y);
        ctx.quadraticCurveTo(m.x, y - h * 2.6 - l * 0.6, m.x - A, y); ctx.closePath(); ctx.fillStyle = f.mulut.warna; ctx.fill();
      }
      ctx.beginPath(); ctx.moveTo(m.x - L, m.y + l - skew);
      ctx.bezierCurveTo(m.x - L * 0.4, m.y - l + wave, m.x + L * 0.4, m.y - l - wave, m.x + L, m.y + l + skew);
      ctx.lineWidth = g.tipis; ctx.strokeStyle = g.fitur; ctx.stroke();
    }
  }

  if (f.kumis) {
    const p = place(0, f.mulut.lintang + 9.5, 1.01);
    if (p.z > 0) {
      ctx.globalAlpha = fade(p.z);
      const L = f.kumis.lebar * p.sx, h = f.kumis.tebal, n = (w.buka ?? 0) * 0.025;
      ctx.beginPath(); ctx.moveTo(p.x, p.y + h * 0.5 + n);
      for (const s of [1, -1]) {
        if (s < 0) ctx.moveTo(p.x, p.y + h * 0.5 + n);
        ctx.bezierCurveTo(p.x + s * L * 0.4, p.y + h * 1.1 + n, p.x + s * L * 0.8, p.y + h * 0.3 + n, p.x + s * L, p.y - h * (f.kumis.ujung ?? 0.4) + n);
        ctx.bezierCurveTo(p.x + s * L * 0.7, p.y - h * 0.8 + n, p.x + s * L * 0.3, p.y - h * 0.5 + n, p.x, p.y - h * 0.2 + n);
      }
      ctx.fillStyle = f.kumis.warna ?? g.rambut; ctx.fill();
    }
  }

  if (f.kacamata) {
    const r = f.kacamata.ukuran;
    ctx.lineWidth = g.tipis * 1.1; ctx.strokeStyle = f.kacamata.warna;
    const lenses = [-1, 1].map((s) => place(s * f.mata.jarak, f.mata.lintang, 1.04));
    lenses.forEach((p, i) => {
      if (p.z <= 0.02) return;
      ctx.globalAlpha = fade(p.z);
      if (f.kacamata.bentuk === 'kotak') { ctx.beginPath(); ctx.roundRect(p.x - r * p.sx, p.y - r * 0.72, 2 * r * p.sx, r * 1.44, r * 0.3); } else ellipse(ctx, p.x, p.y, r * p.sx, r);
      ctx.fillStyle = 'rgba(255,255,255,.16)'; ctx.fill(); ctx.stroke();
      const s = i ? 1 : -1, t = place(s * 84, f.mata.lintang + 2, 1.02);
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
  const k = card.kepala, r = k.rambut;
  const lx = k.lebar ?? 1, ly = k.tinggi ?? 1;
  ctx.save(); ctx.scale(lx, ly);
  ctx.lineJoin = 'round';
  const shell = 1 + (r.tebal ?? 0.06);
  const lagged = { ...angle, putar: angle.putar + (angle.susul ?? 0) * 0.35 };
  const clumps = (r.gumpal ?? []).map((b) => ({ b, p: project(b.bujur, b.lintang, lagged, b.r ?? 1) })).sort((a, b) => a.p.z - b.p.z);
  const ears = [-1, 1].map((s) => project(s * 90, k.telinga?.lintang ?? -6, angle, 1.0));
  const drawEar = (p, u = 1) => { ellipse(ctx, p.x, p.y, 0.15 * mix(0.75, 1, p.foreshorten) * u, 0.19 * u); fillAndStroke(ctx, g.kulit, g);
    ctx.beginPath(); ctx.arc(p.x, p.y, 0.075 * u, -1.2, 1.6); ctx.lineWidth = g.tipis * 0.7; ctx.strokeStyle = g.garisKulit; ctx.stroke();
    const a = k.anting; if (!a) return; const q = (a.ukuran ?? 0.09) * u, y = p.y - 0.19 * u - q * 0.7, x = p.x - (angle.susul ?? 0) * 0.12;
    if (a.jenis === 'cincin') { for (const [w, c] of [[g.tipis * 1.9, g.garis], [g.tipis * 0.95, a.warna]]) { ellipse(ctx, x, y - q * 0.4, q * 1.15, q * 1.35); ctx.lineWidth = w; ctx.strokeStyle = c; ctx.stroke(); } } else { ellipse(ctx, x, y, q, q); fillAndStroke(ctx, a.warna, g, g.tipis * 1.4); } };

  // behind the head
  for (const { b, p } of clumps) if (p.z < 0) clump(ctx, b, p, angle, g);
  if (!r.kerudung) for (const p of ears) if (p.z < 0 && Math.abs(p.x) > 0.8) drawEar(p);

  // hair shell and head
  ellipse(ctx, 0, 0, 1, 1); fillAndStroke(ctx, g.kulit, g, g.tebal * 1.0);
  const shade = () => { // a hard crescent-shaped shadow, not a ball highlight
    const [cx, cy] = g.cahaya;
    const crescent = (shift, color) => { const q = new Path2D(); q.rect(-2, -2, 4, 4); q.ellipse(cx * shift, cy * shift, 1.02, 1.02, 0, 0, 7); ctx.fillStyle = color; ctx.fill(q, 'evenodd'); };
    crescent(0.34, g.bayang);
  };
  ctx.save(); ellipse(ctx, 0, 0, 1, 1); ctx.clip(); shade(); ctx.restore();

  const hairEdge = [];
  for (let v = -90; v <= 90; v += 3) {
    const longitude = v - (angle.putar * 180) / Math.PI;
    hairEdge.push(project(longitude, r.kerudung ? 0 : hairline(r.garis, longitude), angle, 1));
  }
  const faceVisible = Math.cos(wrapAngle(angle.putar)) > -0.35;
  if (r.kerudung) {
    ellipse(ctx, 0, 0, shell, shell); fillAndStroke(ctx, g.rambut, g);
    if (faceVisible) {
      const opening = [];
      for (let a = 0; a < 360; a += 12) {
        const p = project(Math.cos(radians(a)) * r.kerudung.lebar, r.kerudung.lintang + Math.sin(radians(a)) * r.kerudung.tinggi, angle, 1);
        if (p.z < 0) { const n = Math.hypot(p.x, p.y) || 1; p.x /= n; p.y /= n; }
        opening.push(p);
      }
      curve(ctx, opening, true); fillAndStroke(ctx, g.kulit, g, g.tipis * 1.3);
      ctx.save(); curve(ctx, opening, true); ctx.clip(); shade(); ctx.restore();
    }
  } else if (r.garis) {
    const band = new Path2D();
    hairEdge.forEach((p, i) => (i ? band.lineTo(p.x * (i === hairEdge.length - 1 ? 1.3 : 1), p.y) : band.moveTo(p.x * 1.3, p.y)));
    band.lineTo(1.5, 1.6); band.lineTo(-1.5, 1.6); band.closePath();
    ctx.save(); ctx.clip(band);
    ellipse(ctx, 0, 0, shell, shell); fillAndStroke(ctx, g.rambut, g);
    ctx.save(); ellipse(ctx, 0, 0, shell, shell); ctx.clip();
    for (const [b, thickness] of r.kilap ?? []) { // the shine strand follows the ball shape
      const p = []; for (let l = 30; l <= 88; l += 8) p.push(project(b, l, angle, shell * 0.97));
      if (p[0].z > 0.05) { curve(ctx, p); ctx.lineWidth = thickness; ctx.strokeStyle = g.kilap; ctx.stroke(); }
    }
    ctx.restore(); ctx.restore();
    ctx.save(); ellipse(ctx, 0, 0, shell, shell); ctx.clip();
    tracePath(ctx, hairEdge, false); ctx.lineWidth = g.tipis * 1.15; ctx.strokeStyle = g.garis; ctx.stroke(); ctx.restore();
  }

  if (!r.kerudung) for (const p of ears) if (p.z > 0.05) drawEar(p, clamp((p.z - 0.05) * 5 + 0.35)); // grows out from behind the hair, without transparency
  if (faceVisible) { ctx.save(); ellipse(ctx, 0, 0, 1.16, 1.1); ctx.clip(); drawFace(ctx, card, w, angle, g); ctx.restore(); }
  for (const { b, p } of clumps) if (p.z >= 0) clump(ctx, b, p, angle, g);

  if (k.topi) drawHat(ctx, k.topi, angle, g);
  const sweat = w.keringat ?? 0;
  if (sweat > 0.02) {
    const p = project(52, 30, angle, 1.0), s = 0.12 * sweat;
    if (p.z > 0) { ctx.globalAlpha = clamp(sweat * 2); ctx.beginPath(); ctx.moveTo(p.x, p.y + s * 1.6);
      ctx.bezierCurveTo(p.x + s * 1.3, p.y, p.x + s * 0.7, p.y - s, p.x, p.y - s); ctx.bezierCurveTo(p.x - s * 0.7, p.y - s, p.x - s * 1.3, p.y, p.x, p.y + s * 1.6);
      fillAndStroke(ctx, '#9fdcf5', g, g.tipis * 0.8); ctx.globalAlpha = 1; }
  }
  ctx.restore();
}

function drawHat(ctx, t, angle, g) {
  const a = project(0, t.lintang, { ...angle, putar: 0 }, 1), y = Math.max(0.2, a.y), L = Math.sqrt(Math.max(0.05, 1.08 - y * y)) + 0.06;
  if (t.jenis === 'peci') {
    ctx.beginPath(); ctx.moveTo(-L, y); ctx.lineTo(-L * 0.86, y + t.tinggi); ctx.quadraticCurveTo(0, y + t.tinggi * 1.14, L * 0.86, y + t.tinggi);
    ctx.lineTo(L, y); ctx.quadraticCurveTo(0, y - 0.12, -L, y); ctx.closePath();
    fillAndStroke(ctx, t.warna, g);
  } else { // peaked cap; the visor follows the head direction
    const p = project(0, t.lintang, angle, 1.45);
    const visor = () => { ctx.beginPath(); ctx.moveTo(-L * 0.75 + p.x * 0.35, y + 0.02); ctx.quadraticCurveTo(p.x * 1.15, y - 0.2 * Math.max(0, p.z) - 0.05, L * 0.75 + p.x * 0.35, y + 0.02);
      ctx.quadraticCurveTo(p.x * 0.6, y + 0.18, -L * 0.75 + p.x * 0.35, y + 0.02); ctx.closePath(); fillAndStroke(ctx, t.lidah ?? t.warna, g); };
    if (p.z < 0) visor();
    ctx.beginPath(); ctx.moveTo(-L, y); ctx.bezierCurveTo(-L, y + t.tinggi * 1.3, L, y + t.tinggi * 1.3, L, y); ctx.quadraticCurveTo(0, y - 0.1, -L, y); ctx.closePath();
    fillAndStroke(ctx, t.warna, g);
    if (p.z >= 0) visor();
  }
}
