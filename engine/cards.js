// Kartu 2D di atas gambar: layar ponsel yang menunjukkan produk, dan kartu penutup. Semua dihitung dari t.
import { jepit } from './time.js';

const INK = '#161a2c', ABU = '#d9dbe6';
const masuk = (t, lama = 0.45) => { const x = jepit(t / lama); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2; }; // lewat sedikit lalu diam
const halus = (x) => { x = jepit(x); return x * x * (3 - 2 * x); };
export const SEPERDETIK = 17; // huruf per detik saat mengetik

/** Gambar dan huruf yang dipakai kartu-kartu ini; dimuat sekali sebelum menggambar. */
export async function muatKartu(daftar) {
  const gambar = new Map();
  if (!daftar.length) return gambar;
  const f = new FontFace('Bricolage', 'url(/assets/fonts/bricolage-grotesque-latin-wght-normal.woff2)', { weight: '200 800' }); document.fonts.add(await f.load());
  for (const j of new Set(daftar.flatMap((k) => [k.logo, k.gambar]).filter(Boolean))) {
    const g = new Image(); g.src = `/${j}`; await g.decode().catch(() => { throw new Error(`Aset tidak ditemukan: ${j}`); }); gambar.set(j, g);
  }
  return gambar;
}

const kotak = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
function huruf(c, teks, x, y, besar, { tebal = 700, warna = INK, rata = 'left', maks } = {}) {
  c.font = `${tebal} ${besar}px Bricolage`; c.fillStyle = warna; c.textAlign = rata; c.textBaseline = 'alphabetic';
  const w = c.measureText(teks).width; if (maks && w > maks) c.font = `${tebal} ${besar * maks / w}px Bricolage`; c.fillText(teks, x, y);
}
/** Pecah teks menjadi baris yang muat. */
function baris(c, teks, lebar) { const B = ['']; for (const k of teks.split(' ')) { const s = B.at(-1) ? `${B.at(-1)} ${k}` : k; if (c.measureText(s).width > lebar && B.at(-1)) B.push(k); else B[B.length - 1] = s; } return B; }

