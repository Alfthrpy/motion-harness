import assert from 'node:assert/strict';
import { test } from 'node:test';
import { tetapkanTangan } from '../../mesin/benda.js';
import { pelaku, KAM } from './bantu.js';
const orang = (o) => Object.entries(o).map(([nama, kejadian]) => ({ nama, kejadian }));

test('gerak satu tangan memakai tangan yang kosong', () => {
  const R = { benda: [{ nama: 'hp', jenis: 'ponsel', dipegang: 'raka' }], tokoh: orang({ raka: [{ t: 1, lakukan: 'garuk_kepala' }, { t: 2, lakukan: 'ketik' }] }) };
  assert.deepEqual(tetapkanTangan(R), []); assert.equal(R.benda[0].sisi, 'kanan'); assert.equal(R.tokoh[0].kejadian[0].tangan, 'kiri'); assert.equal(R.tokoh[0].kejadian[1].hp, 'kanan');
});
test('benda yang diterima masuk ke tangan kosong, dan tangan penuh dilaporkan', () => {
  const R = { benda: [{ nama: 'hp', jenis: 'ponsel', dipegang: 'raka' }, { nama: 'kopi', jenis: 'gelas', dipegang: 'ayu' }, { nama: 'kue', jenis: 'piring', di: 'meja' }], tokoh: orang({ ayu: [{ t: 1, lakukan: 'beri', benda: 'kopi', ke: 'raka' }], raka: [{ t: 1.15, lakukan: '_terima', dari: 'ayu' }, { t: 3, lakukan: 'ambil', benda: 'kue' }] }) };
  const G = tetapkanTangan(R); assert.equal(R.tokoh[0].kejadian[0].terima, 'kiri'); assert.equal(R.tokoh[1].kejadian[0].tangan, 'kiri'); assert.match(G[0], /kedua tangan penuh/);
});
test('badan tokoh duduk tidak berputar menembus sandaran', () => {
  const p = pelaku([{ t: 1, lakukan: 'nengok', ke: 'kiri_jauh' }], { hadap: 90, duduk: { tinggi: 0.45 } });
  assert.ok(Math.abs(p.nilai('hadap', 4) - Math.PI / 2) < 0.55); p.pose(4, KAM);
});
test('makan: benda ada di tangan, mengecil, lalu habis dan tangannya bebas', async () => {
  const { RiwayatBenda, GIGIT } = await import('../../mesin/benda.js');
  const R = { benda: [{ nama: 'g', jenis: 'gorengan', di: 'meja' }], tokoh: orang({ raka: [{ t: 1, lakukan: 'ambil', benda: 'g' }, { t: 2, lakukan: 'makan', benda: 'g' }, { t: 6, lakukan: 'pikir' }] }) };
  assert.deepEqual(tetapkanTangan(R), []); assert.equal(R.tokoh[0].kejadian[2].tangan, 'kanan');
  const b = new RiwayatBenda(R.benda[0], { tangan: () => ({ x: 0, y: 1, z: 0, pegang: true }), letak: () => ({ x: 1, y: 1, z: 1 }) });
  b.gigit = GIGIT.slice(0, 2).map((x) => 2 + x); b.pindah(1, { pegang: 'raka' }); b.pindah(2 + GIGIT[2], { habis: true });
  assert.ok(b.sisa(2) === 1 && b.sisa(3.5) < 0.5); assert.ok(b.letak(3)); assert.equal(b.letak(5), null);
});
