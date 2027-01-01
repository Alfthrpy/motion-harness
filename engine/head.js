// Kepala 2D yang dihitung dari sudut: semua fitur menempel pada bola semu, jadi bisa diputar 360 derajat tanpa ganti gambar.
// Satuan: jari-jari kepala = 1, pusat kepala (0, 0), y ke atas. Sudut pada bola: bujur (+ = kanan layar) dan lintang (+ = atas), derajat.
import { campur, derajat, jepit, lipat } from './waktu.js';

export function proyeksi(bujur, lintang, { putar, angguk }, r = 1) {
  const o = derajat(bujur) + putar, a = derajat(lintang);
  const x = Math.cos(a) * Math.sin(o), y = Math.sin(a), z = Math.cos(a) * Math.cos(o);
  return {
    x: x * r,
    y: (y * Math.cos(angguk) + z * Math.sin(angguk)) * r,
    z: z * Math.cos(angguk) - y * Math.sin(angguk),
    sempit: Math.abs(Math.cos(o)), // pemendekan mendatar
  };
}

/** Tinggi garis rambut pada bujur tertentu, dari titik kendali [[bujur, lintang], ...]. */
const URUT = new WeakMap();
export function garisRambut(asli, bujur) {
  let titik = URUT.get(asli); if (!titik) URUT.set(asli, (titik = [...asli].sort((a, b) => a[0] - b[0]))); // kartu buatan agen sering tidak berurutan
  const b = (lipat(derajat(bujur)) * 180) / Math.PI;
  const t = [[titik.at(-1)[0] - 360, titik.at(-1)[1]], ...titik, [titik[0][0] + 360, titik[0][1]]];
  const j = t.findIndex((p) => p[0] > b), i = j < 0 ? t.length - 1 : Math.max(1, j);
  const [a, c] = [t[i - 1], t[i]];
  return campur(a[1], c[1], (b - a[0]) / Math.max(1e-6, c[0] - a[0]));
}

const jalur = (ctx, titik, tutup = true) => {
  ctx.beginPath();
  titik.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
  if (tutup) ctx.closePath();
};

/** Kurva mulus melewati titik-titik. */
export function kurva(ctx, p, tutup = false) {
  const n = p.length, ambil = (i) => (tutup ? p[(i + n) % n] : p[jepit(i, 0, n - 1)]);
  ctx.beginPath();
  ctx.moveTo(p[0].x, p[0].y);
  for (let i = 0; i < (tutup ? n : n - 1); i++) {
    const [a, b, c, d] = [ambil(i - 1), ambil(i), ambil(i + 1), ambil(i + 2)];
    ctx.bezierCurveTo(b.x + (c.x - a.x) / 6, b.y + (c.y - a.y) / 6, c.x - (d.x - b.x) / 6, c.y - (d.y - b.y) / 6, c.x, c.y);
  }
  if (tutup) ctx.closePath();
}

const elips = (ctx, x, y, rx, ry, rot = 0) => { ctx.beginPath(); ctx.ellipse(x, y, Math.max(1e-4, rx), Math.max(1e-4, ry), rot, 0, 7); };

function isiGaris(ctx, warna, g, tebal = g.tebal) {
  if (tebal > 0) { ctx.lineWidth = tebal; ctx.strokeStyle = g.garis; ctx.stroke(); }
  if (warna) { ctx.fillStyle = warna; ctx.fill(); }
}