function ponsel(c, K, t, G) {
  const u = t - K.t, sisa = K.sampai - t, naik = masuk(u) - halus(1 - sisa / 0.28);
  const w = 660, h = 1080, warna = K.warna ?? '#2c3a9e', sorot = K.sorot ?? '#ffe55c';
  c.fillStyle = `rgba(20,16,32,${0.34 * jepit(u / 0.3) * jepit(sisa / 0.25)})`; c.fillRect(0, 0, 1080, 1920);
  c.translate(540, 700 + (1 - naik) * 1500); c.rotate(-0.035 + 0.06 * (1 - jepit(u / 0.5))); c.translate(-w / 2, -h / 2);
  c.fillStyle = 'rgba(0,0,0,.28)'; kotak(c, 14, 22, w, h, 78); c.fill();
  c.fillStyle = INK; kotak(c, 0, 0, w, h, 78); c.fill();
  c.save(); kotak(c, 20, 20, w - 40, h - 40, 60); c.clip(); c.fillStyle = '#f6f7fd'; c.fillRect(0, 0, w, h);
  c.fillStyle = warna; c.fillRect(0, 0, w, 190); c.fillStyle = INK; kotak(c, w / 2 - 70, 36, 140, 30, 15); c.fill();
  const logo = G.get(K.logo); if (logo) { c.fillStyle = '#fff'; kotak(c, 56, 92, 72, 72, 18); c.fill(); c.drawImage(logo, 60, 96, 64, 64); }
  huruf(c, K.merek ?? '', logo ? 148 : 56, 145, 50, { tebal: 800, warna: '#fff' }); if (K.alamat) huruf(c, K.alamat, w - 52, 143, 27, { tebal: 500, warna: '#dfe3ff', rata: 'right', maks: 290 });
  const h1 = K.hasil_t != null ? halus((t - K.hasil_t) / 0.4) : 0; // 0 = mengisi, 1 = hasil
  // isian
  c.save(); c.translate(-w * h1, 0);
  huruf(c, K.label ?? '', 56, 280, 36, { tebal: 700 });
  c.fillStyle = '#fff'; c.strokeStyle = warna; c.lineWidth = 6; kotak(c, 54, 306, w - 108, 300, 26); c.fill(); c.stroke();
  // selesai diketik sebelum hasilnya muncul
  const penuh = K.ketik ?? '', laju = K.hasil_t != null ? Math.max(SEPERDETIK, penuh.length / Math.max(0.3, K.hasil_t - K.t - 0.85)) : SEPERDETIK, n = Math.max(0, Math.floor((u - 0.45) * laju)); c.font = '700 50px Bricolage'; const B = baris(c, penuh, w - 170); let s = n;
  B.forEach((b, i) => { const x = b.slice(0, Math.max(0, s)), aktif = s >= 0 && (s <= b.length || i === B.length - 1); huruf(c, x, 84, 378 + i * 64, 50); if (aktif && (n < penuh.length || u % 0.9 < 0.5)) { c.fillStyle = warna; c.fillRect(88 + c.measureText(x).width, 336 + i * 64, 5, 52); } s -= b.length + 1; });
  const siap = n >= penuh.length, tekan = K.hasil_t != null ? halus(1 - Math.abs(t - K.hasil_t + 0.05) / 0.16) : 0;
  c.save(); c.translate(w / 2, 700); c.scale(1 - 0.06 * tekan, 1 - 0.06 * tekan); c.globalAlpha = siap ? 1 : 0.45; c.fillStyle = warna; kotak(c, -w / 2 + 54, -54, w - 108, 108, 30); c.fill(); huruf(c, K.tombol ?? '', 0, 16, 44, { tebal: 800, warna: '#fff', rata: 'center' }); c.restore(); c.restore();
  // hasil: lembar draf yang barisnya muncul satu per satu
  if (h1 > 0) {
    c.save(); c.translate(w * (1 - h1), 0); const v = t - K.hasil_t; c.fillStyle = '#fff'; c.strokeStyle = INK; c.lineWidth = 5; kotak(c, 54, 226, w - 108, 790, 18); c.fill(); c.stroke();
    c.fillStyle = sorot; c.strokeStyle = INK; c.lineWidth = 4; kotak(c, w - 218, 252, 132, 54, 12); c.fill(); c.stroke(); huruf(c, K.cap ?? 'DRAF', w - 152, 291, 33, { tebal: 800, rata: 'center' });
    const H = K.hasil ?? [], jarak = 680 / H.length;
    H.forEach((b, i) => { const a = jepit((v - 0.35 - i * (K.tiap ?? 0.34)) / 0.22); if (!a) return; const y = 300 + i * jarak; c.globalAlpha = a; huruf(c, b, 92 + 24 * (1 - a), y + 16, 40, { tebal: 800, maks: i ? w - 190 : 300 }); const g = jepit((v - 0.45 - i * (K.tiap ?? 0.34)) / 0.5);
      for (let j = 0; j < Math.max(1, Math.floor((jarak - 66) / 30)); j++) { c.fillStyle = i === H.length - 1 && j === 0 ? sorot : ABU; kotak(c, 92, y + 42 + j * 30, (w - 190) * g * [1, 0.86, 0.94, 0.62][j % 4], 14, 7); c.fill(); } });
    c.restore();
  }
  c.restore();
}

