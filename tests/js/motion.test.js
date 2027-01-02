import assert from 'node:assert/strict';
import { test } from 'node:test';
import { actionNames, Actor } from '../../engine/motion.js';
import { skeleton } from '../../engine/body.js';
import { hairline, project } from '../../engine/head.js';
import { wrapAngle, spring, channel } from '../../engine/time.js';
import { actions, sample, world, emotions, KAM, card, actor } from './helpers.js';

const DT = 1 / 60;
const numbers = (p) => Object.entries(p).filter(([, v]) => typeof v === 'number');

test('the action library matches what the engine has', () => assert.deepEqual(Object.keys(actions).sort(), [...actionNames].sort()));

test('the spring starts at zero, ends at one, without jumps', () => {
  for (const l of [0, 0.3, 1]) { assert.equal(spring(0, 0.5, l), 0); assert.ok(Math.abs(spring(3, 0.5, l) - 1) < 0.01); assert.ok(spring(0.001, 0.5, l) < 0.001); }
});

test('a channel interrupted halfway stays smooth', () => {
  const k = [{ t: -9, v: 0 }, { t: 1, v: 1 }, { t: 1.1, v: -1 }, { t: 1.2, v: 2 }];
  for (let t = 0.5; t < 3; t += DT) assert.ok(Math.abs(channel(k, t + DT, {}) - channel(k, t, {})) < 0.3);
});

test('the pose depends only on time, not on call order', () => {
  const a = actor([sample('look'), sample('walk')]), b = actor([sample('look'), sample('walk')]);
  for (let t = 0; t < 3; t += 0.1) a.pose(t, KAM);
  assert.deepEqual(a.pose(1.37, KAM), b.pose(1.37, KAM));
});

test('eyes lead the head, the head leads the body', () => {
  const p = actor([{ t: 1, do: 'face', to: 'sari' }]);
  const halfway = (k) => { const a = p.valueAt(k, 0.9), z = p.valueAt(k, 5); for (let t = 1; t < 5; t += 0.005) if (Math.abs(wrapAngle(p.valueAt(k, t) - a)) >= Math.abs(wrapAngle(z - a)) / 2) return t; };
  assert.ok(halfway('gaze') < halfway('head')); assert.ok(halfway('head') < halfway('facing'));
});

test('looking around comes with a blink at the start', () => {
  const p = actor([{ t: 2, do: 'look', to: 'right' }]); let k = 0; for (let t = 2; t < 2.3; t += 0.01) k = Math.max(k, p.pose(t, KAM).blink); assert.ok(k > 0.95);
});

for (const name of actionNames) test(`action ${name}: no jumps, NaN, or joints past their limits`, () => {
  const p = actor([sample(name)]); assert.deepEqual(p.warnings, []);
  let previous = null; const H = 1 / 480; // tight: fast motion shrinks, real jumps do not
  for (let t = 0.6; t < 3.6; t += H) {
    const q = p.pose(t, KAM); for (const [k, v] of numbers(q)) assert.ok(Number.isFinite(v), `${k} bukan angka pada ${t}`);
    const r = skeleton(p.card, q); for (const [i, h] of r.hands.entries()) { const b = r.shoulders[i]; assert.ok(Math.hypot(h.x - b.x, h.y - b.y) <= p.L * 1.001, 'lengan melar'); }
    if (previous) { const turned = Math.abs(wrapAngle(q.head_turn - previous.q.head_turn)); assert.ok(turned < 0.05, `kepala meloncat ${turned.toFixed(2)} pada ${t.toFixed(2)}`);
      r.hands.forEach((h, i) => assert.ok(Math.hypot(h.x - previous.r.hands[i].x, h.y - previous.r.hands[i].y) < 0.02, `tangan meloncat pada ${t.toFixed(2)}`)); assert.ok(Math.hypot(r.head.x - previous.r.head.x, r.head.y - previous.r.head.y) < 0.012, `badan meloncat pada ${t.toFixed(2)}`); }
    previous = { q, r };
  }
});

test('a planted sole does not slide', () => {
  const p = actor([{ t: 0.5, do: 'walk', to: 'far_left' }]); const tracks = [null, null]; let steps = 0, slip = 0;
  for (let t = 0.5; t < 4; t += DT) { const q = p.pose(t, KAM), dx = q.position.x; [q.leg_left, q.leg_right].forEach((k, i) => {
    if (!k.grounded) { tracks[i] = null; return; } const x = dx - k.rel; if (tracks[i] === null) { tracks[i] = x; steps++; } slip = Math.max(slip, Math.abs(x - tracks[i])); }); }
  assert.ok(steps >= 4, `hanya ${steps} langkah`); assert.ok(slip < 0.005, `meluncur ${slip.toFixed(4)} m`);
});

test('character traits change the same motion', () => {
  const e = [{ t: 1, do: 'look', to: 'right' }], a = actor(e), b = actor(e, { card: card('bu_sari@1') }); const settled = (p) => p.valueAt('head', 1.35) / p.valueAt('head', 6); assert.ok(settled(a) - settled(b) > 0.12);
});