function gumpal(ctx, k, p, sudut, g) {
  const warna = k.warna ?? g.rambut;
  const s = k.ukuran;
  if (k.bentuk === 'duri') {
    const arah = Math.atan2(p.y, p.x), n = { x: -Math.sin(arah), y: Math.cos(arah) };
    const dasar = 0.8, ujung = 1 + s * 1.5;
    const q = { x: p.x / Math.hypot(p.x, p.y, 1e-6), y: p.y / Math.hypot(p.x, p.y, 1e-6) };
    const pjg = Math.hypot(p.x, p.y);
    jalur(ctx, [{ x: q.x * dasar * pjg - n.x * s * 0.62, y: q.y * dasar * pjg - n.y * s * 0.62 },
      { x: q.x * ujung * pjg + n.x * s * (k.condong ?? 0), y: q.y * ujung * pjg + n.y * s * (k.condong ?? 0) },
      { x: q.x * dasar * pjg + n.x * s * 0.62, y: q.y * dasar * pjg + n.y * s * 0.62 }]);
  } else if (k.bentuk === 'ekor') { // kuncir jatuh ke bawah; ujungnya menyusul gerak kepala
    const a = sudut.susul ?? 0, L = k.panjang ?? 0.9;
    kurva(ctx, [{ x: p.x - s * 0.5, y: p.y + s * 0.3 }, { x: p.x + s * 0.5, y: p.y + s * 0.3 },
      { x: p.x + s * 0.62 + a * 0.3, y: p.y - L * 0.5 }, { x: p.x + a * 0.75, y: p.y - L },
      { x: p.x - s * 0.62 + a * 0.3, y: p.y - L * 0.5 }], true);
  } else elips(ctx, p.x, p.y, s, s * (k.gepeng ?? 1));
  isiGaris(ctx, warna, g);
}

