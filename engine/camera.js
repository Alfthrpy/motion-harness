// Kamera dari bidikan bermakna ("dekat raka"), bukan koordinat. Posisi dihitung dari tinggi bingkai yang diinginkan.
import { campur, derajat, derau, halus, jepit, lipat, saluran } from './waktu.js';

const TINGGI = { sangat_dekat: 1.25, dekat: 1.6, sedang: 2.05, penuh: 2.7 }; // tinggi bingkai dalam meter
/** Bagian garis P ke q (0-1) tempat garis masuk ke kotak [x, z, putar, lebar, dalam, y0, y1]; tak hingga bila tidak kena. */
function kenaKotak(P, q, [x, z, h, w, d, y0 = 0, y1 = 9]) {
  const a = derajat(h), C = Math.cos(a), S = Math.sin(a), px = P.x - x, pz = P.z - z, dx = q.x - P.x, dz = q.z - P.z; let m = 0, k = 1;
  for (const [o, v, lo, hi] of [[px * C - pz * S, dx * C - dz * S, -w / 2, w / 2], [px * S + pz * C, dx * S + dz * C, -d / 2, d / 2], [P.y, q.y - P.y, y0, y1]]) {
    if (Math.abs(v) < 1e-9) { if (o < lo || o > hi) return Infinity; continue; }
    const s = (lo - o) / v, e = (hi - o) / v; m = Math.max(m, Math.min(s, e)); k = Math.min(k, Math.max(s, e)); if (m > k) return Infinity;
  }
  return m;
}
function kenaBola(P, q, b) { const dx = q.x - P.x, dy = q.y - P.y, dz = q.z - P.z, l = dx * dx + dy * dy + dz * dz, u = ((b.x - P.x) * dx + (b.y - P.y) * dy + (b.z - P.z) * dz) / l; return u > 0 && u < 1 && Math.hypot(P.x + dx * u - b.x, P.y + dy * u - b.y, P.z + dz * u - b.z) < b.r ? u : Infinity; }
export { kenaKotak };

export const BIDIKAN = ['sangat_dekat', 'dekat', 'sedang', 'penuh', 'dua', 'bahu', 'lebar', 'benda', 'bebas'];
export const GERAK_KAMERA = ['potong', 'geser', 'lembut', 'dorong', 'tarik', 'diam'];

export class Kamera {
  constructor(daftar, dunia, set, gaya, rasio) {
    Object.assign(this, { dunia, set, gaya, rasio });
    this.daftar = daftar.length ? [...daftar].sort((a, b) => a.t - b.t) : [{ t: 0, bidik: 'lebar' }];
    this.bagian = this.daftar.map((k, i) => this.hitung(k, this.daftar[i + 1]?.t ?? k.t + 4));
  }

