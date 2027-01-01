// Badan 2D yang dihitung dari sudut. Satuan meter, titik (0, 0) di lantai di antara kaki, y ke atas.
// Arah pada tubuh: samping (menjauhi badan), atas, depan. Semuanya diproyeksikan dari arah hadap.
import { campur, jepit, lipat } from './waktu.js';
import { gambarKepala, kurva } from './kepala.js';

const TURUN = 0.22; // benda yang maju ke arah kamera tampak sedikit lebih rendah

export const keLayar = (samping, atas, depan, putar) => ({
  x: samping * Math.cos(putar) + depan * Math.sin(putar),
  y: atas - depan * Math.cos(putar) * TURUN,
  z: depan * Math.cos(putar) - samping * Math.sin(putar),
});

/** Ukuran turunan dari kartu dan pose; dipakai gambar, kontak, dan kamera. */
export function rangka(kartu, p) {
  const b = kartu.badan, d = jepit(p.duduk ?? 0);
  const gepeng = p.gepeng ?? 0;
  const pinggul = campur(b.kaki, p.tinggi_duduk ?? 0.46, d) * (1 - gepeng * 0.5) + (p.naik ?? 0) - (p.jongkok ?? 0) * b.kaki * 0.45;
  const miring = p.miring_badan ?? 0, maju = Math.sin(p.condong ?? 0) * b.tinggi;
  const geser = p.geser ?? 0;
  const dasar = { x: geser, y: pinggul };
  const titik = (samping, atas, depan) => {
    const l = keLayar(samping, atas, depan, p.putar_badan);
    return { x: dasar.x + l.x * Math.cos(miring) + l.y * Math.sin(miring), y: dasar.y + l.y * Math.cos(miring) - l.x * Math.sin(miring), z: l.z };
  };
  const T = b.tinggi * (1 - gepeng) * (1 + (p.napas ?? 0) * 0.012);
  const bahu = [-1, 1].map((s) => titik(s * b.lebar * 0.43, T * 0.84, maju * 0.85));
  const leher = titik(0, T, maju);
  const R = kartu.kepala.jari;
  const kepala = { x: leher.x + Math.sin(miring) * R * 0.5, y: leher.y + R * (kartu.kepala.tinggi ?? 1) * 0.9 };
  const tangan = [-1, 1].map((s, i) => {
    const t = i ? p.tangan_kanan : p.tangan_kiri;
    const q = titik(s * (b.lebar * 0.43 + t.samping), T * 0.84 + t.atas, maju * 0.85 + t.depan);
    const L = b.lengan * 2 * 0.97, dx = q.x - bahu[i].x, dy = q.y - bahu[i].y, j = Math.hypot(dx, dy);
    return j > L ? { x: bahu[i].x + (dx * L) / j, y: bahu[i].y + (dy * L) / j, z: q.z } : q;
  });
  const kaki = [-1, 1].map((s, i) => {
    const k = i ? p.kaki_kanan : p.kaki_kiri;
    const pang = { x: dasar.x + s * b.lebar * 0.2 * Math.abs(Math.cos(p.putar_badan)) + Math.sin(p.putar_badan) * s * 0.02, y: pinggul };
    const duduk = keLayar(s * b.lebar * 0.24, 0, 0.36, p.putar_badan);
    const berdiri = { x: pang.x - geser + k.x, y: (k.y ?? 0) + (p.naik ?? 0) };
    return { pangkal: pang, lutut: campur(0, 1, d), tapak: { x: campur(berdiri.x, duduk.x, d), y: campur(berdiri.y, duduk.y + 0.03, d) },
      lututDuduk: { x: dasar.x + keLayar(s * b.lebar * 0.24, 0, 0.36, p.putar_badan).x, y: pinggul + keLayar(0, 0, 0.36, p.putar_badan).y * 0.6 } };
  });
  return { dasar, pinggul, T, bahu, leher, kepala, R, tangan, kaki, titik, miring, maju, atas: kepala.y + R * 1.25 };
}

const garisBulat = (ctx, warna, tebal) => { ctx.lineCap = ctx.lineJoin = 'round'; ctx.lineWidth = tebal; ctx.strokeStyle = warna; ctx.stroke(); };

