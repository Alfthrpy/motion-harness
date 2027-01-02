# Tokoh

Cara termudah: kirim orangnya, mesin yang menggambar.
```json
{"name": "Gembul", "role": "naga kecil penjaga kue", "traits": "penakut, manja", "speaking_style": "pelan dan gemetar", "voice": {"dalang": "F3"},
 "brief": {"species": "katak", "build": "mungil", "outfit": "tanpa", "age": "anak", "gender": "netral", "hat": "", "extras": []},
 "change": {"color": {"skin": "#5fb35a"}, "drawn": [{"on": "body", "at": [150, 0.8], "mirror": true, "curved": true, "color": "#8fd3ff", "points": [[0, 0], [0.5, 0.7], [1.3, 0.9], [0.6, -0.3]]}]}}
```
Pilihan `brief`: species: manusia/kucing/anjing/rubah/serigala/kelinci/beruang/panda/monyet/tikus/sapi/kambing/babi/bebek/ayam/burung/katak/buaya/robot/monster/alien/benda/sayur; build: biasa/kurus/gempal/tinggi/mungil/kekar; outfit: santai/kantor/kerja/warung/tradisional/rapi/jalanan/gamis/tanpa; age: anak/muda/dewasa/tua; gender: perempuan/laki-laki/netral; hat: kosong/caping/bucket/beanie/helmet/chef/crown/bow/topi/peci; extras: kacamata/kumis/jenggot/kerudung/anting/celemek/dasi/kartu/botak. `change` menimpa bagian kartu mana pun; cara `drawn` ada di bawah. Hanya bila itu belum cukup, tulis kartunya lengkap:

Salin kartu di `characters/` yang paling mirip, ganti `id`, lalu ubah siluet dulu (tinggi kaki, lebar badan, bentuk rambut), baru warna. Supaya terbaca perempuan, jangan hanya memanjangkan rambut: pakai juga `face.eyes.lashes` (0.4 sampai 1.6), `face.mouth.color`, `face.blush`, atau `head.earrings` (`{"kind": "butir", "color": "#f3d9a0", "size": 0.055}`); pakai tipis-tipis supaya tidak menor, contoh di `characters/ayu@3`. Jangan meniru tokoh yang sudah terkenal. Figuran: `create("extra", {"number": 7})`.

Bentuk yang membuat tokoh langsung berbeda (semua boleh tidak ada):
- `head.shape`: `square` 0..1 kepala kotak, `taper` + atas lebar, `point` puncak lancip, `chin` dagu lancip.
- `head.top_ears` `{"kind": "cat|round|long|floppy|horn|antenna", "size": 0.5}`, `head.patch` (warna muka), `head.marks` (loreng, bintik), `head.hat` (topi, peci, caping, bucket, beanie, helmet, chef, crown, bow).
- `face.eyes.kind`: dot, white, tall, line, square; `count: 1` mata satu. `face.nose.kind`: button, round, snout (moncong), beak (paruh). `face.beard`.
- `drawn`: bagian yang kamu gambar sendiri bila daftar ini tidak cukup, misalnya sayap atau tanduk rusa. Lihat di bawah.
- `body`: `belly` perut, `box` badan kotak, `hand` mitten atau claw, `tail` (thin, bushy, short, flat). `clothes.feet`: boot atau bare. Pakaian `tanpa` untuk hewan dan robot.

## Tokoh yang belum ada bagiannya
Kartu tokoh menerima `drawn`: bagian yang kamu gambar sendiri. Ia ikut berputar, miring, dan terayun bersama tokohnya.
```json
"drawn": [
  {"name": "sayap", "on": "body", "at": [150, 0.8], "mirror": true, "curved": true, "sway": 0.5, "color": "#8fd3ff",
   "points": [[0, 0], [0.5, 0.7], [1.3, 0.9], [1.1, 0.1], [0.6, -0.3]]},
  {"name": "bekas luka", "on": "head", "at": [25, -5], "flat": true, "open": true, "width": 0.05, "color": "#aa3333", "points": [[-0.1, 0.15], [0.1, -0.15]]}]
```
- `at`: `[bujur, lintang]` di kepala, `[bujur, tinggi 0..1]` di badan. Bujur 0 depan, 90 samping, 180 belakang.
- `points` mengelilingi jangkar. Di kepala satuannya jari-jari kepala, di badan tinggi badan. y ke atas.
- `mirror` membuat pasangannya. `flat` menempel di permukaan. `open` garis, bukan bidang. `sway` seberapa terayun.
- Bagian yang punya `name` bisa digerakkan. Terus-menerus lewat kartu: `"flap": [12, 2]` (derajat, kali per detik). Pada kata tertentu lewat gerak: `{"do": {"steps": [{"duration": 0.15, "drawn": {"sayap": {"angle": 45}}}, {"duration": 0.15, "drawn": {"sayap": {"angle": -20}}}]}}`. Isinya `angle` derajat, `grow` (-1 hilang, 0 biasa, 1 dua kali lebih besar), `side`, `up`.