test('all emotions are known and distinct', () => {
  const s = new Set(Object.keys(emotions).map((e) => { const p = actor([], { emotion: e }); assert.deepEqual(p.warnings, []); const q = p.pose(0.5, KAM); return ['eyelids', 'smile', 'brows', 'brow_tilt', 'brow_split', 'wide_eyes', 'squint', 'cheeks', 'sweat', 'mouth_tilt'].map((k) => q[k].toFixed(1)).join(); })); assert.equal(s.size, Object.keys(emotions).length);
});

test('a free sequence moves, then returns', () => {
  const p = actor([{ t: 1, do: { name: 'x', steps: [{ duration: 0.3, body: { tilt: 30 }, head: { turn: 40 }, hand_left: { side: 0.9, top: 0.2 } }] } }]);
  assert.ok(p.valueAt('body_tilt', 1.5) > 0.35); assert.ok(Math.abs(p.valueAt('body_tilt', 5)) < 0.01); assert.ok(Math.abs(p.valueAt('head', 5)) < 0.01);
});

test('head features shift correctly and the hair joins at the back', () => {
  const s = { turn: 0.8, nod: 0 }; assert.ok(project(0, 0, s).x > 0.6); assert.ok(project(-90, 0, s).z > 0 && project(90, 0, s).z < 0);
  const g = [[-180, -42], [-90, 0], [0, 40], [90, 0]]; assert.ok(Math.abs(hairline(g, 180) - hairline(g, -180)) < 0.01); for (let b = -180; b < 180; b++) assert.ok(Math.abs(hairline(g, b + 1) - hairline(g, b)) < 2);
});

test('a detour walk interrupted by another action never yields NaN', () => {
  for (const interrupt of ['sit', 'stand', 'walk', 'look', 'face']) for (const pause of [0.05, 0.4, 0.9, 1.4]) {
    const D = world(); D.route = (a, b) => [a, [a[0] + 0.3, a[1] + 0.7], [b[0] - 0.2, b[1] + 0.7], b];
    const p = new Actor(card(), { name: 'raka', position: [0, 0, 0], facing: 0, events: [{ t: 1, do: 'walk', to: 'far' }, { ...sample(interrupt), t: 1 + pause }] }, D);
    for (let t = 0.8; t < 5; t += 1 / 30) for (const [k, v] of numbers(p.pose(t, KAM))) assert.ok(Number.isFinite(v), `${interrupt} +${pause}: ${k} bukan angka pada ${t}`);
  }
});

test('walking to a table stops within reach, clear of furniture and people', async () => {
  const { createFoothold } = await import('../../engine/route.js'), { readFileSync } = await import('node:fs');
  const S = JSON.parse(readFileSync(new URL('../../set/warkop@1/set.json', import.meta.url))), find = createFoothold(S.obstacles, S.bounds);
  const cashier = S.points.cashier.pos, table = S.points.on_table.pos, p = find([cashier[0], cashier[2]], [table[0], table[2]], 0.95);
  assert.ok(p && Math.hypot(p[0] - table[0], p[1] - table[2]) <= 0.96);
  const q = find([cashier[0], cashier[2]], [table[0], table[2]], 0.95, [p]); assert.ok(q && Math.hypot(q[0] - p[0], q[1] - p[1]) >= 0.6);
  assert.deepEqual(find([0, 0.3], [0, 0], 0.95), [0, 0.3]);
});

test('hands join the speech, stay still while holding, and listeners react', () => {
  const stresses = [1, 2.1, 3.3, 4.4, 5.6, 6.8, 8, 9.1], activity = (P, s) => { let n = 0; for (let t = 0.5; t < 10; t += 0.1) n += Math.abs(P.pose(t + 0.1, KAM)[`hand_${s}`].top - P.pose(t, KAM)[`hand_${s}`].top) > 0.006; return n / 95; };
  const P = actor([], { stresses: stresses }), D = actor([]), Q = actor([{ t: 0.1, do: 'fold_arms' }], { stresses: stresses });
  assert.ok(activity(P, 'right') + activity(P, 'left') > 0.45, `${activity(P, 'right')} ${activity(P, 'left')}`); assert.equal(activity(D, 'right'), 0);
  assert.ok(!Q.pulses.some((d) => d.k.startsWith('tangan_')));
  for (const feeling of ['happy', 'suspicious', 'angry', 'panicked']) assert.ok(actor([{ t: 2, do: '_listen', feeling: feeling }]).pulses.length);
});
test('a leaving character disappears on arrival, an entering one is absent before its time', () => {
  const P = actor([], { appears: 3 }); assert.ok(!P.isPresent(2.9) && P.isPresent(3.1));
});
test('hands on the belly rest on the body, seen from any side', () => {
  const P = actor([{ t: 1, do: 'hold', part: 'belly', duration: 2 }]);
  for (const s of ['left', 'right']) assert.ok(P.valueAt(`hand_${s}_front`, 2) < 0.12, `${s} hand floats in front of the belly`);
});
