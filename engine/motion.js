// Mesin gerak: kejadian bermakna ("nengok ke Sari") menjadi pose pada waktu t. Semua berupa fungsi waktu.
import { GIGIT } from './benda.js';
import { acak, derau, derajat, gunduk, halus, jepit, lipat, pegas, saluran } from './waktu.js';
import { keLayar } from './badan.js';

const MUTU = { biasa: [1, null], lembut: [1.35, 0.08], berat: [1.6, 0.05], ragu: [1.9, 0], tersentak: [0.45, 0.75], pegas: [1, 0.9] };
const WAJAH = { kelopak: 1, senyum: 0, alis: 0, alis_miring: 0, alis_beda: 0, belalak: 0, sipit: 0, pipi: 0, keringat: 0, gelombang: 0, mulut_miring: 0, lebar: 1, buka: 0, bulat: 0, tatap_y: 0 };
/** Gerak tangan saat bicara: tambahan dari tangan yang menggantung, dalam panjang lengan. */
const ISYARAT = [
  { lama: 1.15, kanan: { atas: 0.66, depan: 0.5, samping: 0.3 } }, // telapak terbuka
  { lama: 1.3, kanan: { atas: 0.56, depan: 0.45, samping: 0.26 }, kiri: { atas: 0.56, depan: 0.45, samping: 0.26 } }, // kedua tangan
  { lama: 0.8, kanan: { atas: 0.5, depan: 0.62, samping: 0.08 } }, // ketukan ke depan
  { lama: 1.3, kanan: { atas: 0.84, depan: 0.34, samping: -0.3 } }, // tangan ke dada
  { lama: 1.1, kanan: { atas: 0.5, depan: 0.16, samping: 0.62 } }, // menyapu ke samping
];
/** Tanggapan kecil pendengar menurut perasaannya: [saluran, mulai, lama, besar]. */
const SIMAK = {
  terima: [[['angguk', 0, 0.36, -0.17], ['angguk', 0.34, 0.34, -0.1]], [['angguk', 0, 0.45, -0.15], ['alis', 0, 0.8, 0.3]], [['miring_kepala', 0, 1.1, 0.11], ['alis', 0.05, 0.9, 0.35]]],
  ragu: [[['miring_kepala', 0, 1.3, 0.17], ['alis_beda', 0, 1.3, 0.6]], [['condong', 0, 1.2, 0.13], ['sipit', 0.05, 1.1, 0.3]], [['miring_kepala', 0, 1.2, -0.15], ['alis', 0, 1.0, -0.3]]],
  tolak: [[['kepala', 0, 0.32, 0.16], ['kepala', 0.26, 0.34, -0.15], ['alis', 0, 1.0, -0.35]], [['condong', 0, 1.1, -0.12], ['alis', 0, 1.1, -0.4]], [['miring_kepala', 0, 1.2, 0.13], ['sipit', 0, 1.1, 0.35]]],
  cemas: [[['condong', 0, 1.0, -0.13], ['belalak', 0, 0.9, 0.4]], [['angguk', 0, 0.3, -0.12], ['angguk', 0.24, 0.3, -0.12], ['angguk', 0.48, 0.3, -0.09]], [['gepeng', 0, 0.8, 0.05], ['alis', 0, 1.0, 0.5]]],
};
const RASA = { bingung: 'ragu', curiga: 'ragu', sinis: 'ragu', datar: 'ragu', marah: 'tolak', kesal: 'tolak', kaget: 'cemas', takut: 'cemas', panik: 'cemas', gugup: 'cemas', malu: 'cemas' };
const BATAS = { angguk: 0.75, miring_kepala: 0.6, miring_badan: 1.5, condong: 0.9, jongkok: 1, gepeng: 0.35 };

export class Pelaku {
  /** data: {nama, letak:[x,y,z], hadap, kejadian, emosi, duduk}. dunia: {letak(nama, t), titik, emosi, seed}. */
  constructor(kartu, data, dunia) {
    this.kartu = kartu; this.nama = data.nama; this.dunia = dunia; this.seed = `${dunia.seed}/${data.nama}`;
    this.g = { cepat: 1, lentur: 0.3, ancang: 0.08, berat: 0.5, gelisah: 0.5, bungkuk: 0, ...kartu.gerak };
    this.muncul = data.muncul ?? -Infinity; this.hilang = Infinity; this.denyut = []; this.jalan = []; this.kedip = []; this.peringatan = [];
    const L = (this.L = kartu.badan.lengan * 2), diam = { samping: 0.012 / L, atas: -0.93, depan: 0.1 };
    this.diam = diam;
    const awal = { hadap: derajat(data.hadap ?? 0), kepala: 0, tatap: 0, angguk: 0, miring_kepala: 0, miring_badan: 0, condong: this.g.bungkuk, duduk: data.duduk ? 1 : 0,
      tinggi_duduk: data.duduk?.tinggi ?? 0.46, gepeng: 0, naik: 0, jongkok: 0, geser: 0, tunjuk_kiri: 0, tunjuk_kanan: 0 };
    for (const s of ['kiri', 'kanan']) for (const k of ['samping', 'atas', 'depan']) awal[`tangan_${s}_${k}`] = diam[k];
    for (const [k, v] of Object.entries(WAJAH)) awal[k] = v;
    this.kunci = Object.fromEntries(Object.entries(awal).map(([k, v]) => [k, [{ t: -99, v }]]));
    this.kunci.kepala[0].v = (t) => this.nilai('hadap', t); // kepala dan mata bernilai sudut dunia
    this.kunci.tatap[0].v = (t) => this.nilai('kepala', t);
    this.ruas = [{ t: -99, lama: 0, dari: data.letak, ke: data.letak }];
    this.dudukDi = !!data.duduk; this.hadapKursi = derajat(data.hadap ?? 0);
    if (data.emosi) this.emosi(data.emosi, -5);
    for (const e of [...(data.kejadian ?? [])].sort((a, b) => a.t - b.t)) this.terapkan(e);
    for (const k of Object.values(this.kunci)) k.sort((a, b) => a.t - b.t);
    this.ucapan = data.ucapan ?? []; // [{t, buka, bulat}]
    this.tekanan = data.tekanan ?? []; // waktu suku kata yang menonjol
    this.isyaratBicara();
    const sengaja = [...this.kedip]; // kedip santai tidak serempak antar tokoh, dan tidak menempel pada kedip yang bermakna
    for (let i = 0; i < 80; i++) { const t = i * 3.6 + acak(this.seed, 'kedip', i) * 2.6; if (!sengaja.some((b) => Math.abs(b - t) < 0.9)) this.kedip.push(t); }
  }

