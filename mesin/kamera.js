// Kamera dari bidikan bermakna ("dekat raka"), bukan koordinat. Posisi dihitung dari tinggi bingkai yang diinginkan.
import { campur, derajat, derau, halus, jepit, lipat, saluran } from './waktu.js';

const TINGGI = { sangat_dekat: 1.25, dekat: 1.6, sedang: 2.05, penuh: 2.7 }; // tinggi bingkai dalam meter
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
    if (k.bidik === 'lebar' || (!orang.length && k.bidik !== 'benda')) {
      const s = set.kamera?.lebar ?? { dari: [0, 1.7, 6], ke: [0, 1.1, 0], fov: 46 };
      return this.kunci(k, sampai, () => ({ px: s.dari[0], py: s.dari[1], pz: s.dari[2], tx: s.ke[0], ty: s.ke[1], tz: s.ke[2], fov: s.fov ?? 46 }));
    }
    if (k.bidik === 'benda') {
      const f = (t) => dunia.letak(k.benda ?? siapa[0], t) ?? { x: 0, y: 1, z: 0 };
      pusat = (t) => { const q = f(t); return { x: q.x, y: q.y, z: q.z }; }; tinggi = k.bingkai ?? 0.8; naik += 0.3;
    } else if (k.bidik === 'dua' && orang.length > 1) {
      const a = orang[0](t0), b = orang[1](t0), lebar = Math.hypot(a.x - b.x, a.z - b.z);
      pusat = (t) => { const p = orang[0](t), q = orang[1](t); return { x: (p.x + q.x) / 2, y: Math.max(p.y, q.y) - 0.34, z: (p.z + q.z) / 2 }; };
      let tegak = Math.atan2(b.x - a.x, b.z - a.z) + Math.PI / 2; if (Math.cos(tegak - utama) < 0) tegak += Math.PI;
      arah = utama + jepit(lipat(tegak - utama), -0.6, 0.6);
      const tampak = lebar * Math.abs(Math.sin(Math.atan2(b.x - a.x, b.z - a.z) - arah));
      tinggi = Math.max(1.9, (tampak + 1.05) / this.rasio);
    } else if (k.bidik === 'bahu' && orang.length > 1) { // dari balik bahu orang kedua, menghadap orang pertama
      const a = orang[0], b = orang[1], p = a(t0), q = b(t0), s = Math.atan2(q.x - p.x, q.z - p.z);
      const sisi = Math.sign(Math.sin(utama - s)) || 1; arah = s + sisi * 0.36;
      pusat = (t) => { const c = a(t); return { x: c.x, y: c.y - 0.16, z: c.z }; };
      const jarak = Math.hypot(q.x - p.x, q.z - p.z) + 1.25;
      return this.kunci(k, sampai, (t) => { const c = pusat(t), P = this.masuk(c, arah, jarak, c.y + 0.2); return { px: P.x, py: P.y, pz: P.z, tx: c.x, ty: c.y, tz: c.z, fov: this.bukaan(1.35, P.j) }; });
    } else {
      tinggi = TINGGI[k.bidik] ?? TINGGI.sedang;
      const H = tinggi; pusat = (t) => { const c = orang[0](t); return { x: c.x, y: c.y - H * 0.16, z: c.z }; };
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
