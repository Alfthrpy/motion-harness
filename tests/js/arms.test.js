import { test } from 'node:test';
import assert from 'node:assert/strict';
import { elbowForTest as elbow } from '../../engine/body.js';
const L = 0.27, a = { x: 0.17, y: 0 };
test('a hanging arm looks straight', () => { const h = { x: 0.18, y: -0.93 * 2 * L }, e = elbow(a, h, L, 0, 1); assert.ok(Math.abs(e.x - (a.x + h.x) / 2) < 0.012, `siku melenceng ${e.x}`); });
test('hands on hips: elbows point outward on both sides', () => { for (const s of [-1, 1]) { const b = { x: 0.17 * s, y: 0 }, e = elbow(b, { x: 0.18 * s, y: -0.68 * 2 * L }, L, 0, s); assert.ok(e.x * s > 0.24, `sisi ${s}: ${e.x}`); } });
test('waving and folding arms: the elbow is below the shoulder-hand line', () => { for (const h of [{ x: 0.45, y: 0.15 }, { x: -0.1, y: -0.18 }]) { const e = elbow(a, h, L, 0, 1); assert.ok(e.y < (a.y + h.y) / 2 - 0.05); } });
test('the elbow never jumps while the hand circles around', () => { for (const j of [0.25, 0.4, 0.52]) for (const turn of [-1.5, 0, 0.7, 1.5]) { let previous; for (let i = 0; i <= 3600; i++) { const q = (i / 3600) * 2 * Math.PI, e = elbow(a, { x: a.x + Math.cos(q) * j, y: Math.sin(q) * j }, L, turn, 1); if (previous) assert.ok(Math.hypot(e.x - previous.x, e.y - previous.y) < 0.004, `j ${j} putar ${turn} sudut ${q}`); previous = e; } } });
