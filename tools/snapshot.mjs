// Potret satu halaman lokal: node tools/snapshot.mjs <halaman> <png> [lebar] [tinggi]. Halaman selesai bila document.title = "ok".
import { mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';
import { chromium } from 'playwright';
import { layani } from './serve.mjs';
const [halaman, keluar, w = 2000, h = 1200] = process.argv.slice(2);
const s = await layani();
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: +w, height: +h } });
p.on('console', (m) => console.log(m.text())); p.on('pageerror', (e) => console.log('GALAT', e.message));
await p.goto(`${s.alamat}/${halaman}`);
await p.waitForFunction(() => document.title === 'ok', null, { timeout: 60000 }).catch((e) => console.log(e.message));
await mkdir(dirname(keluar), { recursive: true });
await p.screenshot({ path: keluar });
await b.close(); s.tutup();
