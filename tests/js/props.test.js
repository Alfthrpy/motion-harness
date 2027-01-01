import assert from 'node:assert/strict';
import { test } from 'node:test';
import { switchHand, assignHands } from '../../engine/props.js';
import { actor, KAM } from './helpers.js';
const people = (o) => Object.entries(o).map(([name, events]) => ({ nama: name, kejadian: events }));

test('one-handed motion uses the empty hand', () => {
  const R = { benda: [{ nama: 'hp', jenis: 'ponsel', dipegang: 'raka' }], tokoh: people({ raka: [{ t: 1, lakukan: 'garuk_kepala' }, { t: 2, lakukan: 'ketik' }] }) };
  assert.deepEqual(assignHands(R), []); assert.equal(R.benda[0].sisi, 'kanan'); assert.equal(R.tokoh[0].kejadian[0].tangan, 'kiri'); assert.equal(R.tokoh[0].kejadian[1].hp, 'kanan');
});
test('a received prop goes to the empty hand, and full hands are reported', () => {
  const R = { benda: [{ nama: 'hp', jenis: 'ponsel', dipegang: 'raka' }, { nama: 'kopi', jenis: 'gelas', dipegang: 'ayu' }, { nama: 'kue', jenis: 'piring', di: 'meja' }], tokoh: people({ ayu: [{ t: 1, lakukan: 'beri', benda: 'kopi', ke: 'raka' }], raka: [{ t: 1.15, lakukan: '_terima', dari: 'ayu' }, { t: 3, lakukan: 'ambil', benda: 'kue' }] }) };
  const G = assignHands(R); assert.equal(R.tokoh[0].kejadian[0].terima, 'kiri'); assert.equal(R.tokoh[1].kejadian[0].tangan, 'kiri'); assert.match(G[0], /kedua tangan penuh/);
});
test('a seated body does not turn through the backrest', () => {
  const p = actor([{ t: 1, lakukan: 'nengok', ke: 'kiri_jauh' }], { hadap: 90, duduk: { tinggi: 0.45 } });
  assert.ok(Math.abs(p.valueAt('hadap', 4) - Math.PI / 2) < 0.55); p.pose(4, KAM);
});
test('eating: the prop is in the hand, shrinks, then runs out and frees the hand', async () => {
  const { PropHistory, BITES } = await import('../../engine/props.js');
  const R = { benda: [{ nama: 'g', jenis: 'gorengan', di: 'meja' }], tokoh: people({ raka: [{ t: 1, lakukan: 'ambil', benda: 'g' }, { t: 2, lakukan: 'makan', benda: 'g' }, { t: 6, lakukan: 'pikir' }] }) };
  assert.deepEqual(assignHands(R), []); assert.equal(R.tokoh[0].kejadian[2].tangan, 'kanan');
  const b = new PropHistory(R.benda[0], { handAt: () => ({ x: 0, y: 1, z: 0, pegang: true }), locate: () => ({ x: 1, y: 1, z: 1 }) });
  b.bites = BITES.slice(0, 2).map((x) => 2 + x); b.moveTo(1, { pegang: 'raka' }); b.moveTo(2 + BITES[2], { habis: true });
  assert.ok(b.remaining(2) === 1 && b.remaining(3.5) < 0.5); assert.ok(b.locate(3)); assert.equal(b.locate(5), null);
});

test('a one-handed free sequence moves to the empty hand, mirrored', () => {
  const ear = { langkah: [{ lama: 0.3, kepala: { miring: 10, angkat: 4 }, tangan_kanan: { atas: 0.5 } }] };
  assert.deepEqual(switchHand(ear, { kanan: 'tas' }).langkah[0], { lama: 0.3, kepala: { miring: -10, angkat: 4 }, tangan_kiri: { atas: 0.5 } });
  assert.equal(switchHand(ear, {}), ear);
  assert.ok(switchHand(ear, {}, 'kiri').langkah[0].tangan_kiri);
  assert.ok(!Object.keys(switchHand(ear, { kanan: 'tas', kiri: 'buku' }).langkah[0]).some((k) => k.startsWith('tangan')));
  const both = { langkah: [{ tangan_kanan: { atas: 1 }, tangan_kiri: { atas: 1 } }] };
  assert.deepEqual(Object.keys(switchHand(both, { kanan: 'tas' }).langkah[0]), ['tangan_kiri']);
});
