---
id: SPEC-002
judul: Kontrak render
milestone: M1
status: draf
---
# SPEC-002: Kontrak render

Fondasi yang membuat hasil bisa diulang, diparalelkan, dan diperiksa per frame.

## Kontrak
- Setiap bagian gambar menyediakan `gambar(waktu, konteks)`. Hasilnya hanya bergantung pada masukan itu.
- Acak selalu memakai seed dari proyek. Pegas dan gerak susulan dihitung dengan rumus tertutup atau prasimulasi yang disimpan.
- Aset wajib selesai dimuat sebelum frame pertama. Aset yang hilang adalah galat, bukan gambar kosong.

## Mode
| Mode | Guna |
|---|---|
| `preview` | Beberapa frame pilihan, resolusi kecil, untuk agen |
| `draft` | Video penuh resolusi rendah |
| `final` | 1080 x 1920, 30 fps, blur gerak |

## Syarat
- Frame yang dirender sendirian sama dengan frame yang sama dari render penuh.
- Render terputus bisa dilanjutkan tanpa mengulang frame yang sudah jadi.
- Mengubah satu baris hanya merender ulang rentang yang terpengaruh.
- Rasio lain (1:1, 16:9) didukung lewat pengaturan, bukan kode terpisah.