  /** Tangan bebas ikut bicara di kata yang ditekan; tangan yang memegang, menunjuk, atau sedang bergerak tidak diganggu. */
  isyaratBicara() {
    const ujung = { kiri: -9, kanan: -9 }; let lalu = -1;
    const bebas = (s, t, lama) => t >= ujung[s] - 0.3 && this.nilai(`tangan_${s}_atas`, t) < -0.6 && !['atas', 'samping', 'depan'].some((x) => this.kunci[`tangan_${s}_${x}`].some((q) => q.t > t - 0.7 && q.t < t + lama + 0.1 && q.t > 0));
    for (const [i, t] of this.tekanan.entries()) {
      const r = acak(this.seed, 'tekan', i);
      this.denyut.push({ k: 'angguk', t: t - 0.08, lama: 0.34, v: -0.06 - 0.07 * r }, { k: 'miring_kepala', t: t - 0.1, lama: 0.9, v: (acak(this.seed, 'miring', i) - 0.5) * 0.16 }, { k: 'condong', t: t - 0.1, lama: 0.8, v: 0.03 + 0.05 * r });
      if (r > 0.8 + this.g.gelisah * 0.2) continue; // kadang tangan istirahat; orang gelisah lebih jarang diam
      let n = Math.floor(acak(this.seed, 'isyarat', i) * ISYARAT.length); if (n === lalu) n = (n + 1) % ISYARAT.length;
      const q = ISYARAT[n], utama = acak(this.seed, 'sisi', i) < 0.62 ? 'kanan' : 'kiri', lain = utama === 'kanan' ? 'kiri' : 'kanan', besar = 0.82 + 0.3 * acak(this.seed, 'besar', i), lama = q.lama / this.g.cepat ** 0.5;
      const pakai = q.kiri ? DUA.filter((s) => bebas(s, t, lama)) : [[utama, lain].find((s) => bebas(s, t, lama))].filter(Boolean);
      for (const s of pakai) { for (const [x, v] of Object.entries(q.kanan)) this.denyut.push({ k: `tangan_${s}_${x}`, t: t - 0.3 * lama, lama, v: v * besar }); ujung[s] = t + 0.7 * lama; }
      if (pakai.length) lalu = n;
    }
  }
  /** Ada di panggung; tokoh yang belum masuk atau sudah keluar tidak digambar. */
  ada(t) { return t >= this.muncul && t <= this.hilang; }

  opsi(k) {
    const { cepat, lentur, ancang, berat } = this.g;
    if (k === 'hadap') return { lama: 0.75 / cepat, lentur: lentur * 0.4, ancang: ancang * 0.5, sudut: true };
    if (k === 'kepala') return { lama: 0.48 / cepat, lentur: lentur * 0.75, ancang, sudut: true };
    if (k === 'tatap') return { lama: 0.16, lentur: 0, sudut: true };
    if (k.startsWith('tangan')) return { lama: 0.5 / cepat, lentur, ancang: ancang * 1.3 };
    if (k in WAJAH) return { lama: 0.26 / cepat, lentur: lentur * 0.5 };
    return { lama: (0.5 + berat * 0.25) / cepat, lentur: lentur * 0.7, ancang };
  }
  nilai(k, t) { return saluran(this.kunci[k], t, this.opsi(k)); }
  pasang(k, t, v, lain = {}) { (this.kunci[k] ??= [{ t: -99, v: 0 }]).push({ t, v, ...lain }); }
  /** Tangan yang satunya sedang memegang benda. */
  pegangLain(e) { return e.tangan === 'kiri' || e.tangan === 'tanpa'; }
  tangan(s, t, p, lain) { if (s === 'tanpa') return; for (const k of ['samping', 'atas', 'depan']) if (p[k] !== undefined) this.pasang(`tangan_${s}_${k}`, t, p[k], lain); }

