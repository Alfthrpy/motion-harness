// Merender rencana.json. Dipakai lewat `stage render`, bisa juga langsung:
//   node tools/render.mjs <folder video> [--mode draf|final] [--dari 0 --sampai 5] [--pekerja 3] [--sampel 1 = tanpa blur gerak, 5x lebih cepat] [--ulang]
//   node tools/render.mjs <folder video> --lihat 0.5,1.2,3 [--mode lihat]
// Frame disimpan dengan sidik isi yang memengaruhinya, sehingga render bisa dilanjutkan dan hanya bagian berubah yang diulang.
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync } from 'node:fs';
import { mkdir, readdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { cpus } from 'node:os';
import { join, resolve } from 'node:path';
import { chromium } from 'playwright';
import { AKAR, layani, TERPUTUS } from './serve.mjs';

const MODE = { lihat: { skala: 0.5, sampel: 1, tiap: 1, mutu: 0.9 }, draf: { skala: 0.5, sampel: 1, tiap: 2, mutu: 0.92 }, final: { skala: 1, sampel: 5, tiap: 1, mutu: 0.97 } };
const arg = process.argv.slice(2), folder = resolve(arg[0] ?? '.');
const opsi = (n, v) => { const i = arg.indexOf(`--${n}`); return i < 0 ? v : arg[i + 1]; };
const mode = opsi('mode', opsi('lihat') ? 'lihat' : 'draf'), M = MODE[mode] && { ...MODE[mode], sampel: Math.max(1, Number(opsi('sampel', MODE[mode].sampel))) };
if (!M) { console.error(`mode "${mode}" tidak ada. Pilih: ${Object.keys(MODE).join(', ')}`); process.exit(2); }

const R = JSON.parse(await readFile(join(folder, 'rencana.json'), 'utf8'));
const fps = R.fps / M.tiap, w = 2 * Math.round((R.ukuran[0] * M.skala) / 2), h = 2 * Math.round((R.ukuran[1] * M.skala) / 2);
const mati = (opsi('mati', '') || '').split(',').filter(Boolean);

const RUANG = R.ruang ?? [{ mulai: 0, sampai: R.durasi, ...R }];
/** Sidik semua kode dan aset yang dipakai satu ruang: mengubah gaya atau tokoh membatalkan frame lama. */
async function sidikDasar(Q) {
  const s = createHash('sha256');
  const baca = async (d) => { for (const f of (await readdir(d, { withFileTypes: true, recursive: true })).filter((x) => x.isFile()).sort((a, b) => (a.parentPath + a.name < b.parentPath + b.name ? -1 : 1))) s.update(f.name).update(await readFile(join(f.parentPath, f.name))); };
  for (const d of ['engine', 'library', `set/${Q.set}`]) await baca(join(AKAR, d));
  for (const f of [`styles/${Q.gaya}.json`, ...new Set(Q.tokoh.map((t) => `characters/${t.kartu}.json`))]) s.update(await readFile(join(AKAR, f)));
  for (const j of new Set((Q.kartu ?? []).flatMap((k) => [k.logo, k.gambar]).filter(Boolean))) s.update(await readFile(join(AKAR, j)).catch(() => ''));
  for (const m of Q.modul ?? []) s.update(await readFile(m.jalur ? join(AKAR, m.jalur) : join(AKAR, 'modules', `${m.nama}.js`)).catch(() => ''));
  const { subtitle, modul, kartu, kamera, tokoh, durasi, sampai, ...tetap } = Q;
  return s.update(JSON.stringify([tetap, w, h, M.sampel, mati, tokoh.map(({ kejadian, ucapan, tekanan, ...x }) => x)])).digest('hex');
}
/** Kejadian memengaruhi frame setelahnya saja (dengan jeda untuk ancang-ancang), jadi sidik dihitung dari riwayat sampai t. */
const PAYAH = 1.2;
function sidikFrame(dasar, Q, t) {
  const lalu = (a) => (a ?? []).filter((x) => x.t <= t + PAYAH), batas = (Q.kamera ?? []).find((k) => k.t > t + PAYAH)?.t;
  return createHash('sha256').update(JSON.stringify([dasar, t.toFixed(4), lalu(Q.kamera), batas, Q.tokoh.map((x) => [lalu(x.kejadian), (x.ucapan ?? []).filter((u) => Math.abs(u.t - t) < 0.8), lalu(x.tekanan?.map((v) => ({ t: v })))]), (Q.subtitle ?? []).filter((s) => s.t <= t && s.sampai > t), Q.modul, (Q.kartu ?? []).filter((k) => k.t <= t && k.sampai > t)])).digest('hex').slice(0, 24);
}

async function halaman(peramban, alamat, mulai = 0) {
  const p = await peramban.newPage({ viewport: { width: 400, height: 300 } });
  let galat = ''; p.on('pageerror', (e) => { galat = e.message; }); p.on('console', (m) => { if (m.type() === 'error' && !/404/.test(m.text())) galat ||= m.text(); });
  await p.goto(`${alamat}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok', null, { timeout: 30000 }).catch(() => { throw new Error(galat || 'halaman mesin gagal dimuat'); });
  const hasil = await p.evaluate(([r, o]) => window.siapkan(r, o), [R, { lebar: w, tinggi: h, sampel: M.sampel, mati, mulai }]).catch((e) => { throw new Error(e.message.replace(/^.*?Error: /s, '').split('\n')[0]); });
  return { p, peringatan: hasil.galat };
}

const server = await layani(), gpu = process.env.PANGGUNG_GPU;
const peramban = await chromium.launch({ args: gpu === '0' ? TERPUTUS : [...TERPUTUS, '--ignore-gpu-blocklist', '--enable-gpu-rasterization', ...(process.platform === 'linux' && !gpu ? [] : ['--use-angle=' + (process.platform === 'win32' ? 'd3d11' : 'default')])] });
let kode = 0;
try {
  if (arg.includes('--laporan')) { // data letak di layar dan bunyi dari gerak, tanpa menggambar
    const { p } = await halaman(peramban, server.alamat), B = await p.evaluate(() => window.bunyi()), langkah = +opsi('tiap', 0.2), L = await p.evaluate((w) => window.laporan(w), Array.from({ length: Math.ceil(R.durasi / langkah) }, (_, i) => i * langkah));
    await writeFile(join(folder, 'laporan.json'), JSON.stringify({ ...B, layar: L })); console.log(JSON.stringify({ laporan: join(folder, 'laporan.json'), peringatan: B.galat }));
  } else if (opsi('lihat')) {
    const { p, peringatan } = await halaman(peramban, server.alamat, +opsi('lihat').split(',')[0]); await mkdir(join(folder, 'lihat'), { recursive: true }); const jadi = [];
    for (const t of opsi('lihat').split(',').map(Number)) { const f = join(folder, 'lihat', `${t.toFixed(2)}.png`); await writeFile(f, Buffer.from(await p.evaluate((x) => window.ambilGambar(x), t), 'base64')); jadi.push(f); }
    console.log(JSON.stringify({ frame: jadi, peringatan }));
  } else {
    const dasar = await Promise.all(RUANG.map(sidikDasar)), diRuang = (t) => { const i = RUANG.findIndex((r) => t < r.sampai - 1e-6); return i < 0 ? RUANG.length - 1 : i; }, simpan = join(folder, `frame-${mode}`); await mkdir(simpan, { recursive: true });
    const dari = +opsi('dari', 0), sampai = Math.min(+opsi('sampai', R.durasi), R.durasi), n0 = Math.round(dari * fps), n1 = Math.round(sampai * fps);
    const semua = Array.from({ length: n1 - n0 }, (_, i) => { const t = (n0 + i) / fps, q = diRuang(t); return { i, t, q, f: join(simpan, `${sidikFrame(dasar[q], RUANG[q], t)}.jpg`) }; });
    const antre = semua.filter((x) => arg.includes('--ulang') || !existsSync(x.f)), total = antre.length, mulai = process.hrtime.bigint(); let jadi = 0, peringatan = [];
    const pekerja = Math.max(1, Math.min(+opsi('pekerja', Math.max(1, Math.min(6, cpus().length - 1))), total || 1));
    if (total) await Promise.all(Array.from({ length: pekerja }, async () => { const H = await halaman(peramban, server.alamat, antre[0]?.t ?? 0); peringatan = H.peringatan; let q = antre[0]?.q;
      for (let x; (x = antre.splice(Math.max(0, antre.findIndex((a) => a.q === q)), 1)[0]);) { q = x.q; // satu pekerja bertahan di satu ruang selama bisa
        const b = Buffer.from(await H.p.evaluate(([t, m]) => window.ambilGambar(t, 'image/jpeg', m), [x.t, M.mutu]), 'base64'); await writeFile(x.f + '.tmp', b); await rename(x.f + '.tmp', x.f); if (++jadi % 5 === 0) console.error(`${jadi}/${total} frame`); } }));
    const detik = Number(process.hrtime.bigint() - mulai) / 1e9, daftar = join(simpan, 'daftar.txt');
    await writeFile(daftar, semua.map((x) => `file '${x.f.replaceAll('\\', '/').replaceAll("'", "'\\''")}'\nduration ${(1 / fps).toFixed(6)}`).join('\n') + '\n');
    const audio = join(folder, 'audio.wav'), ada = existsSync(audio) && !arg.includes('--bisu'), keluar = join(folder, `${mode}.mp4`);
    await new Promise((ya, tidak) => { const c = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-r', String(fps), '-i', daftar, ...(ada ? ['-ss', String(dari), '-t', String(sampai - dari), '-i', audio] : []), '-vf', `fps=${fps},format=yuv420p`, '-c:v', 'libx264', '-preset', mode === 'final' ? 'slow' : 'veryfast', '-crf', mode === 'final' ? '17' : '23', ...(ada ? ['-c:a', 'aac', '-b:a', '192k'] : []), '-t', String((n1 - n0) / fps), '-movflags', '+faststart', keluar]); let e = ''; c.stderr.on('data', (d) => (e += d)); c.on('error', tidak); c.on('close', (k) => (k ? tidak(new Error('ffmpeg: ' + e.slice(0, 400))) : ya())); });
    const pakai = new Set(semua.map((x) => x.f)); if (!opsi('dari') && !opsi('sampai')) for (const f of await readdir(simpan)) if (/\.(jpg|tmp)$/.test(f) && !pakai.has(join(simpan, f))) await rm(join(simpan, f));
    console.log(JSON.stringify({ video: keluar, frame: semua.length, dirender: total, detik: +detik.toFixed(1), fps_render: +(total / Math.max(detik, 0.01)).toFixed(2), ukuran: [w, h], peringatan }));
  }
} catch (e) { console.error(`GALAT: ${e.message}`); kode = 1; } finally { await peramban.close(); server.tutup(); }
process.exit(kode);
