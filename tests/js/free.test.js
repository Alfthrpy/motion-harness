// Blank stage, screen modules, and parts of a character drawn by hand.
import assert from 'node:assert/strict';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { after, before, test } from 'node:test';
import { chromium } from 'playwright';
import { Actor } from '../../engine/motion.js';
import { drawCharacter } from '../../engine/body.js';
import { serve } from '../../tools/serve.mjs';

const DIR = 'out/free-test', CODE = `export function build(api, data) {
  const c = api.screen(), b = api.screen({ behind: true }), L = api.lines;
  return { draw(t) {
    b.fillStyle = '#3a8f95'; b.beginPath(); b.arc(540, 800, 380 + 20 * Math.sin(t), 0, 7); b.fill();
    const x = L.find((q) => t >= q.t && t < q.until); if (!x) return;
    c.font = '800 130px Bricolage'; c.textAlign = 'center'; c.fillStyle = data.color;
    x.words.forEach((w, i) => { if (t >= w.t) c.fillText(w.text, 540, 260 + i * 140); });
  } };
}`;
const words = ['Kenapa', 'langit', 'biru?'].map((text, i) => ({ text, t: 2.2 + i * 0.4, until: 2.5 + i * 0.4 }));
const R = { id: 'f', seed: 'f', start: 2, until: 6, total_duration: 6, fps: 30, size: [1080, 1920], style: 'utama@1', mood: 'evening', set: 'blank@1', backdrop: ['#12343b', '#2f7f86'], characters: [], props: [], camera: [{ t: 2, shot: 'wide' }], subtitle: [],
  lines: [{ t: 2.2, until: 4, who: 'narrator', text: 'Kenapa langit biru?', words }], modules: [{ name: 'uji', path: `/${DIR}/m.js`, content: { color: '#ffd166' } }] };