function siku(a, b, L, arah) { // letak siku dari dua ruas sama panjang
  const dx = b.x - a.x, dy = b.y - a.y, j = Math.max(1e-4, Math.hypot(dx, dy));
  const h = Math.sqrt(Math.max(0, L * L - (j * j) / 4)) * 0.85;
  return { x: (a.x + b.x) / 2 + (-dy / j) * h * arah, y: (a.y + b.y) / 2 + (dx / j) * h * arah };
}

function lengan(ctx, kartu, r, i, p, g) {
  const b = kartu.badan, s = i ? 1 : -1, a = r.bahu[i], h = r.tangan[i], tebal = b.tebalLengan;
  // siku menekuk ke luar dan ke bawah; berbalik halus saat tangan naik di atas bahu
  const e = siku(a, h, b.lengan, s * (Math.cos(p.putar_badan) >= -0.2 ? 1 : -1) * (h.y > a.y + 0.08 ? -1 : 1) * -1);
  const jalan = () => { ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.quadraticCurveTo(e.x, e.y, h.x, h.y); };
  const atas = kartu.pakaian.atas, pendek = atas.lengan === 'pendek';
  jalan(); garisBulat(ctx, g.garis, tebal + g.tebalM * 2);
  ctx.beginPath(); ctx.arc(h.x, h.y, tebal * 0.72 + g.tebalM, 0, 7); ctx.fillStyle = g.garis; ctx.fill();
  jalan(); garisBulat(ctx, pendek ? g.kulit : atas.warna, tebal);
  if (pendek) {
    const q = { x: campur(a.x, e.x, 0.6), y: campur(a.y, e.y, 0.6) };
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(q.x, q.y); garisBulat(ctx, g.garis, tebal * 1.22 + g.tebalM * 1.6);
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(q.x, q.y); garisBulat(ctx, atas.warna, tebal * 1.22);
  }
  ctx.beginPath(); ctx.arc(h.x, h.y, tebal * 0.72, 0, 7); ctx.fillStyle = g.kulit; ctx.fill();
  const arah = Math.atan2(h.y - e.y, h.x - e.x);
  if ((i ? p.tunjuk_kanan : p.tunjuk_kiri) > 0.3) {
    const u = { x: h.x + Math.cos(arah) * tebal * 1.9, y: h.y + Math.sin(arah) * tebal * 1.9 };
    ctx.beginPath(); ctx.moveTo(h.x, h.y); ctx.lineTo(u.x, u.y); garisBulat(ctx, g.garis, tebal * 0.42 + g.tebalM * 1.5);
    ctx.beginPath(); ctx.moveTo(h.x, h.y); ctx.lineTo(u.x, u.y); garisBulat(ctx, g.kulit, tebal * 0.42);
  } else { // ibu jari kecil supaya tangan terbaca
    ctx.beginPath(); ctx.arc(h.x + Math.cos(arah + 1.1 * s) * tebal * 0.62, h.y + Math.sin(arah + 1.1 * s) * tebal * 0.62, tebal * 0.26, 0, 7);
    ctx.fillStyle = g.kulit; ctx.fill(); ctx.lineWidth = g.tebalM * 0.45; ctx.strokeStyle = g.garis; ctx.stroke();
  }
}

function kakiSatu(ctx, kartu, r, i, p, g, d) {
  const k = r.kaki[i], b = kartu.badan, bawah = kartu.pakaian.bawah, tebal = b.tebalKaki;
  const lurus = { x: (k.pangkal.x + k.tapak.x) / 2 + Math.sin(p.putar_badan) * Math.max(0, b.kaki - (k.pangkal.y - k.tapak.y)) * 0.6, y: (k.pangkal.y + k.tapak.y) / 2 };
  const lutut = { x: campur(lurus.x, k.lututDuduk.x, d), y: campur(lurus.y, k.lututDuduk.y, d) };
  const jalan = () => { ctx.beginPath(); ctx.moveTo(k.pangkal.x, k.pangkal.y); d > 0.4 ? (ctx.lineTo(lutut.x, lutut.y), ctx.lineTo(k.tapak.x, k.tapak.y + 0.05)) : ctx.quadraticCurveTo(lutut.x, lutut.y, k.tapak.x, k.tapak.y + 0.05); };
  const arah = Math.sin(p.putar_badan), sx = 0.072 + Math.abs(arah) * 0.03;
  jalan(); garisBulat(ctx, g.garis, tebal + g.tebalM * 2);
  jalan(); garisBulat(ctx, bawah.jenis === 'celana' ? bawah.warna : (bawah.kaki ?? g.kulit), tebal);
  ctx.beginPath(); ctx.ellipse(k.tapak.x + arah * 0.05, k.tapak.y + 0.03, sx, 0.038, 0, 0, 7);
  ctx.lineWidth = g.tebalM * 1.6; ctx.strokeStyle = g.garis; ctx.stroke(); ctx.fillStyle = kartu.pakaian.sepatu; ctx.fill();
}

