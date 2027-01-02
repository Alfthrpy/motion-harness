import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { after, before, test } from 'node:test';
import { chromium } from 'playwright';
import { serve } from '../../tools/serve.mjs';

const R = { id: 'tes', seed: 's', total_duration: 6, fps: 30, size: [1080, 1920], style: 'utama@1', mood: 'evening', set: 'uji@1',
  characters: [{ name: 'raka', card: 'raka@1', at: 'near_table', events: [{ t: 0.6, do: 'take', prop: 'gelas' }, { t: 2, do: 'give', prop: 'gelas', to: 'sari' }, { t: 3, do: 'walk', to: 'middle' }], speech: [{ t: 1, open: 0, round: 0 }, { t: 1.2, open: 0.8, round: 0 }, { t: 1.5, open: 0, round: 0 }] },
    { name: 'sari', card: 'bu_sari@1', at: 'middle', facing: -50, emotion: 'suspicious' }],
  props: [{ name: 'gelas', kind: 'gelas', at: 'table' }], camera: [{ t: 0, shot: 'two', who: ['raka', 'sari'], motion: 'push_in' }, { t: 2.5, shot: 'close', who: 'sari', motion: 'pan' }, { t: 4, shot: 'wide', motion: 'cut' }], subtitle: [{ t: 1, until: 1.6, text: 'Halo' }] };
let server, browser; const openPage = async (r = R, o = {}) => { const p = await browser.newPage(); await p.goto(`${server.url}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok'); const h = await p.evaluate(([a, b]) => window.prepare(a, b), [r, { width: 270, height: 480, samples: 2, ...o }]); return { p, ...h }; };
const fingerprint = (p, t) => p.evaluate((x) => window.captureFrame(x), t).then((b) => createHash('sha256').update(b).digest('hex'));
before(async () => { server = await serve(); browser = await chromium.launch(); }); after(async () => { await browser.close(); server.close(); });

test('20 random frames match the full sequence on another page exactly', async () => {
  const a = await openPage(), b = await openPage(); assert.deepEqual(a.error, []); const times = Array.from({ length: 20 }, (_, i) => (i * 7919) % 180 / 30), ordered = new Map();
  for (const t of [...times].sort((x, y) => x - y)) ordered.set(t, await fingerprint(a.p, t)); for (const t of times) assert.equal(await fingerprint(b.p, t), ordered.get(t), `frame ${t}`);
});
test('a missing asset names its file', async () => {
  await assert.rejects(openPage({ ...R, characters: [{ name: 'x', card: 'tidak_ada@9', at: 'middle' }] }), /characters\/tidak_ada@9\.json/); await assert.rejects(openPage({ ...R, set: 'hilang@1' }), /set\/hilang@1/);
});
test('a wrong point or mood lists the choices', async () => {
  await assert.rejects(openPage({ ...R, characters: [{ name: 'x', card: 'raka@1', at: 'dapur' }] }), /Titik "dapur".*middle/); await assert.rejects(openPage({ ...R, mood: 'badai' }), /badai.*evening/);
});
test('a prop moves from the table to a hand, then to another person', async () => {
  const { p } = await openPage(); const propAt = (t) => p.evaluate((x) => { window.A.setTime(x); const m = window.A.props.get('gelas'); const q = m.locate(x); return { x: q.x, y: q.y, hold: !!q.hold }; }, t);
  const a = await propAt(0), b = await propAt(1.5), c = await propAt(3.8); assert.ok(!a.hold && Math.abs(a.y - 0.78) < 0.01); assert.ok(b.hold && c.hold); assert.ok(c.x - a.x > 0.5);
});
test('the server does not serve secret files or files outside the project', async () => { for (const j of ['/.env', '/.git/config', '/%2e%2e/%2e%2e/etc/passwd', '/..%2f..%2fetc/passwd']) assert.equal((await fetch(server.url + j)).status, 404, j); });
test('two props held from the start sit in different hands', async () => {
  const { p } = await openPage({ ...R, props: [...R.props, { name: 'kertas', kind: 'kertas', held_by: 'sari' }, { name: 'kabel', kind: 'kabel', held_by: 'sari' }] });
  const q = await p.evaluate(() => { window.A.setTime(0.3); return ['kertas', 'kabel'].map((n) => { const { x, y, z } = window.A.props.get(n).locate(0.3); return [x, y, z]; }); });
  assert.ok(Math.hypot(...q[0].map((v, i) => v - q[1][i])) > 0.2, JSON.stringify(q));
});
test('whoever walks to a person finds them where they are by then', async () => {
  // raka is listed first and used to be finished before sari had moved, so he stopped in front of her starting point
  const C = [{ name: 'raka', card: 'raka@1', at: 'middle', events: [{ t: 6, do: 'walk', to: 'sari' }] }, { name: 'sari', card: 'bu_sari@1', at: 'near_table', events: [{ t: 0.5, do: 'walk', to: 'outside' }] }];
  const apart = async (characters) => { const { p } = await openPage({ ...R, characters, props: [], camera: [{ t: 0, shot: 'wide' }], total_duration: 12, door: [2.4, 0.6] }); return p.evaluate(() => { const [a, b] = ['raka', 'sari'].map((n) => window.A.actors.get(n).locate(11)); return { j: Math.hypot(a.x - b.x, a.z - b.z), a: [a.x, a.z], b: [b.x, b.z] }; }); };
  const one = await apart(C), two = await apart([...C].reverse());
  assert.ok(one.j > 0.8 && one.j < 1.12, JSON.stringify(one)); assert.ok(Math.abs(one.j - two.j) < 1e-9, 'the order of the list must not matter');
});
test('eating from a plate leaves the plate, eating a cake does not leave the cake', async () => {
  const eat = async (kind) => { const { p } = await openPage({ ...R, characters: [{ name: 'raka', card: 'raka@1', at: 'middle', events: [{ t: 1, do: 'eat', prop: 'x' }] }], props: [{ name: 'x', kind, held_by: 'raka' }], camera: [{ t: 0, shot: 'wide' }] }); return p.evaluate(() => !!window.A.props.get('x').locate(5)); };
  assert.equal(await eat('piring'), true); assert.equal(await eat('kue'), false);
});
