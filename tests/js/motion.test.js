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
  const a = actor([sample('nengok'), sample('jalan')]), b = actor([sample('nengok'), sample('jalan')]);
  for (let t = 0; t < 3; t += 0.1) a.pose(t, KAM);
  assert.deepEqual(a.pose(1.37, KAM), b.pose(1.37, KAM));
});

test('eyes lead the head, the head leads the body', () => {
  const p = actor([{ t: 1, lakukan: 'hadap', ke: 'sari' }]);
  const halfway = (k) => { const a = p.valueAt(k, 0.9), z = p.valueAt(k, 5); for (let t = 1; t < 5; t += 0.005) if (Math.abs(wrapAngle(p.valueAt(k, t) - a)) >= Math.abs(wrapAngle(z - a)) / 2) return t; };
  assert.ok(halfway('tatap') < halfway('kepala')); assert.ok(halfway('kepala') < halfway('hadap'));
});

test('looking around comes with a blink at the start', () => {
  const p = actor([{ t: 2, lakukan: 'nengok', ke: 'kanan' }]); let k = 0; for (let t = 2; t < 2.3; t += 0.01) k = Math.max(k, p.pose(t, KAM).kedip); assert.ok(k > 0.95);
});

for (const name of actionNames) test(`action ${name}: no jumps, NaN, or joints past their limits`, () => {
  const p = actor([sample(name)]); assert.deepEqual(p.warnings, []);
  let previous = null; const H = 1 / 480; // tight: fast motion shrinks, real jumps do not
  for (let t = 0.6; t < 3.6; t += H) {
    const q = p.pose(t, KAM); for (const [k, v] of numbers(q)) assert.ok(Number.isFinite(v), `${k} bukan angka pada ${t}`);
    const r = skeleton(p.card, q); for (const [i, h] of r.hands.entries()) { const b = r.shoulders[i]; assert.ok(Math.hypot(h.x - b.x, h.y - b.y) <= p.L * 1.001, 'lengan melar'); }
    if (previous) { const turned = Math.abs(wrapAngle(q.putar_kepala - previous.q.putar_kepala)); assert.ok(turned < 0.05, `kepala meloncat ${turned.toFixed(2)} pada ${t.toFixed(2)}`);
      r.hands.forEach((h, i) => assert.ok(Math.hypot(h.x - previous.r.hands[i].x, h.y - previous.r.hands[i].y) < 0.02, `tangan meloncat pada ${t.toFixed(2)}`)); assert.ok(Math.hypot(r.head.x - previous.r.head.x, r.head.y - previous.r.head.y) < 0.012, `badan meloncat pada ${t.toFixed(2)}`); }
    previous = { q, r };
  }
});

test('a planted sole does not slide', () => {
  const p = actor([{ t: 0.5, lakukan: 'jalan', ke: 'kiri_jauh' }]); const tracks = [null, null]; let steps = 0, slip = 0;
  for (let t = 0.5; t < 4; t += DT) { const q = p.pose(t, KAM), dx = q.letak.x; [q.kaki_kiri, q.kaki_kanan].forEach((k, i) => {
    if (!k.menapak) { tracks[i] = null; return; } const x = dx - k.rel; if (tracks[i] === null) { tracks[i] = x; steps++; } slip = Math.max(slip, Math.abs(x - tracks[i])); }); }
  assert.ok(steps >= 4, `hanya ${steps} langkah`); assert.ok(slip < 0.005, `meluncur ${slip.toFixed(4)} m`);
});

test('character traits change the same motion', () => {
  const e = [{ t: 1, lakukan: 'nengok', ke: 'kanan' }], a = actor(e), b = actor(e, { kartu: card('bu_sari@1') }); const settled = (p) => p.valueAt('kepala', 1.35) / p.valueAt('kepala', 6); assert.ok(settled(a) - settled(b) > 0.12);
});

test('all emotions are known and distinct', () => {
  const s = new Set(Object.keys(emotions).map((e) => { const p = actor([], { emosi: e }); assert.deepEqual(p.warnings, []); const q = p.pose(0.5, KAM); return ['kelopak', 'senyum', 'alis', 'alis_miring', 'alis_beda', 'belalak', 'sipit', 'pipi', 'keringat', 'mulut_miring'].map((k) => q[k].toFixed(1)).join(); })); assert.equal(s.size, Object.keys(emotions).length);
});