let server, browser;
const openPage = async (r) => { const p = await browser.newPage(); await p.goto(`${server.url}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok'); await p.evaluate(([x, o]) => window.prepare(x, o), [r, { width: 270, height: 480 }]); return p; };
const frame = (p, t) => p.evaluate((x) => window.captureFrame(x), t), hash = (b) => createHash('sha256').update(b).digest('hex');
before(async () => { mkdirSync(DIR, { recursive: true }); writeFileSync(`${DIR}/m.js`, CODE); server = await serve(); browser = await chromium.launch(); });
after(async () => { rmSync(DIR, { recursive: true, force: true }); await browser.close(); server.close(); });

test('a screen module follows the words and does not depend on frame order', async () => {
  const a = await openPage(R), b = await openPage(R), T = [2.1, 2.3, 2.7, 3.2, 5], x = [], y = new Map();
  for (const t of T) x.push(hash(await frame(a, t))); for (const t of [...T].reverse()) y.set(t, hash(await frame(b, t)));
  assert.deepEqual(x, T.map((t) => y.get(t))); assert.equal(new Set(x).size, T.length);
  const plain = await openPage({ ...R, modules: [] }); assert.notEqual(hash(await frame(plain, 5)), x[4]); // the layer behind is visible
});
test('a layer behind the characters needs the blank stage', async () => {
  await assert.rejects(openPage({ ...R, set: 'uji@1' }), /blank@1/);
});
test('parts drawn by hand go behind, in front, and in pairs', () => {
  globalThis.Path2D ??= class { constructor() { return new Proxy(this, { get: () => () => {} }); } };
  const card = JSON.parse(readFileSync('characters/raka@1.json', 'utf8')), g = { thickness: 0.05, thin: 0.03, line: '#111', light: [-1, 1], shade: 'rgba(0,0,0,.1)', cheeks: '#f00', shine: '#fff' };
  const wing = { on: 'body', at: [180, 0.8], color: '#8fd3ff', points: [[0, 0], [1, 1], [1, 0]] };
  const order = (drawn, turn) => {
    const L = [], ctx = new Proxy({}, { get: () => () => {}, set: (t, k, v) => { if (k === 'fillStyle') L.push(v); return true; } });
    const pose = { body_turn: turn, head_turn: turn, nod: 0, hand_left: { side: 0.05, top: -0.35, front: 0.1 }, hand_right: { side: 0.1, top: 0.1, front: 0.2 }, leg_left: { x: 0 }, leg_right: { x: 0 } };
    drawCharacter(ctx, { ...card, ...(drawn ? { drawn } : {}) }, pose, g); return [L.flatMap((c, i) => (c === '#8fd3ff' ? [i] : [])), L.length];
  };
  const [back, n] = order([wing], 0), [front, m] = order([wing], Math.PI);
  assert.equal(back.length, 1); assert.equal(back[0], 0); assert.equal(front.length, 1); assert.ok(front[0] > 3 && front[0] < m && n > 1);
  assert.equal(order([{ ...wing, at: [150, 0.8], mirror: true }], 0)[0].length, 2);
  assert.equal(order([{ ...wing, flat: true }], 0)[0].length, 0); // painted on the back, so invisible from the front
  assert.deepEqual(order([], 0), order(null, 0));
});
test('a prop drawn by hand is placed like any other', async () => {
  const prop = { name: 'kue', at: 'waist_center', size: [0.8, 0.6], shapes: [{ color: '#ff0000', line: false, points: [[-0.35, 0], [0.35, 0], [0.35, 0.5], [-0.35, 0.5]] }] };
  const p = await openPage({ ...R, modules: [], props: [prop] }), q = await openPage({ ...R, modules: [] });
  assert.notEqual(hash(await frame(p, 3)), hash(await frame(q, 3)));
  assert.ok(await p.evaluate(() => { const m = window.A.props.get('kue'); return m.mesh.visible && Math.abs(m.mesh.position.y - 0.7) < 0.01; }));
});
test('a part drawn by hand moves by name, on a word and all the time', () => {
  const card = JSON.parse(readFileSync('characters/raka@1.json', 'utf8')), part = { name: 'sayap', on: 'body', at: [150, 0.8], color: '#8fd3ff', points: [[0, 0], [1, 1], [1, 0]] };
  const actor = (d, events = []) => new Actor({ ...card, drawn: [d] }, { name: 'x', position: [0, 0, 0], emotion: 'neutral', events }, { seed: 's', emotions: JSON.parse(readFileSync('library/emotions.json', 'utf8')), points: {}, locate: () => null });
  const at = (a, t) => a.pose(t, { x: 0, y: 1.4, z: 6 }, 0).drawn_sayap_angle;
  const a = actor(part, [{ t: 1, do: { steps: [{ duration: 0.3, drawn: { sayap: { angle: 45 } } }] } }]);
  assert.equal(at(a, 0.5), 0); assert.ok(at(a, 1.4) > 0.5); assert.ok(Math.abs(at(a, 4)) < 0.02);
  const b = actor({ ...part, flap: [20, 2] }); assert.notEqual(at(b, 1), at(b, 1.1)); assert.equal(at(b, 1), at(b, 1));
  assert.match(actor(part, [{ t: 1, do: { steps: [{ drawn: { ekor: { angle: 1 } } }] } }]).warnings.join(), /ekor/);
});
test('the report tells where the words of a module are', async () => {
  writeFileSync(`${DIR}/n.js`, `export function build(api) { const c = api.screen(); return { draw() { c.font = '800 200px Bricolage'; c.fillText('terlalu panjang sekali', 300, 400); c.setTransform(0.5, 0, 0, 0.5, 0, 0); c.fillText('kecil', 100, 1000); if (c.canvas.width !== 1080) throw new Error('lebar'); } }; }`);
  const p = await openPage({ ...R, modules: [{ name: 'uji', path: `/${DIR}/n.js`, content: {} }] }), q = (await p.evaluate(() => window.report([3])))[0].painted;
  assert.equal(q.texts.length, 2); assert.ok(q.texts[0].box[2] > 1080); assert.equal(q.texts[1].size, 100); assert.ok(q.texts[1].box[0] < 80 && q.texts[1].box[1] > 380 && q.texts[1].box[3] < 520);
  assert.ok(q.used[3] < 0.45);
});
test('the steps of a free movement follow each other', () => {
  const card = JSON.parse(readFileSync('characters/raka@1.json', 'utf8')), make = (steps) => new Actor(card, { name: 'x', position: [0, 0, 0], emotion: 'neutral', events: [{ t: 1, do: { steps } }] }, { seed: 's', emotions: JSON.parse(readFileSync('library/emotions.json', 'utf8')), points: {}, locate: () => null });
  const crouch = (a, t) => a.valueAt('crouch', t), a = make([{ duration: 0.4, body: { crouch: 1 } }, { duration: 0.4, body: { crouch: 0 } }, { duration: 0.4, body: { crouch: 1 } }]);
  assert.ok(crouch(a, 1.4) > 0.8 && crouch(a, 1.8) < 0.25 && crouch(a, 2.2) > 0.8, [1.4, 1.8, 2.2].map((t) => crouch(a, t)).join());
  assert.ok(Math.abs(crouch(make([{ duration: 0.4, body: { crouch: 1 } }, { after: 0, duration: 0.4, body: { crouch: 0 } }]), 1.4)) < 0.1);
});
test('wrapped words stay inside and never touch', async () => {
  writeFileSync(`${DIR}/w.js`, `export function build(api) { const c = api.screen(); return { draw() { c.font = '800 90px Bricolage'; for (const [i, align] of ['left', 'center', 'right'].entries()) for (const w of api.wrap(c, 'Seekor ikan menggantungkan lampunya supaya mangsanya mendekat'.split(' '), { y: 200 + i * 550, align })) c.fillText(w.text, w.x, w.y); api.wrap(c, []); } }; }`);
  const p = await openPage({ ...R, modules: [{ name: 'uji', path: `/${DIR}/w.js`, content: {} }] }), T = (await p.evaluate(() => window.report([3])))[0].painted.texts.map((x) => x.box);
  assert.equal(T.length, 21); assert.ok(T.every((b) => b[0] >= 70 && b[2] <= 1010));
  for (const [i, a] of T.entries()) for (const b of T.slice(i + 1)) assert.ok(a[2] <= b[0] + 2 || b[2] <= a[0] + 2 || a[3] <= b[1] + 2 || b[3] <= a[1] + 2);
});
test('colours on the blank stage are the colours that were asked for', async () => {
  for (const color of ['#020610', '#0e6b7a', '#f4d35e']) {
    const p = await openPage({ ...R, modules: [], backdrop: color, style: 'utama@1' }), q = await p.evaluate(() => { window.A.draw(3); return [...window.A.canvas.getContext('2d').getImageData(135, 200, 1, 1).data].slice(0, 3); });
    const want = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16)); assert.ok(q.every((v, i) => Math.abs(v - want[i]) <= 8), `${color}: ${q}`);
  }
});
