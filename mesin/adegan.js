// Merakit satu video dari rencana.json lalu menggambar waktu mana pun: gambar(t) tidak bergantung pada frame sebelumnya.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { acak, campur, derajat, jepit } from './waktu.js';
import { gambarTokoh, rangka } from './badan.js';
import { Pelaku } from './gerak.js';
import { Kamera } from './kamera.js';
import { BENDA, RiwayatBenda } from './benda.js';
import { Akhir } from './akhir.js';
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
    this.adegan = new THREE.Scene(); this.adegan.background = new THREE.Color(this.suasana.latar);
    this.kam = new THREE.PerspectiveCamera(32, this.w / this.h, 0.1, 60); this.akhir = new Akhir(this.w, this.h, gaya, this.suasana, mati);
    await this.muatSet(R);

    const dunia = (this.dunia = { seed: R.seed ?? R.id ?? 'panggung', titik: this.set.titik, emosi, letak: (n, t, dari) => this.letak(n, t, dari), kepala: (n, t) => this.kepala(n, t), tangan: (n, s, t) => this.tangan(n, s, t) });
    this.pelaku = new Map(); this.benda = new Map(); this.potretKam = { x: 0, z: 5 };
    for (const d of R.benda ?? []) { if (!BENDA[d.jenis] && !d.modul) throw new Error(`Benda "${d.jenis}" tidak ada. Pilih: ${Object.keys(BENDA).join(', ')}`); this.benda.set(d.nama, new RiwayatBenda(d, dunia)); }
    const kartu = Object.fromEntries(await Promise.all([...new Set(R.tokoh.map((t) => t.kartu))].map(async (k) => [k, await ambil(`/tokoh/${k}.json`)])));
    // dua tahap: letak awal dulu, supaya tokoh bisa saling menatap sejak kejadian pertama
    for (const d of R.tokoh) for (const e of d.kejadian ?? []) if (e.lakukan === 'beri') { const x = R.tokoh.find((o) => o.nama === e.ke); if (x && !(x.kejadian ?? []).some((o) => o.lakukan === '_terima' && o.t === e.t + 0.15)) (x.kejadian ??= []).push({ t: e.t + 0.15, lakukan: '_terima', dari: d.nama }); }
    for (const d of R.tokoh) { const q = this.tempat(d.di); this.pelaku.set(d.nama, { awal: q, kartu: kartu[d.kartu] }); }
    for (const d of R.tokoh) { const q = this.pelaku.get(d.nama).awal;
      const duduk = d.duduk ?? (q.jenis === 'duduk' ? { tinggi: q.tinggi } : null);
      const P = new Pelaku(kartu[d.kartu], { ...d, letak: [q.x, q.lantai ?? 0, q.z], hadap: d.hadap ?? q.hadap ?? 0, duduk }, dunia); this.pelaku.set(d.nama, P); this.catatBenda(P, d); }
    for (const P of this.pelaku.values()) this.galat.push(...P.peringatan);
    for (const P of this.pelaku.values()) this.lembar(P, rapat ?? Math.round(this.h * 0.55));
    this.siapkanBenda(rapat ?? Math.round(this.h * 0.55));
    await this.muatModul(R.modul ?? []);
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
        const pancar = m.emissive && m.emissive.r + m.emissive.g + m.emissive.b > 0.01;
        o.material = new THREE.MeshBasicMaterial({ map: m.map ?? null, color: pancar ? m.emissive.clone() : m.color, vertexColors: !!o.geometry.attributes.color, transparent: m.transparent || m.opacity < 1, opacity: m.opacity, side: m.side, ...(pancar ? {} : { lightMap: peta, lightMapIntensity: Math.PI * (set.skala_cahaya?.[R.suasana] ?? 1) }) });
        if (pancar && o.material.map) o.material.map = m.emissiveMap ?? m.map; if (o.material.transparent) o.material.depthWrite = false; });
      this.adegan.add(glb.scene); this.glb = glb.scene;
      const bayang = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ color: this.gaya.warna.bayangan, opacity: set.bayangan ?? 0.34 })); bayang.rotation.x = -Math.PI / 2; bayang.position.y = 0.006; bayang.receiveShadow = true; this.adegan.add(bayang);
    }
    if (set.kode) { const m = await import(`${akar}/${set.kode}`); this.setHidup = await m.bangun({ THREE, adegan: this.adegan, gaya: this.gaya, suasana: S, set, ...alatGambar }); }
  }

  /** Modul buatan agen: {bangun(alat, isi) -> {gambar(t)}}; lihat SPEC-011. */
  async muatModul(daftar) {
    this.modul = [];
    for (const m of daftar) { const kode = await import(m.jalur ?? `/modul/${m.nama}.js`);
      const grup = new THREE.Group(); grup.name = `modul:${m.nama}`; const q = m.di ? this.tempat(m.di) : null; if (q) { grup.position.set(q.x, q.y, q.z); if (q.hadap) grup.rotation.y = derajat(q.hadap); } this.adegan.add(grup);
      const hidup = await kode.bangun({ THREE, grup, adegan: grup, gaya: this.gaya, suasana: this.suasana, set: this.set, seed: this.dunia.seed, letak: (n, t) => this.letak(n, t), ...alatGambar }, m.isi ?? {});
      if (typeof hidup?.gambar !== 'function') throw new Error(`Modul "${m.nama}": bangun() harus mengembalikan {gambar(t)}`); this.modul.push({ ...m, grup, hidup }); }
  }

  tempat(n) {
    if (Array.isArray(n)) return { x: n[0], y: n.length > 2 ? n[1] : 0, z: n.at(-1), lantai: 0 };
    const q = this.set.titik[n]; if (!q) throw new Error(`Titik "${n}" tidak ada di set ${this.R.set}. Pilih: ${Object.keys(this.set.titik).join(', ')}`);
    return { x: q.pos[0], y: q.pos[1], z: q.pos[2], lantai: q.lantai ?? (q.jenis === 'taruh' || q.jenis === 'pandang' ? undefined : 0), hadap: q.hadap, jenis: q.jenis, tinggi: q.tinggi };
  }
  letak(n, t) {
    if (n === 'kamera') return { x: this.potretKam.x, y: 1.5, z: this.potretKam.z };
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
    for (const e of d.kejadian ?? []) { const b = this.benda.get(e.benda); if (!b) { if (['ambil', 'taruh', 'beri'].includes(e.lakukan)) this.galat.push(`${d.nama}: benda "${e.benda}" tidak ada`); continue; }
      const sisi = e.tangan ?? 'kanan';
      if (e.lakukan === 'ambil') b.pindah(e.t, { pegang: d.nama, sisi }); if (e.lakukan === 'taruh') b.pindah(e.t, { titik: e.di ?? b.asal });
      if (e.lakukan === 'beri') b.pindah(e.t + 0.45, { pegang: e.ke, sisi: 'kanan' }); }
  }

  lembar(P, rapat) {
    const k = document.createElement('canvas'); k.width = Math.round(LEBAR * rapat); k.height = Math.round(TINGGI * rapat);
    const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.premultiplyAlpha = true; x.generateMipmaps = true; x.minFilter = THREE.LinearMipmapLinearFilter; x.anisotropy = 4;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(LEBAR, TINGGI).translate(0, TINGGI / 2 - BAWAH, 0), new THREE.MeshBasicMaterial({ map: x, transparent: true, premultipliedAlpha: true, alphaTest: 0.03, color: this.suasana.warna_tokoh }));
    m.castShadow = true; m.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: x, alphaTest: 0.5 }); this.adegan.add(m);
    const bayang = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.5).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: this.noda(), transparent: true, depthWrite: false, color: this.gaya.warna.bayangan })); bayang.renderOrder = 1; this.adegan.add(bayang);
    Object.assign(P, { kanvas: k, c: k.getContext('2d'), tekstur: x, mesh: m, bayang, rapat });
  }
  noda() { if (this._noda) return this._noda; const k = document.createElement('canvas'); k.width = k.height = 128; const c = k.getContext('2d'), q = c.createRadialGradient(64, 64, 4, 64, 64, 62); q.addColorStop(0, 'rgba(255,255,255,.75)'); q.addColorStop(0.45, 'rgba(255,255,255,.36)'); q.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = q; c.fillRect(0, 0, 128, 128); return (this._noda = new THREE.CanvasTexture(k)); }
  siapkanBenda(rapat) {
    for (const b of this.benda.values()) { const [w, h, f] = BENDA[b.data.jenis], s = b.data.besar ?? 1, k = document.createElement('canvas'), R = rapat * 1.3; k.width = Math.ceil(w * R); k.height = Math.ceil(h * R); const c = k.getContext('2d'); c.translate(k.width / 2, k.height - 2); c.scale(R, -R); f(c, this.g, b.data);
      const x = new THREE.CanvasTexture(k); x.colorSpace = THREE.SRGBColorSpace; x.premultiplyAlpha = true;
      b.mesh = new THREE.Mesh(new THREE.PlaneGeometry(w * s, h * s).translate(0, (h * s) / 2, 0), new THREE.MeshBasicMaterial({ map: x, transparent: true, premultipliedAlpha: true, alphaTest: 0.05, color: this.suasana.warna_tokoh })); b.mesh.castShadow = true; b.mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: x, alphaTest: 0.5 }); this.adegan.add(b.mesh); }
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
    this.keadaan = {};
    for (const P of this.pelaku.values()) {
      const p = P.pose(t, this.kamSekarang, this.gaya.kamera.curang), c = P.c; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, P.kanvas.width, P.kanvas.height);
      c.setTransform(P.rapat, 0, 0, -P.rapat, P.kanvas.width / 2, P.kanvas.height - BAWAH * P.rapat);
      const r = gambarTokoh(c, P.kartu, p, this.g); if (this.gaya.tokoh.sesudah) this.bubuh(P); P.tekstur.needsUpdate = true;
      P.mesh.position.set(p.letak.x, p.letak.y, p.letak.z); P.mesh.rotation.y = p.arahKam; P.mesh.material.color.copy(this.warnaDi(p.letak.x, p.letak.z));
      const tinggi = p.naik; P.bayang.position.set(p.letak.x + Math.cos(p.arahKam) * p.geser, p.letak.y + 0.012, p.letak.z); P.bayang.material.opacity = 0.62 / (1 + tinggi * 5); P.bayang.scale.setScalar(1 + tinggi); P.bayang.visible = !(p.duduk > 0.5);
      this.keadaan[P.nama] = { p, r };
    }
    for (const b of this.benda.values()) { const q = b.letak(t); b.mesh.visible = !!q; if (!q) continue; b.mesh.position.set(q.x, q.y, q.z); b.mesh.rotation.y = Math.atan2(k.px - q.x, k.pz - q.z); }
    this.setHidup?.gambar?.(t); for (const m of this.modul) { const on = t >= (m.mulai ?? -1) && t <= (m.sampai ?? 1e9); m.grup.visible = on; if (on) m.hidup.gambar(t - Math.max(0, m.mulai ?? 0), t); }
  }
  bubuh(P) { const s = this.gaya.tokoh.sesudah, c = P.c, W = P.kanvas.width, H = P.kanvas.height; c.setTransform(1, 0, 0, 1, 0, 0); // tepi kertas dan tekstur untuk gaya lain
    if (s.tepi) { const b = (this._b ??= document.createElement('canvas')); b.width = W; b.height = H; const d = b.getContext('2d'); d.drawImage(P.kanvas, 0, 0); d.globalCompositeOperation = 'source-in'; d.fillStyle = s.tepi; d.fillRect(0, 0, W, H); const n = P.rapat * s.lebar; c.globalCompositeOperation = 'destination-over'; for (let a = 0; a < 16; a++) c.drawImage(b, Math.cos(a * 0.3927) * n, Math.sin(a * 0.3927) * n); }
    if (s.butir) { if (!this._t) { const n = (this._t = document.createElement('canvas')); n.width = n.height = 256; const d = n.getContext('2d'), q = d.createImageData(256, 256); for (let i = 0; i < 65536; i++) { const v = acak('butir', i); q.data.set([60, 30, 50, v < s.butir ? 150 * acak('b2', i) : 0], i * 4); } d.putImageData(q, 0, 0); } c.globalCompositeOperation = 'source-atop'; c.fillStyle = c.createPattern(this._t, 'repeat'); c.fillRect(0, 0, W, H); }
    c.globalCompositeOperation = 'source-over'; }

  /** Gambar frame pada waktu t ke this.kanvas. */
  gambar(t) {
    const n = this.sampel, c = this.c, buka = (this.gaya.akhir.blur / this.R.fps);
    for (let i = 0; i < n; i++) { this.atur(n > 1 ? t + buka * (i / (n - 1) - 0.5) : t); this.akhir.gambar(this.r, this.adegan, this.kam, this.fokus, acak('grain', Math.round(t * 1000), i)); c.globalAlpha = 1 / (i + 1); c.drawImage(this.r.domElement, 0, 0); }
    c.globalAlpha = 1; this.subtitle(t); return this.kanvas;
  }
  subtitle(t) {
    const s = (this.R.subtitle ?? []).find((x) => t >= x.t && t < x.sampai); if (!s) return; const c = this.c, H = this.gaya.huruf, u = this.w * 0.088, u2 = Math.min(1, 0.86 + (t - s.t) * 2.2);
    c.save(); c.translate(this.w / 2, this.h * (s.y ?? 0.7)); c.font = `800 ${u}px "Baloo 2"`; const lebar = c.measureText(s.teks).width, z = Math.min(1, (this.w * 0.88) / lebar) * u2; c.scale(z, z); c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round'; c.lineWidth = u * 0.24; c.strokeStyle = H.garis; c.strokeText(s.teks, 0, 0); c.fillStyle = s.warna ?? H.isi; c.fillText(s.teks, 0, 0); c.restore();
  }

  /** Data layar untuk pemeriksaan mutu: letak kepala dan subtitle dalam bagian layar 0-1. */
  laporan(t) {
    this.atur(t); this.kam.updateMatrixWorld(); const hasil = {};
    for (const P of this.pelaku.values()) { const { p, r } = this.keadaan[P.nama], a = p.arahKam, ke = (x, y) => { const v = new THREE.Vector3(p.letak.x + Math.cos(a) * x, p.letak.y + y, p.letak.z - Math.sin(a) * x); const j = v.clone().applyMatrix4(this.kam.matrixWorldInverse).z; v.project(this.kam); return [(v.x + 1) / 2, (1 - v.y) / 2, -j]; };
      const c = ke(r.kepala.x, r.kepala.y), q = ke(r.kepala.x + r.R, r.kepala.y); hasil[P.nama] = { kepala: [+c[0].toFixed(3), +c[1].toFixed(3)], jari: +Math.abs(q[0] - c[0]).toFixed(3), jarak: +c[2].toFixed(2), putar: +p.putar_kepala.toFixed(2), tangan: r.tangan.map((h) => ke(h.x, h.y).slice(0, 2).map((v) => +v.toFixed(3))), tapak: [p.kaki_kiri, p.kaki_kanan].map((f) => ({ x: +(p.letak.x + Math.cos(a) * f.x).toFixed(4), menapak: f.menapak ?? true })), letak: [p.letak.x, p.letak.y, p.letak.z] }; }
    return { t, kamera: this.kam.position.toArray(), tokoh: hasil };
  }
}
