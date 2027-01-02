// Lying in bed, and legs that bring the hand within reach.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Actor, bedAt, headOnPillow, onSheet } from '../../engine/motion.js';
import { skeleton } from '../../engine/body.js';
import { card, world, KAM } from './helpers.js';
const bed = { x: 0, z: 0, height: 0.48, length: 2, head: 180, facing: 90, cover: '#7a3b5e', beside: [0.9, 0], floor: 0 };
const place = (extra = {}) => { const w = world(), old = w.locate; return Object.assign(w, { locate: (n, t) => (n === 'bed' ? bed : Array.isArray(n) ? { x: n[0], y: 0, z: n[1], floor: 0 } : old(n, t)), ...extra }); };
const person = (events, extra = {}, w = place()) => new Actor(card(), { name: 'raka', position: [0, 0, 0], facing: 0, events, ...extra }, w);
const head = (P, t, cam = KAM) => { const p = P.pose(t, cam), h = skeleton(P.card, p).head; return { p, q: onSheet(p, h.x, h.y) }; };

test('a character placed in bed has the head on the pillow from every side', () => {
  const P = person([], { lie: bedAt(bed) }), H = headOnPillow(bedAt(bed));
  for (const cam of [{ x: 4, z: 0 }, { x: -4, z: 0 }, { x: 0, z: 5 }, { x: 3, z: 3 }]) { const { q, p } = head(P, 1, cam); assert.ok(Math.hypot(q.x - H[0], q.z - H[2]) < 0.35 && q.y > 0.6 && q.y < 1.25, JSON.stringify([cam, q, H])); assert.ok(Math.abs(p.head_turn) < 1); }
});
test('seen from the side the body is nearly flat', () => {
  const P = person([], { lie: bedAt(bed) }), { p, q } = head(P, 1, { x: 4, z: 0 }), feet = onSheet(p, 0, 0);
  assert.ok(feet.z - q.z > 1 && Math.abs(feet.y - q.y) < 0.45, JSON.stringify([feet, q]));
});
test('lying down and getting up have no jumps and end beside the bed', () => {
  const P = person([{ t: 1, do: 'lie', at: 'bed' }, { t: 5, do: 'stand' }], { position: [0.9, 0, 0] }); let before = head(P, 0.5).q;
  for (let t = 0.5 + 1 / 30; t < 7; t += 1 / 30) { const { q } = head(P, t); assert.ok(Math.hypot(q.x - before.x, q.y - before.y, q.z - before.z) < 0.16, `melompat di ${t.toFixed(2)}`); before = q; }
  const q = P.locate(6.5); assert.deepEqual([q.x, q.z], [0.9, 0]); assert.equal(P.pose(6.5, KAM).sheet, undefined);
});
test('from far away the character walks to the bed first', () => {
  const P = person([{ t: 1, do: 'lie', at: 'bed' }], { position: [3, 0, 1] }); assert.ok(P.segments.some((s) => s.steps && Math.abs(s.to[0] - 0.9) < 1e-6)); assert.ok(P.valueAt('lie', 1.5) < 0.1 && P.valueAt('lie', 8) > 0.95);
});
test('the legs bring a distant prop within reach before the hand goes out', () => {
  const at = { cup: { x: 3, y: 0.8, z: 0 } }, w = place({ isTarget: (n) => n === 'cup', foothold: () => [2.4, 0], route: undefined }), old = w.locate; w.locate = (n, t) => at[n] ?? old(n, t);
  const P = person([{ t: 5, do: 'take', prop: 'cup' }], {}, w), q = P.locate(5); assert.ok(Math.abs(q.x - 2.4) < 0.01); assert.equal(P.warnings.length, 0); assert.ok(P.segments.at(-1).t > 0.5);
  const late = person([{ t: 0.6, do: 'take', prop: 'cup' }], {}, w); assert.equal(late.segments.length, 1); assert.match(late.warnings[0], /terlalu jauh/); // no teleporting when there is no time
});
test('handing something over a desk goes around the desk', async () => {
  const { createFoothold, createRoute, hitsFurniture } = await import('../../engine/route.js'), desk = [[0, 0, 0, 1.6, 0.8, 0, 0.75]], bounds = [-3, 3, -3, 5];
  const w = place({ foothold: createFoothold(desk, bounds), route: createRoute(desk, bounds), inFurniture: (x, z) => hitsFurniture(desk, x, z, 0.12), peopleAt: () => [[0, -1]] }), old = w.locate; w.locate = (n, t) => (n === 'sari' ? { x: 0, y: 1.4, z: -1, floor: 0, character: true } : old(n, t));
  const P = person([{ t: 6, do: 'give', to: 'sari', prop: 'x' }], { position: [0, 0, 1.2] }, w), q = P.locate(6);
  assert.ok(Math.hypot(q.x, q.z + 1) <= 1.2, JSON.stringify([q.x, q.z])); assert.ok(!hitsFurniture(desk, q.x, q.z, 0.1));
});
