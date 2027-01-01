// Kamera di semua set dan semua pasangan titik: tidak di dalam benda, wajah terlihat, tangan menempel pada benda yang dipegang.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import { chromium } from 'playwright';
import { AKAR, layani, TERPUTUS } from '../../alat/layani.mjs';
let s, b; before(async () => { s = await layani(); b = await chromium.launch({ args: TERPUTUS }); }); after(async () => { await b.close(); s.tutup(); });
const sets = (await readdir(`${AKAR}/set`)).filter((x) => x.endsWith('@1') && x !== 'uji@1');
async function halaman(R) { const p = await b.newPage(); await p.goto(`${s.alamat}/mesin/panggung.html`); await p.waitForFunction(() => document.title === 'ok'); await p.evaluate((r) => window.siapkan(r, { lebar: 54, tinggi: 96, rapat: 40 }), R); return p; }
const dasar = (set, x) => ({ id: 'k', seed: 'k', gaya: 'utama@1', set, suasana: 'sore', fps: 30, ukuran: [1080, 1920], subtitle: [], ...x });

for (const set of sets) test(`kamera di ${set}`, { concurrency: true, timeout: 100000 }, async () => {
  const S = JSON.parse(await readFile(`${AKAR}/set/${set}/set.json`, 'utf8')), T = Object.entries(S.titik).filter(([, v]) => ['berdiri', 'duduk'].includes(v.jenis)).map(([n]) => n), pasang = [];
  for (const a of T) for (const c of T) if (a < c && Math.hypot(S.titik[a].pos[0] - S.titik[c].pos[0], S.titik[a].pos[2] - S.titik[c].pos[2]) > 0.55) pasang.push([a, c]);
  const bidik = [['lebar'], ['dekat', 'raka'], ['dekat', 'nina'], ['sedang', 'raka'], ['sedang', 'nina'], ['penuh', 'raka'], ['dua', ['raka', 'nina']], ['bahu', ['raka', 'nina']]], ruang = pasang.map(([a, c], i) => dasar(set, { mulai: i * 8, sampai: i * 8 + 8, kamera: bidik.map(([x, p], j) => ({ t: i * 8 + j, bidik: x, ...(p && { siapa: p }), })), tokoh: [{ nama: 'raka', kartu: 'raka@1', di: a, kejadian: [{ t: i * 8, lakukan: 'nengok', ke: 'nina' }] }, { nama: 'nina', kartu: 'nina@1', di: c, kejadian: [{ t: i * 8, lakukan: 'nengok', ke: 'raka' }] }] }));
  const p = await halaman({ id: 'k', fps: 30, durasi: ruang.length * 8, ukuran: [1080, 1920], ruang }), L = await p.evaluate((w) => window.laporan(w), ruang.flatMap((r) => bidik.map((_, j) => r.mulai + j + 0.9))); await p.close(); const buruk = [], lepas = [], luar = [];
  L.forEach((f, n) => { const [x, y, z] = f.kamera, [jenis, siapa] = bidik[n % 8], di = `${pasang[f.ruang].join(' & ')}: ${jenis} ${siapa ?? ''}`;
    for (const [hx, hz, h, w, d, y0, y1] of S.halang) { const a = (h * Math.PI) / 180, dx = x - hx, dz = z - hz; if (y > y0 && y < y1 && Math.abs(dx * Math.cos(a) - dz * Math.sin(a)) < w / 2 && Math.abs(dx * Math.sin(a) + dz * Math.cos(a)) < d / 2) buruk.push(di); }
    if (jenis === 'lebar' || jenis === 'dua') for (const [n, k] of Object.entries(f.tokoh)) if (k.kepala[0] < 0.02 || k.kepala[0] > 0.98 || k.jarak < 0.5) luar.push(`${di} ${n} ${k.kepala} jarak ${k.jarak}`);
    if (typeof siapa === 'string' || jenis === 'bahu') { const k = f.tokoh[jenis === 'bahu' ? 'nina' : siapa]; if (k.kepala[0] < 0.1 || k.kepala[0] > 0.9 || k.kepala[1] < 0.03 || k.kepala[1] > 0.66 || Math.abs(k.putar) > 1.9) lepas.push(`${di} ${k.kepala} ${k.putar}`); } });
  assert.deepEqual(buruk, [], 'kamera di dalam benda'); assert.deepEqual(luar, [], 'tokoh di luar bidikan lebar'); assert.ok(lepas.length <= L.length * 0.02, `${lepas.length}/${L.length} wajah lepas: ${lepas.slice(0, 6).join(' | ')}`);
});

test('tangan menempel saat benda diambil, dibawa, dan ditaruh', async () => {
  const p = await halaman(dasar('warkop@1', { durasi: 9, kamera: [{ t: 0, bidik: 'penuh', siapa: 'raka' }], benda: [{ nama: 'kopi', jenis: 'gelas', di: 'atas_etalase' }], tokoh: [{ nama: 'raka', kartu: 'raka@1', di: 'depan_etalase', kejadian: [{ t: 1, lakukan: 'ambil', benda: 'kopi' }, { t: 2.5, lakukan: 'jalan', ke: 'tengah' }, { t: 5.5, lakukan: 'jalan', ke: 'depan_etalase' }, { t: 7.8, lakukan: 'taruh', benda: 'kopi', di: 'atas_etalase' }] }] }));
  const H = await p.evaluate(() => { const A = window.A, H = []; for (let t = 1.6; t < 7.7; t += 0.1) { A.atur(t); const b = A.benda.get('kopi').letak(t), h = A.tangan('raka', 'kanan', t); H.push([t, Math.hypot(b.x - h.x, b.y - h.y, b.z - h.z)]); } A.atur(8.9); const b = A.benda.get('kopi').letak(8.9), q = A.set.titik.atas_etalase.pos; return { H, akhir: Math.hypot(b.x - q[0], b.y - q[1], b.z - q[2]) }; });
  const jauh = H.H.filter(([, d]) => d > 0.16); assert.deepEqual(jauh, []); assert.ok(H.akhir < 0.12, `ditaruh meleset ${H.akhir}`);
});
