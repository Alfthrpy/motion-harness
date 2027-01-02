import assert from 'node:assert/strict';
import { test } from 'node:test';
import { switchHand, assignHands } from '../../engine/props.js';
import { actor, KAM } from './helpers.js';
const people = (o) => Object.entries(o).map(([name, events]) => ({ name: name, events: events }));

test('one-handed motion uses the empty hand', () => {
  const R = { props: [{ name: 'phone', kind: 'ponsel', held_by: 'raka' }], characters: people({ raka: [{ t: 1, do: 'scratch_head' }, { t: 2, do: 'type' }] }) };
  assert.deepEqual(assignHands(R), []); assert.equal(R.props[0].side_of, 'right'); assert.equal(R.characters[0].events[0].hand, 'left'); assert.equal(R.characters[0].events[1].phone, 'right');
});
test('a received prop goes to the empty hand, and full hands are reported', () => {
  const R = { props: [{ name: 'phone', kind: 'ponsel', held_by: 'raka' }, { name: 'kopi', kind: 'gelas', held_by: 'ayu' }, { name: 'kue', kind: 'piring', at: 'table' }], characters: people({ ayu: [{ t: 1, do: 'give', prop: 'kopi', to: 'raka' }], raka: [{ t: 1.15, do: '_receive', from: 'ayu' }, { t: 3, do: 'take', prop: 'kue' }] }) };
  const G = assignHands(R); assert.equal(R.characters[0].events[0].receive, 'left'); assert.equal(R.characters[1].events[0].hand, 'left'); assert.match(G[0], /kedua tangan penuh/);
});
test('a seated body does not turn through the backrest', () => {
  const p = actor([{ t: 1, do: 'look', to: 'far_left' }], { facing: 90, sit: { height: 0.45 } });
  assert.ok(Math.abs(p.valueAt('facing', 4) - Math.PI / 2) < 0.55); p.pose(4, KAM);
});
test('eating: the prop is in the hand, shrinks, then runs out and frees the hand', async () => {
  const { PropHistory, BITES } = await import('../../engine/props.js');
  const R = { props: [{ name: 'g', kind: 'gorengan', at: 'table' }], characters: people({ raka: [{ t: 1, do: 'take', prop: 'g' }, { t: 2, do: 'eat', prop: 'g' }, { t: 6, do: 'think' }] }) };
  assert.deepEqual(assignHands(R), []); assert.equal(R.characters[0].events[2].hand, 'right');
  const b = new PropHistory(R.props[0], { handAt: () => ({ x: 0, y: 1, z: 0, hold: true }), locate: () => ({ x: 1, y: 1, z: 1 }) });
  b.bites = BITES.slice(0, 2).map((x) => 2 + x); b.moveTo(1, { hold: 'raka' }); b.moveTo(2 + BITES[2], { finished: true });
  assert.ok(b.remaining(2) === 1 && b.remaining(3.5) < 0.5); assert.ok(b.locate(3)); assert.equal(b.locate(5), null);
});

test('a one-handed free sequence moves to the empty hand, mirrored', () => {
  const ear = { steps: [{ duration: 0.3, head: { tilt: 10, lift: 4 }, hand_right: { top: 0.5 } }] };
  assert.deepEqual(switchHand(ear, { right: 'tas' }).steps[0], { duration: 0.3, head: { tilt: -10, lift: 4 }, hand_left: { top: 0.5 } });
  assert.equal(switchHand(ear, {}), ear);
  assert.ok(switchHand(ear, {}, 'left').steps[0].hand_left);
  assert.ok(!Object.keys(switchHand(ear, { right: 'tas', left: 'buku' }).steps[0]).some((k) => k.startsWith('hand')));
  const both = { steps: [{ hand_right: { top: 1 }, hand_left: { top: 1 } }] };
  assert.deepEqual(Object.keys(switchHand(both, { right: 'tas' }).steps[0]), ['hand_left']);
});
test('props that share a point stand side by side on the table, food stays on its plate', async () => {
  const { PropHistory, spreadProps } = await import('../../engine/props.js');
  const points = { on_table: { kind: 'surface', pos: [0.3, 0.74, 0] } }, w = { locate: () => ({ x: 0.3, y: 0.74, z: 0 }) }, P = ['kotak', 'piring_kosong', 'gorengan', 'ponsel'].map((kind) => new PropHistory({ name: kind, kind, at: 'on_table' }, w));
  spreadProps(P, points, [[0, 0, 0, 1.6, 0.7, 0, 0.74]]); const x = P.map((b) => b.locate(1).x);
  assert.equal(x[1], x[2]); for (const [a, b] of [[0, 1], [0, 3], [1, 3]]) assert.ok(Math.abs(x[a] - x[b]) > 0.2, x.join()); for (const v of x) assert.ok(Math.abs(v) < 0.8, x.join());
  const alone = new PropHistory({ name: 'a', kind: 'kotak', at: 'on_table' }, w); spreadProps([alone], points); assert.equal(alone.locate(1).x, 0.3);
});
test('the palm continues from the wrist along the forearm', async () => {
  const { palmAt } = await import('../../engine/body.js');
  const card = { body: { arm: 0.3, arm_thickness: 0.1 } }, r = { shoulders: [{ x: -0.2, y: 1 }, { x: 0.2, y: 1 }], hands: [{ x: -0.2, y: 0.41 }, { x: 0.79, y: 1 }] };
  const down = palmAt(card, r, 0, 0), out = palmAt(card, r, 1, 0);
  assert.ok(down.y < 0.37 && Math.abs(down.x + 0.2) < 0.03, JSON.stringify(down)); assert.ok(out.x > 0.83, JSON.stringify(out));
});