  letak(t) {
    let i = this.ruas.length - 1; while (i > 0 && this.ruas[i].t > t) i--;
    const r = this.ruas[i], u = r.lama ? halus((t - r.t) / r.lama) : 1;
    const y = r.dari[1] + (r.ke[1] - r.dari[1]) * u;
    if (r.jalur) { const q = titikJalur(r.jalur, u); return { x: q.x, y, z: q.z, arah: q.arah, ruas: r, u }; }
    return { x: r.dari[0] + (r.ke[0] - r.dari[0]) * u, y, z: r.dari[2] + (r.ke[2] - r.dari[2]) * u, ruas: r, u };
  }
  sudutKe(nama, t) {
    const p = this.letak(t), q = this.dunia.letak(nama, t, this.nama);
    return q ? Math.atan2(q.x - p.x, q.z - p.z) : this.nilai('hadap', t);
  }
  /** Arah tujuan sebagai {sudut: fungsi waktu, angguk}. */
  arah(ke, t0) {
    const h0 = this.nilai('hadap', t0), d = derajat;
    const tetap = { kiri: -62, kanan: 62 }[ke];
    if (tetap !== undefined) { return { sudut: () => h0 + d(tetap), angguk: 0 }; } // kiri dan kanan menurut penonton saat tokoh menghadapnya
    if (ke === 'atas' || ke === 'bawah') return { sudut: () => h0, angguk: ke === 'atas' ? 0.42 : -0.42 };
    if (ke === 'depan') return { sudut: (t) => this.nilai('hadap', t), angguk: 0 };
    const q = this.dunia.letak(ke, t0, this.nama), p = this.letak(t0);
    if (!q) this.peringatan.push(`${this.nama}: sasaran "${ke}" tidak ditemukan`);
    const jauh = q ? Math.hypot(q.x - p.x, q.z - p.z) : 1, mata = this.kartu.badan.kaki + this.kartu.badan.tinggi + this.kartu.kepala.jari;
    return { sudut: (t) => this.sudutKe(ke, t), angguk: q ? jepit(Math.atan2(q.y - mata - p.y, Math.max(0.5, jauh)) * 0.7, -0.5, 0.5) : 0 };
  }
  nengok(ke, t, lain = {}) {
    const a = this.arah(ke, t), beda = Math.abs(lipat(a.sudut(t) - this.nilai('kepala', t)));
    const batas = (q) => { const h = this.nilai('hadap', q); return h + jepit(lipat(a.sudut(q) - h), -1.35, 1.35); };
    const lama = (0.34 + 0.2 * (beda / 1.5)) / this.g.cepat;
    this.pasang('tatap', t, a.sudut, lain.mata);
    this.pasang('kepala', t + 0.07, batas, { lama, ...lain });
    this.pasang('angguk', t + 0.07, a.angguk, { lama });
    if (beda > 0.35) this.kedip.push(t + 0.03);
    const perlu = lipat(a.sudut(t) - this.nilai('hadap', t));
    if (this.nilai('duduk', t) > 0.5) { const k = this.hadapKursi ?? 0, mau = k + jepit(lipat(a.sudut(t) - k) * 0.4, -0.5, 0.5); if (Math.abs(perlu) > 0.95) this.pasang('hadap', t + 0.16, mau); return; } // pinggul tetap di kursi; hanya bahu yang ikut sedikit
    if (Math.abs(perlu) > 0.95) this.pasang('hadap', t + 0.16, this.nilai('hadap', t) + perlu - Math.sign(perlu) * 0.5);
  }
  emosi(nama, t) {
    const e = this.dunia.emosi[nama]; if (!e) { this.peringatan.push(`${this.nama}: emosi "${nama}" tidak ada`); return; }
    for (const k of Object.keys(WAJAH)) if (!['buka', 'bulat'].includes(k)) this.pasang(k, t, e.wajah[k] ?? WAJAH[k]);
    for (const k of ['buka', 'bulat']) { const v = e.wajah[k] ?? 0; this.pasang(k, t, v); if (v && nama !== 'tawa') this.pasang(k, t + 0.9, 0); }
    for (const k of ['condong', 'miring_kepala']) this.pasang(k, t + 0.06, (e.tubuh?.[k] ?? 0) + (k === 'condong' ? this.g.bungkuk : 0));
    if (e.tubuh?.angguk) this.pasang('angguk', t + 0.06, e.tubuh.angguk);
  }