const R0 = (kartu) => kartu.kepala.jari;

/** Pola kain yang menempel pada silinder badan, jadi ikut berputar. */
function pola(ctx, kartu, r, p, g, lebar) {
  const a = kartu.pakaian.atas, T = r.T, y0 = 0;
  const letak = (bujur, y) => { const o = bujur + p.putar_badan; return { x: Math.sin(o) * lebar * 0.5, y: y0 + y * T, z: Math.cos(o), s: Math.abs(Math.cos(o)) }; };
  if (a.pola === 'garis') for (let y = 0.1; y < 1; y += 0.16) { ctx.beginPath(); ctx.moveTo(-lebar, y * T); ctx.quadraticCurveTo(0, y * T - 0.02, lebar, y * T); ctx.lineWidth = 0.028; ctx.strokeStyle = a.warna2; ctx.stroke(); }
  if (a.pola === 'batik') for (let i = 0; i < 14; i++) for (let j = 0; j < 7; j++) {
    const q = letak((i / 14) * 2 * Math.PI + (j % 2) * 0.22, 0.06 + j * 0.15);
    if (q.z < 0.08) continue;
    ctx.save(); ctx.translate(q.x, q.y); ctx.scale(q.s, 1); ctx.rotate(Math.PI / 4);
    ctx.fillStyle = a.warna2; ctx.fillRect(-0.02, -0.02, 0.04, 0.04); ctx.fillStyle = a.warna3 ?? a.warna; ctx.fillRect(-0.009, -0.009, 0.018, 0.018); ctx.restore();
  }
  if (a.pola === 'kotak') { for (let i = 0; i < 16; i++) { const q = letak((i / 16) * 2 * Math.PI, 0); if (q.z < 0.05) continue; ctx.fillStyle = a.warna2; ctx.globalAlpha = 0.55; ctx.fillRect(q.x - 0.012 * q.s, 0, 0.024 * q.s, T); }
    for (let y = 0.08; y < 1; y += 0.17) ctx.fillRect(-lebar, y * T, lebar * 2, 0.022); ctx.globalAlpha = 1; }
  const tengah = letak(0, 0);
  if (tengah.z > -0.05 && ['kemeja', 'jas', 'jaket', 'batik'].includes(a.jenis)) {
    const x = tengah.x;
    if (a.jenis === 'jas' || a.jenis === 'jaket') { // dalaman berbentuk V
      const w = 0.085 * tengah.s + 0.01;
      ctx.beginPath(); ctx.moveTo(x - w, T * 1.02); ctx.lineTo(x, T * (a.jenis === 'jas' ? 0.42 : 0.1)); ctx.lineTo(x + w, T * 1.02); ctx.closePath();
      ctx.fillStyle = a.dalam ?? '#f4efe4'; ctx.fill(); ctx.lineWidth = g.tebalM * 0.7; ctx.strokeStyle = g.garis; ctx.stroke();
      if (a.dasi) { ctx.beginPath(); ctx.moveTo(x - 0.018 * tengah.s, T * 0.93); ctx.lineTo(x + 0.018 * tengah.s, T * 0.93); ctx.lineTo(x + 0.024 * tengah.s, T * 0.58); ctx.lineTo(x, T * 0.5); ctx.lineTo(x - 0.024 * tengah.s, T * 0.58); ctx.closePath(); ctx.fillStyle = a.dasi; ctx.fill(); ctx.stroke(); }
    }
    ctx.beginPath(); ctx.moveTo(x, a.jenis === 'jas' ? T * 0.42 : T); ctx.lineTo(x, 0); ctx.lineWidth = g.tebalM * 0.6; ctx.strokeStyle = g.garis; ctx.globalAlpha = 0.75; ctx.stroke(); ctx.globalAlpha = 1;
    if (a.jenis !== 'jaket') for (const y of a.jenis === 'jas' ? [0.3, 0.16] : [0.78, 0.6, 0.42, 0.24]) { ctx.beginPath(); ctx.arc(x + 0.014 * tengah.s, y * T, 0.008, 0, 7); ctx.fillStyle = g.garis; ctx.fill(); }
    if (a.jenis === 'kemeja' || a.jenis === 'batik') for (const s of [-1, 1]) { const c = letak(s * 0.5, 0.96); if (c.z < 0) continue; ctx.beginPath(); ctx.moveTo(x, T * 0.97); ctx.lineTo(c.x, T * 1.04); ctx.lineTo(c.x * 0.9 + x * 0.1, T * 0.84); ctx.closePath(); ctx.fillStyle = a.kerah ?? a.warna; ctx.fill(); ctx.lineWidth = g.tebalM * 0.6; ctx.strokeStyle = g.garis; ctx.stroke(); }
  }
  for (const h of kartu.pakaian.hiasan ?? []) {
    const q = letak(h.bujur ?? 0, h.tinggi ?? 0.5); if (q.z < 0.05) continue;
    if (h.jenis === 'kartu') { // tali leher dan kartu nama
      ctx.lineWidth = 0.014; ctx.strokeStyle = h.warna; for (const s of [-1, 1]) { const c = letak(s * 0.6, 1); ctx.beginPath(); ctx.moveTo(c.x, T); ctx.lineTo(q.x, q.y + 0.03); ctx.stroke(); }
      ctx.fillStyle = '#fbf6ea'; ctx.fillRect(q.x - 0.036 * q.s, q.y - 0.06, 0.072 * q.s, 0.09); ctx.lineWidth = g.tebalM * 0.5; ctx.strokeStyle = g.garis; ctx.strokeRect(q.x - 0.036 * q.s, q.y - 0.06, 0.072 * q.s, 0.09);
      ctx.fillStyle = h.warna; ctx.fillRect(q.x - 0.036 * q.s, q.y + 0.012, 0.072 * q.s, 0.018); ctx.fillStyle = g.garis; ctx.beginPath(); ctx.arc(q.x, q.y - 0.014, 0.016 * q.s, 0, 7); ctx.fill();
    } else if (h.jenis === 'saku') { ctx.beginPath(); ctx.roundRect(q.x - 0.04 * q.s, q.y - 0.045, 0.08 * q.s, 0.085, 0.012); ctx.lineWidth = g.tebalM * 0.55; ctx.strokeStyle = g.garis; ctx.globalAlpha = 0.7; ctx.stroke(); ctx.globalAlpha = 1;
    } else if (h.jenis === 'gambar') { ctx.beginPath(); for (let i = 0; i < 10; i++) { const A = (i / 10) * 2 * Math.PI + Math.PI / 2, R = (i % 2 ? 0.5 : 1) * (h.ukuran ?? 0.07); ctx.lineTo(q.x + Math.cos(A) * R * q.s, q.y + Math.sin(A) * R); } ctx.closePath(); ctx.fillStyle = h.warna; ctx.fill();
    } else if (h.jenis === 'celemek') { ctx.beginPath(); ctx.roundRect(q.x - lebar * 0.36 * q.s, -0.1, lebar * 0.72 * q.s, T * 0.78, 0.03); ctx.fillStyle = h.warna; ctx.fill(); ctx.lineWidth = g.tebalM * 0.7; ctx.strokeStyle = g.garis; ctx.stroke(); }
  }
}

