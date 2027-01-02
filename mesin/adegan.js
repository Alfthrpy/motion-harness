// Merakit satu video dari rencana.json lalu menggambar waktu mana pun: gambar(t) tidak bergantung pada frame sebelumnya.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { acak, campur, derajat, jepit } from './waktu.js';
import { gambarTokoh, rangka } from './badan.js';
import { Pelaku } from './gerak.js';
import { Kamera, kenaKotak } from './kamera.js';
import { BENDA, GIGIT, PIPIH, RiwayatBenda, tetapkanTangan } from './benda.js';
import { Akhir } from './akhir.js';
import { buatPijakan, buatRute } from './rute.js';
import { gambarKartu, muatKartu } from './kartu.js';
import * as alatGambar from './waktu.js';

const ambil = async (jalur) => { const r = await fetch(jalur); if (!r.ok) throw new Error(`Aset tidak ditemukan: ${jalur}`); return r.json(); };
const LEBAR = 2.7, TINGGI = 2.85, BAWAH = 0.16; // ukuran lembar tokoh dalam meter

export class Adegan {
  static async buat(rencana, opsi = {}) { const a = new Adegan(); await a.siapkan(rencana, opsi); return a; }

  async siapkan(R, { lebar, tinggi, sampel = 1, mati = [], kanvas, rapat }) {
    this.R = R; this.w = lebar ?? R.ukuran[0]; this.h = tinggi ?? R.ukuran[1]; this.sampel = sampel; this.galat = [];
    const [gaya, emosi] = await Promise.all([ambil(`/gaya/${R.gaya}.json`), ambil('/pustaka/emosi.json')]);
    this.gaya = gaya; this.suasana = gaya.suasana[R.suasana]; if (!this.suasana) throw new Error(`Suasana "${R.suasana}" tidak ada di ${R.gaya}. Pilih: ${Object.keys(gaya.suasana).join(', ')}`);
    this.g = { tebal: gaya.garis.tebal, tipis: gaya.garis.tipis, garis: gaya.garis.warna, fitur: gaya.garis.fitur ?? gaya.garis.warna, ...gaya.tokoh };
    const [b, s] = [800, 600].map((n) => new FontFace('Baloo 2', `url(/aset/huruf/baloo-2-latin-${n}-normal.woff2)`, { weight: String(n) })); document.fonts.add(await b.load()); document.fonts.add(await s.load());

    this.kanvas = kanvas ?? document.createElement('canvas'); this.kanvas.width = this.w; this.kanvas.height = this.h; this.c = this.kanvas.getContext('2d', { willReadFrequently: true });
    const r = (this.r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }));
    r.setSize(this.w, this.h, false); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    this.adegan = new THREE.Scene(); this.adegan.background = this.langit(this.suasana, R.seed ?? R.id);
    this.kam = new THREE.PerspectiveCamera(32, this.w / this.h, 0.1, 60); this.akhir = new Akhir(this.w, this.h, gaya, this.suasana, mati);
    await this.muatSet(R);

    const dunia = (this.dunia = { seed: R.seed ?? R.id ?? 'panggung', titik: this.set.titik, emosi, rute: buatRute(this.set.halang, this.set.batas), pijakan: buatPijakan(this.set.halang, this.set.batas), sasaran: (n) => this.set.titik[n]?.jenis === 'taruh' || this.benda.has(n), orang: (n, t) => [...this.pelaku].filter(([m, P]) => m !== n && (P.ada ? P.ada(t) : P.muncul === undefined || t >= P.muncul)).map(([, P]) => { const q = P.letak ? P.letak(t) : P.awal; return [q.x, q.z]; }), letak: (n, t, dari) => this.letak(n, t, dari), kepala: (n, t) => this.kepala(n, t), hadir: (a = -1e9, b = 1e9) => [...this.pelaku].filter(([, P]) => b > P.muncul && a < P.hilang).map(([n]) => n), arahKepala: (n, t) => this.pelaku.get(n)?.nilai('kepala', t), tangan: (n, s, t) => this.tangan(n, s, t),
      bendaRebah: (t) => [...this.benda.values()].flatMap((b) => { const h = b.tahap.filter((x) => x.t <= t).at(-1) ?? b.tahap[0]; if (h.pegang || h.habis || PIPIH.has(b.data.jenis)) return []; const q = this.letak(h.titik, t), [w, l] = BENDA[b.data.jenis], s = b.data.besar ?? 1; return q ? [{ x: q.x, y: q.y + (l * s) / 2, z: q.z, r: (Math.max(w, l) * s) / 2 }] : []; }) });
    this.pelaku = new Map(); this.benda = new Map(); this.potretKam = { x: 0, z: 5 };
    for (const d of R.benda ?? []) { if (!BENDA[d.jenis] && !d.modul) throw new Error(`Benda "${d.jenis}" tidak ada. Pilih: ${Object.keys(BENDA).join(', ')}`); this.benda.set(d.nama, new RiwayatBenda(d, dunia)); }
    const kartu = Object.fromEntries(await Promise.all([...new Set(R.tokoh.map((t) => t.kartu))].map(async (k) => [k, await ambil(`/tokoh/${k}.json`)])));
    // dua tahap: letak awal dulu, supaya tokoh bisa saling menatap sejak kejadian pertama
    for (const d of R.tokoh) for (const e of d.kejadian ?? []) if (e.lakukan === 'beri') { const x = R.tokoh.find((o) => o.nama === e.ke); if (x && !(x.kejadian ?? []).some((o) => o.lakukan === '_terima' && o.t === e.t + 0.15)) (x.kejadian ??= []).push({ t: e.t + 0.15, lakukan: '_terima', dari: d.nama }); }
    this.galat.push(...tetapkanTangan(R));
    for (const d of R.benda ?? []) this.benda.get(d.nama).tahap[0].sisi = d.sisi;
    for (const d of R.tokoh) { const q = this.tempat(d.di); this.pelaku.set(d.nama, { awal: q, kartu: kartu[d.kartu], muncul: d.muncul }); }
    for (const d of R.tokoh) { const q = this.pelaku.get(d.nama).awal;
      const duduk = d.duduk ?? (q.jenis === 'duduk' ? { tinggi: q.tinggi } : null);
      const P = new Pelaku(kartu[d.kartu], { ...d, letak: [q.x, q.lantai ?? 0, q.z], hadap: d.hadap ?? q.hadap ?? 0, duduk }, dunia); this.pelaku.set(d.nama, P); this.catatBenda(P, d); }
    for (const P of this.pelaku.values()) this.galat.push(...P.peringatan);
    for (const P of this.pelaku.values()) this.lembar(P, rapat ?? Math.round(this.h * 0.55));
    this.siapkanBenda(rapat ?? Math.round(this.h * 0.55));
    await this.muatModul(R.modul ?? []); this.gambarKartu = await muatKartu(R.kartu ?? []);
    this.kamera = new Kamera(R.kamera ?? [], dunia, this.set, gaya, this.w / this.h);
  }

  async muatSet(R) {
    const akar = `/set/${R.set}`; const set = (this.set = { titik: {}, ...(await ambil(`${akar}/set.json`)) });
    const S = this.suasana, matahari = (this.matahari = new THREE.DirectionalLight(S.matahari, 1)), a = set.matahari ?? [-3, 6, 3];
    matahari.position.set(...a); matahari.castShadow = true; matahari.shadow.mapSize.set(2048, 2048); Object.assign(matahari.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 0.5, far: 24 }); matahari.shadow.radius = 5; matahari.shadow.bias = -0.0005;
    this.adegan.add(matahari, matahari.target);
    if (set.glb) {
      const glb = await new GLTFLoader().loadAsync(`${akar}/${set.glb}`);
      const peta = await new THREE.TextureLoader().loadAsync(`${akar}/cahaya-${R.suasana}.webp`).catch(() => { throw new Error(`Aset tidak ditemukan: ${akar}/cahaya-${R.suasana}.webp. Panggang suasana "${R.suasana}" untuk set ini`); });
      peta.flipY = false; peta.channel = 1; peta.colorSpace = THREE.SRGBColorSpace; this.kisi = set.kisi?.[R.suasana];
      glb.scene.traverse((o) => { if (!o.isMesh) return; const m = o.material; if (m.map) { m.map.anisotropy = 8; m.map.colorSpace = THREE.SRGBColorSpace; }
        const nama = m.name, kaca = nama === 'kaca', pancar = /^!?pancar:/.test(nama) || (nama.startsWith('pancar_malam') && R.suasana === 'malam');
        const sama = { map: m.map ?? null, side: m.side }; if (kaca) { o.material = new THREE.MeshBasicMaterial({ color: S.langit, transparent: true, opacity: 0.12, depthWrite: false, side: THREE.DoubleSide }); return; }
        o.material = new THREE.MeshBasicMaterial(pancar ? { ...sama, color: nama.startsWith('pancar_malam') ? '#ffc873' : '#ffffff' } : { ...sama, lightMap: peta, lightMapIntensity: Math.PI * (set.skala_cahaya?.[R.suasana] ?? 1) }); });
      this.adegan.add(glb.scene); this.depan = glb.scene.getObjectByName('depan');
      const bayang = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ color: this.gaya.warna.bayangan, opacity: set.bayangan ?? 0.34 })); bayang.rotation.x = -Math.PI / 2; bayang.position.y = 0.006; bayang.receiveShadow = true; this.adegan.add(bayang);
    }
    if (R.jam) this.jamDinding(R.jam, set);
    if (set.kode) { const m = await import(`${akar}/${set.kode}`); this.setHidup = await m.bangun({ THREE, adegan: this.adegan, gaya: this.gaya, suasana: S, set, ...alatGambar }); }
  }

  /** Muka jam dengan waktu cerita, menutupi jarum yang ikut terpanggang di set. */
  jamDinding(pukul, set) {
    const [J, M] = pukul.split(':').map(Number);
    for (const [x, z, h, w, d, y0, y1] of set.halang ?? []) {
      if (Math.abs(d - 0.06) > 0.001 || Math.abs(y1 - y0 - w) > 0.001 || y0 < 1) continue; // bentuk jam di katalog: bulat, tebal 6 cm, menempel di dinding
      const r = w / 2 - 0.036, k = document.createElement('canvas'); k.width = k.height = 256; const c = k.getContext('2d'); c.translate(128, 128); c.scale(126 / r, 126 / r);
      c.beginPath(); c.arc(0, 0, r, 0, 7); c.fillStyle = '#fbf4e4'; c.fill(); c.strokeStyle = '#2b1f22'; c.lineCap = 'round';
      const garis = (a, u, v, t) => { c.beginPath(); c.moveTo(Math.sin(a) * u, -Math.cos(a) * u); c.lineTo(Math.sin(a) * v, -Math.cos(a) * v); c.lineWidth = t; c.stroke(); };
      for (let i = 0; i < 12; i++) garis((i * Math.PI) / 6, r * (i % 3 ? 0.86 : 0.78), r * 0.94, 0.008);
      garis(((J % 12) + M / 60) * (Math.PI / 6), -r * 0.12, r * 0.52, 0.018); garis((M / 30) * Math.PI, -r * 0.14, r * 0.78, 0.012); c.beginPath(); c.arc(0, 0, 0.014, 0, 7); c.fillStyle = '#e4572e'; c.fill();
      const q = new THREE.CanvasTexture(k); q.colorSpace = THREE.SRGBColorSpace; q.anisotropy = 8; const a = derajat(h), m = new THREE.Mesh(new THREE.CircleGeometry(r, 40), new THREE.MeshBasicMaterial({ map: q, color: this.warnaDi(x, z) }));
      m.position.set(x + Math.sin(a) * 0.042, (y0 + y1) / 2, z + Math.cos(a) * 0.042); m.rotation.y = a; this.adegan.add(m);
    }
  }
  /** Langit lukisan: gradasi, awan bertepi tegas, dan dua lapis bukit. Terlihat di luar jendela dan di set luar ruangan. */
  langit(S, seed) {
    const k = document.createElement('canvas'); k.width = 2048; k.height = 1024; const c = k.getContext('2d'), a = new THREE.Color(S.latar), b = new THREE.Color(S.langit), malam = a.getHSL({}).l < 0.35;
    const w = (x, g) => '#' + x.clone().multiplyScalar(g).getHexString(); const q = c.createLinearGradient(0, 120, 0, 540); q.addColorStop(0, w(b, malam ? 0.55 : 0.86)); q.addColorStop(1, w(a.clone().lerp(new THREE.Color('#fff4df'), malam ? 0.06 : 0.45), 1)); c.fillStyle = q; c.fillRect(0, 0, 2048, 1024);
    if (malam) { c.fillStyle = '#f4ead6'; for (let i = 0; i < 260; i++) { c.globalAlpha = 0.25 + acak(seed, 'bt', i) * 0.6; c.beginPath(); c.arc(acak(seed, 'bx', i) * 2048, acak(seed, 'by', i) * 470, 0.8 + acak(seed, 'br', i) * 1.5, 0, 7); c.fill(); } c.globalAlpha = 1; }
    for (let i = 0; i < 16; i++) { const x = acak(seed, 'ax', i) * 2048, y = 230 + acak(seed, 'ay', i) * 220, s = 26 + acak(seed, 'as', i) * 34; for (const [dy, t] of [[7, malam ? 0.1 : 0.55], [0, malam ? 0.16 : 0.9]]) { c.fillStyle = `rgba(255,248,232,${t * 0.8})`; c.beginPath(); for (let j = -3; j <= 3; j++) { const r = s * (1 - Math.abs(j) * 0.22) * (0.8 + acak(seed, i, j) * 0.4); for (const o of [-2048, 0, 2048]) { c.moveTo(x + o + j * s * 0.75 + r, y + dy); c.arc(x + o + j * s * 0.75, y + dy, r, Math.PI, 0); } } c.fill(); } }
    for (const [lapis, dasar, tinggi, g] of [[0, 500, 46, 0.78], [1, 522, 30, 0.6]]) { c.fillStyle = w(a.clone().lerp(new THREE.Color(malam ? '#20304a' : '#4f8a72'), 0.35 + lapis * 0.3), malam ? 0.8 : g + 0.2); c.beginPath(); c.moveTo(0, 1024); for (let x = 0; x <= 2048; x += 8) { const u = (x / 2048) * Math.PI * 2; c.lineTo(x, dasar - tinggi * (0.5 + 0.28 * Math.sin(u * 5 + lapis * 2) + 0.22 * Math.sin(u * 11 + lapis))); } c.lineTo(2048, 1024); c.fill(); }
    const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.mapping = THREE.EquirectangularReflectionMapping; return x;
  }

  /** Modul buatan agen: {bangun(alat, isi) -> {gambar(t)}}; lihat SPEC-011. */
  async muatModul(daftar) {
    this.modul = [];
    for (const m of daftar) { const kode = await import(m.jalur ?? `/modul/${m.nama}.js`);
      const grup = new THREE.Group(); grup.name = `modul:${m.nama}`; const q = m.di ? this.tempat(m.di) : null; if (q) { grup.position.set(q.x, q.y, q.z); if (q.hadap) grup.rotation.y = derajat(q.hadap); } this.adegan.add(grup);
      const hidup = await kode.bangun({ THREE, grup, adegan: grup, gaya: this.gaya, suasana: this.suasana, set: this.set, seed: this.dunia.seed, letak: (n, t) => this.letak(n, t), kanvas: (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h }), ...alatGambar }, m.isi ?? {});
      if (typeof hidup?.gambar !== 'function') throw new Error(`Modul "${m.nama}": bangun() harus mengembalikan {gambar(t)}`); this.modul.push({ ...m, grup, hidup }); }
  }

  tempat(n) {
    if (Array.isArray(n)) return { x: n[0], y: n.length > 2 ? n[1] : 0, z: n.at(-1), lantai: 0 };
    const q = this.set.titik[n]; if (!q) throw new Error(`Titik "${n}" tidak ada di set ${this.R.set}. Pilih: ${Object.keys(this.set.titik).join(', ')}`);
    return { x: q.pos[0], y: q.pos[1], z: q.pos[2], lantai: q.lantai ?? (q.jenis === 'taruh' || q.jenis === 'pandang' ? undefined : 0), hadap: q.hadap, jenis: q.jenis, tinggi: q.tinggi };
  }
  letak(n, t) {
    if (n === 'kamera') return { x: this.potretKam.x, y: 1.5, z: this.potretKam.z };
    if (n === 'luar') return { ...this.tempat(this.R.pintu), hadap: undefined };
    if (Array.isArray(n)) return this.tempat(n);
    if (typeof n === 'string' && n.startsWith('asal:')) return this.letak(this.benda.get(n.slice(5))?.asal, t);
    const P = this.pelaku?.get(n); if (P) { const q = P.letak ? P.letak(t) : P.awal, b = P.kartu.badan, d = P.nilai ? jepit(P.nilai('duduk', t)) : 0; return { x: q.x, y: (q.lantai ?? q.y ?? 0) + campur(b.kaki, 0.46, d) + b.tinggi + P.kartu.kepala.jari, z: q.z, lantai: q.y ?? 0, tokoh: true }; }
    const b = this.benda?.get(n); // benda di tangan diwakili badan pemegangnya; letak persisnya bergantung pada pose, yang mungkin sedang menatap benda ini
    if (b) { const h = b.tahap.filter((x) => x.t <= t).at(-1) ?? b.tahap[0]; if (!h.pegang) return this.letak(h.titik, t); const q = this.letak(h.pegang, t); return q && { x: q.x, y: q.lantai + 1.0, z: q.z + 0.15 }; }
    return this.set.titik[n] ? this.tempat(n) : null;
  }
  poseCepat(P, t) { const q = P.letak(t), k = this.kamPada?.(t) ?? this.potretKam; return { p: P.pose(t, k, this.gaya.kamera.curang), q, k }; }
  kepala(n, t) { const P = this.pelaku.get(n); if (!P?.letak) return null; const q = this.letak(n, t); return { x: q.x, y: q.y, z: q.z }; }
  /** Letak tangan di dunia, pada bidang gambar tokoh. */
  tangan(n, s, t) {
    const P = this.pelaku.get(n); if (!P) return null; const k = this.kamSekarang ?? this.potretKam, p = P.pose(t, k, this.gaya.kamera.curang), r = rangka(P.kartu, p).tangan[s === 'kiri' ? 0 : 1], q = p.letak, a = p.arahKam;
    return { x: q.x + Math.cos(a) * r.x + Math.sin(a) * 0.04, y: q.y + r.y - 0.03, z: q.z - Math.sin(a) * r.x + Math.cos(a) * 0.04, pegang: true };
  }
  catatBenda(P, d) {
    for (const e of d.kejadian ?? []) { const b = this.benda.get(e.benda); if (!b) { if (['ambil', 'taruh', 'beri', 'makan'].includes(e.lakukan)) this.galat.push(`${d.nama}: benda "${e.benda}" tidak ada`); continue; }
      const sisi = e.tangan ?? 'kanan';
      if (e.lakukan === 'ambil') b.pindah(e.t, { pegang: d.nama, sisi }); if (e.lakukan === 'taruh') b.pindah(e.t, { titik: e.di ?? b.asal });
      if (e.lakukan === 'makan') { b.pindah(e.t, { pegang: d.nama, sisi }); b.gigit = GIGIT.slice(0, 2).map((x) => e.t + x); b.pindah(e.t + GIGIT[2], { habis: true }); }
      if (e.lakukan === 'beri') b.pindah(e.t + 0.45, { pegang: e.ke, sisi: e.terima ?? 'kanan' }); }
  }

  lembar(P, rapat) {
    const k = document.createElement('canvas'); k.width = Math.round(LEBAR * rapat); k.height = Math.round(TINGGI * rapat);
    const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.premultiplyAlpha = true; x.generateMipmaps = true; x.minFilter = THREE.LinearMipmapLinearFilter; x.anisotropy = 4;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(LEBAR, TINGGI).translate(0, TINGGI / 2 - BAWAH, 0), new THREE.MeshBasicMaterial({ map: x, transparent: true, premultipliedAlpha: true, alphaTest: 0.03, color: this.suasana.warna_tokoh }));
    m.castShadow = true; m.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: x, alphaTest: 0.5 }); this.adegan.add(m);
    // Kartu datar di tengah kursi akan terpotong papan duduk. Saat duduk, kedalamannya saja yang dimajukan ke tepi kursi; gambarnya tidak bergeser.
    P.maju = { value: 0 }; this.majukan(m.material, P.maju);
    const bayang = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.5).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: this.noda(), transparent: true, depthWrite: false, color: this.gaya.warna.bayangan })); bayang.renderOrder = 1; this.adegan.add(bayang);
    Object.assign(P, { kanvas: k, c: k.getContext('2d'), tekstur: x, mesh: m, bayang, rapat });
  }
  noda() { if (this._noda) return this._noda; const k = document.createElement('canvas'); k.width = k.height = 128; const c = k.getContext('2d'), q = c.createRadialGradient(64, 64, 4, 64, 64, 62); q.addColorStop(0, 'rgba(255,255,255,.75)'); q.addColorStop(0.45, 'rgba(255,255,255,.36)'); q.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = q; c.fillRect(0, 0, 128, 128); return (this._noda = new THREE.CanvasTexture(k)); }
  siapkanBenda(rapat) {
    for (const b of this.benda.values()) { const [w, h, f] = BENDA[b.data.jenis], s = b.data.besar ?? 1, k = document.createElement('canvas'), R = rapat * 1.3; k.width = Math.ceil(w * R); k.height = Math.ceil(h * R); const c = k.getContext('2d'); c.translate(k.width / 2, k.height - 2); c.scale(R, -R); f(c, this.g, b.data);
      const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.premultiplyAlpha = true;
      b.mesh = new THREE.Mesh(new THREE.PlaneGeometry(w * s, h * s).translate(0, (h * s) / 2, 0), new THREE.MeshBasicMaterial({ map: x, transparent: true, premultipliedAlpha: true, alphaTest: 0.05, color: this.suasana.warna_tokoh })); b.maju = { value: 0 }; this.majukan(b.mesh.material, b.maju); b.mesh.castShadow = true; b.mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: x, alphaTest: 0.5 }); this.adegan.add(b.mesh); }
  }
  /** Majukan kedalaman saja sejauh maju.value meter; letak di gambar tidak berubah. */
  majukan(bahan, maju) { bahan.onBeforeCompile = (s) => { s.uniforms.maju = maju; s.vertexShader = s.vertexShader.replace('void main() {', 'uniform float maju;\nvoid main() {').replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 q = projectionMatrix * (mvPosition + vec4(0.0, 0.0, maju, 0.0)); gl_Position.z = q.z / q.w * gl_Position.w; }'); }; }
  hadapDi(P, t) { return P.nilai('hadap', t); }
  /** Jarak dari titik duduk ke tepi depan kursi. */
  dalamKursi(q) {
    let d = 0.22; for (const [x, z, h, w, l] of this.set.halang ?? []) { const a = derajat(h), dx = q.x - x, dz = q.z - z, u = dx * Math.cos(a) - dz * Math.sin(a), v = dx * Math.sin(a) + dz * Math.cos(a); if (Math.abs(u) < w / 2 && Math.abs(v) < l / 2) d = Math.min(0.5, l / 2 - v + 0.03); }
    return d;
  }
  /** Warna cahaya ruangan di sekitar tokoh, dari kisi hasil panggang. */
  warnaDi(x, z) {
    const w = new THREE.Color(this.suasana.warna_tokoh), k = this.kisi; if (!k) return w;
    const u = jepit((x - k.x[0]) / (k.x[1] - k.x[0])) * (k.n - 1), v = jepit((z - k.z[0]) / (k.z[1] - k.z[0])) * (k.n - 1), i = Math.min(k.n - 2, Math.floor(u)), j = Math.min(k.n - 2, Math.floor(v)), c = [0, 1, 2].map((q) => { const a = (ii, jj) => k.isi[(jj * k.n + ii) * 3 + q]; return campur(campur(a(i, j), a(i + 1, j), u - i), campur(a(i, j + 1), a(i + 1, j + 1), u - i), v - j); });
    return w.multiply(new THREE.Color(...c));
  }

  /** Atur seluruh dunia pada waktu t. */
  atur(t) {
    const k = this.kamera.pada(t); this.kamSekarang = { x: k.px, z: k.pz }; this.potretKam = this.kamSekarang;
    this.kam.position.set(k.px, k.py, k.pz); this.kam.fov = k.fov; this.kam.updateProjectionMatrix(); this.kam.up.set(Math.sin(k.miring), Math.cos(k.miring), 0); this.kam.lookAt(k.tx, k.ty, k.tz); this.fokus = Math.hypot(k.px - k.tx, k.pz - k.tz, k.py - k.ty);
    if (this.depan) this.depan.visible = k.pz < this.set.depan - 0.05; // dinding depan hanya ada bila kamera di dalam ruangan
    this.keadaan = {};
    for (const P of this.pelaku.values()) {
      P.mesh.visible = P.bayang.visible = P.ada(t); if (!P.mesh.visible) continue;
      const p = P.pose(t, this.kamSekarang, this.gaya.kamera.curang), c = P.c; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, P.kanvas.width, P.kanvas.height);
      c.setTransform(P.rapat, 0, 0, -P.rapat, P.kanvas.width / 2, P.kanvas.height - BAWAH * P.rapat);
      for (const b of this.benda.values()) { const h = b.tahap.filter((x) => x.t <= t).at(-1); if (h?.pegang === P.nama) p[`pegang_${h.sisi ?? 'kanan'}`] = 1; }
      const r = gambarTokoh(c, P.kartu, p, this.g); if (this.gaya.tokoh.sesudah) this.bubuh(P); P.tekstur.needsUpdate = true;
      P.mesh.position.set(p.letak.x, p.letak.y, p.letak.z); P.mesh.rotation.y = p.arahKam; P.maju.value = p.duduk > 0 ? jepit(p.duduk) * jepit(0.5 + 2 * Math.cos(p.arahKam - this.hadapDi(P, t))) * this.dalamKursi(p.letak) : 0; P.mesh.material.color.copy(this.warnaDi(p.letak.x, p.letak.z));
      const tinggi = p.naik; P.bayang.position.set(p.letak.x + Math.cos(p.arahKam) * p.geser, p.letak.y + 0.012, p.letak.z); P.bayang.material.opacity = 0.62 / (1 + tinggi * 5); P.bayang.scale.setScalar(1 + tinggi); P.bayang.visible = !(p.duduk > 0.5);
      this.keadaan[P.nama] = { p, r };
    }
    for (const b of this.benda.values()) { const q = b.letak(t); b.mesh.visible = !!q; if (!q) continue; b.mesh.scale.setScalar(b.sisa(t)); b.maju.value = q.pegang ? this.pelaku.get(b.tahap.filter((x) => x.t <= t).at(-1)?.pegang)?.maju.value ?? 0 : 0; const rebah = !q.pegang && PIPIH.has(b.data.jenis); b.mesh.rotation.order = 'YXZ'; b.mesh.rotation.set(rebah ? -Math.PI / 2 : 0, rebah ? derajat(b.data.putar ?? 12) : Math.atan2(k.px - q.x, k.pz - q.z), 0);
      if (rebah) { const s = (BENDA[b.data.jenis][1] * (b.data.besar ?? 1)) / 2, a = b.mesh.rotation.y; b.mesh.position.set(q.x + Math.sin(a) * s, q.y + 0.008, q.z + Math.cos(a) * s); } else b.mesh.position.set(q.x, q.y, q.z); }
    this.setHidup?.gambar?.(t); for (const m of this.modul) { const on = t >= (m.mulai ?? -1) && t <= (m.sampai ?? 1e9); m.grup.visible = on; if (on) m.hidup.gambar(t - Math.max(0, m.mulai ?? 0), t); }
  }
  bubuh(P) { const s = this.gaya.tokoh.sesudah, c = P.c, W = P.kanvas.width, H = P.kanvas.height; c.setTransform(1, 0, 0, 1, 0, 0); // tepi kertas dan tekstur untuk gaya lain
    if (s.tepi) { const b = (this._b ??= document.createElement('canvas')); b.width = W; b.height = H; const d = b.getContext('2d'); d.drawImage(P.kanvas, 0, 0); d.globalCompositeOperation = 'source-in'; d.fillStyle = s.tepi; d.fillRect(0, 0, W, H); const n = P.rapat * s.lebar; c.globalCompositeOperation = 'destination-over'; for (let a = 0; a < 16; a++) c.drawImage(b, Math.cos(a * 0.3927) * n, Math.sin(a * 0.3927) * n); if (s.jatuh) { d.fillStyle = s.jatuh; d.fillRect(0, 0, W, H); c.drawImage(b, n * 1.6, n * 1.8); } }
    if (s.butir) { if (!this._t) { const n = (this._t = document.createElement('canvas')); n.width = n.height = 256; const d = n.getContext('2d'), q = d.createImageData(256, 256); for (let i = 0; i < 65536; i++) { const v = acak('butir', i); q.data.set([60, 30, 50, v < s.butir ? 150 * acak('b2', i) : 0], i * 4); } d.putImageData(q, 0, 0); } c.globalCompositeOperation = 'source-atop'; c.fillStyle = c.createPattern(this._t, 'repeat'); c.fillRect(0, 0, W, H); }
    c.globalCompositeOperation = 'source-over'; }

  /** Gambar frame pada waktu t ke this.kanvas. */
  gambar(t) {
    const n = this.sampel, c = this.c, buka = (this.gaya.akhir.blur / this.R.fps);
    for (let i = 0; i < n; i++) { this.atur(n > 1 ? t + buka * (i / (n - 1) - 0.5) : t); this.akhir.gambar(this.r, this.adegan, this.kam, this.fokus, acak('grain', Math.round(t * 1000), i)); c.globalAlpha = 1 / (i + 1); c.drawImage(this.r.domElement, 0, 0); }
    c.globalAlpha = 1; gambarKartu(c, this.R.kartu ?? [], t, this.w, this.h, this.gambarKartu); if (!(this.R.kartu ?? []).some((k) => k.jenis === 'penutup' && t >= k.t && t < k.sampai)) this.subtitle(t); return this.kanvas;
  }
  subtitle(t) {
    const s = (this.R.subtitle ?? []).find((x) => t >= x.t && t < x.sampai); if (!s) return; const c = this.c, H = this.gaya.huruf, u = this.w * 0.088, u2 = Math.min(1, 0.86 + (t - s.t) * 2.2);
    c.save(); c.translate(this.w / 2, this.h * (s.y ?? 0.7)); c.font = `800 ${u}px "Baloo 2"`; const lebar = c.measureText(s.teks).width, z = Math.min(1, (this.w * 0.88) / lebar) * u2; c.scale(z, z); c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round'; c.lineWidth = u * 0.24; c.strokeStyle = H.garis; c.strokeText(s.teks, 0, 0); c.fillStyle = s.warna ?? H.isi; c.fillText(s.teks, 0, 0); c.restore();
  }

  /** Bunyi yang lahir dari gerak: telapak menapak, benda diambil dan ditaruh, badan duduk. */
  bunyi() {
    const B = [];
    for (const P of this.pelaku.values()) {
      for (const r of P.ruas) { if (!r.langkah) continue; let lalu = null;
        for (let t = r.t; t <= r.t + r.lama; t += 0.008) { const s = P.letak(t).u * r.jarak, c = 0.3 + s / (2 * r.langkah), n = [Math.floor(c), Math.floor(c + 0.5)]; if (lalu && (n[0] !== lalu[0] || n[1] !== lalu[1])) B.push({ t, nama: 'langkah', siapa: P.nama }); lalu = n; } B.push({ t: r.t + r.lama * 0.97, nama: 'langkah', siapa: P.nama }); }
      for (const e of this.R.tokoh.find((x) => x.nama === P.nama).kejadian ?? []) if (['ambil', 'taruh', 'duduk'].includes(e.lakukan)) B.push({ t: e.t + (e.lakukan === 'duduk' ? 0.42 : 0), nama: e.lakukan, siapa: P.nama });
    }
    return B.map((b) => ({ ...b, t: +b.t.toFixed(3) })).sort((a, b) => a.t - b.t);
  }

  /** Bagian wajah (mata dan mulut) yang tertutup, dan oleh apa. Dihitung dari bentuk sederhana, tanpa menggambar. */
  tutupWajah(P) {
    const { p, r } = this.keadaan[P.nama], K = this.kam.position, a = p.arahKam, R = r.R, y = p.putar_kepala, dunia = (q, x, t) => ({ x: q.letak.x + Math.cos(q.arahKam) * x, y: q.letak.y + t, z: q.letak.z - Math.sin(q.arahKam) * x });
    if (Math.cos(y) < 0.05) return { bagian: 0 };
    const titik = [[-0.38, 0.05], [0.38, 0.05], [-0.2, -0.45], [0, -0.45], [0.2, -0.45], [0, -0.1]].map(([x, t]) => dunia(p, r.kepala.x + Math.sin(y + x) * R * 0.9, r.kepala.y + t * R)), oleh = {}; let n = 0;
    for (const q of titik) { let kena = null; const v = new THREE.Vector3(q.x, q.y, q.z).project(this.kam);
      if (Math.abs(v.x) > 1 || Math.abs(v.y) > 1) kena = 'tepi gambar';
      for (const O of this.pelaku.values()) { if (kena || O === P || !this.keadaan[O.nama]) continue; const o = this.keadaan[O.nama], L = o.p.letak, nx = Math.sin(o.p.arahKam), nz = Math.cos(o.p.arahKam), b = (q.x - K.x) * nx + (q.z - K.z) * nz; if (Math.abs(b) < 1e-6) continue;
        const u = ((L.x - K.x) * nx + (L.z - K.z) * nz) / b; if (u <= 0.02 || u >= 0.995) continue; const h = { x: K.x + (q.x - K.x) * u, y: K.y + (q.y - K.y) * u, z: K.z + (q.z - K.z) * u }, lx = (h.x - L.x) * Math.cos(o.p.arahKam) - (h.z - L.z) * Math.sin(o.p.arahKam), ly = h.y - L.y;
        if (Math.hypot((lx - o.r.kepala.x) / (o.r.R * 1.08), (ly - o.r.kepala.y) / o.r.R) < 1 || (Math.abs(lx - o.r.dasar.x) < O.kartu.badan.lebar * 0.5 && ly > 0.3 && ly < o.r.leher.y)) kena = O.nama; }
      for (const b of this.benda.values()) { if (kena || !b.mesh.visible || b.mesh.rotation.x) continue; const m = b.mesh.position, [w, l] = BENDA[b.data.jenis], s = b.data.besar ?? 1, c = { x: m.x, y: m.y + (l * s) / 2, z: m.z }, d = Math.hypot(q.x - K.x, q.z - K.z), e = Math.hypot(c.x - K.x, c.z - K.z); if (e > d + 0.02) continue;
        const u = e / d, dx = K.x + (q.x - K.x) * u - c.x, dy = K.y + (q.y - K.y) * u - c.y, dz = K.z + (q.z - K.z) * u - c.z; if (Math.abs(dy) < (l * s) * 0.45 && Math.hypot(dx, dz) < w * s * 0.4) kena = b.data.nama; }
      if (!kena && (this.set.halang ?? []).some((k) => kenaKotak(K, q, k) < 0.93)) kena = 'perabot';
      if (kena) { n += 1; oleh[kena] = (oleh[kena] ?? 0) + 1; } }
    return { bagian: +(n / titik.length).toFixed(2), ...(n ? { oleh: Object.entries(oleh).sort((x, z) => z[1] - x[1])[0][0] } : {}) };
  }
  /** Data layar untuk pemeriksaan mutu: letak kepala dan subtitle dalam bagian layar 0-1. */
  laporan(t) {
    this.atur(t); this.kam.updateMatrixWorld(); const hasil = {};
    for (const P of this.pelaku.values()) { if (!this.keadaan[P.nama]) continue; const { p, r } = this.keadaan[P.nama], a = p.arahKam, ke = (x, y) => { const v = new THREE.Vector3(p.letak.x + Math.cos(a) * x, p.letak.y + y, p.letak.z - Math.sin(a) * x); const j = v.clone().applyMatrix4(this.kam.matrixWorldInverse).z; v.project(this.kam); return [(v.x + 1) / 2, (1 - v.y) / 2, -j]; };
      const c = ke(r.kepala.x, r.kepala.y), q = ke(r.kepala.x + r.R, r.kepala.y); hasil[P.nama] = { kepala: [+c[0].toFixed(3), +c[1].toFixed(3)], jari: +Math.abs(q[0] - c[0]).toFixed(3), jarak: +c[2].toFixed(2), putar: +p.putar_kepala.toFixed(2), tangan: r.tangan.map((h) => ke(h.x, h.y).slice(0, 2).map((v) => +v.toFixed(3))), tapak: [p.kaki_kiri, p.kaki_kanan].map((f) => ({ x: +(p.letak.x + Math.cos(a) * f.x).toFixed(4), menapak: f.menapak ?? true })), letak: [p.letak.x, p.letak.y, p.letak.z], tutup: this.tutupWajah(P) }; }
    const k = this.kamera.pada(t), c = { x: k.tx, y: k.ty, z: k.tz }, tinggi = 2 * Math.hypot(k.px - k.tx, k.pz - k.tz) * Math.tan(derajat(k.fov) / 2);
    return { t, kamera: this.kam.position.toArray(), depan: +this.kamera.latarDepan({ x: k.px, y: k.py, z: k.pz }, c, tinggi, t).toFixed(2), tokoh: hasil };
  }
}
