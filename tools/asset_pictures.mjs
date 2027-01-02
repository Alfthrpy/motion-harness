// Pictures for the asset library: node tools/asset_pictures.mjs <tasks.json>
// tasks: [{key, page: "set"|"character"|"gesture"|"prop"|"furniture"|"module", output, width, height, ...}]. One browser, one line of JSON per finished task.
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';
import { chromium } from 'playwright';
import { serve, OFFLINE } from './serve.mjs';

const tasks = JSON.parse(await readFile(process.argv[2], 'utf8')), server = await serve();
const gpu = process.env.STAGE_GPU, browser = await chromium.launch({ args: [...OFFLINE, ...(gpu === '0' || process.platform === 'linux' ? [] : ['--ignore-gpu-blocklist', '--use-angle=' + (process.platform === 'win32' ? 'd3d11' : 'default')])] });
const say = (d) => console.log(JSON.stringify(d));
const save = async (f, base64) => { await mkdir(dirname(f), { recursive: true }); await writeFile(f + '.tmp', Buffer.from(base64, 'base64')); await rename(f + '.tmp', f); };
const withLimit = (p, ms) => { let k; return Promise.race([p, new Promise((_, no) => { k = setTimeout(() => no(new Error(`lebih dari ${ms / 1000} detik`)), ms); })]).finally(() => clearTimeout(k)); };

/** One set, without people. Every mood of the same set reuses the page. */
async function drawSet(page, x) {
  const plan = { id: 'photo', seed: 'photo', style: x.style ?? 'utama@1', set: x.id, mood: x.mood, fps: 30, total_duration: 3, size: [x.width, x.height], characters: [], props: [], camera: [x.camera ?? { t: 0, shot: 'wide' }], subtitle: [], modules: x.modules ?? [] };
  await page.goto(`${server.url}/engine/stage.html`); await page.waitForFunction(() => document.title === 'ok', null, { timeout: 30000 });
  return page.evaluate(async ([r, o, t]) => { await window.prepare(r, o); const L = []; for (const s of t) L.push(await window.captureFrame(s, 'image/webp', 0.88)); return L; }, [plan, { width: x.width, height: x.height, samples: 1 }, x.times ?? [0.5]]).then((L) => (x.times ? L : L[0]));
}
async function drawFlat(page, x) {
  const { output, ...rest } = x; await page.setViewportSize({ width: 400, height: 300 });
  await page.goto(`${server.url}/tools/asset_picture.html`); await page.waitForFunction(() => document.title === 'ok', null, { timeout: 30000 });
  return page.evaluate((d) => window.picture(d), rest);
}
let failed = 0;
for (const x of tasks) {
  const page = await browser.newPage(); let problem = ''; page.on('pageerror', (e) => { problem ||= e.message; });
  try {
    const g = await withLimit(x.page === 'set' ? drawSet(page, x) : drawFlat(page, x), 60000);
    if (problem) throw new Error(problem);
    if (Array.isArray(g)) for (const [i, b] of g.entries()) await save(x.output.replace('%', String(i).padStart(3, '0')), b); else await save(x.output, g);
    say({ key: x.key, done: true, count: Array.isArray(g) ? g.length : 1 });
  } catch (e) { failed++; say({ key: x.key, error: e.message.replace(/^page\.evaluate: (Error: )?/, '').split('\n')[0].slice(0, 300) }); }
  await page.close().catch(() => {});
}
await browser.close(); server.close(); process.exit(failed === tasks.length && failed ? 1 : 0);
