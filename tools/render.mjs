// Renders plan.json. Used through `stage render`, or directly:
//   node tools/render.mjs <video folder> [--mode draft|final] [--from 0 --to 5] [--workers 3] [--samples 1 = no motion blur, 5x faster] [--force]
//   node tools/render.mjs <video folder> --stills 0.5,1.2,3 [--mode lihat]
// Frames are stored under a fingerprint of the content that affects them, so a render can resume and only changed parts are redone.
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync } from 'node:fs';
import { mkdir, readdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { cpus } from 'node:os';
import { join, resolve } from 'node:path';
import { chromium } from 'playwright';
import { ROOT, serve, OFFLINE } from './serve.mjs';

const MODE = { preview: { scale: 0.5, samples: 1, every: 1, quality: 0.9 }, draft: { scale: 0.5, samples: 1, every: 2, quality: 0.92 }, final: { scale: 1, samples: 5, every: 1, quality: 0.97 } };
const args = process.argv.slice(2), folder = resolve(args[0] ?? '.');
const option = (n, v) => { const i = args.indexOf(`--${n}`); return i < 0 ? v : args[i + 1]; };
const mode = option('mode', option('stills') ? 'preview' : 'draft'), M = MODE[mode] && { ...MODE[mode], samples: Math.max(1, Number(option('samples', MODE[mode].samples))) };
if (!M) { console.error(`mode "${mode}" tidak ada. Pilih: ${Object.keys(MODE).join(', ')}`); process.exit(2); }

const R = JSON.parse(await readFile(join(folder, 'plan.json'), 'utf8'));
const fps = R.fps / M.every, w = 2 * Math.round((R.size[0] * M.scale) / 2), h = 2 * Math.round((R.size[1] * M.scale) / 2);
const disabled = (option('without', '') || '').split(',').filter(Boolean);

const ROOMS = R.rooms ?? [{ start: 0, until: R.total_duration, ...R }];
/** Fingerprint of all code and assets used by one room: changing the style or a character invalidates old frames. */
async function baseFingerprint(Q) {
  const s = createHash('sha256');
  const hashFolder = async (d) => { for (const f of (await readdir(d, { withFileTypes: true, recursive: true })).filter((x) => x.isFile()).sort((a, b) => (a.parentPath + a.name < b.parentPath + b.name ? -1 : 1))) s.update(f.name).update(await readFile(join(f.parentPath, f.name))); };
  for (const d of ['engine', 'library', `set/${Q.set}`]) await hashFolder(join(ROOT, d));
  for (const f of [`styles/${Q.style}.json`, ...new Set(Q.characters.map((t) => `characters/${t.card}.json`))]) s.update(await readFile(join(ROOT, f)));
  for (const j of new Set((Q.card ?? []).flatMap((k) => [k.logo, k.image]).filter(Boolean))) s.update(await readFile(join(ROOT, j)).catch(() => ''));
  for (const m of Q.modules ?? []) s.update(await readFile(m.path ? join(ROOT, m.path) : join(ROOT, 'modules', `${m.name}.js`)).catch(() => ''));
  const { subtitle, modules: modules, card: cards, camera: camera, characters: characters, total_duration: duration, until: to, ...rest } = Q;
  return s.update(JSON.stringify([rest, w, h, M.samples, disabled, characters.map(({ events: events, speech: speech, stresses: stresses, ...x }) => x)])).digest('hex');
}
/** Events only affect later frames (with a margin for wind-up), so the fingerprint is computed from the history up to t. */
const LEAD = 1.2;
function frameFingerprint(base, Q, t) {
  const upTo = (a) => (a ?? []).filter((x) => x.t <= t + LEAD), nextCut = (Q.camera ?? []).find((k) => k.t > t + LEAD)?.t;
  return createHash('sha256').update(JSON.stringify([base, t.toFixed(4), upTo(Q.camera), nextCut, Q.characters.map((x) => [upTo(x.events), (x.speech ?? []).filter((u) => Math.abs(u.t - t) < 0.8), upTo(x.stresses?.map((v) => ({ t: v })))]), (Q.subtitle ?? []).filter((s) => s.t <= t && s.until > t), Q.modules, (Q.card ?? []).filter((k) => k.t <= t && k.until > t)])).digest('hex').slice(0, 24);
}

async function openPage(browser, url, start = 0) {
  const p = await browser.newPage({ viewport: { width: 400, height: 300 } });
  let error = ''; p.on('pageerror', (e) => { error = e.message; }); p.on('console', (m) => { if (m.type() === 'error' && !/404/.test(m.text())) error ||= m.text(); });
  await p.goto(`${url}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok', null, { timeout: 30000 }).catch(() => { throw new Error(error || 'halaman mesin gagal dimuat'); });
  const result = await p.evaluate(([r, o]) => window.prepare(r, o), [R, { width: w, height: h, samples: M.samples, disabled, start }]).catch((e) => { throw new Error(e.message.replace(/^.*?Error: /s, '').split('\n')[0]); });
  return { p, warnings: result.error };
}

const server = await serve(), gpu = process.env.STAGE_GPU;
// Left alone, Chromium draws a character's canvas on the GPU for a few frames and then on the CPU, so a resumed render would jump (K-026).
const browser = await chromium.launch({ args: gpu === '0' ? OFFLINE : [...OFFLINE, '--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--disable-accelerated-2d-canvas', ...(process.platform === 'linux' && !gpu ? [] : ['--use-angle=' + (process.platform === 'win32' ? 'd3d11' : 'default')])] });
let exitCode = 0;
try {
  if (args.includes('--report')) { // on-screen positions and sounds from motion, without drawing
    const { p } = await openPage(browser, server.url), B = await p.evaluate(() => window.sounds()), every = +option('every', 0.2), L = await p.evaluate((w) => window.report(w), Array.from({ length: Math.ceil(R.total_duration / every) }, (_, i) => i * every));
    await writeFile(join(folder, 'report.json'), JSON.stringify({ ...B, screen: L })); console.log(JSON.stringify({ report: join(folder, 'report.json'), warnings: B.error }));
  } else if (option('stills')) {
    const { p, warnings } = await openPage(browser, server.url, +option('stills').split(',')[0]); await mkdir(join(folder, 'preview'), { recursive: true }); const done = [];
    for (const t of option('stills').split(',').map(Number)) { const f = join(folder, 'preview', `${t.toFixed(2)}.png`); await writeFile(f, Buffer.from(await p.evaluate((x) => window.captureFrame(x), t), 'base64')); done.push(f); }
    console.log(JSON.stringify({ frame: done, warnings: warnings }));
  } else {
    const base = await Promise.all(ROOMS.map(baseFingerprint)), roomAt = (t) => { const i = ROOMS.findIndex((r) => t < r.until - 1e-6); return i < 0 ? ROOMS.length - 1 : i; }, frameDir = join(folder, `frame-${mode}`); await mkdir(frameDir, { recursive: true });
    const from = +option('from', 0), to = Math.min(+option('to', R.total_duration), R.total_duration), n0 = Math.round(from * fps), n1 = Math.round(to * fps);
    const frames = Array.from({ length: n1 - n0 }, (_, i) => { const t = (n0 + i) / fps, q = roomAt(t); return { i, t, q, f: join(frameDir, `${frameFingerprint(base[q], ROOMS[q], t)}.jpg`) }; });
    const queue = frames.filter((x) => args.includes('--force') || !existsSync(x.f)), total = queue.length, start = process.hrtime.bigint(); let done = 0, warnings = [];
    const workers = Math.max(1, Math.min(+option('workers', Math.max(1, Math.min(6, cpus().length - 1))), total || 1));
    if (total) await Promise.all(Array.from({ length: workers }, async () => { const H = await openPage(browser, server.url, queue[0]?.t ?? 0); warnings = H.warnings; let q = queue[0]?.q;
      for (let x; (x = queue.splice(Math.max(0, queue.findIndex((a) => a.q === q)), 1)[0]);) { q = x.q; // a worker stays in one room as long as it can
        const b = Buffer.from(await H.p.evaluate(([t, m]) => window.captureFrame(t, 'image/jpeg', m), [x.t, M.quality]), 'base64'); await writeFile(x.f + '.tmp', b); await rename(x.f + '.tmp', x.f); if (++done % 5 === 0) console.error(`${done}/${total} frame`); } }));
    const seconds = Number(process.hrtime.bigint() - start) / 1e9, listFile = join(frameDir, 'daftar.txt');
    await writeFile(listFile, frames.map((x) => `file '${x.f.replaceAll('\\', '/').replaceAll("'", "'\\''")}'\nduration ${(1 / fps).toFixed(6)}`).join('\n') + '\n');
    const audio = join(folder, 'audio.wav'), hasAudio = existsSync(audio) && !args.includes('--mute'), output = join(folder, `${mode}.mp4`), part = join(folder, `${mode}.part.mp4`); // swapped in when complete, so a half-written file is never taken for a finished video
    await new Promise((resolvePromise, reject) => { const c = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-r', String(fps), '-i', listFile, ...(hasAudio ? ['-ss', String(from), '-t', String(to - from), '-i', audio] : []), '-vf', `fps=${fps},format=yuv420p`, '-c:v', 'libx264', '-preset', mode === 'final' ? 'slow' : 'veryfast', '-crf', mode === 'final' ? '17' : '23', ...(hasAudio ? ['-c:a', 'aac', '-b:a', '256k', '-aac_tns', '0'] : []), '-t', String((n1 - n0) / fps), '-movflags', '+faststart', part]); let e = ''; c.stderr.on('data', (d) => (e += d)); c.on('error', reject); c.on('close', (k) => (k ? reject(new Error('ffmpeg: ' + e.slice(0, 400))) : resolvePromise())); }).catch(async (e) => { await rm(part, { force: true }); throw e; });
    await rename(part, output);
    const used = new Set(frames.map((x) => x.f)); if (!option('from') && !option('to')) for (const f of await readdir(frameDir)) if (/\.(jpg|tmp)$/.test(f) && !used.has(join(frameDir, f))) await rm(join(frameDir, f));
    console.log(JSON.stringify({ video: output, frame: frames.length, rendered: total, seconds: +seconds.toFixed(1), render_fps: +(total / Math.max(seconds, 0.01)).toFixed(2), size: [w, h], warnings: warnings }));
  }
} catch (e) { console.error(`GALAT: ${e.message}`); exitCode = 1; } finally { await browser.close(); server.close(); }
process.exit(exitCode);