function torso(ctx, kartu, r, p, g) {
  const b = kartu.badan, T = r.T, tebal = b.tebal ?? 0.8; // dari samping badan lebih pipih
  const lebar = b.lebar * campur(tebal, 1, Math.abs(Math.cos(p.putar_badan)));
  const condongX = r.leher.x - r.dasar.x - T * Math.sin(r.miring);
  ctx.save(); ctx.translate(r.dasar.x, r.dasar.y); ctx.rotate(-r.miring); ctx.transform(1, 0, condongX / T, 1, 0, 0);
  const a = b.bahu ?? 0.84, pj = b.pinggul ?? 1;
  const bentuk = () => { ctx.beginPath(); ctx.moveTo(-lebar * 0.5 * pj, 0.04);
    ctx.bezierCurveTo(-lebar * 0.56 * pj, T * 0.5, -lebar * 0.52 * a, T * 0.98, -lebar * 0.16, T * 1.0);
    ctx.lineTo(lebar * 0.16, T * 1.0); ctx.bezierCurveTo(lebar * 0.52 * a, T * 0.98, lebar * 0.56 * pj, T * 0.5, lebar * 0.5 * pj, 0.04);
    ctx.quadraticCurveTo(lebar * 0.48 * pj, -0.07, 0, -0.08); ctx.quadraticCurveTo(-lebar * 0.48 * pj, -0.07, -lebar * 0.5 * pj, 0.04); ctx.closePath(); };
  bentuk(); ctx.lineWidth = g.tebalM * 2; ctx.strokeStyle = g.garis; ctx.lineJoin = 'round'; ctx.stroke();
  ctx.fillStyle = kartu.pakaian.atas.warna; ctx.fill();
  ctx.save(); bentuk(); ctx.clip();
  const bw = kartu.pakaian.bawah;
  if (bw.pinggang !== false) { ctx.fillStyle = bw.warna; ctx.fillRect(-1, -0.2, 2, 0.2 + T * 0.06); }
  pola(ctx, kartu, r, p, g, lebar);
  if (bw.pinggang !== false) { ctx.fillStyle = kartu.pakaian.sabuk ?? g.garis; ctx.fillRect(-1, T * 0.045, 2, T * 0.045); }
  const kiri = g.cahaya[0] < 0; ctx.fillStyle = g.bayang; ctx.beginPath(); // bayangan tegas di sisi jauh dari cahaya
  const tx = (v) => (kiri ? v : -v) * lebar;
  ctx.moveTo(tx(0.2), T * 1.1); ctx.quadraticCurveTo(tx(0.36), T * 0.5, tx(0.2), -0.2); ctx.lineTo(tx(1), -0.2); ctx.lineTo(tx(1), T * 1.1); ctx.closePath(); ctx.fill();
  ctx.beginPath(); ctx.ellipse(condongX * 0, T * 1.1, R0(kartu) * 0.95, T * 0.24, 0, 0, 7); ctx.fill(); // bayangan kepala
  ctx.restore(); ctx.restore();
}

