import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sikuUji as siku } from '../../mesin/badan.js';
const L = 0.27, a = { x: 0.17, y: 0 };
test('lengan menggantung tampak lurus', () => { const h = { x: 0.18, y: -0.93 * 2 * L }, e = siku(a, h, L, 0, 1); assert.ok(Math.abs(e.x - (a.x + h.x) / 2) < 0.012, `siku melenceng ${e.x}`); });
test('berkacak pinggang: siku ke luar pada kedua sisi', () => { for (const s of [-1, 1]) { const b = { x: 0.17 * s, y: 0 }, e = siku(b, { x: 0.18 * s, y: -0.68 * 2 * L }, L, 0, s); assert.ok(e.x * s > 0.24, `sisi ${s}: ${e.x}`); } });
test('melambai dan melipat tangan: siku di bawah garis bahu-tangan', () => { for (const h of [{ x: 0.45, y: 0.15 }, { x: -0.1, y: -0.18 }]) { const e = siku(a, h, L, 0, 1); assert.ok(e.y < (a.y + h.y) / 2 - 0.05); } });
test('siku tidak pernah meloncat saat tangan berkeliling', () => { for (const j of [0.25, 0.4, 0.52]) for (const putar of [-1.5, 0, 0.7, 1.5]) { let lalu; for (let i = 0; i <= 3600; i++) { const q = (i / 3600) * 2 * Math.PI, e = siku(a, { x: a.x + Math.cos(q) * j, y: Math.sin(q) * j }, L, putar, 1); if (lalu) assert.ok(Math.hypot(e.x - lalu.x, e.y - lalu.y) < 0.004, `j ${j} putar ${putar} sudut ${q}`); lalu = e; } } });
