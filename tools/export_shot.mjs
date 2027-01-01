// Export shots from the engine: camera and character sheets per frame, so Blender renders exactly the same shot (T-003).
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { chromium } from 'playwright';
import { serve, OFFLINE } from './serve.mjs';
const [folder, output, from, to, fps = '30'] = process.argv.slice(2), R = JSON.parse(await readFile(join(resolve(folder), 'rencana.json'), 'utf8')), d = resolve(output);
await mkdir(d, { recursive: true }); const s = await serve(), b = await chromium.launch({ args: OFFLINE });
try {
  const p = await b.newPage(); await p.goto(`${s.url}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok');
  await p.evaluate(([r, t]) => window.prepare(r, { width: 540, height: 960, start: t, density: 900 }), [R, +from]); const frames = [];
  for (let i = 0; i < Math.round((to - from) * fps); i++) {
    const t = +from + i / fps, h = await p.evaluate((t) => { const A = window.A; A.setTime(t); const k = A.camera.at(t), l = (m) => { const g = m.geometry; g.computeBoundingBox(); const q = g.boundingBox; return { pos: m.position.toArray(), putar: m.rotation.y, kotak: [q.min.x, q.min.y, q.max.x, q.max.y], warna: m.material.color.toArray() }; };
      return { kamera: [k.px, k.py, k.pz, k.tx, k.ty, k.tz, k.fov], lembar: [...[...A.actors].map(([n, P]) => ({ nama: n, ...l(P.mesh), png: P.canvas.toDataURL().split(',')[1] })), ...[...A.props].filter(([, b]) => b.mesh.visible).map(([n, b]) => ({ nama: n, ...l(b.mesh), png: b.mesh.material.map.image.toDataURL().split(',')[1] }))], set: A.R.set, suasana: A.R.suasana, gaya: A.R.gaya }; }, t);
    for (const q of h.lembar) { const f = `${q.nama}-${i}.png`; await writeFile(join(d, f), Buffer.from(q.png, 'base64')); q.png = f; } frames.push({ t, ...h });
  }
  await writeFile(join(d, 'shot.json'), JSON.stringify({ fps: +fps, ukuran: R.ukuran, bingkai: frames })); console.log(JSON.stringify({ frame: frames.length, folder: d }));
} finally { await b.close(); s.close(); } process.exit(0);