function rok(ctx, kartu, r, p, g, d) {
  const bw = kartu.pakaian.bawah, b = kartu.badan; if (!['rok', 'sarung', 'gamis'].includes(bw.jenis)) return;
  const bawah = campur(bw.panjang ?? 0.3, 0.16, d * 0.5), y = r.pinggul, L = b.lebar * 0.5 * (b.pinggul ?? 1), m = bw.mekar ?? 1.25;
  const k = r.kaki.map((q) => q.tapak.x), kiri = Math.min(...k) - 0.07, kanan = Math.max(...k) + 0.07, x = r.dasar.x;
  const dp = keLayar(0, 0, 0.3 * d, p.putar_badan).x;
  const lk = Math.min(x - L * m + dp, kiri), ln = Math.max(x + L * m + dp, kanan);
  ctx.beginPath(); ctx.moveTo(x - L * 0.98, y + 0.05); ctx.bezierCurveTo(x - L * 1.1, y - 0.1, lk, bawah + 0.15, lk, bawah);
  ctx.quadraticCurveTo((lk + ln) / 2, bawah - 0.04, ln, bawah); ctx.bezierCurveTo(ln, bawah + 0.15, x + L * 1.1, y - 0.1, x + L * 0.98, y + 0.05); ctx.closePath();
  ctx.lineWidth = g.tebalM * 2; ctx.strokeStyle = g.garis; ctx.stroke(); ctx.fillStyle = bw.warna; ctx.fill();
  ctx.save(); ctx.clip();
  if (bw.pola === 'kotak') { ctx.fillStyle = bw.warna2; ctx.globalAlpha = 0.6; for (let i = -6; i < 7; i++) ctx.fillRect(x + i * 0.07, bawah - 0.1, 0.018, 1); for (let yy = bawah; yy < y + 0.1; yy += 0.08) ctx.fillRect(x - 1, yy, 2, 0.018); ctx.globalAlpha = 1; }
  ctx.globalAlpha = 0.35; ctx.lineWidth = g.tebalM * 0.7; for (const s of [-0.5, 0.1, 0.6]) { ctx.beginPath(); ctx.moveTo(x + s * L * 0.7, y); ctx.lineTo(campur(lk, ln, (s + 1) / 2), bawah); ctx.stroke(); } ctx.globalAlpha = 1;
  ctx.restore();
}

