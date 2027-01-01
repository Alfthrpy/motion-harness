import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { after, before, test } from 'node:test';
import { chromium } from 'playwright';
import { layani } from '../../tools/serve.mjs';

const R = { id: 'tes', seed: 's', durasi: 6, fps: 30, ukuran: [1080, 1920], gaya: 'utama@1', suasana: 'sore', set: 'uji@1',
  tokoh: [{ nama: 'raka', kartu: 'raka@1', di: 'dekat_meja', kejadian: [{ t: 0.6, lakukan: 'ambil', benda: 'gelas' }, { t: 2, lakukan: 'beri', benda: 'gelas', ke: 'sari' }, { t: 3, lakukan: 'jalan', ke: 'tengah' }], ucapan: [{ t: 1, buka: 0, bulat: 0 }, { t: 1.2, buka: 0.8, bulat: 0 }, { t: 1.5, buka: 0, bulat: 0 }] },
    { nama: 'sari', kartu: 'bu_sari@1', di: 'tengah', hadap: -50, emosi: 'curiga' }],
  benda: [{ nama: 'gelas', jenis: 'gelas', di: 'meja' }], kamera: [{ t: 0, bidik: 'dua', siapa: ['raka', 'sari'], gerak: 'dorong' }, { t: 2.5, bidik: 'dekat', siapa: 'sari', gerak: 'geser' }, { t: 4, bidik: 'lebar', gerak: 'potong' }], subtitle: [{ t: 1, sampai: 1.6, teks: 'Halo' }] };
let server, peramban; const buka = async (r = R, o = {}) => { const p = await peramban.newPage(); await p.goto(`${server.alamat}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok'); const h = await p.evaluate(([a, b]) => window.siapkan(a, b), [r, { lebar: 270, tinggi: 480, sampel: 2, ...o }]); return { p, ...h }; };
const sidik = (p, t) => p.evaluate((x) => window.ambilGambar(x), t).then((b) => createHash('sha256').update(b).digest('hex'));
before(async () => { server = await layani(); peramban = await chromium.launch(); }); after(async () => { await peramban.close(); server.tutup(); });

test('20 frame acak sama persis dengan urutan penuh di halaman lain', async () => {
  const a = await buka(), b = await buka(); assert.deepEqual(a.galat, []); const waktu = Array.from({ length: 20 }, (_, i) => (i * 7919) % 180 / 30), urut = new Map();
  for (const t of [...waktu].sort((x, y) => x - y)) urut.set(t, await sidik(a.p, t)); for (const t of waktu) assert.equal(await sidik(b.p, t), urut.get(t), `frame ${t}`);
});
test('aset hilang menyebut nama filenya', async () => {
  await assert.rejects(buka({ ...R, tokoh: [{ nama: 'x', kartu: 'tidak_ada@9', di: 'tengah' }] }), /characters\/tidak_ada@9\.json/); await assert.rejects(buka({ ...R, set: 'hilang@1' }), /set\/hilang@1/);
});
test('titik dan suasana salah menyebut pilihannya', async () => {
  await assert.rejects(buka({ ...R, tokoh: [{ nama: 'x', kartu: 'raka@1', di: 'dapur' }] }), /Titik "dapur".*tengah/); await assert.rejects(buka({ ...R, suasana: 'badai' }), /badai.*sore/);
});
test('benda berpindah dari meja ke tangan lalu ke orang lain', async () => {
  const { p } = await buka(); const di = (t) => p.evaluate((x) => { window.A.atur(x); const m = window.A.benda.get('gelas'); const q = m.letak(x); return { x: q.x, y: q.y, pegang: !!q.pegang }; }, t);
  const a = await di(0), b = await di(1.5), c = await di(3.8); assert.ok(!a.pegang && Math.abs(a.y - 0.78) < 0.01); assert.ok(b.pegang && c.pegang); assert.ok(c.x - a.x > 0.5);
});
test('server tidak memberikan file rahasia atau di luar proyek', async () => { for (const j of ['/.env', '/.git/config', '/%2e%2e/%2e%2e/etc/passwd', '/..%2f..%2fetc/passwd']) assert.equal((await fetch(server.alamat + j)).status, 404, j); });
