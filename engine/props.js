// Small 2D props that can be held. Drawn with the same line as the characters so they blend in.
import { smooth, clamp } from './time.js';
import { trace } from './drawn.js';

const outline = (c, g, fill) => { c.lineWidth = 0.014; c.strokeStyle = g.line; c.lineJoin = c.lineCap = 'round'; c.stroke(); if (fill) { c.fillStyle = fill; c.fill(); } };
const box = (c, x, y, w, h, r = 0.01) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
/** name: [width, height, draw(ctx, style, data)]; point (0, 0) is bottom centre, y up, metres. */
export const PROPS = {
  gelas: [0.16, 0.2, (c, g, i) => { c.beginPath(); c.moveTo(-0.045, 0.01); c.lineTo(-0.055, 0.14); c.lineTo(0.055, 0.14); c.lineTo(0.045, 0.01); c.closePath(); outline(c, g, 'rgba(235,245,240,.9)'); c.beginPath(); c.moveTo(-0.044, 0.018); c.lineTo(-0.051, 0.105); c.lineTo(0.051, 0.105); c.lineTo(0.044, 0.018); c.closePath(); c.fillStyle = i.color ?? '#8a4a24'; c.fill(); }],
  cangkir: [0.2, 0.16, (c, g, i) => { c.beginPath(); c.arc(0.06, 0.06, 0.03, 0, 7); outline(c, g); box(c, -0.055, 0.01, 0.11, 0.1, 0.025); outline(c, g, i.color ?? '#f3ead8'); }],
  ponsel: [0.12, 0.2, (c, g, i) => { box(c, -0.042, 0.01, 0.084, 0.165, 0.014); outline(c, g, '#2c3440'); box(c, -0.032, 0.026, 0.064, 0.132, 0.006); c.fillStyle = i.color ?? '#8fd3e8'; c.fill(); }],
  kertas: [0.24, 0.3, (c, g, i) => { c.save(); c.rotate(0.06); box(c, -0.09, 0.01, 0.18, 0.25, 0.006); outline(c, g, i.color ?? '#fbf6e8'); c.strokeStyle = '#8c7f78'; c.lineWidth = 0.007; for (let y = 0.06; y < 0.22; y += 0.035) { c.beginPath(); c.moveTo(-0.065, y); c.lineTo(y > 0.18 ? 0.02 : 0.065, y); c.stroke(); } c.restore(); }],
  amplop: [0.26, 0.2, (c, g, i) => { box(c, -0.11, 0.01, 0.22, 0.15, 0.008); outline(c, g, i.color ?? '#e9c48b'); c.beginPath(); c.moveTo(-0.11, 0.155); c.lineTo(0, 0.07); c.lineTo(0.11, 0.155); outline(c, g); }],
  buku: [0.26, 0.28, (c, g, i) => { box(c, -0.095, 0.01, 0.19, 0.24, 0.012); outline(c, g, i.color ?? '#c7512f'); c.fillStyle = '#f7ecd2'; c.fillRect(-0.055, 0.14, 0.11, 0.06); c.fillStyle = g.line; c.globalAlpha = 0.25; c.fillRect(-0.095, 0.012, 0.022, 0.236); c.globalAlpha = 1; }],
  tas: [0.42, 0.44, (c, g, i) => { c.beginPath(); c.arc(0, 0.27, 0.07, 0, Math.PI); outline(c, g); box(c, -0.16, 0.01, 0.32, 0.29, 0.06); outline(c, g, i.color ?? '#3f6b8c'); box(c, -0.11, 0.03, 0.22, 0.12, 0.03); outline(c, g, i.color2 ?? '#34597a'); }],
  kantong: [0.32, 0.36, (c, g, i) => { c.beginPath(); c.arc(0, 0.24, 0.055, 0, Math.PI); outline(c, g); c.beginPath(); c.moveTo(-0.11, 0.25); c.quadraticCurveTo(-0.15, 0.04, -0.09, 0.01); c.lineTo(0.09, 0.01); c.quadraticCurveTo(0.15, 0.04, 0.11, 0.25); c.closePath(); outline(c, g, i.color ?? '#e5533d'); }],
  piring: [0.34, 0.14, (c, g, i) => { c.beginPath(); c.ellipse(0, 0.03, 0.14, 0.024, 0, 0, 7); outline(c, g, '#fbf6ea'); c.beginPath(); c.ellipse(0, 0.055, 0.085, 0.04, 0, 0, 7); outline(c, g, i.color ?? '#e9b44c'); }],
  piring_kosong: [0.34, 0.1, (c, g) => { c.beginPath(); c.ellipse(0, 0.035, 0.14, 0.026, 0, 0, 7); outline(c, g, '#fbf6ea'); c.beginPath(); c.ellipse(0, 0.038, 0.085, 0.012, 0, 0, 7); c.lineWidth = 0.006; c.strokeStyle = '#cdbfa6'; c.stroke(); }],
  kue: [0.36, 0.36, (c, g, i) => { const y = 0.05, h = 0.15; c.beginPath(); c.ellipse(0, 0.03, 0.165, 0.024, 0, 0, 7); outline(c, g, '#fbf6ea'); // birthday cake: layers, dripping icing, candles
    c.beginPath(); c.roundRect(-0.13, y, 0.26, h, 0.02); outline(c, g, i.color ?? '#7a4a2e'); c.fillStyle = '#fbe8c8'; c.fillRect(-0.122, y + 0.055, 0.244, 0.024);
    c.beginPath(); c.moveTo(-0.13, y + h - 0.02); for (let k = 0; k < 5; k++) { const x = -0.13 + k * 0.052; c.quadraticCurveTo(x + 0.006, y + h - (k % 2 ? 0.085 : 0.06), x + 0.026, y + h - (k % 2 ? 0.085 : 0.06)); c.quadraticCurveTo(x + 0.046, y + h - 0.055, x + 0.052, y + h - 0.035); } c.lineTo(0.13, y + h); c.quadraticCurveTo(0.13, y + h + 0.02, 0.1, y + h + 0.02); c.lineTo(-0.1, y + h + 0.02); c.quadraticCurveTo(-0.13, y + h + 0.02, -0.13, y + h); c.closePath(); outline(c, g, '#f7a8b8');
    for (const [k, col] of [[-0.06, '#33658a'], [0, '#f2a541'], [0.06, '#1f7a6b']]) { c.beginPath(); c.roundRect(k - 0.008, y + h + 0.016, 0.016, 0.065, 0.004); outline(c, g, col); c.beginPath(); c.moveTo(k, y + h + 0.125); c.quadraticCurveTo(k + 0.018, y + h + 0.098, k, y + h + 0.086); c.quadraticCurveTo(k - 0.018, y + h + 0.098, k, y + h + 0.125); c.fillStyle = '#ffb627'; c.fill(); } }],
  gorengan: [0.22, 0.16, (c, g, i) => { c.beginPath(); c.moveTo(-0.075, 0.03); c.bezierCurveTo(-0.1, 0.1, -0.03, 0.135, 0.01, 0.115); c.bezierCurveTo(0.07, 0.14, 0.1, 0.07, 0.078, 0.032); c.bezierCurveTo(0.04, 0.005, -0.04, 0.005, -0.075, 0.03); c.closePath(); outline(c, g, i.color ?? '#e0983a'); c.fillStyle = '#b8691f'; for (const [x, y] of [[-0.035, 0.07], [0.02, 0.055], [0.045, 0.09], [-0.005, 0.095]]) { c.beginPath(); c.ellipse(x, y, 0.011, 0.007, 0.5, 0, 7); c.fill(); } }],
  uang: [0.26, 0.16, (c, g, i) => { c.save(); c.rotate(-0.08); box(c, -0.1, 0.015, 0.2, 0.1, 0.006); outline(c, g, i.color ?? '#e07a8b'); c.beginPath(); c.arc(0, 0.065, 0.026, 0, 7); c.fillStyle = '#fbe9dc'; c.fill(); c.restore(); }],
  bola: [0.3, 0.3, (c, g, i) => { c.beginPath(); c.arc(0, 0.12, 0.11, 0, 7); outline(c, g, i.color ?? '#f2a541'); c.beginPath(); c.arc(0.05, 0.12, 0.11, 2.2, 4.1); outline(c, g); }],
  bunga: [0.24, 0.42, (c, g, i) => { c.beginPath(); c.moveTo(0, 0.01); c.quadraticCurveTo(0.02, 0.15, 0, 0.27); c.lineWidth = 0.02; c.strokeStyle = '#3d7a4a'; c.stroke(); for (let k = 0; k < 5; k++) { const a = k * 1.257; c.beginPath(); c.arc(Math.cos(a) * 0.045, 0.3 + Math.sin(a) * 0.045, 0.035, 0, 7); outline(c, g, i.color ?? '#e4572e'); } c.beginPath(); c.arc(0, 0.3, 0.028, 0, 7); c.fillStyle = '#f6d365'; c.fill(); }],
  kunci: [0.3, 0.18, (c, g, i) => { c.beginPath(); c.arc(-0.06, 0.08, 0.042, 0, 7); c.moveTo(-0.018, 0.08); c.lineTo(0.11, 0.08); c.lineTo(0.11, 0.04); c.moveTo(0.072, 0.08); c.lineTo(0.072, 0.048); c.lineJoin = c.lineCap = 'round'; c.lineWidth = 0.044; c.strokeStyle = g.line; c.stroke(); c.lineWidth = 0.02; c.strokeStyle = i.color ?? '#e0b04a'; c.stroke(); }],
  router: [0.34, 0.3, (c, g, i) => { for (const x of [-0.1, 0.1]) { c.beginPath(); c.moveTo(x, 0.08); c.lineTo(x * 1.25, 0.26); c.lineWidth = 0.034; c.strokeStyle = g.line; c.stroke(); c.lineWidth = 0.014; c.strokeStyle = '#3a4350'; c.stroke(); } box(c, -0.14, 0.01, 0.28, 0.09, 0.02); outline(c, g, i.color ?? '#f3efe4'); [0, 1, 2].forEach((k) => { c.beginPath(); c.arc(-0.07 + k * 0.045, 0.055, 0.011, 0, 7); c.fillStyle = i.off ? '#8c8f93' : ['#39b36b', '#39b36b', '#f0a63a'][k]; c.fill(); }); }],
  kabel: [0.26, 0.34, (c, g, i) => { c.beginPath(); c.moveTo(0, 0.2); c.bezierCurveTo(0.1, 0.14, -0.12, 0.1, 0.02, 0.02); c.lineWidth = 0.038; c.strokeStyle = g.line; c.stroke(); c.lineWidth = 0.018; c.strokeStyle = i.color ?? '#4a5566'; c.stroke(); for (const x of [-0.025, 0.025]) { c.beginPath(); c.moveTo(x, 0.27); c.lineTo(x, 0.315); c.lineWidth = 0.022; c.strokeStyle = g.line; c.stroke(); c.lineWidth = 0.01; c.strokeStyle = '#d9d4c6'; c.stroke(); } box(c, -0.05, 0.19, 0.1, 0.085, 0.02); outline(c, g, i.color ?? '#4a5566'); }],
  kotak: [0.44, 0.38, (c, g, i) => { box(c, -0.17, 0.01, 0.34, 0.27, 0.01); outline(c, g, i.color ?? '#c99a62'); c.fillStyle = i.ribbon ?? '#e8d6ae'; c.fillRect(-0.03, 0.015, 0.06, 0.26); }],
};

