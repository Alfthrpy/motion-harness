import assert from 'node:assert/strict';
import { test } from 'node:test';
import { daftarAksi, Pelaku } from '../../engine/motion.js';
import { rangka } from '../../engine/body.js';
import { garisRambut, proyeksi } from '../../engine/head.js';
import { lipat, pegas, saluran } from '../../engine/time.js';
import { aksi, contoh, dunia, emosi, KAM, kartu, pelaku } from './helpers.js';

const DT = 1 / 60;
const angka = (p) => Object.entries(p).filter(([, v]) => typeof v === 'number');

test('pustaka aksi sama dengan yang dimiliki mesin', () => assert.deepEqual(Object.keys(aksi).sort(), [...daftarAksi].sort()));

test('pegas mulai dari nol, berakhir di satu, tanpa lompatan', () => {
  for (const l of [0, 0.3, 1]) { assert.equal(pegas(0, 0.5, l), 0); assert.ok(Math.abs(pegas(3, 0.5, l) - 1) < 0.01); assert.ok(pegas(0.001, 0.5, l) < 0.001); }
});

test('saluran yang dipotong di tengah tetap mulus', () => {
  const k = [{ t: -9, v: 0 }, { t: 1, v: 1 }, { t: 1.1, v: -1 }, { t: 1.2, v: 2 }];
  for (let t = 0.5; t < 3; t += DT) assert.ok(Math.abs(saluran(k, t + DT, {}) - saluran(k, t, {})) < 0.3);
});

test('pose hanya bergantung pada waktu, bukan urutan pemanggilan', () => {
  const a = pelaku([contoh('nengok'), contoh('jalan')]), b = pelaku([contoh('nengok'), contoh('jalan')]);
  for (let t = 0; t < 3; t += 0.1) a.pose(t, KAM);
  assert.deepEqual(a.pose(1.37, KAM), b.pose(1.37, KAM));
});

test('mata mendahului kepala, kepala mendahului badan', () => {
  const p = pelaku([{ t: 1, lakukan: 'hadap', ke: 'sari' }]);
  const setengah = (k) => { const a = p.nilai(k, 0.9), z = p.nilai(k, 5); for (let t = 1; t < 5; t += 0.005) if (Math.abs(lipat(p.nilai(k, t) - a)) >= Math.abs(lipat(z - a)) / 2) return t; };
  assert.ok(setengah('tatap') < setengah('kepala')); assert.ok(setengah('kepala') < setengah('hadap'));
});

test('nengok disertai kedip di awal gerak', () => {
  const p = pelaku([{ t: 2, lakukan: 'nengok', ke: 'kanan' }]); let k = 0; for (let t = 2; t < 2.3; t += 0.01) k = Math.max(k, p.pose(t, KAM).kedip); assert.ok(k > 0.95);
});

for (const nama of daftarAksi) test(`aksi ${nama}: tanpa loncatan, NaN, atau sendi lewat batas`, () => {
  const p = pelaku([contoh(nama)]); assert.deepEqual(p.peringatan, []);
  let lalu = null; const H = 1 / 480; // rapat: gerak cepat mengecil, loncatan sejati tidak
  for (let t = 0.6; t < 3.6; t += H) {
    const q = p.pose(t, KAM); for (const [k, v] of angka(q)) assert.ok(Number.isFinite(v), `${k} bukan angka pada ${t}`);
    const r = rangka(p.kartu, q); for (const [i, h] of r.tangan.entries()) { const b = r.bahu[i]; assert.ok(Math.hypot(h.x - b.x, h.y - b.y) <= p.L * 1.001, 'lengan melar'); }
    if (lalu) { const sudut = Math.abs(lipat(q.putar_kepala - lalu.q.putar_kepala)); assert.ok(sudut < 0.05, `kepala meloncat ${sudut.toFixed(2)} pada ${t.toFixed(2)}`);
      r.tangan.forEach((h, i) => assert.ok(Math.hypot(h.x - lalu.r.tangan[i].x, h.y - lalu.r.tangan[i].y) < 0.02, `tangan meloncat pada ${t.toFixed(2)}`)); assert.ok(Math.hypot(r.kepala.x - lalu.r.kepala.x, r.kepala.y - lalu.r.kepala.y) < 0.012, `badan meloncat pada ${t.toFixed(2)}`); }
    lalu = { q, r };
  }
});

test('telapak yang menapak tidak meluncur', () => {
  const p = pelaku([{ t: 0.5, lakukan: 'jalan', ke: 'kiri_jauh' }]); const jejak = [null, null]; let langkah = 0, geser = 0;
  for (let t = 0.5; t < 4; t += DT) { const q = p.pose(t, KAM), dx = q.letak.x; [q.kaki_kiri, q.kaki_kanan].forEach((k, i) => {
    if (!k.menapak) { jejak[i] = null; return; } const x = dx - k.rel; if (jejak[i] === null) { jejak[i] = x; langkah++; } geser = Math.max(geser, Math.abs(x - jejak[i])); }); }
  assert.ok(langkah >= 4, `hanya ${langkah} langkah`); assert.ok(geser < 0.005, `meluncur ${geser.toFixed(4)} m`);
});

