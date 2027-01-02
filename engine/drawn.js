// Parts of a character that an agent or owner drew by hand: wings, antlers, a cape, scars, anything that parts.js does not have.
// Each part is an outline around an anchor on the head or the body, so it turns, tilts, and follows through with the character.
import { clamp, mix, radians } from './time.js';
import { project } from './head.js';

/** The outline of a hand-drawn shape: straight, curved through the points, closed or open. */
export function trace(ctx, P, d) {
  ctx.beginPath();
  if (!d.curved || P.length < 3) { P.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); if (!d.open) ctx.closePath(); return; }
  const n = P.length, mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  if (d.open) { ctx.moveTo(...P[0]); for (let i = 1; i < n - 1; i++) ctx.quadraticCurveTo(...P[i], ...(i === n - 2 ? P[n - 1] : mid(P[i], P[i + 1]))); return; }
  ctx.moveTo(...mid(P[n - 1], P[0])); for (let i = 0; i < n; i++) ctx.quadraticCurveTo(...P[i], ...mid(P[i], P[(i + 1) % n])); ctx.closePath();
}

/** Draw the parts of one place ("head" or "body"). front = false draws what is behind it. Head units: head radius. Body units: body height. */
export function drawOwn(ctx, card, r, p, g, on, front) {
  for (const d of card.drawn ?? []) {
    if ((d.on ?? 'head') !== on) continue;
    for (const s of d.mirror ? [1, -1] : [1]) {
      const head = on === 'head', turn = head ? p.head_turn : p.body_turn, longitude = (d.at?.[0] ?? 0) * s, o = radians(longitude) + turn;
      const z = head ? project(longitude, d.at?.[1] ?? 0, { turn, nod: p.nod ?? 0 }).z : Math.cos(o);
      if ((z >= -0.05) !== front || (d.flat && z < 0.05)) continue;
      ctx.save();
      let unit, thickness;
      if (head) {
        const q = project(longitude, d.at?.[1] ?? 0, { turn, nod: p.nod ?? 0 }, d.flat ? 1 : 0.94), k = card.head;
        ctx.translate(r.head.x, r.head.y); ctx.rotate(-(p.head_tilt ?? 0) - r.tilt * 0.6); unit = r.R; ctx.translate(q.x * unit * (k.width ?? 1), q.y * unit * (k.height ?? 1)); thickness = g.thickness;
      } else {
        const a = radians(longitude), half = card.body.width / 2, q = r.point(Math.sin(a) * half, r.T * (d.at?.[1] ?? 0.6), Math.cos(a) * half * 0.6);
        ctx.translate(q.x, q.y); ctx.rotate(-r.tilt); unit = card.body.height; thickness = g.thickness_m / unit * 2;
      }
      const narrow = mix(d.flat ? 0.1 : 0.4, 1, Math.abs(Math.cos(o))), lag = (p.follow_through ?? 0) * (d.sway ?? 0.2);
      ctx.scale(unit, unit);
      const move = (k) => (d.name && p[`drawn_${d.name}_${k}`]) || 0, turned = move('angle'), C = Math.cos(turned), S = Math.sin(turned), big = Math.max(0, 1 + move('grow'));
      trace(ctx, d.points.map(([x, y]) => { const u = (x * C - y * S) * big + move('side'), v = (x * S + y * C) * big + move('up'); return [u * s * narrow + lag * Math.hypot(u, v), v]; }), d);
      ctx.lineJoin = ctx.lineCap = 'round';
      if (d.open) { const w = d.width ?? 0.08; if (d.line !== false) { ctx.lineWidth = w + thickness; ctx.strokeStyle = g.line; ctx.stroke(); } ctx.lineWidth = w; ctx.strokeStyle = d.color; ctx.stroke(); }
      else { if (d.line !== false) { ctx.lineWidth = thickness; ctx.strokeStyle = g.line; ctx.stroke(); } ctx.globalAlpha = clamp(d.opacity ?? 1); ctx.fillStyle = d.color; ctx.fill(); }
      ctx.restore();
    }
  }
}