/** Gambar mata, alis, hidung, mulut, kumis, kacamata. */
function wajah(ctx, kartu, w, sudut, g) {
  const f = kartu.wajah;
  const pudar = (z) => jepit(z * 5);
  const letak = (b, l, r = 1) => { const p = proyeksi(b, l, sudut, r); p.sx = campur(1, p.sempit, 0.75); return p; };
  ctx.lineCap = ctx.lineJoin = 'round';

  const pipi = Math.max(w.pipi ?? 0, f.rona ?? 0);
  if (pipi > 0.01) for (const s of [-1, 1]) {
    const p = letak(s * 40, f.mata.lintang - 20);
    if (p.z <= 0) continue;
    ctx.globalAlpha = 0.5 * pipi * pudar(p.z); ctx.fillStyle = g.pipi;
    elips(ctx, p.x, p.y, 0.17 * p.sx, 0.1); ctx.fill();
  }

  /** Bulu mata: garis kelopak atas yang tebal, melebar ke sudut luar, dengan dua helai (satu bila di bawah 0.7, supaya tidak menggumpal). n = -1 untuk mata tersenyum yang tertutup. */
  const bulu = (p, s, rx, y, n = 1) => {
    if (!f.mata.bulu) return;
    const u = f.mata.ukuran * f.mata.bulu, X = p.x + s * rx * 1.05;
    ctx.strokeStyle = g.fitur; ctx.lineWidth = g.tipis * 1.05;
    ctx.beginPath(); ctx.moveTo(p.x - s * rx * 0.9, y - u * 0.05); ctx.quadraticCurveTo(p.x + s * rx * 0.3, y + u * 0.34 * Math.max(n, 0), X + s * u * 0.8 * p.sx, y + u * 0.42); ctx.stroke();
    ctx.lineWidth = g.tipis * 0.75;
    for (const [a, b, c] of f.mata.bulu < 0.7 ? [[-0.1, 0.75, 1.15]] : [[0.1, 0.62, 0.95], [-0.5, 0.05, 1.05]]) { ctx.beginPath(); ctx.moveTo(X + s * u * a * p.sx, y + u * 0.18); ctx.lineTo(X + s * u * b * p.sx, y + u * c); ctx.stroke(); }
  };
  // tatapan menggeser mata di permukaan wajah
  const gx = jepit(w.tatap_x ?? 0, -1, 1), gy = jepit(w.tatap_y ?? 0, -1, 1);
  const mata = [];
  for (const s of [-1, 1]) {
    const p = letak(s * f.mata.jarak + gx * 5, f.mata.lintang + gy * 4);
    mata.push(p);
    if (p.z <= 0.02) continue;
    ctx.globalAlpha = pudar(p.z);
    const buka = jepit((w.kelopak ?? 1) * (1 - (w.kedip ?? 0)), 0, 1.3);
    const besar = jepit(w.belalak ?? 0), u = f.mata.ukuran;
    const rx = u * campur(0.62, 1.55, besar) * p.sx, ry = u * campur(1, 1.6, besar);
    const senyum = jepit(w.sipit ?? 0);
    if (buka < 0.14 || senyum > 0.75) { // tertutup: garis, atau lengkung bila tersenyum
      const naik = senyum > 0.75 ? u * 0.95 : -u * 0.12;
      ctx.beginPath(); ctx.moveTo(p.x - u * 1.25 * p.sx, p.y - naik * 0.3);
      ctx.quadraticCurveTo(p.x, p.y + naik, p.x + u * 1.25 * p.sx, p.y - naik * 0.3);
      ctx.lineWidth = g.tipis * 1.25; ctx.strokeStyle = g.fitur; ctx.stroke(); bulu(p, s, u * p.sx, p.y - naik * 0.1, -1);
      continue;
    }
    ctx.save();
    if (buka < 1) { // kelopak memotong mata dari atas, miring mengikuti emosi
      const m = (w.alis_miring ?? 0) * 0.35 * s, atas = p.y + ry * (buka * 2 - 1);
      ctx.beginPath(); ctx.moveTo(p.x - 1, atas - m); ctx.lineTo(p.x + 1, atas + m);
      ctx.lineTo(p.x + 1, p.y - 1); ctx.lineTo(p.x - 1, p.y - 1); ctx.closePath(); ctx.clip();
    }
    if (besar > 0.05) {
      elips(ctx, p.x, p.y, rx, ry); isiGaris(ctx, '#fffdf7', { garis: g.fitur }, g.tipis * 0.9);
      elips(ctx, p.x + gx * rx * 0.4, p.y + gy * ry * 0.4, u * 0.42 * p.sx, u * 0.46);
      ctx.fillStyle = g.fitur; ctx.fill();
    } else {
      elips(ctx, p.x, p.y, rx, ry); ctx.fillStyle = g.fitur; ctx.fill();
      elips(ctx, p.x - rx * 0.25, p.y + ry * 0.42, rx * 0.3, ry * 0.2); ctx.fillStyle = 'rgba(255,255,255,.8)'; ctx.fill();
    }
    ctx.restore();
    if (buka < 0.9) {
      const m = (w.alis_miring ?? 0) * 0.35 * s * u * 1.3, atas = p.y + ry * (buka * 2 - 1);
      ctx.beginPath(); ctx.moveTo(p.x - u * 1.25 * p.sx, atas - m); ctx.lineTo(p.x + u * 1.25 * p.sx, atas + m);
      ctx.lineWidth = g.tipis; ctx.strokeStyle = g.fitur; ctx.stroke();
    }
    bulu(p, s, Math.max(rx, buka < 0.9 ? u * 1.15 * p.sx : 0), buka < 0.9 ? p.y + ry * (buka * 2 - 1) : p.y + ry * 0.72);
  }

  for (const s of [-1, 1]) {
    const beda = (w.alis_beda ?? 0) * s;
    const p = letak(s * (f.mata.jarak + 1) + gx * 3, f.mata.lintang + f.alis.tinggi + 9 * ((w.alis ?? 0) + beda) + gy * 3);
    if (p.z <= 0.02) continue;
    ctx.globalAlpha = pudar(p.z);
    const L = f.alis.panjang * p.sx, m = -(w.alis_miring ?? 0) * 0.15 * -s;
    ctx.beginPath(); ctx.moveTo(p.x - L, p.y - m); ctx.quadraticCurveTo(p.x, p.y + f.alis.lengkung, p.x + L, p.y + m);
    ctx.lineWidth = f.alis.tebal; ctx.strokeStyle = f.alis.warna ?? g.fitur; ctx.stroke();
  }

  if (f.hidung) { // memberi petunjuk arah yang jelas saat kepala berputar
    const a = letak(0, f.hidung.lintang + 5, 1), b = letak(0, f.hidung.lintang, 1 + f.hidung.maju), c = letak(0, f.hidung.lintang - 7, 1);
    if (b.z > 0) {
      ctx.globalAlpha = pudar(b.z);
      const sisi = Math.sin(lipat(sudut.putar)) >= 0 ? 1 : -1;
      ctx.beginPath(); ctx.moveTo(a.x, a.y);
      ctx.quadraticCurveTo(b.x + sisi * f.hidung.lebar, b.y, c.x - sisi * f.hidung.lebar * 0.2, c.y);
      ctx.lineWidth = g.tipis; ctx.strokeStyle = g.garisKulit; ctx.stroke();
    }
  }

  const m = letak(0, f.mulut.lintang);
  if (m.z > 0) {
    ctx.globalAlpha = pudar(m.z);
    const buka = jepit(w.buka ?? 0), bulat = jepit(w.bulat ?? 0), senyum = w.senyum ?? 0;
    const L = f.mulut.lebar * (w.lebar ?? 1) * campur(1, 0.5, bulat) * m.sx, miring = (w.mulut_miring ?? 0) * 0.07;
    if (buka > 0.08) {
      const h = 0.03 + buka * 0.2, l = senyum * 0.1 * (1 - bulat);
      const rongga = new Path2D(), a = h * campur(0.25, 1, bulat);
      rongga.moveTo(m.x - L, m.y + l - miring);
      rongga.bezierCurveTo(m.x - L * 0.55, m.y + a, m.x + L * 0.55, m.y + a, m.x + L, m.y + l + miring);
      rongga.bezierCurveTo(m.x + L * 0.85, m.y - h * 1.15, m.x - L * 0.85, m.y - h * 1.15, m.x - L, m.y + l - miring);
      rongga.closePath(); if (f.mulut.warna) { ctx.lineWidth = g.tipis * 1.7; ctx.strokeStyle = f.mulut.warna; ctx.stroke(rongga); }
      ctx.fillStyle = '#4a1720'; ctx.fill(rongga);
      ctx.save(); ctx.clip(rongga);
      elips(ctx, m.x, m.y - h * 0.95, L * 0.62, h * 0.5); ctx.fillStyle = '#d3606a'; ctx.fill();
      if (bulat < 0.5 && buka > 0.2) { ctx.fillStyle = '#fffaf0'; ctx.fillRect(m.x - L, m.y + Math.max(l, 0) * 0.3 + h * 0.02, L * 2, h); }
      ctx.restore();
      ctx.lineWidth = g.tipis * 0.9; ctx.strokeStyle = g.fitur; ctx.stroke(rongga);
    } else {
      const l = senyum * 0.13, gelombang = (w.gelombang ?? 0) * 0.05;
      if (f.mulut.warna) { // bibir: dua lengkung di atas dan satu di bawah garis mulut
        const A = L * 0.74, y = m.y + l * 0.1, h = 0.05;
        ctx.beginPath(); ctx.moveTo(m.x - A, y); ctx.quadraticCurveTo(m.x - A * 0.45, y + h * 1.5, m.x, y + h * 0.75); ctx.quadraticCurveTo(m.x + A * 0.45, y + h * 1.5, m.x + A, y);
        ctx.quadraticCurveTo(m.x, y - h * 2.6 - l * 0.6, m.x - A, y); ctx.closePath(); ctx.fillStyle = f.mulut.warna; ctx.fill();
      }
      ctx.beginPath(); ctx.moveTo(m.x - L, m.y + l - miring);
      ctx.bezierCurveTo(m.x - L * 0.4, m.y - l + gelombang, m.x + L * 0.4, m.y - l - gelombang, m.x + L, m.y + l + miring);
      ctx.lineWidth = g.tipis; ctx.strokeStyle = g.fitur; ctx.stroke();
    }
  }

  if (f.kumis) {
    const p = letak(0, f.mulut.lintang + 9.5, 1.01);
    if (p.z > 0) {
      ctx.globalAlpha = pudar(p.z);
      const L = f.kumis.lebar * p.sx, h = f.kumis.tebal, n = (w.buka ?? 0) * 0.025;
      ctx.beginPath(); ctx.moveTo(p.x, p.y + h * 0.5 + n);
      for (const s of [1, -1]) {
        if (s < 0) ctx.moveTo(p.x, p.y + h * 0.5 + n);
        ctx.bezierCurveTo(p.x + s * L * 0.4, p.y + h * 1.1 + n, p.x + s * L * 0.8, p.y + h * 0.3 + n, p.x + s * L, p.y - h * (f.kumis.ujung ?? 0.4) + n);
        ctx.bezierCurveTo(p.x + s * L * 0.7, p.y - h * 0.8 + n, p.x + s * L * 0.3, p.y - h * 0.5 + n, p.x, p.y - h * 0.2 + n);
      }
      ctx.fillStyle = f.kumis.warna ?? g.rambut; ctx.fill();
    }
  }

  if (f.kacamata) {
    const r = f.kacamata.ukuran;
    ctx.lineWidth = g.tipis * 1.1; ctx.strokeStyle = f.kacamata.warna;
    const lensa = [-1, 1].map((s) => letak(s * f.mata.jarak, f.mata.lintang, 1.04));
    lensa.forEach((p, i) => {
      if (p.z <= 0.02) return;
      ctx.globalAlpha = pudar(p.z);
      if (f.kacamata.bentuk === 'kotak') { ctx.beginPath(); ctx.roundRect(p.x - r * p.sx, p.y - r * 0.72, 2 * r * p.sx, r * 1.44, r * 0.3); } else elips(ctx, p.x, p.y, r * p.sx, r);
      ctx.fillStyle = 'rgba(255,255,255,.16)'; ctx.fill(); ctx.stroke();
      const s = i ? 1 : -1, t = letak(s * 84, f.mata.lintang + 2, 1.02);
      if (t.z > -0.15) { ctx.beginPath(); ctx.moveTo(p.x + s * r * p.sx, p.y); ctx.lineTo(t.x, t.y); ctx.stroke(); }
    });
    if (lensa[0].z > 0 && lensa[1].z > 0) {
      ctx.globalAlpha = 1; ctx.beginPath(); ctx.moveTo(lensa[0].x + r * lensa[0].sx, lensa[0].y + 0.02);
      ctx.quadraticCurveTo((lensa[0].x + lensa[1].x) / 2, lensa[0].y + 0.07, lensa[1].x - r * lensa[1].sx, lensa[1].y + 0.02); ctx.stroke();
    }
  }
  ctx.globalAlpha = 1;
}

