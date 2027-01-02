// Portraits of several characters with one browser: node tools/portraits.mjs <folder> <id> [<id> ...]. Writes <folder>/<id>.png with a transparent background.
import { mkdir, rename } from 'node:fs/promises';
import { join } from 'node:path';
import { chromium } from 'playwright';
import { serve, OFFLINE } from './serve.mjs';
const [folder, ...ids] = process.argv.slice(2), s = await serve(), b = await chromium.launch({ args: OFFLINE });
await mkdir(folder, { recursive: true });
try {
  for (const id of ids) {
    const p = await b.newPage({ viewport: { width: 400, height: 460 } });
    try {
      await p.goto(`${s.url}/engine/portrait.html?id=${encodeURIComponent(id)}`);
      await p.waitForFunction(() => document.title === 'ok', null, { timeout: 15000 });
      const f = join(folder, `${id}.part.png`);
      await p.screenshot({ path: f, omitBackground: true }); await rename(f, join(folder, `${id}.png`));
    } catch (e) { console.log(`GALAT ${id}: ${e.message.split('\n')[0]}`); } // one broken card must not stop the others
    await p.close();
  }
} finally { await b.close(); s.close(); }
