// Snapshot of one local page: node tools/snapshot.mjs <page> <png> [width] [height]. The page is done when document.title = "ok".
import { mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';
import { chromium } from 'playwright';
import { serve } from './serve.mjs';
const [page, output, w = 2000, h = 1200] = process.argv.slice(2);
const s = await serve();
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: +w, height: +h } });
p.on('console', (m) => console.log(m.text())); p.on('pageerror', (e) => console.log('GALAT', e.message));
await p.goto(`${s.url}/${page}`);
await p.waitForFunction(() => document.title === 'ok', null, { timeout: 60000 }).catch((e) => console.log(e.message));
await mkdir(dirname(output), { recursive: true });
await p.screenshot({ path: output });
await b.close(); s.close();