  terapkan(e) {
    const { t } = e, k = e.lakukan;
    if (k && typeof k === 'object') return this.rangkaian(k, t);
    const f = AKSI[k];
    if (!f) { this.peringatan.push(`${this.nama}: aksi "${k}" tidak dikenal`); return; }
    f.call(this, e, t);
  }
  /** Gerak bebas dari bagian tubuh. Sudut dalam derajat, tangan dalam panjang lengan, jarak dalam meter. */
  rangkaian(r, t0) {
    const peta = { kepala: { putar: 'kepala', angkat: 'angguk', miring: 'miring_kepala' }, badan: { putar: 'hadap', miring: 'miring_badan', condong: 'condong', naik: 'naik', jongkok: 'jongkok', geser: 'geser', gepeng: 'gepeng' } };
    const sudut = ['angguk', 'miring_kepala', 'miring_badan', 'condong'];
    const dipakai = new Map(); let t = t0, akhir = t0;
    for (const l of r.langkah ?? []) {
      t += l.sesudah ?? 0;
      const [kali, lentur] = MUTU[l.kualitas] ?? MUTU.biasa, lain = { lama: (l.lama ?? 0.45) * kali, ...(lentur === null ? {} : { lentur }) };
      akhir = Math.max(akhir, t + lain.lama);
      const taruh = (k, v) => { if (!dipakai.has(k)) dipakai.set(k, this.kunci[k]?.at(-1).v ?? 0); this.pasang(k, t, v, lain); };
      for (const [bagian, isi] of Object.entries(peta)) for (const [n, k] of Object.entries(isi)) {
        const v = l[bagian]?.[n]; if (v === undefined) continue;
        if (k === 'kepala') { taruh(k, (q) => this.nilai('hadap', q) + derajat(v)); taruh('tatap', (q) => this.nilai('kepala', q)); } else if (k === 'hadap') taruh(k, this.nilai('hadap', t) + derajat(v));
        else taruh(k, sudut.includes(k) ? derajat(v) : v);
      }
      for (const s of ['kiri', 'kanan']) for (const [n, v] of Object.entries(l[`tangan_${s}`] ?? {})) if (`tangan_${s}_${n}` in this.kunci) taruh(`tangan_${s}_${n}`, v);
      for (const [n, v] of Object.entries(l.wajah ?? {})) if (n in WAJAH) taruh(n, v);
    }
    if (r.kembali !== false) for (const [k, v] of dipakai) if (k !== 'hadap') this.pasang(k, akhir + (r.tahan ?? 0.25), v);
  }

  mulut(t) { // bentuk mulut dari ucapan: interpolasi halus antar bunyi
    const u = this.ucapan; if (!u.length || t < u[0].t - 0.1 || t > u.at(-1).t + 0.15) return null;
    let a = 0, b = u.length - 1; while (b - a > 1) { const m = (a + b) >> 1; u[m].t <= t ? (a = m) : (b = m); }
    const s = halus((t - u[a].t) / Math.max(0.02, u[b].t - u[a].t));
    return { buka: u[a].buka + (u[b].buka - u[a].buka) * s, bulat: u[a].bulat + (u[b].bulat - u[a].bulat) * s };
  }

  /** Pose lengkap pada waktu t, dilihat dari kamera di titik kam {x, z}. */
  pose(t, kam, curang = 0.5) {
    const p = {}; const L = this.L, g = this.g;
    for (const k of Object.keys(this.kunci)) p[k] = this.nilai(k, t);
    for (const d of this.denyut) p[d.k] = (p[d.k] ?? 0) + d.v * gunduk(t - d.t, d.lama);
    const q = this.letak(t), arahKam = Math.atan2(kam.x - q.x, kam.z - q.z);
    const lihat = (h) => { const y = lipat(h - arahKam); return y - curang * Math.sin(y); }; // tokoh sedikit dibuka ke kamera, seperti di panggung
    p.putar_badan = lihat(p.hadap);
    p.putar_kepala = lihat(p.kepala) + derau(t * 0.45, this.seed + 'kx') * 0.035;
    p.tatap_x = jepit(Math.sin(lipat(p.tatap - p.kepala)) * 1.25 + (p.lirik ?? 0), -1, 1);
    p.susul = jepit(-(lihat(p.kepala) - lihat(saluran(this.kunci.kepala, t - 0.1, this.opsi('kepala')))) * 2.2, -1, 1);
    p.angguk += derau(t * 0.5, this.seed + 'ky') * 0.02;
    p.miring_kepala += derau(t * 0.35, this.seed + 'kr') * 0.025 + p.miring_badan * -0.25;
    p.napas = Math.sin((t / (3.4 - g.gelisah * 0.6) + acak(this.seed)) * 2 * Math.PI);
    const tumpu = derau(t / (5 - g.gelisah * 2), this.seed + 'tumpu'); // berat badan pindah kaki
    if (!p.duduk || p.duduk < 0.1) { p.geser += tumpu * 0.018; p.miring_badan += tumpu * 0.018; }
    p.kedip = 0; for (const b of this.kedip) p.kedip = Math.max(p.kedip, gunduk(t - b, 0.19) ** 0.7);
    const m = this.mulut(t); if (m) { p.buka = Math.max(p.buka * 0.3, m.buka); p.bulat = m.bulat; if (p.sipit > 0.8 && p.buka < 0.1) p.sipit = 1; }

    const kaki = [{ x: 0, y: 0 }, { x: 0, y: 0 }], r = q.ruas; // langkah: telapak yang menapak diam di lantai
    if (r.langkah && t > r.t && t < r.t + r.lama) {
      const s = q.u * r.jarak, c = 0.3 + s / (2 * r.langkah), arah = lipat((q.arah ?? Math.atan2(r.ke[0] - r.dari[0], r.ke[2] - r.dari[2])) - arahKam);
      const tepi = jepit(Math.min(s, r.jarak - s) / (r.langkah * 0.5));
      for (const i of [0, 1]) {
        const ci = c + i * 0.5, n = Math.floor(ci), f = ci - n, ayun = jepit((f - 0.6) / 0.4);
        const rel = (n + 0.3 + halus(ayun) - ci) * 2 * r.langkah, l = keLayar(0, 0, rel, arah);
        kaki[i] = { x: l.x, y: Math.sin(Math.PI * ayun) * 0.085 * (i && s < r.langkah ? tepi : 1) * Math.max(tepi, 0.15) + Math.max(0, l.y) * 0.5, rel, menapak: ayun === 0 };
      }
      const fase = 2 * Math.PI * c, a = 0.5 * tepi;
      if (p.tangan_kiri_atas < -0.6) p.tangan_kiri_depan += Math.sin(fase) * a; if (p.tangan_kanan_atas < -0.6) p.tangan_kanan_depan -= Math.sin(fase) * a;
      p.naik += Math.abs(Math.sin(fase)) * 0.028 * tepi; p.miring_badan += Math.sin(fase) * 0.03 * tepi; p.condong += 0.07 * tepi;
      kaki.forEach((k) => { k.y = Math.max(0, k.y - Math.abs(Math.sin(fase)) * 0.028 * tepi); });
    }
    p.kaki_kiri = kaki[0]; p.kaki_kanan = kaki[1];
    for (const [k, b] of Object.entries(BATAS)) p[k] = jepit(p[k], k === 'gepeng' || k === 'jongkok' ? (k === 'jongkok' ? 0 : -b) : -b, b);
    p.naik = Math.max(0, p.naik);
    for (const s of ['kiri', 'kanan']) p[`tangan_${s}`] = { samping: p[`tangan_${s}_samping`] * L, atas: p[`tangan_${s}_atas`] * L, depan: p[`tangan_${s}_depan`] * L };
    p.letak = q; p.arahKam = arahKam;
    return p;
  }
}

