# Membuat yang belum ada

Cari dulu. Bila tidak ada, pilih yang paling sederhana.

## Gerak: merangkai bagian tubuh
```json
{"name": "kepleset", "purpose": "terpeleset lalu menyeimbangkan badan", "steps": [
  {"duration": 0.15, "body": {"tilt": -25}, "hand_left": {"side": 0.8, "top": 0.5}, "hand_right": {"side": 0.8, "top": 0.3}, "face": {"wide_eyes": 1}, "quality": "jerky"},
  {"duration": 0.4, "body": {"tilt": 14}},
  {"duration": 0.5, "body": {"tilt": 0}, "face": {"wide_eyes": 0}, "quality": "soft"}]}
```
Bagian: `head` (`turn`, `lift`, `tilt`), `body` (`turn`, `tilt`, `lean`, `rise`, `crouch`, `shift`, `squash`), `hand_left` dan `hand_right` (`side`, `top`, `front`: -1 sampai 1), `face`. Sudut dalam derajat. `quality`: plain, soft, heavy, hesitant, jerky, springy. Kirim dengan `create("gesture", ...)`, atau tulis langsung di `do`.

Arti `face`: `eyelids` 1 terbuka dan **0 terpejam**; `wide_eyes` 1 melotot; `squint` 1 mata tersenyum; `smile` -1 cemberut sampai 1; `brows` -1 turun sampai 1 naik; `brow_tilt` 1 marah, -1 sedih; `brow_split` satu alis naik; `open` mulut terbuka; `round` mulut membentuk O; `mouth_tilt` senyum sebelah; `width` 1 lebar mulut biasa; `waver` bibir gemetar; `gaze_y` -1 ke bawah sampai 1 ke atas; `cheeks` merona; `sweat` tetes. Untuk ekspresi biasa pakai `emotion`, termasuk `asleep`.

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
- Kirim `{"name", "purpose", "content", "example", "code"}` dengan `create("module", ...)`. `content` menjelaskan masukan, `example` nilai siap pakai.
- Kode hanya berisi `export function build`. `create(...)` adalah alat, jangan ditulis di dalam kode.
- Semua dihitung dari `t`. Tanpa `Date`, `Math.random`, impor, jaringan, atau `document`. Kanvas: `api.canvas(w, h)`.
- `api`: THREE, group, style, mood, set, seed, locate(nama, t), canvas, random, noise, spring, smooth, clamp, mix, bump.
- Sumbu: x kanan, y atas, z ke arah kamera. Satuan meter. Tokoh setinggi sekitar 1,6.

## Set: hubungan, bukan koordinat
```json
{"id": "pos_ronda@1", "name": "Pos Ronda", "purpose": "obrolan malam", "size": [5, 4, 2.8],
 "floor": "semen:#b8ab98", "walls": {"top": "cat:#d9c08a", "bottom": "panel:#5f7488", "trim": "#6f4028"},
 "props": [
  {"name": "meja", "kind": "meja", "position": {"relation": "area", "x": 0, "z": -0.1}},
  {"name": "kursi1", "kind": "kursi", "position": {"relation": "left_of", "to": "meja"}, "look_at": "meja"},
  {"name": "jam", "kind": "jam", "position": {"relation": "on_wall", "to": "back_wall", "shift": 0.3, "height": 1.7}},
  {"name": "termos", "kind": "termos", "position": {"relation": "on_top_of", "to": "meja"}}],
 "points": [
  {"name": "right_of_table", "position": {"relation": "right_of", "to": "meja", "distance_apart": 0.3}, "look_at": "meja"},
  {"name": "front", "position": {"relation": "area", "x": -0.5, "z": 0.7}},
  {"name": "seat", "kind": "sit", "of": "kursi1"},
  {"name": "on_table", "kind": "surface", "of": "meja"}]}
```
Nama benda: `search("furniture")`. `area`: x dan z dari -1 sampai 1. Contoh lengkap ada di `library/layouts/`. Pemeriksa menyebut hubungan dan letak yang benar bila salah. Membuat set butuh Blender dan beberapa menit.

## Tokoh
Salin kartu di `characters/` yang paling mirip, ganti `id`, lalu ubah siluet dulu (tinggi kaki, lebar badan, bentuk rambut), baru warna. Supaya terbaca perempuan, jangan hanya memanjangkan rambut: pakai juga `face.eyes.lashes` (0.4 sampai 1.6), `face.mouth.color`, `face.blush`, atau `head.earrings` (`{"kind": "butir", "color": "#f3d9a0", "size": 0.055}`); pakai tipis-tipis supaya tidak menor, contoh di `characters/ayu@3`. Jangan meniru tokoh yang sudah terkenal. Figuran: `create("extra", {"number": 7})`.

Bentuk yang membuat tokoh langsung berbeda (semua boleh tidak ada):
- `head.shape`: `square` 0..1 kepala kotak, `taper` + atas lebar, `point` puncak lancip, `chin` dagu lancip.
- `head.top_ears` `{"kind": "cat|round|long|floppy|horn|antenna", "size": 0.5}`, `head.patch` (warna muka), `head.marks` (loreng, bintik), `head.hat` (topi, peci, caping, bucket, beanie, helmet, chef, crown, bow).
- `face.eyes.kind`: dot, white, tall, line, square; `count: 1` mata satu. `face.nose.kind`: button, round, snout (moncong), beak (paruh). `face.beard`.
- `body`: `belly` perut, `box` badan kotak, `hand` mitten atau claw, `tail` (thin, bushy, short, flat). `clothes.feet`: boot atau bare. Pakaian `tanpa` untuk hewan dan robot.