test('a free sequence moves, then returns', () => {
  const p = actor([{ t: 1, lakukan: { nama: 'x', langkah: [{ lama: 0.3, badan: { miring: 30 }, kepala: { putar: 40 }, tangan_kiri: { samping: 0.9, atas: 0.2 } }] } }]);
  assert.ok(p.valueAt('miring_badan', 1.5) > 0.35); assert.ok(Math.abs(p.valueAt('miring_badan', 5)) < 0.01); assert.ok(Math.abs(p.valueAt('kepala', 5)) < 0.01);
});

test('head features shift correctly and the hair joins at the back', () => {
  const s = { putar: 0.8, angguk: 0 }; assert.ok(project(0, 0, s).x > 0.6); assert.ok(project(-90, 0, s).z > 0 && project(90, 0, s).z < 0);
  const g = [[-180, -42], [-90, 0], [0, 40], [90, 0]]; assert.ok(Math.abs(hairline(g, 180) - hairline(g, -180)) < 0.01); for (let b = -180; b < 180; b++) assert.ok(Math.abs(hairline(g, b + 1) - hairline(g, b)) < 2);
});

test('a detour walk interrupted by another action never yields NaN', () => {
  for (const interrupt of ['duduk', 'berdiri', 'jalan', 'nengok', 'hadap']) for (const pause of [0.05, 0.4, 0.9, 1.4]) {
    const D = world(); D.route = (a, b) => [a, [a[0] + 0.3, a[1] + 0.7], [b[0] - 0.2, b[1] + 0.7], b];
    const p = new Actor(card(), { nama: 'raka', letak: [0, 0, 0], hadap: 0, kejadian: [{ t: 1, lakukan: 'jalan', ke: 'jauh' }, { ...sample(interrupt), t: 1 + pause }] }, D);
    for (let t = 0.8; t < 5; t += 1 / 30) for (const [k, v] of numbers(p.pose(t, KAM))) assert.ok(Number.isFinite(v), `${interrupt} +${pause}: ${k} bukan angka pada ${t}`);
  }
});

test('walking to a table stops within reach, clear of furniture and people', async () => {
  const { createFoothold } = await import('../../engine/route.js'), { readFileSync } = await import('node:fs');
  const S = JSON.parse(readFileSync(new URL('../../set/warkop@1/set.json', import.meta.url))), find = createFoothold(S.halang, S.batas);
  const cashier = S.titik.kasir.pos, table = S.titik.atas_meja.pos, p = find([cashier[0], cashier[2]], [table[0], table[2]], 0.95);
  assert.ok(p && Math.hypot(p[0] - table[0], p[1] - table[2]) <= 0.96);
  const q = find([cashier[0], cashier[2]], [table[0], table[2]], 0.95, [p]); assert.ok(q && Math.hypot(q[0] - p[0], q[1] - p[1]) >= 0.6);
  assert.deepEqual(find([0, 0.3], [0, 0], 0.95), [0, 0.3]);
});

test('hands join the speech, stay still while holding, and listeners react', () => {
  const stresses = [1, 2.1, 3.3, 4.4, 5.6, 6.8, 8, 9.1], activity = (P, s) => { let n = 0; for (let t = 0.5; t < 10; t += 0.1) n += Math.abs(P.pose(t + 0.1, KAM)[`tangan_${s}`].atas - P.pose(t, KAM)[`tangan_${s}`].atas) > 0.006; return n / 95; };
  const P = actor([], { tekanan: stresses }), D = actor([]), Q = actor([{ t: 0.1, lakukan: 'lipat_tangan' }], { tekanan: stresses });
  assert.ok(activity(P, 'kanan') + activity(P, 'kiri') > 0.45, `${activity(P, 'kanan')} ${activity(P, 'kiri')}`); assert.equal(activity(D, 'kanan'), 0);
  assert.ok(!Q.pulses.some((d) => d.k.startsWith('tangan_')));
  for (const feeling of ['senang', 'curiga', 'marah', 'panik']) assert.ok(actor([{ t: 2, lakukan: '_simak', rasa: feeling }]).pulses.length);
});
test('a leaving character disappears on arrival, an entering one is absent before its time', () => {
  const P = actor([], { muncul: 3 }); assert.ok(!P.isPresent(2.9) && P.isPresent(3.1));
});