/** Titik pada jalur berbelok di bagian u (0-1), dengan arah yang dihaluskan di tikungan. */
function titikJalur(J, u) {
  const P = (v) => { const ruas = J.slice(1).map((b, i) => Math.hypot(b[0] - J[i][0], b[1] - J[i][1])), total = ruas.reduce((a, b) => a + b, 0); let s = jepit(v) * total, i = 0; while (i < ruas.length - 1 && s > ruas[i]) s -= ruas[i++]; const k = ruas[i] ? s / ruas[i] : 0; return [J[i][0] + (J[i + 1][0] - J[i][0]) * k, J[i][1] + (J[i + 1][1] - J[i][1]) * k]; };
  const h = 0.035, r = [0, 0]; for (const d of [-1, -0.5, 0, 0.5, 1]) { const q = P(u + d * h * Math.min(1, u / h, (1 - u) / h)); r[0] += q[0] / 5; r[1] += q[1] / 5; }
  const a = P(u - 0.04), b = P(u + 0.04); return { x: r[0], z: r[1], arah: Math.atan2(b[0] - a[0], b[1] - a[1]) };
}

const DUA = ['kiri', 'kanan'];
const AKSI = {
  /** Tanggapan pendengar; ditulis mesin, bukan agen. */
  _simak(e, t) { const D = SIMAK[RASA[e.rasa] ?? 'terima'], r = acak(this.seed, 'simak', Math.round(t * 100)); for (const [k, m, lama, v] of D[Math.floor(r * D.length)]) this.denyut.push({ k, t: t + m, lama, v }); },
  nengok(e, t) { this.nengok(e.ke, t); },
  lirik(e, t) { const a = this.arah(e.ke, t); this.pasang('tatap', t, a.sudut); this.pasang('tatap_y', t, jepit(a.angguk * 2, -1, 1)); this.pasang('tatap_y', t + 1.2, 0); },
  hadap(e, t) { this.nengok(e.ke, t); if (this.nilai('duduk', t) > 0.5) return; const s = this.arah(e.ke, t).sudut(t); this.pasang('hadap', t + 0.14, s); },
  jalan(e, t) {
    const p = this.letak(t), q = this.dunia.letak(e.ke, t, this.nama); if (!q) return this.peringatan.push(`${this.nama}: tujuan jalan "${e.ke}" tidak ada`);
    if (this.nilai('duduk', t) > 0.5) { AKSI.berdiri.call(this, e, t); t += 0.45; }
    let dx = q.x - p.x, dz = q.z - p.z, j = Math.hypot(dx, dz);
    if (q.tokoh) { const sisa = Math.max(0, j - 1); dx *= sisa / (j || 1); dz *= sisa / (j || 1); j = sisa; } // berhenti di depan orangnya
    const orang = this.dunia.orang?.(this.nama, t) ?? [], sesak = !q.tokoh && e.ke !== 'luar' && orang.some((o) => Math.hypot(o[0] - q.x, o[1] - q.z) < 0.85); // titiknya sudah didekati orang: berdiri di sebelahnya
    if (sesak && !this.dunia.sasaran?.(e.ke) && this.dunia.titik?.[e.ke]?.jenis === 'berdiri') { const s = this.dunia.pijakan([p.x, p.z], [q.x, q.z], 1.1, orang); if (s) { dx = s[0] - p.x; dz = s[1] - p.z; j = Math.hypot(dx, dz); } }
    const raih = !q.tokoh && this.dunia.sasaran?.(e.ke); // meja atau benda: berhenti di tempat yang bisa menjangkaunya
    if (raih) { const s = this.dunia.pijakan([p.x, p.z], [q.x, q.z], this.L + 0.4, orang); if (!s) return this.peringatan.push(`${this.nama}: tidak ada tempat berdiri di dekat ${e.ke} pada detik ${t.toFixed(1)}; taruh bendanya di titik lain`); dx = s[0] - p.x; dz = s[1] - p.z; j = Math.hypot(dx, dz); }
    const jalur = this.dunia.rute?.([p.x, p.z], [p.x + dx, p.z + dz]); if (jalur?.length > 2) j = jalur.slice(1).reduce((n, a, i) => n + Math.hypot(a[0] - jalur[i][0], a[1] - jalur[i][1]), 0);
    if (j < 0.05) { if (e.ke === 'luar') this.hilang = t; return; }
    const kecepatan = 1.0 * this.g.cepat * (e.cepat ?? 1), lama = e.lama ?? Math.max(0.5, (j / kecepatan) * 1.25);
    const pj = 0.46 * (this.kartu.badan.kaki / 0.6) * Math.sqrt(e.cepat ?? 1), n = Math.max(1, Math.round(j / pj));
    this.ruas.push({ t, lama, dari: [p.x, p.y, p.z], ke: [p.x + dx, raih ? p.y : q.lantai ?? p.y, p.z + dz], jarak: j, langkah: j / n, ...(jalur?.length > 2 ? { jalur } : {}) });
    const s = jalur?.length > 2 ? (u) => this.letak(Math.min(t + lama, Math.max(t, u + 0.12))).arah ?? Math.atan2(p.x + dx - jalur.at(-2)[0], p.z + dz - jalur.at(-2)[1]) : Math.atan2(dx, dz); this.pasang('tatap', t - 0.05, s); this.pasang('kepala', t, (u) => this.nilai('hadap', u)); this.pasang('hadap', t - 0.02, s, { lama: 0.45 }); this.pasang('angguk', t, 0);
    const akhir = q.hadap !== undefined && !raih ? derajat(q.hadap) : q.tokoh || raih ? Math.atan2(q.x - p.x - dx, q.z - p.z - dz) : null;
    if (akhir !== null) this.pasang('hadap', t + lama * 0.86, akhir); if (e.ke === 'luar') this.hilang = t + lama;
  },
  duduk(e, t) {
    const q = e.di ? this.dunia.letak(e.di, t, this.nama) : null, p = this.letak(t);
    if (q) { this.ruas.push({ t, lama: 0.5, dari: [p.x, p.y, p.z], ke: [q.x, q.lantai ?? 0, q.z] }); this.hadapKursi = q.hadap !== undefined ? derajat(q.hadap) : this.nilai('hadap', t); if (q.hadap !== undefined) this.pasang('hadap', t - 0.1, derajat(q.hadap)); this.pasang('tinggi_duduk', t - 0.5, q.tinggi ?? 0.46, { lama: 0.1 }); }
    this.pasang('duduk', t + 0.08, 1, { lama: 0.55, lentur: 0.15, ancang: 0 }); this.denyut.push({ k: 'condong', t, lama: 0.7, v: 0.35 }, { k: 'gepeng', t: t + 0.42, lama: 0.35, v: 0.06 });
  },
  berdiri(e, t) { this.denyut.push({ k: 'condong', t: t - 0.05, lama: 0.6, v: 0.4 }); this.pasang('duduk', t + 0.14, 0, { lama: 0.5, ancang: 0 }); },
  ambil(e, t) { this.raih(e, t, true); },
  taruh(e, t) { this.raih(e, t, false); },
  beri(e, t) { const s = e.tangan ?? 'kanan'; this.nengok(e.ke, t - 0.1); this.tangan(s, t, { samping: 0.05, atas: -0.25, depan: 0.95 }); this.tangan(s, t + 0.75, this.diam); },
  _terima(e, t) { const s = e.tangan ?? 'kanan'; this.nengok(e.dari, t - 0.2); this.tangan(s, t, { samping: 0.05, atas: -0.25, depan: 0.95 }); this.tangan(s, t + 0.7, { samping: -0.1, atas: -0.5, depan: 0.62 }); },
  tunjuk(e, t) {
    const a = this.arah(e.ke, t), d = lipat(a.sudut(t) - this.nilai('hadap', t)), sisi = d < 0 ? 'kiri' : 'kanan', s = e.penuh?.length === 1 && e.penuh[0] === sisi ? (sisi === 'kiri' ? 'kanan' : 'kiri') : sisi, x = s === sisi ? Math.abs(Math.sin(d)) : -0.45 * Math.abs(Math.sin(d)); // tangan yang memegang benda tidak dipakai menunjuk
    if (e.nengok !== false) this.nengok(e.ke, t - 0.12);
    this.tangan(s, t, { samping: x * 0.9, atas: jepit(-0.08 + a.angguk * 1.2, -0.5, 0.75), depan: Math.max(0.12, Math.cos(d)) * 0.9 }, { lentur: Math.max(0.5, this.g.lentur) });
    this.pasang(`tunjuk_${s}`, t, 1, { lama: 0.2 }); const akhir = t + (e.lama ?? 1.3); this.tangan(s, akhir, this.diam); this.pasang(`tunjuk_${s}`, akhir, 0, { lama: 0.2 });
  },
  lambai(e, t) { const s = e.tangan ?? 'kanan'; this.tangan(s, t, { samping: 0.62, atas: 0.42, depan: 0.05 }); for (let i = 0; i < 3; i++) this.denyut.push({ k: `tangan_${s}_samping`, t: t + 0.3 + i * 0.34, lama: 0.34, v: -0.26 }); this.tangan(s, t + 1.45, this.diam); },
  angguk(e, t) { for (let i = 0; i < jepit(e.kali ?? 2, 1, 4); i++) this.denyut.push({ k: 'angguk', t: t + i * 0.3, lama: 0.34, v: -0.3 / (1 + i * 0.35) }); },
  geleng(e, t) { const n = jepit(e.kali ?? 2, 1, 4) * 2; for (let i = 0; i < n; i++) this.denyut.push({ k: 'kepala', t: t + i * 0.2, lama: 0.3, v: (i % 2 ? 1 : -1) * 0.42 * (1 - (i / n) * 0.45) }); this.kedip.push(t); },
  kaget(e, t) {
    this.emosi('kaget', t); this.denyut.push({ k: 'gepeng', t: t - 0.1, lama: 0.16, v: 0.1 }, { k: 'naik', t, lama: 0.32, v: this.nilai('duduk', t) > 0.5 ? 0.03 : 0.09 }, { k: 'gepeng', t: t + 0.02, lama: 0.3, v: -0.09 }, { k: 'condong', t, lama: 0.9, v: -0.22 });
    for (const s of DUA) { this.tangan(s, t, { samping: 0.32, atas: -0.3, depan: 0.3 }, { lama: 0.25, lentur: 0.6 }); this.tangan(s, t + 0.85, this.diam); }
  },
  lompat(e, t) { const h = e.tinggi ?? 0.25, l = Math.sqrt(h) * 0.95; this.denyut.push({ k: 'jongkok', t: t - 0.28, lama: 0.4, v: 0.5 }, { k: 'naik', t: t + 0.04, lama: l, v: h }, { k: 'gepeng', t: t + 0.04, lama: l, v: -0.08 }, { k: 'jongkok', t: t + l - 0.04, lama: 0.4, v: 0.45 });
    for (const s of DUA) this.denyut.push({ k: `tangan_${s}_atas`, t, lama: l + 0.15, v: 1.2 }, { k: `tangan_${s}_samping`, t, lama: l + 0.15, v: 0.5 }); },
  angkat_bahu(e, t) { for (const s of DUA) { this.tangan(s, t, { samping: 0.5, atas: -0.28, depan: 0.42 }); this.tangan(s, t + 0.95, this.diam); } this.denyut.push({ k: 'gepeng', t, lama: 1.0, v: -0.05 }, { k: 'miring_kepala', t, lama: 1.1, v: 0.16 }, { k: 'alis', t, lama: 1, v: 0.8 }); },
  lipat_tangan(e, t) { this.tangan('kiri', t, { samping: -0.5, atas: -0.34, depan: 0.3 }); this.tangan('kanan', t + 0.07, { samping: -0.48, atas: -0.42, depan: 0.3 }); },
  tangan_pinggang(e, t) { for (const s of DUA) if (!e.penuh?.includes(s)) this.tangan(s, t, { samping: 0.03, atas: -0.68, depan: 0.05 }); },
  pikir(e, t) { const s = e.tangan ?? 'kanan'; this.tangan(s, t, { samping: -0.34, atas: 0.04, depan: 0.25 }); if (!this.pegangLain(e)) this.tangan(s === 'kiri' ? 'kanan' : 'kiri', t, { samping: -0.46, atas: -0.42, depan: 0.3 }); this.pasang('miring_kepala', t, 0.1); this.pasang('tatap_y', t, 0.7); this.pasang('tatap_y', t + 1.4, 0); },
  makan(e, t) {
    const s = e.tangan ?? 'kanan', dekat = { samping: -0.36, atas: 0.09, depan: 0.5 }; this.tangan(s, t, dekat, { lama: 0.32 });
    for (const x of GIGIT) { this.pasang('buka', t + x - 0.2, 0.9); this.pasang('buka', t + x, 0.05); this.denyut.push({ k: 'angguk', t: t + x - 0.14, lama: 0.3, v: -0.14 }, { k: `tangan_${s}_atas`, t: t + x + 0.06, lama: 0.5, v: -0.16 }); for (let i = 0; i < 2; i++) this.denyut.push({ k: 'lebar', t: t + x + 0.1 + i * 0.22, lama: 0.22, v: -0.3 }, { k: 'pipi', t: t + x + 0.1 + i * 0.22, lama: 0.24, v: 0.5 }); }
    this.pasang('senyum', t + 0.5, 0.6); this.tangan(s, t + GIGIT[2] + 0.25, this.diam);
  },
  tepuk_jidat(e, t) { const s = e.tangan ?? 'kanan'; this.tangan(s, t, { samping: -0.42, atas: 0.78, depan: 0.5 }, { lama: 0.3, lentur: 0.2 }); this.denyut.push({ k: 'angguk', t: t + 0.16, lama: 0.5, v: -0.3 }); this.kedip.push(t + 0.16, t + 0.28, t + 0.4); this.tangan(s, t + 1.1, this.diam); },
  garuk_kepala(e, t) { const s = e.tangan ?? 'kanan'; this.tangan(s, t, { samping: 0.15, atas: 1.0, depan: 0.05 }); for (let i = 0; i < 4; i++) this.denyut.push({ k: `tangan_${s}_atas`, t: t + 0.35 + i * 0.2, lama: 0.2, v: 0.1 }); this.pasang('miring_kepala', t, -0.14); this.tangan(s, t + 1.35, this.diam); this.pasang('miring_kepala', t + 1.35, 0); },
  angkat_tangan(e, t) { for (const s of DUA) { this.tangan(s, t, { samping: 0.48, atas: 0.8, depan: 0.1 }); this.tangan(s, t + (e.lama ?? 1.2), this.diam); } },
  condong(e, t) { this.pasang('condong', t, this.g.bungkuk + 0.38 * jepit(e.sejauh ?? 0.7, -1, 1)); },
  ketik(e, t) {
    if (e.hp) { // mengetik di ponsel: ponsel setinggi dada, jempol tangan lain mengetuk, mata turun ke layar
      const s = e.hp, l = s === 'kiri' ? 'kanan' : 'kiri', akhir = t + (e.lama ?? 2), n = Math.round((e.lama ?? 2) / 0.24);
      this.tangan(s, t, { samping: -0.26, atas: -0.3, depan: 0.5 }); this.tangan(l, t + 0.05, { samping: -0.4, atas: -0.44, depan: 0.5 }); this.pasang('angguk', t, -0.16); this.pasang('tatap_y', t, -0.8);
      for (let i = 2; i < n; i++) this.denyut.push({ k: `tangan_${l}_atas`, t: t + i * 0.24 + acak(this.seed, 'hp', i) * 0.07, lama: 0.16, v: 0.05 });
      this.tangan(s, akhir, this.diam); this.tangan(l, akhir, this.diam); this.pasang('angguk', akhir, 0); this.pasang('tatap_y', akhir, 0); return;
    }
    const n = Math.round((e.lama ?? 2) / 0.17); for (const s of DUA) { this.tangan(s, t, { samping: -0.2, atas: -0.55, depan: 0.72 }); this.tangan(s, t + (e.lama ?? 2), this.diam); } for (let i = 2; i < n; i++) this.denyut.push({ k: `tangan_${DUA[i % 2]}_atas`, t: t + i * 0.17 + acak(this.seed, 'ketik', i) * 0.05, lama: 0.15, v: 0.09 }); },
  gemetar(e, t) { const n = Math.round((e.lama ?? 1.2) / 0.07); for (let i = 0; i < n; i++) this.denyut.push({ k: 'geser', t: t + i * 0.07, lama: 0.09, v: (i % 2 ? 1 : -1) * 0.012 }, { k: 'miring_kepala', t: t + i * 0.07, lama: 0.09, v: (i % 2 ? 1 : -1) * 0.03 }); },
  santai(e, t) { for (const s of DUA) this.tangan(s, t, this.diam); this.pasang('condong', t, this.g.bungkuk); this.pasang('miring_kepala', t, 0); },
  emosi(e, t) { this.emosi(e.jadi, t); },
};