/** Seconds of each bite after the eating action starts. */
export const BITES = [0.42, 1.12, 1.82];
/** Flat props lie down when not held; other props stand. */
/** A prop from the list, or one drawn by hand: { size: [width, height], shapes: [{ points, color, ... }] } in metres, (0, 0) at the bottom centre. */
export const propOf = (d) => (d.shapes ? [d.size[0], d.size[1], (c, g) => d.shapes.forEach((s) => drawShape(c, s, g))] : PROPS[d.kind]);
function drawShape(c, s, g) {
  trace(c, s.points, s); c.lineJoin = c.lineCap = 'round'; const w = s.width ?? 0.02;
  if (s.line !== false) { c.lineWidth = s.open ? w + 0.014 : 0.014; c.strokeStyle = g.line; c.stroke(); }
  if (s.open) { c.lineWidth = w; c.strokeStyle = s.color; c.stroke(); } else { c.fillStyle = s.color; c.fill(); }
}
/** Small props sit inside the fist, this far above their bottom edge; the others stand on the hand. */
export const GRIP = { kunci: 0.08 };
/** Eaten or drunk from: one helping does not make the dish disappear. The same names as DISHES in stage/direction.py. */
export const DISHES = new Set(['piring', 'gelas', 'cangkir']);
export const FLAT_PROPS = new Set(['kertas', 'amplop', 'uang', 'buku', 'ponsel', 'kunci', 'kabel']);

