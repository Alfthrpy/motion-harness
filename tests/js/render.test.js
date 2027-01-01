import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { after, before, test } from 'node:test';
import { chromium } from 'playwright';
import { serve } from '../../tools/serve.mjs';

const R = { id: 'tes', seed: 's', durasi: 6, fps: 30, ukuran: [1080, 1920], gaya: 'utama@1', suasana: 'sore', set: 'uji@1',
  tokoh: [{ nama: 'raka', kartu: 'raka@1', di: 'dekat_meja', kejadian: [{ t: 0.6, lakukan: 'ambil', benda: 'gelas' }, { t: 2, lakukan: 'beri', benda: 'gelas', ke: 'sari' }, { t: 3, lakukan: 'jalan', ke: 'tengah' }], ucapan: [{ t: 1, buka: 0, bulat: 0 }, { t: 1.2, buka: 0.8, bulat: 0 }, { t: 1.5, buka: 0, bulat: 0 }] },
    { nama: 'sari', kartu: 'bu_sari@1', di: 'tengah', hadap: -50, emosi: 'curiga' }],
  benda: [{ nama: 'gelas', jenis: 'gelas', di: 'meja' }], kamera: [{ t: 0, bidik: 'dua', siapa: ['raka', 'sari'], gerak: 'dorong' }, { t: 2.5, bidik: 'dekat', siapa: 'sari', gerak: 'geser' }, { t: 4, bidik: 'lebar', gerak: 'potong' }], subtitle: [{ t: 1, sampai: 1.6, teks: 'Halo' }] };
let server, browser; const openPage = async (r = R, o = {}) => { const p = await browser.newPage(); await p.goto(`${server.url}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok'); const h = await p.evaluate(([a, b]) => window.prepare(a, b), [r, { width: 270, height: 480, samples: 2, ...o }]); return { p, ...h }; };
const fingerprint = (p, t) => p.evaluate((x) => window.captureFrame(x), t).then((b) => createHash('sha256').update(b).digest('hex'));
before(async () => { server = await serve(); browser = await chromium.launch(); }); after(async () => { await browser.close(); server.close(); });

test('20 random frames match the full sequence on another page exactly', async () => {
  const a = await openPage(), b = await openPage(); assert.deepEqual(a.galat, []); const times = Array.from({ length: 20 }, (_, i) => (i * 7919) % 180 / 30), ordered = new Map();
  for (const t of [...times].sort((x, y) => x - y)) ordered.set(t, await fingerprint(a.p, t)); for (const t of times) assert.equal(await fingerprint(b.p, t), ordered.get(t), `frame ${t}`);
});
test('a missing asset names its file', async () => {
  await assert.rejects(openPage({ ...R, tokoh: [{ nama: 'x', kartu: 'tidak_ada@9', di: 'tengah' }] }), /characters\/tidak_ada@9\.json/); await assert.rejects(openPage({ ...R, set: 'hilang@1' }), /set\/hilang@1/);
});
test('a wrong point or mood lists the choices', async () => {
  await assert.rejects(openPage({ ...R, tokoh: [{ nama: 'x', kartu: 'raka@1', di: 'dapur' }] }), /Titik "dapur".*tengah/); await assert.rejects(openPage({ ...R, suasana: 'badai' }), /badai.*sore/);
});
test('a prop moves from the table to a hand, then to another person', async () => {
  const { p } = await openPage(); const propAt = (t) => p.evaluate((x) => { window.A.setTime(x); const m = window.A.props.get('gelas'); const q = m.locate(x); return { x: q.x, y: q.y, pegang: !!q.pegang }; }, t);
  const a = await propAt(0), b = await propAt(1.5), c = await propAt(3.8); assert.ok(!a.pegang && Math.abs(a.y - 0.78) < 0.01); assert.ok(b.pegang && c.pegang); assert.ok(c.x - a.x > 0.5);
});
test('the server does not serve secret files or files outside the project', async () => { for (const j of ['/.env', '/.git/config', '/%2e%2e/%2e%2e/etc/passwd', '/..%2f..%2fetc/passwd']) assert.equal((await fetch(server.url + j)).status, 404, j); });
test('two props held from the start sit in different hands', async () => {
  const { p } = await openPage({ ...R, benda: [...R.benda, { nama: 'kertas', jenis: 'kertas', dipegang: 'sari' }, { nama: 'kabel', jenis: 'kabel', dipegang: 'sari' }] });
  const q = await p.evaluate(() => { window.A.setTime(0.3); return ['kertas', 'kabel'].map((n) => { const { x, y, z } = window.A.props.get(n).locate(0.3); return [x, y, z]; }); });
  assert.ok(Math.hypot(...q[0].map((v, i) => v - q[1][i])) > 0.2, JSON.stringify(q));
});