  hitung(k, sampai) {
    const { dunia, set } = this, siapa = [k.siapa ?? []].flat(), t0 = k.t;
    const orang = siapa.map((n) => (t) => dunia.kepala(n, t)).filter((f) => f(t0));
    const utama = derajat((set.kamera?.arah ?? 0) + (k.sisi ?? 0));
    let pusat, tinggi, arah = utama, naik = k.tinggi ?? 0, samping = 0;
    if (k.bidik === 'bebas' && k.dari && k.ke) {
      const D = k.dari, K = k.ke;
      return this.kunci(k, sampai, () => ({ px: D[0], py: D[1], pz: D[2], tx: K[0], ty: K[1], tz: K[2], fov: k.fov ?? 40 }));
    }
    if (k.bidik === 'lebar' || (!orang.length && k.bidik !== 'benda')) return this.kunci(k, sampai, this.lebar(k, sampai, utama));
    if (k.bidik === 'benda') {
      const f = (t) => dunia.letak(k.benda ?? siapa[0], t) ?? { x: 0, y: 1, z: 0 };
      pusat = (t) => { const q = f(t); return { x: q.x, y: q.y, z: q.z }; }; tinggi = k.bingkai ?? 0.8; naik += 0.3;
    } else if (k.bidik === 'dua' && orang.length > 1) {
      pusat = (t) => { const p = orang[0](t), q = orang[1](t); return { x: (p.x + q.x) / 2, y: Math.max(p.y, q.y) - 0.34, z: (p.z + q.z) / 2 }; };
      const ukur = (h) => { const a = orang[0](t0), b = orang[1](t0); return Math.max(1.9, (Math.hypot(a.x - b.x, a.z - b.z) * Math.abs(Math.sin(Math.atan2(b.x - a.x, b.z - a.z) - h)) + 1.15) / this.rasio); };
      arah = k.sisi !== undefined ? utama : this.cariSudut(siapa, pusat, ukur, utama, t0, sampai, 9); tinggi = ukur(arah);
      const semua = [t0 + 0.05, (t0 + sampai) / 2, sampai - 0.05].map((t) => { const P = this.masuk(pusat(t), arah, tinggi / 2 / Math.tan(derajat(this.gaya.kamera.fov) / 2), 1.5); return this.didalam(P) || orang.some((f) => Math.hypot(f(t).x - P.x, f(t).z - P.z) < 1) || this.muat({ x: P.x, z: P.z }, orang.map((f) => f(t)), 0.45, 1).butuh > 80; });
      if (k.sisi === undefined && semua.some(Boolean)) return this.kunci(k, sampai, this.lebar(k, sampai, utama, siapa)); // terlalu sempit untuk dua orang: mundur
      const jarak = tinggi / 2 / Math.tan(derajat(k.fov ?? this.gaya.kamera.fov) / 2);
      return this.kunci(k, sampai, (t) => { const c = pusat(t), P = this.masuk(c, arah, jarak, c.y + 0.06 + naik), m = this.muat(P, orang.map((f) => f(t)), 0.45, Math.max(1, Math.hypot(c.x - P.x, c.z - P.z))); return { px: P.x, py: P.y, pz: P.z, tx: m.tx, ty: c.y, tz: m.tz, fov: jepit(Math.max(this.bukaan(tinggi, P.j), m.butuh), 12, 88) }; });
    } else if (k.bidik === 'bahu' && orang.length > 1) { // dari balik bahu orang pertama, menghadap orang kedua
      const a = orang[1], b = orang[0], p = a(t0), q = b(t0), s = Math.atan2(q.x - p.x, q.z - p.z);
      const sisi = Math.sign(Math.sin(utama - s)) || 1;
      pusat = (t) => { const c = a(t); return { x: c.x, y: c.y - 0.16, z: c.z }; };
      let jarak = 0, murah = Infinity; const l = Math.hypot(q.x - p.x, q.z - p.z);
      for (const lebih of [1.25, 0.95, 0.7]) for (const [i, g] of [0.36, 0.5, 0.24, 0.7].entries()) for (const z of [sisi, -sisi]) { const h = s + z * g, P = this.masuk(pusat(t0), h, l + lebih, p.y + 0.04); // cari bahu yang tidak memasukkan kamera ke benda
        const n = (this.didalam(P) ? 6 : 0) + this.terhalang(P, p, siapa[1], [siapa[1]], t0, 1) * 3 + (z !== sisi ? 1 : 0) + i * 0.2 + (1.25 - lebih) + Math.max(0, l + lebih - P.j) * 1.5; if (n < murah) { murah = n; arah = h; jarak = l + lebih; } }
      return this.kunci(k, sampai, (t) => { const c = pusat(t), P = this.masuk(c, arah, jarak, c.y + 0.2); return { px: P.x, py: P.y, pz: P.z, tx: c.x, ty: c.y, tz: c.z, fov: this.bukaan(1.35, P.j) }; });
    } else {
      tinggi = TINGGI[k.bidik] ?? TINGGI.sedang;
      const H = tinggi; pusat = (t) => { const c = orang[0](t); return { x: c.x, y: c.y - H * 0.16, z: c.z }; };
      if (k.sisi === undefined) arah = this.cariSudut(siapa.slice(0, 1), pusat, () => k.bingkai ?? H, utama, t0, sampai, 0);
      samping = k.ruang ?? 0;
    }
    if (k.bingkai) tinggi = k.bingkai;
    const fov = k.fov ?? this.gaya.kamera.fov, jarak = tinggi / 2 / Math.tan(derajat(fov) / 2);
    const kx = Math.cos(arah) * samping * tinggi * 0.5, kz = -Math.sin(arah) * samping * tinggi * 0.5;
    return this.kunci(k, sampai, (t) => {
      const c = pusat(t); c.x += kx; c.z += kz;
      const P = this.masuk(c, arah, jarak, c.y + 0.06 + naik);
      return { px: P.x, py: P.y, pz: P.z, tx: c.x, ty: c.y, tz: c.z, fov: this.bukaan(tinggi, P.j) };
    });
  }
  /** Bidikan lebar: semua tokoh yang hadir masuk bingkai, dari sisi depan set. */
  lebar(k, sampai, utama, hanya) {
    const s = this.set.kamera?.lebar ?? { dari: [0, 1.7, 6], ke: [0, 1.1, 0], fov: 50 }, n = hanya ?? this.dunia.hadir?.(k.t, sampai) ?? [], T = [k.t + 0.05, (k.t + sampai) / 2, sampai - 0.05], P = n.flatMap((o) => T.map((t) => this.dunia.kepala(o, t))).filter(Boolean);
    if (!P.length || k.tetap) return () => ({ px: s.dari[0], py: s.dari[1], pz: s.dari[2], tx: s.ke[0], ty: s.ke[1], tz: s.ke[2], fov: s.fov ?? 50 });
    const x0 = Math.min(...P.map((p) => p.x)), x1 = Math.max(...P.map((p) => p.x)), z = P.reduce((a, p) => a + p.z, 0) / P.length, zd = Math.max(...P.map((p) => p.z)), b = this.set.batas;
    const fov = 50, perlu = Math.max(x1 - x0 + 1.5, 2.1) / this.rasio, j = perlu / 2 / Math.tan(derajat(fov) / 2), maks = b ? b[3] + 0.3 : 12, pz = Math.min(maks, Math.max(zd + j, zd + 2.6)), cx = (x0 + x1) / 2, sempit = jepit(Math.atan(perlu / 2 / Math.max(0.5, pz - zd)) * 2 * 180 / Math.PI, 30, 72);
    // bila satu tokoh menutupi yang lain, kamera bergeser menyamping secukupnya
    const R = pz - z; let pilih = null, murah = Infinity;
    const utamaN = hanya ?? [k.bicara ?? []].flat().filter((o) => n.includes(o));
    // arah dan bukaan dari sudut tiap kepala terhadap kamera, supaya tokoh yang dekat kamera tetap masuk bingkai
    const bidik = (q) => { const F = (utamaN.length ? utamaN.map((o) => this.dunia.kepala(o, T[1])).filter(Boolean) : P), m = this.muat({ x: q.px, z: q.pz }, P, 0.5, F.reduce((a, p) => a + Math.hypot(p.x - q.px, p.z - q.pz), 0) / F.length); return { ...m, ty: 1.12, fov: jepit(Math.max(m.butuh, sempit), 30, 88) }; };
    for (let d = -66; d <= 66; d += 6) { const h = derajat(d), q = { px: cx * 0.8 + Math.sin(h) * R, pz: z + Math.cos(h) * R }; if (b) { q.px = jepit(q.px, b[0] + 0.2, b[1] - 0.2); q.pz = Math.min(q.pz, maks); }
      q.bidik = bidik(q); let c = Math.abs(d) * 0.012 + Math.max(0, q.bidik.butuh - 70) * 0.08; for (const t of T) for (const o of n) { const e = this.dunia.kepala(o, t); if (!e) continue; const penting = utamaN.includes(o); c += this.terhalang({ x: q.px, y: 1.62, z: q.pz }, e, o, n, t, 1) * (penting ? 2.6 : 1.5); if (penting) { const y = Math.abs(lipat((this.dunia.arahKepala?.(o, t) ?? utama) - Math.atan2(q.px - e.x, q.pz - e.z))); c += Math.max(0, y - 1.15) * 1.3; } } if (c < murah - 1e-6) { murah = c; pilih = q; } }
    return () => ({ px: pilih.px, py: 1.62, pz: pilih.pz, ...pilih.bidik });
  }
  /** Cari arah kamera (radian) tempat wajah terlihat, tidak terhalang, dan tetap di sisi yang sama dengan bidikan lain. */
  cariSudut(siapa, pusat, ukur, utama, t0, sampai, tahan) {
    const D = this.dunia, akhir = Math.min(sampai, t0 + 6), T = [0.12, 0.5, 0.9].map((u) => t0 + (akhir - t0) * u), semua = D.hadir?.(t0, sampai) ?? siapa, fov = this.gaya.kamera.fov, garis = semua.length > 1 ? this.garisArah(semua, siapa, t0) : null; let pilih = utama, murah = Infinity;
    for (let d = -180; d < 180; d += 9) {
      const h = utama + derajat(d), tinggi = ukur(h), ingin = tinggi / 2 / Math.tan(derajat(fov) / 2); let n = Math.abs(d) * 0.008;
      for (const t of T) {
        const c = pusat(t), P = this.masuk(c, h, ingin, c.y + 0.06);
        if (P.j < ingin * 0.8) n += (0.8 - P.j / ingin) * 5; if (P.j < 1.0) n += 2; if (this.didalam(P)) n += 6;
        if (siapa.length > 1) { const K = siapa.map((s) => D.kepala(s, t)); n += Math.max(0, this.muat({ x: P.x, z: P.z }, K, 0.45, 1).butuh - 58) * 0.1 + K.filter((q) => Math.hypot(q.x - P.x, q.z - P.z) < 1.3).length * 2; }
        for (const s of siapa) { const q = D.kepala(s, t), y = Math.abs(lipat((D.arahKepala?.(s, t) ?? utama) - Math.atan2(P.x - q.x, P.z - q.z))); n += y < 0.2 ? 0.12 : y < 0.95 ? 0 : y < 1.4 ? (y - 0.95) * 2.2 : 1 + (y - 1.4) * 4;
          n += this.terhalang(P, q, s, semua, t, 1.0) * 3.2 + this.terhalang(P, { ...q, y: q.y - 0.5 }, s, semua, t, 0.3) * 0.8 + this.terhalang(P, { ...q, y: q.y - Math.min(0.85, tinggi * 0.62) }, s, semua, t, 0.3) * 0.5;
          const l = Math.hypot(q.x - P.x, q.z - P.z) || 1, sx = ((q.z - P.z) / l) * 0.27, sz = (-(q.x - P.x) / l) * 0.27; for (const k of [1, -1]) n += this.terhalang(P, { x: q.x + sx * k, y: q.y - 0.05, z: q.z + sz * k }, s, semua, t, 0.3) * 1.4; } // kedua sisi kepala juga harus bebas
        if (siapa.length > 1) { const J = siapa.map((s) => { const q = D.kepala(s, t); return Math.hypot(q.x - P.x, q.z - P.z); }); n += Math.max(0, Math.max(...J) / Math.max(0.3, Math.min(...J)) - 1.35) * 3; } // yang satu tidak boleh jauh lebih besar
        if (t === T[1]) n += this.latarDepan(P, c, tinggi, t) * 5;
        const arahP = Math.atan2(c.x - P.x, P.z - c.z), separuh = (tinggi / 2 / P.j) * this.rasio; // kepala orang lain: seluruhnya masuk atau seluruhnya di luar
        for (const o of semua) { if (siapa.includes(o)) continue; const q = D.kepala(o, t); if (!q) continue; const dx = q.x - P.x, dz = P.z - q.z, l = Math.hypot(dx, dz), a = lipat(Math.atan2(dx, dz) - arahP); if (Math.abs(a) > 1.3) continue; const x = Math.abs(Math.tan(a)) / separuh, jr = 0.3 / l / separuh; if (x - jr < 1 && x + jr > 1.02) n += 1.7; }
        if (garis && Math.sign(garis(P)) !== garis.sisi) n += 0.5;
      }
      if (n < murah - 1e-6) { murah = n; pilih = h; }
    }
    return pilih;
  }
  /** Garis antara dua orang yang berbicara; kamera sebaiknya tetap di satu sisinya. */
  garisArah(semua, siapa, t) {
    const a = this.dunia.kepala(siapa[0], t), lain = semua.filter((n) => n !== siapa[0]).map((n) => this.dunia.kepala(n, t)).filter(Boolean).sort((p, q) => Math.hypot(p.x - a.x, p.z - a.z) - Math.hypot(q.x - a.x, q.z - a.z))[0]; if (!lain) return null;
    let [p, q] = [a, lain]; if (p.x > q.x || (p.x === q.x && p.z > q.z)) [p, q] = [q, p]; const f = (o) => (q.x - p.x) * (o.z - p.z) - (q.z - p.z) * (o.x - p.x); const s = this.set.kamera?.lebar?.dari ?? [0, 1.6, 5]; f.sisi = Math.sign(f({ x: s[0], z: s[2] })) || 1; return f;
  }
  /** Benda yang tergeletak, sebagai titik pusat dan jari-jari. Yang dipegang ikut tangan dan tidak dihitung. */
  bendaDi(t) { return (this.dunia.bendaRebah?.(t) ?? []); }
  /** Bagian bingkai (0-1) yang tertutup perabot jauh di depan tokoh: papan di tepi gambar, taplak di kaki kamera. */
  latarDepan(P, c, tinggi, t) {
    const D = Math.hypot(c.x - P.x, c.z - P.z), h = Math.atan2(c.x - P.x, c.z - P.z), rx = -Math.cos(h), rz = Math.sin(h), H = this.set.halang ?? [], B = this.bendaDi(t); let n = 0, jumlah = 0;
    for (const u of [-0.42, -0.25, 0, 0.25, 0.42]) for (const v of [-0.42, -0.27, -0.1, 0.1, 0.3, 0.44]) {
      const q = { x: c.x + rx * u * tinggi * this.rasio, y: c.y + v * tinggi, z: c.z + rz * u * tinggi * this.rasio }, w = v > -0.2 ? 1.6 : 1; jumlah += w;
      if (H.some((k) => kenaKotak(P, q, k) < 0.72) || B.some((b) => kenaBola(P, q, b) < 0.85)) n += w;
    }
    return D > 0 ? n / jumlah : 0;
  }
  terhalang(P, q, siapa, semua, t, ketat) {
    for (const n of semua) { if (n === siapa) continue; const o = this.dunia.kepala(n, t); if (!o) continue; const dx = q.x - P.x, dz = q.z - P.z, l = Math.hypot(dx, dz), u = ((o.x - P.x) * dx + (o.z - P.z) * dz) / (l * l); if (u > -0.05 && u < 0.97 && Math.abs((o.x - P.x) * dz - (o.z - P.z) * dx) / l < 0.3 + 0.16 * ketat) return 1; }
    for (const [hx, hz, h, w, d, y0 = 0, y1 = 9] of this.set.halang ?? []) { const a = derajat(h), C = Math.cos(a), S = Math.sin(a);
      for (let i = 1; i < 24; i++) { const u = i / 24, y = P.y + (q.y - P.y) * u; if (y < y0 || y > y1 + 0.16 * ketat) continue; const dx = P.x + (q.x - P.x) * u - hx, dz = P.z + (q.z - P.z) * u - hz; if (Math.abs(dx * C - dz * S) < w / 2 + 0.05 && Math.abs(dx * S + dz * C) < d / 2 + 0.05) return 1; } }
    for (const b of this.bendaDi(t)) if (kenaBola(P, q, b) < 0.97) return 1;
    return 0;
  }
  didalam(P) { return (this.set.halang ?? []).some(([x, z, h, w, d, y0 = 0, y1 = 9]) => { const a = derajat(h), dx = P.x - x, dz = P.z - z; return P.y > y0 - 0.1 && P.y < y1 + 0.1 && Math.abs(dx * Math.cos(a) - dz * Math.sin(a)) < w / 2 + 0.12 && Math.abs(dx * Math.sin(a) + dz * Math.cos(a)) < d / 2 + 0.12; }); }
  /** Arah dan bukaan yang memuat semua kepala dari titik kamera. */
  muat(K, kepala, ruang, R) {
    const A = kepala.map((p) => { const dx = p.x - K.x, dz = K.z - p.z; return [Math.atan2(dx, dz), Math.atan(ruang / Math.max(0.6, Math.hypot(dx, dz)))]; }), acu = A[0][0]; for (const q of A) q[0] = acu + lipat(q[0] - acu);
    const a = Math.min(...A.map(([h, m]) => h - m)), c = Math.max(...A.map(([h, m]) => h + m)), h = (a + c) / 2;
    return { butuh: (Math.atan(Math.tan(Math.min(1.35, (c - a) / 2)) / this.rasio) * 360) / Math.PI, tx: K.x + Math.sin(h) * R, tz: K.z - Math.cos(h) * R };
  }
  bukaan(tinggi, jarak) { return jepit((2 * Math.atan(tinggi / 2 / jarak) * 180) / Math.PI, 12, 68); }
  /** Letak kamera; ditarik masuk bila menembus batas set, dan bukaannya melebar agar bingkai tetap sama. */
  masuk(c, arah, jarak, y) {
    const b = this.set.batas; let j = jarak; const dx = Math.sin(arah), dz = Math.cos(arah);
    if (b) for (const [d, p, lo, hi] of [[dx, c.x, b[0], b[1]], [dz, c.z, b[2], b[3]]]) { if (d > 1e-3) j = Math.min(j, (hi - p) / d); if (d < -1e-3) j = Math.min(j, (lo - p) / d); }
    j = Math.max(0.7, j); return { x: c.x + dx * j, y: jepit(y, 0.25, (b?.[4] ?? 9) - 0.15), z: c.z + dz * j, j };
  }
  kunci(k, sampai, f) { // dorong dan tarik berjalan perlahan selama bidikan
    const ke = { dorong: 0.16, tarik: -0.16 }[k.gerak] ?? 0;
    const g = (t) => { const v = f(t); if (ke) { const u = ke * halus((t - k.t) / Math.max(1.2, sampai - k.t)); v.px = campur(v.px, v.tx, u); v.py = campur(v.py, v.ty, u); v.pz = campur(v.pz, v.tz, u); } return v; };
    return { t: k.t, f: g, lama: { geser: 0.5, lembut: 1.3 }[k.gerak] ?? 0.0001 };
  }

  pada(t) {
    const v = {}, aktif = this.bagian;
    let mulai = 0; aktif.forEach((b, i) => { if (b.lama < 0.001 && b.t <= t) mulai = i; }); // potongan membuang riwayat sebelumnya
    const pakai = aktif.slice(mulai).filter((b, i) => i === 0 || b.t <= t), isi = pakai.map((b) => b.f(t));
    for (const k of Object.keys(isi[0])) v[k] = saluran(pakai.map((b, i) => ({ t: b.t, v: isi[i][k], lama: b.lama })), t, { lentur: 0.05 });
    const g = this.gaya.kamera.goyang, j = Math.hypot(v.px - v.tx, v.pz - v.tz);
    v.tx += derau(t * 0.55, 'kamx') * g * j; v.ty += derau(t * 0.47, 'kamy') * g * j; v.px += derau(t * 0.38, 'kampx') * g * 1.5; v.miring = derau(t * 0.3, 'kamr') * g * 0.5;
    v.fokus = j; return v;
  }
}
