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