/**
 * Gambar kepala utuh. ctx sudah diskalakan: 1 satuan = jari-jari kepala, y ke atas.
 * sudut: {putar, angguk, susul} radian. g: warna dan garis dari kitab gaya.
 */
export function gambarKepala(ctx, kartu, w, sudut, g) {
  const k = kartu.kepala, r = k.rambut;
  const lx = k.lebar ?? 1, ly = k.tinggi ?? 1;
  ctx.save(); ctx.scale(lx, ly);
  ctx.lineJoin = 'round';
  const cangkang = 1 + (r.tebal ?? 0.06);
  const susul = { ...sudut, putar: sudut.putar + (sudut.susul ?? 0) * 0.35 };
  const butir = (r.gumpal ?? []).map((b) => ({ b, p: proyeksi(b.bujur, b.lintang, susul, b.r ?? 1) })).sort((a, b) => a.p.z - b.p.z);
  const telinga = [-1, 1].map((s) => proyeksi(s * 90, k.telinga?.lintang ?? -6, sudut, 1.0));
  const gambarTelinga = (p, u = 1) => { elips(ctx, p.x, p.y, 0.15 * campur(0.75, 1, p.sempit) * u, 0.19 * u); isiGaris(ctx, g.kulit, g);
    ctx.beginPath(); ctx.arc(p.x, p.y, 0.075 * u, -1.2, 1.6); ctx.lineWidth = g.tipis * 0.7; ctx.strokeStyle = g.garisKulit; ctx.stroke();
    const a = k.anting; if (!a) return; const q = (a.ukuran ?? 0.09) * u, y = p.y - 0.19 * u - q * 0.7, x = p.x - (sudut.susul ?? 0) * 0.12;
    if (a.jenis === 'cincin') { for (const [w, c] of [[g.tipis * 1.9, g.garis], [g.tipis * 0.95, a.warna]]) { elips(ctx, x, y - q * 0.4, q * 1.15, q * 1.35); ctx.lineWidth = w; ctx.strokeStyle = c; ctx.stroke(); } } else { elips(ctx, x, y, q, q); isiGaris(ctx, a.warna, g, g.tipis * 1.4); } };

  // di belakang kepala
  for (const { b, p } of butir) if (p.z < 0) gumpal(ctx, b, p, sudut, g);
  if (!r.kerudung) for (const p of telinga) if (p.z < 0 && Math.abs(p.x) > 0.8) gambarTelinga(p);

  // cangkang rambut dan kepala
  elips(ctx, 0, 0, 1, 1); isiGaris(ctx, g.kulit, g, g.tebal * 1.0);
  const naungan = () => { // bayangan tegas berbentuk sabit, bukan kilau bola
    const [cx, cy] = g.cahaya;
    const sabit = (geser, warna) => { const q = new Path2D(); q.rect(-2, -2, 4, 4); q.ellipse(cx * geser, cy * geser, 1.02, 1.02, 0, 0, 7); ctx.fillStyle = warna; ctx.fill(q, 'evenodd'); };
    sabit(0.34, g.bayang);
  };
  ctx.save(); elips(ctx, 0, 0, 1, 1); ctx.clip(); naungan(); ctx.restore();

  const tepi = [];
  for (let v = -90; v <= 90; v += 3) {
    const bujur = v - (sudut.putar * 180) / Math.PI;
    tepi.push(proyeksi(bujur, r.kerudung ? 0 : garisRambut(r.garis, bujur), sudut, 1));
  }
  const wajahTampak = Math.cos(lipat(sudut.putar)) > -0.35;
  if (r.kerudung) {
    elips(ctx, 0, 0, cangkang, cangkang); isiGaris(ctx, g.rambut, g);
    if (wajahTampak) {
      const lubang = [];
      for (let a = 0; a < 360; a += 12) {
        const p = proyeksi(Math.cos(derajat(a)) * r.kerudung.lebar, r.kerudung.lintang + Math.sin(derajat(a)) * r.kerudung.tinggi, sudut, 1);
        if (p.z < 0) { const n = Math.hypot(p.x, p.y) || 1; p.x /= n; p.y /= n; }
        lubang.push(p);
      }
      kurva(ctx, lubang, true); isiGaris(ctx, g.kulit, g, g.tipis * 1.3);
      ctx.save(); kurva(ctx, lubang, true); ctx.clip(); naungan(); ctx.restore();
    }
  } else if (r.garis) {
    const pita = new Path2D();
    tepi.forEach((p, i) => (i ? pita.lineTo(p.x * (i === tepi.length - 1 ? 1.3 : 1), p.y) : pita.moveTo(p.x * 1.3, p.y)));
    pita.lineTo(1.5, 1.6); pita.lineTo(-1.5, 1.6); pita.closePath();
    ctx.save(); ctx.clip(pita);
    elips(ctx, 0, 0, cangkang, cangkang); isiGaris(ctx, g.rambut, g);
    ctx.save(); elips(ctx, 0, 0, cangkang, cangkang); ctx.clip();
    for (const [b, tebal] of r.kilap ?? []) { // helai kilap mengikuti bentuk bola
      const p = []; for (let l = 30; l <= 88; l += 8) p.push(proyeksi(b, l, sudut, cangkang * 0.97));
      if (p[0].z > 0.05) { kurva(ctx, p); ctx.lineWidth = tebal; ctx.strokeStyle = g.kilap; ctx.stroke(); }
    }
    ctx.restore(); ctx.restore();
    ctx.save(); elips(ctx, 0, 0, cangkang, cangkang); ctx.clip();
    jalur(ctx, tepi, false); ctx.lineWidth = g.tipis * 1.15; ctx.strokeStyle = g.garis; ctx.stroke(); ctx.restore();
  }

  if (!r.kerudung) for (const p of telinga) if (p.z > 0.05) gambarTelinga(p, jepit((p.z - 0.05) * 5 + 0.35)); // tumbuh dari balik rambut, tanpa transparan
  if (wajahTampak) { ctx.save(); elips(ctx, 0, 0, 1.16, 1.1); ctx.clip(); wajah(ctx, kartu, w, sudut, g); ctx.restore(); }
  for (const { b, p } of butir) if (p.z >= 0) gumpal(ctx, b, p, sudut, g);

  if (k.topi) topi(ctx, k.topi, sudut, g);
  const keringat = w.keringat ?? 0;
  if (keringat > 0.02) {
    const p = proyeksi(52, 30, sudut, 1.0), s = 0.12 * keringat;
    if (p.z > 0) { ctx.globalAlpha = jepit(keringat * 2); ctx.beginPath(); ctx.moveTo(p.x, p.y + s * 1.6);
      ctx.bezierCurveTo(p.x + s * 1.3, p.y, p.x + s * 0.7, p.y - s, p.x, p.y - s); ctx.bezierCurveTo(p.x - s * 0.7, p.y - s, p.x - s * 1.3, p.y, p.x, p.y + s * 1.6);
      isiGaris(ctx, '#9fdcf5', g, g.tipis * 0.8); ctx.globalAlpha = 1; }
  }
  ctx.restore();
}