/** Tangan meraih titik dunia, lalu kembali. Benda berpindah tepat saat tangan sampai (lihat benda.js). */
Pelaku.prototype.raih = function raih(e, t, ambil) {
  const s = e.tangan ?? 'kanan', q = this.dunia.letak(ambil ? e.benda : (e.di ?? `asal:${e.benda}`), t, this.nama), p = this.letak(t);
  if (!q) return this.peringatan.push(`${this.nama}: tidak menemukan ${ambil ? e.benda : e.di ?? e.benda}`);
  const h = this.nilai('hadap', t), d = lipat(Math.atan2(q.x - p.x, q.z - p.z) - h), j = Math.hypot(q.x - p.x, q.z - p.z), b = this.kartu.badan;
  if (j > this.L + 0.55) this.peringatan.push(`${this.nama}: ${e.benda} terlalu jauh (${j.toFixed(1)} m) untuk diraih pada detik ${t.toFixed(1)}; tambahkan {"lakukan": "jalan", "ke": "${ambil ? e.benda : e.di ?? 'titik taruhnya'}"} di baris sebelumnya`);
  const sisi = s === 'kiri' ? -1 : 1, y = (q.y - p.y - b.kaki - b.tinggi * 0.84) / this.L;
  this.nengok(ambil ? e.benda : (e.di ?? `asal:${e.benda}`), t - 0.42);
  this.tangan(s, t - 0.3, { samping: jepit((Math.sin(d) * j * sisi - b.lebar * 0.43) / this.L, -0.6, 1), atas: jepit(y, -0.9, 0.9), depan: jepit((Math.cos(d) * j) / this.L, 0, 1) }, { lama: 0.42, lentur: 0.1 });
  this.denyut.push({ k: 'condong', t: t - 0.3, lama: 0.9, v: 0.12 });
  this.tangan(s, t + 0.16, ambil ? { samping: -0.1, atas: -0.5, depan: 0.62 } : this.diam);
};
export const daftarAksi = Object.keys(AKSI).filter((k) => !k.startsWith('_'));