const ONE_HANDED = new Set(['wave', 'think', 'hold', 'facepalm', 'scratch_head']), otherHand = (s) => (s === 'left' ? 'right' : 'left');
/** Free sequences also avoid the hand that holds a prop: one-handed motion is mirrored to the empty hand, two-handed motion only uses the empty ones. `tangan` in the action forces a side. */
export function switchHand(r, H, forced) {
  const used = ['right', 'left'].filter((s) => r.steps?.some((l) => l[`hand_${s}`])), omit = (l, S) => Object.fromEntries(Object.entries(l).filter(([k]) => !S.includes(k)));
  if (used.length !== 1) return used.some((s) => H[s]) ? { ...r, steps: r.steps.map((l) => omit(l, ['right', 'left'].filter((s) => H[s]).map((s) => `hand_${s}`))) } : r;
  const s = used[0], target = forced ?? (!H[s] ? s : !H[otherHand(s)] ? otherHand(s) : null);
  if (target === s) return r;
  if (!target) return { ...r, steps: r.steps.map((l) => omit(l, [`hand_${s}`])) };
  const negate = (o, K) => o && Object.fromEntries(Object.entries(o).map(([k, v]) => [k, K.includes(k) ? -v : v]));
  return { ...r, steps: r.steps.map((l) => ({ ...omit(l, [`hand_${s}`]), ...(l[`hand_${s}`] ? { [`hand_${target}`]: l[`hand_${s}`] } : {}), ...(l.head ? { head: negate(l.head, ['turn', 'tilt']) } : {}), ...(l.body ? { body: negate(l.body, ['turn', 'tilt', 'shift']) } : {}) })) };
}

