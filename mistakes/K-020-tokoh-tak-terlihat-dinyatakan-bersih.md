# K-020: tokoh tidak terlihat, pemeriksa tetap menyatakan bersih
Status: dicegah
Kata kunci: masuk, luar, muncul, pemeriksa, kosong, pintu

## Gejala
Setengah video `episode-lima` berisi ruangan kosong dengan suara. Pemeriksa hanya melaporkan dua benda terlalu jauh.

## Penyebab
1. `susun()` mencari tokoh yang baru masuk sebelum posisi adegan dibaca, sehingga semua yang berjalan dianggap tamu dan disembunyikan sampai langkah pertamanya.
2. Tes fitur itu tidak memuat tokoh yang sudah hadir lalu berjalan.
3. Semua pemeriksaan membaca tokoh yang ada di layar. Yang tidak ada tidak pernah diperiksa.

## Pencegahan
Temuan `pembicara_tidak_ada` di `panggung/mutu.py`. Tes: `test_tokoh_yang_sudah_ada_lalu_berjalan_bukan_tamu`, `test_pembicara_yang_tidak_ada_di_panggung`. Peran penonton di `alat/crew.py` melihat gambar sebelum render; dialah yang menemukan cacat ini.

## Asal
Log `2027-01-01-10-kru`.