test('sifat tokoh mengubah gerak yang sama', () => {
  const e = [{ t: 1, lakukan: 'nengok', ke: 'kanan' }], a = pelaku(e), b = pelaku(e, { kartu: kartu('bu_sari@1') }); const di = (p) => p.nilai('kepala', 1.35) / p.nilai('kepala', 6); assert.ok(di(a) - di(b) > 0.12);
});

test('semua emosi dikenal dan berbeda', () => {
  const s = new Set(Object.keys(emosi).map((e) => { const p = pelaku([], { emosi: e }); assert.deepEqual(p.peringatan, []); const q = p.pose(0.5, KAM); return ['kelopak', 'senyum', 'alis', 'alis_miring', 'alis_beda', 'belalak', 'sipit', 'pipi', 'keringat', 'mulut_miring'].map((k) => q[k].toFixed(1)).join(); })); assert.equal(s.size, Object.keys(emosi).length);
});

test('rangkaian bebas bergerak lalu kembali', () => {
  const p = pelaku([{ t: 1, lakukan: { nama: 'x', langkah: [{ lama: 0.3, badan: { miring: 30 }, kepala: { putar: 40 }, tangan_kiri: { samping: 0.9, atas: 0.2 } }] } }]);
  assert.ok(p.nilai('miring_badan', 1.5) > 0.35); assert.ok(Math.abs(p.nilai('miring_badan', 5)) < 0.01); assert.ok(Math.abs(p.nilai('kepala', 5)) < 0.01);
});

test('fitur kepala bergeser benar dan rambut nyambung di belakang', () => {
  const s = { putar: 0.8, angguk: 0 }; assert.ok(proyeksi(0, 0, s).x > 0.6); assert.ok(proyeksi(-90, 0, s).z > 0 && proyeksi(90, 0, s).z < 0);
  const g = [[-180, -42], [-90, 0], [0, 40], [90, 0]]; assert.ok(Math.abs(garisRambut(g, 180) - garisRambut(g, -180)) < 0.01); for (let b = -180; b < 180; b++) assert.ok(Math.abs(garisRambut(g, b + 1) - garisRambut(g, b)) < 2);
});

test('jalan memutar yang dipotong aksi lain tidak pernah menghasilkan NaN', () => {
  for (const potong of ['duduk', 'berdiri', 'jalan', 'nengok', 'hadap']) for (const jeda of [0.05, 0.4, 0.9, 1.4]) {
    const D = dunia(); D.rute = (a, b) => [a, [a[0] + 0.3, a[1] + 0.7], [b[0] - 0.2, b[1] + 0.7], b];
    const p = new Pelaku(kartu(), { nama: 'raka', letak: [0, 0, 0], hadap: 0, kejadian: [{ t: 1, lakukan: 'jalan', ke: 'jauh' }, { ...contoh(potong), t: 1 + jeda }] }, D);
    for (let t = 0.8; t < 5; t += 1 / 30) for (const [k, v] of angka(p.pose(t, KAM))) assert.ok(Number.isFinite(v), `${potong} +${jeda}: ${k} bukan angka pada ${t}`);
  }
});

test('jalan ke meja berhenti di tempat yang menjangkaunya, di luar perabot dan orang', async () => {
  const { buatPijakan } = await import('../../engine/route.js'), { readFileSync } = await import('node:fs');
  const S = JSON.parse(readFileSync(new URL('../../set/warkop@1/set.json', import.meta.url))), cari = buatPijakan(S.halang, S.batas);
  const kasir = S.titik.kasir.pos, meja = S.titik.atas_meja.pos, p = cari([kasir[0], kasir[2]], [meja[0], meja[2]], 0.95);
  assert.ok(p && Math.hypot(p[0] - meja[0], p[1] - meja[2]) <= 0.96);
  const q = cari([kasir[0], kasir[2]], [meja[0], meja[2]], 0.95, [p]); assert.ok(q && Math.hypot(q[0] - p[0], q[1] - p[1]) >= 0.6);
  assert.deepEqual(cari([0, 0.3], [0, 0], 0.95), [0, 0.3]);
});

test('tangan ikut bicara, diam saat memegang, dan pendengar menanggapi', () => {
  const tekanan = [1, 2.1, 3.3, 4.4, 5.6, 6.8, 8, 9.1], gerak = (P, s) => { let n = 0; for (let t = 0.5; t < 10; t += 0.1) n += Math.abs(P.pose(t + 0.1, KAM)[`tangan_${s}`].atas - P.pose(t, KAM)[`tangan_${s}`].atas) > 0.006; return n / 95; };
  const P = pelaku([], { tekanan }), D = pelaku([]), Q = pelaku([{ t: 0.1, lakukan: 'lipat_tangan' }], { tekanan });
  assert.ok(gerak(P, 'kanan') + gerak(P, 'kiri') > 0.45, `${gerak(P, 'kanan')} ${gerak(P, 'kiri')}`); assert.equal(gerak(D, 'kanan'), 0);
  assert.ok(!Q.denyut.some((d) => d.k.startsWith('tangan_')));
  for (const rasa of ['senang', 'curiga', 'marah', 'panik']) assert.ok(pelaku([{ t: 2, lakukan: '_simak', rasa }]).denyut.length);
});
test('tokoh yang keluar hilang setelah sampai, yang masuk belum ada sebelum waktunya', () => {
  const P = pelaku([], { muncul: 3 }); assert.ok(!P.ada(2.9) && P.ada(3.1));
});