/** Choose the hand for each event: props are taken and received with an empty hand, one-handed motion uses the hand that holds nothing. Returns warnings. */
export function assignHands(R) {
  const held = Object.fromEntries(R.characters.map((t) => [t.name, {}])), errors = [];
  const freeHand = (n, preferred = 'right') => (!held[n][preferred] ? preferred : !held[n][otherHand(preferred)] ? otherHand(preferred) : null), holdingHand = (n, b) => ['right', 'left'].find((s) => held[n]?.[s] === b), kinds = Object.fromEntries((R.props ?? []).map((b) => [b.name, b.kind]));
  const handsFull = (n, b, t) => errors.push(`${n}: kedua tangan penuh, tidak bisa memegang ${b} pada detik ${t.toFixed(1)}; taruh atau beri dulu salah satu`);
  for (const b of R.props ?? []) if (b.held_by && held[b.held_by]) { const s = freeHand(b.held_by); if (!s) { handsFull(b.held_by, b.name, 0); continue; } held[b.held_by][s] = b.name; b.side_of = s; }
  for (const { n, e } of R.characters.flatMap((t) => (t.events ?? []).map((e) => ({ n: t.name, e }))).sort((a, b) => a.e.t - b.e.t)) {
    const k = e.do, H = held[n];
    if (k?.steps) e.do = switchHand(k, H, (e.prop && holdingHand(n, e.prop)) || e.hand); // a motion about a held prop is made by the hand that holds it
    else if (k === 'take') {
      const giver = Object.keys(held).find((o) => holdingHand(o, e.prop)), s = holdingHand(n, e.prop) ?? freeHand(n, e.hand); if (giver && giver !== n) held[giver][holdingHand(giver, e.prop)] = null;
      if (!s) handsFull(n, e.prop, e.t); e.hand = s ?? 'right'; H[e.hand] = e.prop;
    } else if (k === 'eat') { e.hand = holdingHand(n, e.prop) ?? freeHand(n, e.hand) ?? 'right'; if (DISHES.has(kinds[e.prop])) H[e.hand] = e.prop; else if (H[e.hand] === e.prop) H[e.hand] = null;
    } else if (k === 'put') { e.hand = holdingHand(n, e.prop) ?? e.hand ?? 'right'; if (H[e.hand] === e.prop) H[e.hand] = null; }
    else if (k === 'give') {
      e.hand = holdingHand(n, e.prop) ?? e.hand ?? 'right'; if (H[e.hand] === e.prop) H[e.hand] = null; if (!held[e.to]) continue;
      const s = freeHand(e.to); if (!s) handsFull(e.to, e.prop, e.t); e.receive = s ?? 'right'; held[e.to][e.receive] = e.prop;
      const q = R.characters.find((o) => o.name === e.to).events.find((o) => o.do === '_receive' && o.from === n && Math.abs(o.t - e.t - 0.15) < 1e-6); if (q) q.hand = e.receive;
    } else if (ONE_HANDED.has(k)) e.hand = freeHand(n, e.hand) ?? 'none';
    else if (k === 'type') { const s = ['right', 'left'].find((x) => kinds[H[x]] === 'ponsel'); if (s) e.phone = s; }
    else if (k === 'point' || k === 'hands_on_hips' || k === 'fold_arms') e.full = ['right', 'left'].filter((s) => H[s]);
  }
  return errors;
}