function topi(ctx, t, sudut, g) {
  const a = proyeksi(0, t.lintang, { ...sudut, putar: 0 }, 1), y = Math.max(0.2, a.y), L = Math.sqrt(Math.max(0.05, 1.08 - y * y)) + 0.06;
  if (t.jenis === 'peci') {
    ctx.beginPath(); ctx.moveTo(-L, y); ctx.lineTo(-L * 0.86, y + t.tinggi); ctx.quadraticCurveTo(0, y + t.tinggi * 1.14, L * 0.86, y + t.tinggi);
    ctx.lineTo(L, y); ctx.quadraticCurveTo(0, y - 0.12, -L, y); ctx.closePath();
    isiGaris(ctx, t.warna, g);
  } else { // topi berlidah; lidahnya ikut arah kepala
    const p = proyeksi(0, t.lintang, sudut, 1.45);
    const lidah = () => { ctx.beginPath(); ctx.moveTo(-L * 0.75 + p.x * 0.35, y + 0.02); ctx.quadraticCurveTo(p.x * 1.15, y - 0.2 * Math.max(0, p.z) - 0.05, L * 0.75 + p.x * 0.35, y + 0.02);
      ctx.quadraticCurveTo(p.x * 0.6, y + 0.18, -L * 0.75 + p.x * 0.35, y + 0.02); ctx.closePath(); isiGaris(ctx, t.lidah ?? t.warna, g); };
    if (p.z < 0) lidah();
    ctx.beginPath(); ctx.moveTo(-L, y); ctx.bezierCurveTo(-L, y + t.tinggi * 1.3, L, y + t.tinggi * 1.3, L, y); ctx.quadraticCurveTo(0, y - 0.1, -L, y); ctx.closePath();
    isiGaris(ctx, t.warna, g);
    if (p.z >= 0) lidah();
  }
}
