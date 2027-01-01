// Menguji satu modul agen di peramban terputus: node tools/module_trial.mjs <jalur modul relatif> <isi json> <set>
// Lolos bila: memuat tanpa galat, terlihat, bergerak tanpa bergantung urutan, dan cukup cepat.
import { chromium } from 'playwright';
import { createHash } from 'node:crypto';
import { layani, TERPUTUS } from './serve.mjs';
const [jalur, isi = '{}', set = 'uji@1', di = ''] = process.argv.slice(2), BATAS = 20000;
const s = await layani(), b = await chromium.launch({ args: TERPUTUS }), galat = [];
const R = (modul) => ({ id: 'uji', seed: 'uji', gaya: 'utama@1', set, suasana: 'sore', fps: 30, durasi: 6, ukuran: [360, 640], tokoh: [], benda: [], kamera: [{ t: 0, bidik: 'lebar' }], subtitle: [], modul });
const keluar = (h) => process.stdout.write(JSON.stringify(h) + '\n', () => process.exit(0)); // tunggu pipa selesai; gambar bisa lebih dari 64 KB
const jam = setTimeout(() => keluar({ lolos: false, galat: [`lebih dari ${BATAS / 1000} detik; kemungkinan perulangan tanpa akhir`] }), BATAS);
async function foto(modul, waktu) {
  const p = await b.newPage(); let e = ''; p.on('pageerror', (x) => { e ||= x.message; });
  await p.goto(`${s.alamat}/engine/stage.html`); await p.waitForFunction(() => document.title === 'ok');
  await p.evaluate(([r, o]) => window.siapkan(r, o), [R(modul), { lebar: 360, tinggi: 640 }]);
  const H = {}; for (const t of waktu) { const a = performance.now(), g = await p.evaluate((x) => window.ambilGambar(x), t); H[t] = { s: createHash('md5').update(g).digest('hex'), ms: performance.now() - a, g }; }
  if (modul.length) H.dasar = await p.evaluate(async () => { const { Box3 } = await import('three'), k = new Box3(); for (const m of window.A.modul) { m.grup.updateMatrixWorld(true); k.expandByObject(m.grup); } return k.isEmpty() ? null : [k.min.y, k.max.y]; });
  if (e) throw new Error(e); await p.close(); return H;
}
try {
  const m = [{ nama: 'uji', jalur: '/' + jalur, isi: JSON.parse(isi), ...(di ? { di } : {}) }], T = [0.3, 1.1, 2.4, 4.7];
  const [maju, mundur, kosong] = [await foto(m, T), await foto(m, [...T].reverse()), await foto([], T)];
  const beda = T.filter((t) => maju[t].s !== mundur[t].s); if (beda.length) galat.push(`gambar pada ${beda.join(', ')} detik berubah bila urutannya dibalik. Hitung semuanya dari t di gambar(t); jangan menambah nilai sedikit demi sedikit, dan pakai alat.acak(seed, i)`);
  if (T.every((t) => maju[t].s === kosong[t].s)) galat.push('modul tidak terlihat. Tambahkan objek ke alat.grup, dan pastikan letaknya di depan kamera (y 0 sampai 2)');
  else {
    const p = await b.newPage(), luas = Math.max(...await p.evaluate(async (P) => { const px = async (g) => { const i = new Image(); i.src = 'data:image/png;base64,' + g; await i.decode(); const c = Object.assign(document.createElement('canvas'), { width: i.width, height: i.height }).getContext('2d'); c.drawImage(i, 0, 0); return c.getImageData(0, 0, i.width, i.height).data; }; const H = []; for (const [a, b] of P) { const [x, y] = [await px(a), await px(b)]; let n = 0; for (let j = 0; j < x.length; j += 4) if (Math.abs(x[j] - y[j]) + Math.abs(x[j + 1] - y[j + 1]) + Math.abs(x[j + 2] - y[j + 2]) > 36) n++; H.push(n / (x.length / 4)); } return H; }, T.map((t) => [maju[t].g, kosong[t].g])));
    if (luas < 0.0015) galat.push(`modul nyaris tidak terlihat: paling banyak ${(luas * 100).toFixed(2)}% layar berubah. Perbesar, perbanyak, atau pertegas warnanya; ukuran benda 0.1 sampai 1 meter, kamera sekitar 5 meter dari titik 0`);
    const [bawah, atas] = maju.dasar ?? [0, 1]; if (bawah < -0.12 && -bawah > (atas - bawah) * 0.08) galat.push(`sebagian modul tenggelam di bawah lantai: titik terendah y=${bawah.toFixed(2)}. Lantai ada di y=0, jadi naikkan ${(-bawah).toFixed(2)} meter`);
  }
  const ms = Math.max(...T.slice(1).map((t) => maju[t].ms)), dasar = Math.max(...T.slice(1).map((t) => kosong[t].ms)); if (ms > dasar + 700) galat.push(`satu frame ${ms.toFixed(0)} ms, terlalu lambat. Pakai InstancedMesh atau kurangi jumlah objek`);
  const diam = new Set(T.map((t) => maju[t].s)).size === 1;
  clearTimeout(jam); keluar({ lolos: !galat.length, galat, diam, ms: Math.round(ms - dasar), gambar: maju[2.4].g });
} catch (e) { keluar({ lolos: false, galat: [e.message.replace(/^page\.evaluate: (Error: )?/, '').split('\n')[0]] }); }
