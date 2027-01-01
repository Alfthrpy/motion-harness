// The camera in every set and every pair of points: not inside furniture, faces visible, hands attached to held props.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import { chromium } from 'playwright';
import { ROOT, serve, OFFLINE } from '../../tools/serve.mjs';
let s, b; before(async () => { s = await serve(); b = await chromium.launch({ args: OFFLINE }); }); after(async () => { await b.close(); s.close(); });
const sets = (await readdir(`${ROOT}/set`)).filter((x) => x.endsWith('@1') && x !== 'uji@1');
async function openPage(R) { const p = await b.newPage(); await p.goto(`${s.url}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok'); await p.evaluate((r) => window.prepare(r, { width: 54, height: 96, density: 40 }), R); return p; }
const basePlan = (set, x) => ({ id: 'k', seed: 'k', gaya: 'utama@1', set, suasana: 'sore', fps: 30, ukuran: [1080, 1920], subtitle: [], ...x });

for (const set of sets) test(`camera in ${set}`, { concurrency: true, timeout: 100000 }, async () => {
  const S = JSON.parse(await readFile(`${ROOT}/set/${set}/set.json`, 'utf8')), T = Object.entries(S.titik).filter(([, v]) => ['berdiri', 'duduk'].includes(v.jenis)).map(([n]) => n), pairs = [];
  for (const a of T) for (const c of T) if (a < c && Math.hypot(S.titik[a].pos[0] - S.titik[c].pos[0], S.titik[a].pos[2] - S.titik[c].pos[2]) > 0.55) pairs.push([a, c]);
  const shots = [['lebar'], ['dekat', 'raka'], ['dekat', 'nina'], ['sedang', 'raka'], ['sedang', 'nina'], ['penuh', 'raka'], ['dua', ['raka', 'nina']], ['bahu', ['raka', 'nina']]], rooms = pairs.map(([a, c], i) => basePlan(set, { mulai: i * 8, sampai: i * 8 + 8, kamera: shots.map(([x, p], j) => ({ t: i * 8 + j, bidik: x, ...(p && { siapa: p }), })), tokoh: [{ nama: 'raka', kartu: 'raka@1', di: a, kejadian: [{ t: i * 8, lakukan: 'nengok', ke: 'nina' }] }, { nama: 'nina', kartu: 'nina@1', di: c, kejadian: [{ t: i * 8, lakukan: 'nengok', ke: 'raka' }] }] }));
  const p = await openPage({ id: 'k', fps: 30, durasi: rooms.length * 8, ukuran: [1080, 1920], ruang: rooms }), L = await p.evaluate((w) => window.report(w), rooms.flatMap((r) => shots.map((_, j) => r.mulai + j + 0.9))); await p.close(); const bad = [], detached = [], outside = [];
  L.forEach((f, n) => { const [x, y, z] = f.kamera, [kind, who] = shots[n % 8], where = `${pairs[f.ruang].join(' & ')}: ${kind} ${who ?? ''}`;
    for (const [hx, hz, h, w, d, y0, y1] of S.halang) { const a = (h * Math.PI) / 180, dx = x - hx, dz = z - hz; if (y > y0 && y < y1 && Math.abs(dx * Math.cos(a) - dz * Math.sin(a)) < w / 2 && Math.abs(dx * Math.sin(a) + dz * Math.cos(a)) < d / 2) bad.push(where); }
    if (kind === 'lebar' || kind === 'dua') for (const [n, k] of Object.entries(f.tokoh)) if (k.kepala[0] < 0.02 || k.kepala[0] > 0.98 || k.jarak < 0.5) outside.push(`${where} ${n} ${k.kepala} jarak ${k.jarak}`);
    if (typeof who === 'string' || kind === 'bahu') { const k = f.tokoh[kind === 'bahu' ? 'nina' : who]; if (k.kepala[0] < 0.1 || k.kepala[0] > 0.9 || k.kepala[1] < 0.03 || k.kepala[1] > 0.66 || Math.abs(k.putar) > 1.9) detached.push(`${where} ${k.kepala} ${k.putar}`); } });
  assert.deepEqual(bad, [], 'kamera di dalam benda'); assert.deepEqual(outside, [], 'tokoh di luar bidikan lebar'); assert.ok(detached.length <= L.length * 0.02, `${detached.length}/${L.length} wajah lepas: ${detached.slice(0, 6).join(' | ')}`);
});

test('the hand stays attached while a prop is taken, carried, and put down', async () => {
  const p = await openPage(basePlan('warkop@1', { durasi: 9, kamera: [{ t: 0, bidik: 'penuh', siapa: 'raka' }], benda: [{ nama: 'kopi', jenis: 'gelas', di: 'atas_etalase' }], tokoh: [{ nama: 'raka', kartu: 'raka@1', di: 'depan_etalase', kejadian: [{ t: 1, lakukan: 'ambil', benda: 'kopi' }, { t: 2.5, lakukan: 'jalan', ke: 'tengah' }, { t: 5.5, lakukan: 'jalan', ke: 'depan_etalase' }, { t: 7.8, lakukan: 'taruh', benda: 'kopi', di: 'atas_etalase' }] }] }));
  const H = await p.evaluate(() => { const A = window.A, H = []; for (let t = 1.6; t < 7.7; t += 0.1) { A.setTime(t); const b = A.props.get('kopi').locate(t), h = A.handAt('raka', 'kanan', t); H.push([t, Math.hypot(b.x - h.x, b.y - h.y, b.z - h.z)]); } A.setTime(8.9); const b = A.props.get('kopi').locate(8.9), q = A.set.titik.atas_etalase.pos; return { H, end: Math.hypot(b.x - q[0], b.y - q[1], b.z - q[2]) }; });
  const away = H.H.filter(([, d]) => d > 0.16); assert.deepEqual(away, []); assert.ok(H.end < 0.12, `ditaruh meleset ${H.end}`);
});
