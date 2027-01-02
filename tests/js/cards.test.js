// Cards that are already in someone's video must keep drawing exactly the same. New parts may only add.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { drawCharacter } from '../../engine/body.js';

const GOLDEN = 'tests/js/cards.golden.json'; // to accept a change on purpose: UPDATE_GOLDEN=1 node --test tests/js/cards.test.js
const round = (x) => (typeof x === 'number' ? +x.toFixed(6) : Array.isArray(x) ? x.map(round) : x);
globalThis.Path2D ??= class { constructor() { this.l = []; return new Proxy(this, { get: (t, k) => (k === 'l' ? t.l : (...a) => t.l.push([k, ...a])) }); } };
const pose = { body_turn: 0, head_turn: 0, nod: 0.1, hand_left: { side: 0.05, top: -0.35, front: 0.1 }, hand_right: { side: 0.1, top: 0.1, front: 0.2 }, leg_left: { x: 0 }, leg_right: { x: 0 }, follow_through: 0.2, smile: 0.5, open: 0.3, wide_eyes: 0.3 };
const g = { thickness: 0.05, thin: 0.03, line: '#111', light: [-1, 1], shade: 'rgba(0,0,0,.1)', cheeks: '#f00', shine: '#fff' };

function calls(card) {
  const L = [], ctx = new Proxy({}, { get: (t, k) => (...a) => { L.push([k, ...a.map((x) => round(x?.l ?? x))]); }, set: (t, k, v) => { L.push(['=', k, round(v)]); return true; } });
  for (let a = 0; a < 6.3; a += 0.5) for (const sit of [0, 1]) for (const open of [0, 0.5]) drawCharacter(ctx, card, { ...pose, body_turn: a, head_turn: a, sit, open }, g);
  return createHash('md5').update(JSON.stringify(L)).digest('hex').slice(0, 12);
}

test('shipped cards draw exactly as before', () => {
  const golden = JSON.parse(readFileSync(GOLDEN, 'utf8')), now = Object.fromEntries(Object.keys(golden).map((id) => [id, calls(JSON.parse(readFileSync(`characters/${id}.json`, 'utf8')))]));
  if (process.env.UPDATE_GOLDEN) writeFileSync(GOLDEN, JSON.stringify(now, null, 1) + '\n');
  else assert.deepEqual(now, golden);
});