/** Location history of a prop: it moves between set points and characters' hands. */
/** Props that share one point on a table stand next to each other; an empty plate stays under its food. Returns nothing, each history gets its own shift per point. */
export function spreadProps(histories, points, obstacles = []) {
  for (const [name, q] of Object.entries(points ?? {})) {
    if (q.kind !== 'surface') continue;
    const here = [...histories].filter((b) => b.stages.some((h) => h.points === name)); if (here.length < 2) continue;
    const slots = []; for (const b of here) { const plate = b.data.kind === 'piring_kosong', partner = slots.find((s) => s.length === 1 && (s[0].data.kind === 'piring_kosong') !== plate && propOf((plate ? s[0] : b).data)[0] <= 0.36 && !FLAT_PROPS.has((plate ? s[0] : b).data.kind) && FOOD.has((plate ? s[0] : b).data.kind)); if (partner) partner.push(b); else slots.push([b]); }
    if (slots.length < 2) continue;
    const box = obstacles.find(([x, z, h, w, d, y0 = 0]) => { const a = (h * Math.PI) / 180, dx = q.pos[0] - x, dz = q.pos[2] - z; return y0 < q.pos[1] && Math.abs(dx * Math.cos(a) - dz * Math.sin(a)) <= w / 2 && Math.abs(dx * Math.sin(a) + dz * Math.cos(a)) <= d / 2; });
    const [cx, cz, h, w, d] = box ?? [q.pos[0], q.pos[2], 0, 0.9, 0.3], a = (h * Math.PI) / 180 + (w >= d ? 0 : Math.PI / 2), axis = [Math.cos(a), -Math.sin(a)], room = Math.max(w, d) / 2 - 0.16, at = (q.pos[0] - cx) * axis[0] + (q.pos[2] - cz) * axis[1];
    const width = (s) => Math.max(...s.map((b) => propOf(b.data)[0] * (b.data.scale ?? 1))) + 0.05, total = slots.reduce((n, s) => n + width(s), 0), squeeze = Math.min(1, (2 * room + 0.2) / total);
    let u = clamp(at - (total * squeeze) / 2, -room - 0.1, Math.max(-room - 0.1, room + 0.1 - total * squeeze)); for (const s of slots) { const k = width(s) * squeeze, shift = u + k / 2 - at; u += k; for (const b of s) (b.spread ??= {})[name] = [axis[0] * shift, axis[1] * shift]; }
  }
}
const FOOD = new Set(['gorengan', 'kue', 'roti', 'nasi', 'mie', 'buah', 'donat', 'apel', 'pisang']);
export class PropHistory {
  constructor(data, world) {
    this.data = data; this.world = world; this.origin = data.at; this.stages = [{ t: -99, points: data.at, hold: data.held_by, side_of: data.side_of }];
  }
  moveTo(t, destination) { this.stages.push({ t, ...destination }); this.stages.sort((a, b) => a.t - b.t); }
  /** Size of the remaining food: shrinks with each bite. */
  remaining(t) { return Math.max(0.3, 1 - 0.27 * (this.bites ?? []).filter((x) => x <= t).length); }
  atStage(h, t) { return h.finished ? null : h.hold ? this.world.handAt(h.hold, h.side_of ?? 'right', t, GRIP[this.data.kind]) : this.resting(h.points, t); }
  /** Where it stands on a point that it may share with other props. */
  resting(points, t) { const q = this.world.locate(points, t), s = q && typeof points === 'string' ? this.spread?.[points] : null; return s ? { ...q, x: q.x + s[0], z: q.z + s[1] } : q; }
  locate(t) {
    let i = this.stages.length - 1; while (i > 0 && this.stages[i].t > t) i--;
    const b = this.atStage(this.stages[i], t); if (!i) return b;
    const u = smooth((t - this.stages[i].t) / 0.14), a = u < 1 ? this.atStage(this.stages[i - 1], t) : null;
    return a && b ? { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u, z: a.z + (b.z - a.z) * u, hold: b.hold } : b;
  }
  get heldAt() { return (t) => { const h = this.stages.filter((x) => x.t <= t).at(-1); return clamp(h?.hold ? 1 : 0); }; }
}