/** Gambar satu tokoh lengkap. Mengembalikan rangka untuk kontak dan kamera. */
export function gambarTokoh(ctx, kartu, p, gaya) {
  const r = rangka(kartu, p), R = r.R, d = jepit(p.duduk ?? 0);
  const g = { ...gaya, tebalM: gaya.tebal * R * 0.5, kulit: kartu.warna.kulit, garisKulit: kartu.warna.garisKulit, rambut: kartu.warna.rambut, fitur: gaya.fitur ?? gaya.garis };
  const depan = Math.cos(lipat(p.putar_badan)) >= 0;
  const urut = [0, 1].sort((a, b) => (b ? -1 : 1) * Math.sin(p.putar_badan) - (a ? -1 : 1) * Math.sin(p.putar_badan));
  const jauh = [0, 1].filter((i) => { const s = i ? 1 : -1; return -s * Math.sin(p.putar_badan) * 0.5 + r.tangan[i].z < -0.1; });
  const kepala = () => {
    ctx.save(); ctx.translate(r.kepala.x, r.kepala.y); ctx.rotate(-(p.miring_kepala ?? 0) - r.miring * 0.6); ctx.scale(R, R);
    gambarKepala(ctx, kartu, p, { putar: p.putar_kepala, angguk: p.angguk ?? 0, susul: p.susul ?? 0 }, g); ctx.restore();
  };
  const belakang = kartu.kepala.rambut.panjang;
  const rambutBelakang = () => { if (!belakang) return; const L = belakang.panjang * R, w = belakang.lebar * R, s = (p.susul ?? 0) * 0.25 * R;
    const q = r.kepala, c = Math.sin(p.putar_kepala) * -0.28 * R;
    kurva(ctx, [{ x: q.x - w, y: q.y + R * 0.3 }, { x: q.x + w, y: q.y + R * 0.3 }, { x: q.x + w * 1.05 + c + s * 0.6, y: q.y - L * 0.6 }, { x: q.x + w * 0.5 + c + s, y: q.y - L }, { x: q.x - w * 0.5 + c + s, y: q.y - L }, { x: q.x - w * 1.05 + c + s * 0.6, y: q.y - L * 0.6 }], true);
    ctx.lineWidth = g.tebal * R; ctx.strokeStyle = g.garis; ctx.stroke(); ctx.fillStyle = belakang.warna ?? g.rambut; ctx.fill(); };
  const kepalaDepan = Math.cos(lipat(p.putar_kepala)) > -0.1;

  if (kepalaDepan) rambutBelakang();
  for (const i of jauh) lengan(ctx, kartu, r, i, p, g);
  for (const i of urut) if (!(d > 0.5 && depan)) kakiSatu(ctx, kartu, r, i, p, g, d);
  if (!(d > 0.5 && depan)) rok(ctx, kartu, r, p, g, d);
  torso(ctx, kartu, r, p, g);
  if (d > 0.5 && depan) { for (const i of urut) kakiSatu(ctx, kartu, r, i, p, g, d); rok(ctx, kartu, r, p, g, d); }
  const dekat = [0, 1].filter((i) => !jauh.includes(i)), atasKepala = dekat.filter((i) => r.tangan[i].y > r.leher.y - 0.02);
  for (const i of dekat) if (!atasKepala.includes(i)) lengan(ctx, kartu, r, i, p, g);
  kepala();
  if (!kepalaDepan) rambutBelakang();
  for (const i of atasKepala) lengan(ctx, kartu, r, i, p, g);
  return r;
}