function penutup(c, K, t, G) {
  const u = t - K.t, warna = K.warna ?? '#2c3a9e', sorot = K.sorot ?? '#ffe55c', buka = halus(u / 0.35);
  c.fillStyle = warna; c.fillRect(0, 1920 * (1 - buka), 1080, 1920); if (buka < 1) { c.beginPath(); c.rect(0, 1920 * (1 - buka), 1080, 1920); c.clip(); }
  const logo = G.get(K.logo); if (logo) { c.fillStyle = '#fff'; kotak(c, 84, 226, 104, 104, 28); c.fill(); c.drawImage(logo, 90, 232, 92, 92); }
  huruf(c, K.merek ?? '', logo ? 214 : 84, 303, 72, { tebal: 800, warna: '#fff' }); if (K.oleh) { c.font = '800 72px Bricolage'; const x = (logo ? 238 : 108) + c.measureText(K.merek ?? '').width; huruf(c, K.oleh, x, 301, 40, { tebal: 500, warna: '#dfe3ff', maks: 1000 - x }); }
  // kalimat utama: tiap baris muncul berurutan; *kata* diberi stabilo
  (K.teks ?? []).forEach((b, i) => { const v = u - 0.3 - (K.waktu_baris?.[i] ?? i * 0.45); if (v <= 0) return; const a = masuk(v, 0.38), y = 530 + i * 156; let besar = 134; c.font = `800 ${besar}px Bricolage`; const polos = b.replaceAll('*', ''), q = c.measureText(polos).width; if (q > 890) besar *= 890 / q;
    c.save(); c.globalAlpha = jepit(v / 0.15); c.translate(84 - 60 * (1 - a), y); c.font = `800 ${besar}px Bricolage`; let x = 0;
    b.split('*').forEach((p, j) => { if (!p) return; const w = c.measureText(p).width; if (j % 2) { c.fillStyle = sorot; kotak(c, x - 14, -besar * 0.84, (w + 28) * halus((v - 0.1) / 0.3), besar * 1.12, 14); c.fill(); } huruf(c, p, x, 0, besar, { tebal: 800, warna: j % 2 ? '#1a1804' : '#fff' }); x += w; }); c.restore(); });
  const m = G.get(K.gambar); if (m) { const a = masuk(u - 0.5, 0.5), w = 560, h = w * m.height / m.width, n = Math.sin(u * 2.1); c.save(); c.translate(540, 1400 + (1 - a) * 700); c.rotate(0.05); c.scale(1 - 0.008 * n, 1 + 0.014 * n); c.drawImage(m, -w / 2, -h, w, h); c.restore();
    if (K.tidur) for (let i = 0; i < 3; i++) { const v = ((u * 0.45 + i / 3) % 1), A = Math.sin(v * Math.PI) * jepit((u - 1) / 0.4); if (A <= 0) continue; c.save(); c.globalAlpha = A; c.translate(800 + v * 80 + 14 * Math.sin(v * 7), 1085 - v * 130); c.rotate(-0.15 + 0.3 * v); huruf(c, 'z', 0, 0, 62 + 46 * v, { tebal: 800, warna: '#fff' }); c.restore(); } }
  const k = (x) => jepit((u - x) / 0.3);
  if (K.alamat) { c.save(); c.globalAlpha = k(1.1); c.fillStyle = '#fff'; kotak(c, 84, 1480, 912, 128, 34); c.fill(); huruf(c, K.alamat, 540, 1566, 66, { tebal: 800, warna, rata: 'center', maks: 830 }); c.restore(); }
  if (K.catatan) { c.globalAlpha = k(1.4); huruf(c, K.catatan, 540, 1686, 44, { tebal: 500, warna: '#dfe3ff', rata: 'center', maks: 912 }); }
}

const JENIS = { ponsel, penutup };
/** Menggambar kartu yang sedang tampil. Ukuran kerja 1080 x 1920 dan dipusatkan pada layar lain. */
export function gambarKartu(c, daftar, t, W, H, gambar) {
  for (const K of daftar) {
    if (t < K.t || t >= K.sampai) continue;
    c.save(); const s = Math.min(W / 1080, H / 1920); if (K.jenis === 'penutup') { c.fillStyle = K.warna ?? '#2c3a9e'; if (W / H > 0.5626 && t - K.t > 0.35) c.fillRect(0, 0, W, H); }
    c.translate((W - 1080 * s) / 2, (H - 1920 * s) / 2); c.scale(s, s); JENIS[K.jenis](c, K, t, gambar); c.restore();
  }
}
