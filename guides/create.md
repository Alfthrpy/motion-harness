# Membuat yang belum ada

Cari dulu. Bila tidak ada, pilih yang paling sederhana.

## Gerak: merangkai bagian tubuh
```json
{"nama": "kepleset", "guna": "terpeleset lalu menyeimbangkan badan", "langkah": [
  {"lama": 0.15, "badan": {"miring": -25}, "tangan_kiri": {"samping": 0.8, "atas": 0.5}, "tangan_kanan": {"samping": 0.8, "atas": 0.3}, "wajah": {"belalak": 1}, "kualitas": "tersentak"},
  {"lama": 0.4, "badan": {"miring": 14}},
  {"lama": 0.5, "badan": {"miring": 0}, "wajah": {"belalak": 0}, "kualitas": "lembut"}]}
```
Bagian: `kepala` (putar, angkat, miring), `badan` (putar, miring, condong, naik, jongkok, geser, gepeng), `tangan_kiri` dan `tangan_kanan` (samping, atas, depan: -1 sampai 1), `wajah`. Sudut dalam derajat. Kualitas: biasa, lembut, berat, ragu, tersentak, pegas. Kirim dengan `create("gerak", ...)`, atau tulis langsung di `lakukan`.

Arti `wajah`: `kelopak` 1 terbuka dan **0 terpejam**; `belalak` 1 melotot; `sipit` 1 mata tersenyum; `senyum` -1 cemberut sampai 1; `alis` -1 turun sampai 1 naik; `alis_miring` 1 marah, -1 sedih; `alis_beda` satu alis naik; `buka` mulut terbuka; `bulat` mulut membentuk O; `mulut_miring` senyum sebelah; `lebar` 1 lebar mulut biasa; `gelombang` bibir gemetar; `tatap_y` -1 ke bawah sampai 1 ke atas; `pipi` merona; `keringat` tetes. Untuk ekspresi biasa pakai `emosi`, termasuk `tidur`.

## Modul: kode untuk hujan, kendaraan, grafik, efek
```js
export function build(api, data) {
  const { THREE, group, seed, random } = api, n = data.jumlah ?? 200;
  const m = new THREE.InstancedMesh(new THREE.BoxGeometry(0.01, 0.18, 0.01), new THREE.MeshBasicMaterial({ color: '#bcd3e6', transparent: true, opacity: 0.6 }), n);
  group.add(m); const M = new THREE.Matrix4();
  return { draw(t) {
    for (let i = 0; i < n; i++) { const y = 4 - ((random(seed, i, 'y') * 4 + t * 7) % 4); M.setPosition(random(seed, i, 'x') * 8 - 4, y, random(seed, i, 'z') * 6 - 3); m.setMatrixAt(i, M); }
    m.instanceMatrix.needsUpdate = true;
  } };
}
```
- Kirim `{"nama", "guna", "isi", "contoh", "kode"}` dengan `create("modul", ...)`. `isi` menjelaskan masukan, `contoh` nilai siap pakai.
- Kode hanya berisi `export function build`. `create(...)` adalah alat, jangan ditulis di dalam kode.
- Semua dihitung dari `t`. Tanpa `Date`, `Math.random`, impor, jaringan, atau `document`. Kanvas: `api.canvas(w, h)`.
- `api`: THREE, group, style, mood, set, seed, locate(nama, t), canvas, random, noise, spring, smooth, clamp, mix, bump.
- Sumbu: x kanan, y atas, z ke arah kamera. Satuan meter. Tokoh setinggi sekitar 1,6.

## Set: hubungan, bukan koordinat
```json
{"id": "pos_ronda@1", "nama": "Pos Ronda", "guna": "obrolan malam", "ukuran": [5, 4, 2.8],
 "lantai": "semen:#b8ab98", "dinding": {"atas": "cat:#d9c08a", "bawah": "panel:#5f7488", "lis": "#6f4028"},
 "benda": [
  {"nama": "meja", "jenis": "meja", "letak": {"hub": "area", "x": 0, "z": -0.1}},
  {"nama": "kursi1", "jenis": "kursi", "letak": {"hub": "di_kiri", "ke": "meja"}, "menghadap": "meja"},
  {"nama": "jam", "jenis": "jam", "letak": {"hub": "di_dinding", "ke": "dinding_belakang", "geser": 0.3, "tinggi": 1.7}},
  {"nama": "termos", "jenis": "termos", "letak": {"hub": "di_atas", "ke": "meja"}}],
 "titik": [
  {"nama": "kanan_meja", "letak": {"hub": "di_kanan", "ke": "meja", "jarak": 0.3}, "menghadap": "meja"},
  {"nama": "depan", "letak": {"hub": "area", "x": -0.5, "z": 0.7}},
  {"nama": "duduk", "jenis": "duduk", "pada": "kursi1"},
  {"nama": "atas_meja", "jenis": "taruh", "pada": "meja"}]}
```
Nama benda: `search("benda_set")`. `area`: x dan z dari -1 sampai 1. Contoh lengkap ada di `library/layouts/`. Pemeriksa menyebut hubungan dan letak yang benar bila salah. Membuat set butuh Blender dan beberapa menit.

## Tokoh
Salin kartu di `characters/` yang paling mirip, ganti `id`, lalu ubah siluet dulu (tinggi kaki, lebar badan, bentuk rambut), baru warna. Supaya terbaca perempuan, jangan hanya memanjangkan rambut: pakai juga `wajah.mata.bulu` (0.4 sampai 1.6), `wajah.mulut.warna`, `wajah.rona`, atau `kepala.anting` (`{"jenis": "butir", "warna": "#f3d9a0", "ukuran": 0.055}`); pakai tipis-tipis supaya tidak menor, contoh di `characters/ayu@3`. Jangan meniru tokoh yang sudah terkenal. Figuran: `create("figuran", {"nomor": 7})`.
