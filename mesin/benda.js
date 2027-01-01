// Benda kecil bergambar 2D yang bisa dipegang. Digambar dengan garis yang sama dengan tokoh agar menyatu.
import { halus, jepit } from './waktu.js';

const garis = (c, g, isi) => { c.lineWidth = 0.014; c.strokeStyle = g.garis; c.lineJoin = c.lineCap = 'round'; c.stroke(); if (isi) { c.fillStyle = isi; c.fill(); } };
const kotak = (c, x, y, w, h, r = 0.01) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
/** nama: [lebar, tinggi, gambar(ctx, gaya, isi)]; titik (0, 0) di tengah bawah, y ke atas, meter. */
export const BENDA = {
  gelas: [0.16, 0.2, (c, g, i) => { c.beginPath(); c.moveTo(-0.045, 0.01); c.lineTo(-0.055, 0.14); c.lineTo(0.055, 0.14); c.lineTo(0.045, 0.01); c.closePath(); garis(c, g, 'rgba(235,245,240,.9)'); c.beginPath(); c.moveTo(-0.044, 0.018); c.lineTo(-0.051, 0.105); c.lineTo(0.051, 0.105); c.lineTo(0.044, 0.018); c.closePath(); c.fillStyle = i.warna ?? '#8a4a24'; c.fill(); }],
  cangkir: [0.2, 0.16, (c, g, i) => { c.beginPath(); c.arc(0.06, 0.06, 0.03, 0, 7); garis(c, g); kotak(c, -0.055, 0.01, 0.11, 0.1, 0.025); garis(c, g, i.warna ?? '#f3ead8'); }],
  ponsel: [0.12, 0.2, (c, g, i) => { kotak(c, -0.042, 0.01, 0.084, 0.165, 0.014); garis(c, g, '#2c3440'); kotak(c, -0.032, 0.026, 0.064, 0.132, 0.006); c.fillStyle = i.warna ?? '#8fd3e8'; c.fill(); }],
  kertas: [0.24, 0.3, (c, g, i) => { c.save(); c.rotate(0.06); kotak(c, -0.09, 0.01, 0.18, 0.25, 0.006); garis(c, g, i.warna ?? '#fbf6e8'); c.strokeStyle = '#8c7f78'; c.lineWidth = 0.007; for (let y = 0.06; y < 0.22; y += 0.035) { c.beginPath(); c.moveTo(-0.065, y); c.lineTo(y > 0.18 ? 0.02 : 0.065, y); c.stroke(); } c.restore(); }],
  amplop: [0.26, 0.2, (c, g, i) => { kotak(c, -0.11, 0.01, 0.22, 0.15, 0.008); garis(c, g, i.warna ?? '#e9c48b'); c.beginPath(); c.moveTo(-0.11, 0.155); c.lineTo(0, 0.07); c.lineTo(0.11, 0.155); garis(c, g); }],
  buku: [0.26, 0.28, (c, g, i) => { kotak(c, -0.095, 0.01, 0.19, 0.24, 0.012); garis(c, g, i.warna ?? '#c7512f'); c.fillStyle = '#f7ecd2'; c.fillRect(-0.055, 0.14, 0.11, 0.06); c.fillStyle = g.garis; c.globalAlpha = 0.25; c.fillRect(-0.095, 0.012, 0.022, 0.236); c.globalAlpha = 1; }],
  tas: [0.42, 0.44, (c, g, i) => { c.beginPath(); c.arc(0, 0.27, 0.07, 0, Math.PI); garis(c, g); kotak(c, -0.16, 0.01, 0.32, 0.29, 0.06); garis(c, g, i.warna ?? '#3f6b8c'); kotak(c, -0.11, 0.03, 0.22, 0.12, 0.03); garis(c, g, i.warna2 ?? '#34597a'); }],
  kantong: [0.32, 0.36, (c, g, i) => { c.beginPath(); c.arc(0, 0.24, 0.055, 0, Math.PI); garis(c, g); c.beginPath(); c.moveTo(-0.11, 0.25); c.quadraticCurveTo(-0.15, 0.04, -0.09, 0.01); c.lineTo(0.09, 0.01); c.quadraticCurveTo(0.15, 0.04, 0.11, 0.25); c.closePath(); garis(c, g, i.warna ?? '#e5533d'); }],
  piring: [0.34, 0.14, (c, g, i) => { c.beginPath(); c.ellipse(0, 0.03, 0.14, 0.024, 0, 0, 7); garis(c, g, '#fbf6ea'); c.beginPath(); c.ellipse(0, 0.055, 0.085, 0.04, 0, 0, 7); garis(c, g, i.warna ?? '#e9b44c'); }],
  uang: [0.26, 0.16, (c, g, i) => { c.save(); c.rotate(-0.08); kotak(c, -0.1, 0.015, 0.2, 0.1, 0.006); garis(c, g, i.warna ?? '#e07a8b'); c.beginPath(); c.arc(0, 0.065, 0.026, 0, 7); c.fillStyle = '#fbe9dc'; c.fill(); c.restore(); }],
  bola: [0.3, 0.3, (c, g, i) => { c.beginPath(); c.arc(0, 0.12, 0.11, 0, 7); garis(c, g, i.warna ?? '#f2a541'); c.beginPath(); c.arc(0.05, 0.12, 0.11, 2.2, 4.1); garis(c, g); }],
  bunga: [0.24, 0.42, (c, g, i) => { c.beginPath(); c.moveTo(0, 0.01); c.quadraticCurveTo(0.02, 0.15, 0, 0.27); c.lineWidth = 0.02; c.strokeStyle = '#3d7a4a'; c.stroke(); for (let k = 0; k < 5; k++) { const a = k * 1.257; c.beginPath(); c.arc(Math.cos(a) * 0.045, 0.3 + Math.sin(a) * 0.045, 0.035, 0, 7); garis(c, g, i.warna ?? '#e4572e'); } c.beginPath(); c.arc(0, 0.3, 0.028, 0, 7); c.fillStyle = '#f6d365'; c.fill(); }],
  kunci: [0.2, 0.12, (c, g, i) => { c.beginPath(); c.arc(-0.05, 0.05, 0.03, 0, 7); c.moveTo(-0.02, 0.05); c.lineTo(0.07, 0.05); c.lineTo(0.07, 0.025); c.lineWidth = 0.032; c.strokeStyle = g.garis; c.stroke(); c.lineWidth = 0.014; c.strokeStyle = i.warna ?? '#e0b04a'; c.stroke(); }],
  kotak: [0.44, 0.38, (c, g, i) => { kotak(c, -0.17, 0.01, 0.34, 0.27, 0.01); garis(c, g, i.warna ?? '#c99a62'); c.fillStyle = i.pita ?? '#e8d6ae'; c.fillRect(-0.03, 0.015, 0.06, 0.26); }],
};

/** Riwayat letak benda: berpindah antara titik set dan tangan tokoh. */
export class RiwayatBenda {
  constructor(data, dunia) {
    this.data = data; this.dunia = dunia; this.asal = data.di; this.tahap = [{ t: -99, titik: data.di, pegang: data.dipegang }];
  }
  pindah(t, tujuan) { this.tahap.push({ t, ...tujuan }); this.tahap.sort((a, b) => a.t - b.t); }
  diTahap(h, t) { return h.pegang ? this.dunia.tangan(h.pegang, h.sisi ?? 'kanan', t) : this.dunia.letak(h.titik, t); }
  letak(t) {
    let i = this.tahap.length - 1; while (i > 0 && this.tahap[i].t > t) i--;
    const b = this.diTahap(this.tahap[i], t); if (!i) return b;
    const u = halus((t - this.tahap[i].t) / 0.14), a = u < 1 ? this.diTahap(this.tahap[i - 1], t) : null;
    return a && b ? { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u, z: a.z + (b.z - a.z) * u, pegang: b.pegang } : b;
  }
  get dipegang() { return (t) => { const h = this.tahap.filter((x) => x.t <= t).at(-1); return jepit(h?.pegang ? 1 : 0); }; }
}
