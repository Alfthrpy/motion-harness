// Tests one agent module in an offline browser: node tools/module_trial.mjs <relative module path> <content json> <set>
// Passes when it loads without errors, is visible, moves independently of order, and is fast enough.
import { chromium } from 'playwright';
import { createHash } from 'node:crypto';
import { serve, OFFLINE } from './serve.mjs';
const [path, content = '{}', set = 'uji@1', where = ''] = process.argv.slice(2), TIME_LIMIT = 20000;
const s = await serve(), b = await chromium.launch({ args: OFFLINE }), errors = [];
const R = (modules) => ({ id: 'uji', seed: 'uji', style: 'utama@1', set, mood: 'evening', fps: 30, total_duration: 6, start: 0, until: 6, lines: [{ t: 0.4, until: 2.6, who: 'narrator', text: 'Contoh kalimat untuk uji', words: ['Contoh', 'kalimat', 'untuk', 'uji'].map((text, i) => ({ text, t: 0.4 + i * 0.55, until: 0.9 + i * 0.55 })) }], size: [360, 640], characters: [], props: [], camera: [{ t: 0, shot: 'wide' }], subtitle: [], modules: modules });
const finish = (h) => process.stdout.write(JSON.stringify(h) + '\n', () => process.exit(0)); // wait for the pipe to finish; the image can exceed 64 KB
const timer = setTimeout(() => finish({ passed: false, error: [`lebih dari ${TIME_LIMIT / 1000} detik; kemungkinan perulangan tanpa akhir`] }), TIME_LIMIT);
async function capture(modules, times) {
  const p = await b.newPage(); let e = ''; p.on('pageerror', (x) => { e ||= x.message; });
  await p.goto(`${s.url}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok');
  await p.evaluate(([r, o]) => window.prepare(r, o), [R(modules), { width: 360, height: 640 }]);
  const H = {}; for (const t of times) { const a = performance.now(), g = await p.evaluate((x) => window.captureFrame(x), t); H[t] = { s: createHash('md5').update(g).digest('hex'), ms: performance.now() - a, g }; }
  if (modules.length) H.bounds = await p.evaluate(async () => { const { Box3 } = await import('three'), k = new Box3(); for (const m of window.A.modules) { m.group.updateMatrixWorld(true); k.expandByObject(m.group); } return k.isEmpty() ? null : [k.min.y, k.max.y]; });
  if (e) throw new Error(e); await p.close(); return H;
}
try {
  const m = [{ name: 'uji', path: '/' + path, content: JSON.parse(content), ...(where ? { at: where } : {}) }], T = [0.3, 1.1, 2.4, 4.7];
  const [forward, backward, empty] = [await capture(m, T), await capture(m, [...T].reverse()), await capture([], T)];
  const changed = T.filter((t) => forward[t].s !== backward[t].s); if (changed.length) errors.push(`gambar pada ${changed.join(', ')} detik berubah bila urutannya dibalik. Hitung semuanya dari t di draw(t); jangan menambah nilai sedikit demi sedikit, dan pakai api.random(seed, i)`);
  if (T.every((t) => forward[t].s === empty[t].s)) errors.push('modul tidak terlihat. Tambahkan objek ke api.group, dan pastikan letaknya di depan kamera (y 0 sampai 2)');
  else {
    const p = await b.newPage(), area = Math.max(...await p.evaluate(async (P) => { const px = async (g) => { const i = new Image(); i.src = 'data:image/png;base64,' + g; await i.decode(); const c = Object.assign(document.createElement('canvas'), { width: i.width, height: i.height }).getContext('2d'); c.drawImage(i, 0, 0); return c.getImageData(0, 0, i.width, i.height).data; }; const H = []; for (const [a, b] of P) { const [x, y] = [await px(a), await px(b)]; let n = 0; for (let j = 0; j < x.length; j += 4) if (Math.abs(x[j] - y[j]) + Math.abs(x[j + 1] - y[j + 1]) + Math.abs(x[j + 2] - y[j + 2]) > 36) n++; H.push(n / (x.length / 4)); } return H; }, T.map((t) => [forward[t].g, empty[t].g])));
    if (area < 0.0015) errors.push(`modul nyaris tidak terlihat: paling banyak ${(area * 100).toFixed(2)}% layar berubah. Perbesar, perbanyak, atau pertegas warnanya; ukuran benda 0.1 sampai 1 meter, kamera sekitar 5 meter dari titik 0`);
    const [low, high] = forward.bounds ?? [0, 1]; if (low < -0.12 && -low > (high - low) * 0.08) errors.push(`sebagian modul tenggelam di bawah lantai: titik terendah y=${low.toFixed(2)}. Lantai ada di y=0, jadi naikkan ${(-low).toFixed(2)} meter`);
  }
  const ms = Math.max(...T.slice(1).map((t) => forward[t].ms)), baseline = Math.max(...T.slice(1).map((t) => empty[t].ms)); if (ms > baseline + 700) errors.push(`satu frame ${ms.toFixed(0)} ms, terlalu lambat. Pakai InstancedMesh atau kurangi jumlah objek`);
  const still = new Set(T.map((t) => forward[t].s)).size === 1;
  clearTimeout(timer); finish({ passed: !errors.length, error: errors, pause: still, ms: Math.round(ms - baseline), image: forward[2.4].g });
} catch (e) { finish({ passed: false, error: [e.message.replace(/^page\.evaluate: (Error: )?/, '').split('\n')[0]] }); }
