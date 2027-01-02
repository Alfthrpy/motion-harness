// The camera in every set and every pair of points: not inside furniture, faces visible, hands attached to held props.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import { chromium } from 'playwright';
import { ROOT, serve, OFFLINE } from '../../tools/serve.mjs';
let s, b; before(async () => { s = await serve(); b = await chromium.launch({ args: OFFLINE }); }); after(async () => { await b.close(); s.close(); });
const sets = (await readdir(`${ROOT}/set`)).filter((x) => x.endsWith('@1') && x !== 'uji@1');
async function openPage(R) { const p = await b.newPage(); await p.goto(`${s.url}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok'); await p.evaluate((r) => window.prepare(r, { width: 54, height: 96, density: 40 }), R); return p; }
const basePlan = (set, x) => ({ id: 'k', seed: 'k', style: 'utama@1', set, mood: 'evening', fps: 30, size: [1080, 1920], subtitle: [], ...x });

for (const set of sets) test(`camera in ${set}`, { concurrency: true, timeout: 100000 }, async () => {
  const S = JSON.parse(await readFile(`${ROOT}/set/${set}/set.json`, 'utf8')), T = Object.entries(S.points).filter(([, v]) => ['stand', 'sit', 'lie'].includes(v.kind)).map(([n]) => n), pairs = [];
  for (const a of T) for (const c of T) if (a < c && Math.hypot(S.points[a].pos[0] - S.points[c].pos[0], S.points[a].pos[2] - S.points[c].pos[2]) > 0.55) pairs.push([a, c]);
  const shots = [['wide'], ['close', 'raka'], ['close', 'nina'], ['medium', 'raka'], ['medium', 'nina'], ['full', 'raka'], ['two', ['raka', 'nina']], ['shoulder', ['raka', 'nina']]], rooms = pairs.map(([a, c], i) => basePlan(set, { start: i * 8, until: i * 8 + 8, camera: shots.map(([x, p], j) => ({ t: i * 8 + j, shot: x, ...(p && { who: p }), })), characters: [{ name: 'raka', card: 'raka@1', at: a, events: [{ t: i * 8, do: 'look', to: 'nina' }] }, { name: 'nina', card: 'nina@1', at: c, events: [{ t: i * 8, do: 'look', to: 'raka' }] }] }));
  const p = await openPage({ id: 'k', fps: 30, total_duration: rooms.length * 8, size: [1080, 1920], rooms: rooms }), L = await p.evaluate((w) => window.report(w), rooms.flatMap((r) => shots.map((_, j) => r.start + j + 0.9))); await p.close(); const bad = [], detached = [], outside = [];
  L.forEach((f, n) => { const [x, y, z] = f.camera, [kind, who] = shots[n % 8], where = `${pairs[f.rooms].join(' & ')}: ${kind} ${who ?? ''}`;
    for (const [hx, hz, h, w, d, y0, y1] of S.obstacles) { const a = (h * Math.PI) / 180, dx = x - hx, dz = z - hz; if (y > y0 && y < y1 && Math.abs(dx * Math.cos(a) - dz * Math.sin(a)) < w / 2 && Math.abs(dx * Math.sin(a) + dz * Math.cos(a)) < d / 2) bad.push(where); }
    if (kind === 'wide' || kind === 'two') for (const [n, k] of Object.entries(f.characters)) if (k.head[0] < 0.02 || k.head[0] > 0.98 || k.distance_apart < 0.5) outside.push(`${where} ${n} ${k.head} jarak ${k.distance_apart}`);
    if (typeof who === 'string' || kind === 'shoulder') { const k = f.characters[kind === 'shoulder' ? 'nina' : who]; if (k.head[0] < 0.1 || k.head[0] > 0.9 || k.head[1] < 0.03 || k.head[1] > 0.66 || Math.abs(k.turn) > 1.9) detached.push(`${where} ${k.head} ${k.turn}`); } });
  assert.deepEqual(bad, [], 'kamera di dalam benda'); assert.deepEqual(outside, [], 'tokoh di luar bidikan lebar'); assert.ok(detached.length <= L.length * 0.02, `${detached.length}/${L.length} wajah lepas: ${detached.slice(0, 6).join(' | ')}`);
});

test('the hand stays attached while a prop is taken, carried, and put down', async () => {
  const p = await openPage(basePlan('warkop@1', { total_duration: 9, camera: [{ t: 0, shot: 'full', who: 'raka' }], props: [{ name: 'kopi', kind: 'gelas', at: 'on_display_case' }], characters: [{ name: 'raka', card: 'raka@1', at: 'front_of_display_case', events: [{ t: 1, do: 'take', prop: 'kopi' }, { t: 2.5, do: 'walk', to: 'middle' }, { t: 5.5, do: 'walk', to: 'front_of_display_case' }, { t: 7.8, do: 'put', prop: 'kopi', at: 'on_display_case' }] }] }));
  const H = await p.evaluate(() => { const A = window.A, H = []; for (let t = 1.6; t < 7.7; t += 0.1) { A.setTime(t); const b = A.props.get('kopi').locate(t), h = A.handAt('raka', 'right', t); H.push([t, Math.hypot(b.x - h.x, b.y - h.y, b.z - h.z)]); } A.setTime(8.9); const b = A.props.get('kopi').locate(8.9), q = A.set.points.on_display_case.pos; return { H, end: Math.hypot(b.x - q[0], b.y - q[1], b.z - q[2]) }; });
  const away = H.H.filter(([, d]) => d > 0.16); assert.deepEqual(away, []); assert.ok(H.end < 0.12, `ditaruh meleset ${H.end}`);
});
