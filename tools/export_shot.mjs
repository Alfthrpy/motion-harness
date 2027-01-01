// Mengekspor shot dari mesin: kamera dan lembar tokoh per frame, supaya Blender merender shot yang persis sama (T-003).
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { chromium } from 'playwright';
import { layani, TERPUTUS } from './layani.mjs';
const [folder, keluar, dari, sampai, fps = '30'] = process.argv.slice(2), R = JSON.parse(await readFile(join(resolve(folder), 'rencana.json'), 'utf8')), d = resolve(keluar);
await mkdir(d, { recursive: true }); const s = await layani(), b = await chromium.launch({ args: TERPUTUS });
try {
  const p = await b.newPage(); await p.goto(`${s.alamat}/mesin/panggung.html`); await p.waitForFunction(() => document.title === 'ok');
  await p.evaluate(([r, t]) => window.siapkan(r, { lebar: 540, tinggi: 960, mulai: t, rapat: 900 }), [R, +dari]); const bingkai = [];
  for (let i = 0; i < Math.round((sampai - dari) * fps); i++) {
    const t = +dari + i / fps, h = await p.evaluate((t) => { const A = window.A; A.atur(t); const k = A.kamera.pada(t), l = (m) => { const g = m.geometry; g.computeBoundingBox(); const q = g.boundingBox; return { pos: m.position.toArray(), putar: m.rotation.y, kotak: [q.min.x, q.min.y, q.max.x, q.max.y], warna: m.material.color.toArray() }; };
      return { kamera: [k.px, k.py, k.pz, k.tx, k.ty, k.tz, k.fov], lembar: [...[...A.pelaku].map(([n, P]) => ({ nama: n, ...l(P.mesh), png: P.kanvas.toDataURL().split(',')[1] })), ...[...A.benda].filter(([, b]) => b.mesh.visible).map(([n, b]) => ({ nama: n, ...l(b.mesh), png: b.mesh.material.map.image.toDataURL().split(',')[1] }))], set: A.R.set, suasana: A.R.suasana, gaya: A.R.gaya }; }, t);
    for (const q of h.lembar) { const f = `${q.nama}-${i}.png`; await writeFile(join(d, f), Buffer.from(q.png, 'base64')); q.png = f; } bingkai.push({ t, ...h });
  }
  await writeFile(join(d, 'shot.json'), JSON.stringify({ fps: +fps, ukuran: R.ukuran, bingkai })); console.log(JSON.stringify({ frame: bingkai.length, folder: d }));
} finally { await b.close(); s.tutup(); } process.exit(0);
