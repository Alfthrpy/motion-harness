# K-020: tokoh tidak terlihat, pemeriksa tetap menyatakan bersih
Status: dicegah
Kata kunci: masuk, luar, muncul, pemeriksa, kosong, pintu

## Gejala
Setengah video `episode-lima` berisi ruangan kosong dengan suara. Pemeriksa hanya melaporkan dua benda terlalu jauh.

## Penyebab
1. `compile_plan()` mencari tokoh yang baru masuk sebelum posisi adegan dibaca, sehingga semua yang berjalan dianggap tamu dan disembunyikan sampai langkah pertamanya.
2. Tes fitur itu tidak memuat tokoh yang sudah hadir lalu berjalan.
3. Semua pemeriksaan membaca tokoh yang ada di layar. Yang tidak ada tidak pernah diperiksa.

## Pencegahan
Temuan `pembicara_tidak_ada` di `stage/quality.py`. Tes: `test_present_character_who_walks_is_not_a_guest`, `test_speaker_missing_from_stage`. Peran penonton di `tools/crew.py` melihat gambar sebelum render; dialah yang menemukan cacat ini.

## Asal
Log `2027-01-01-10-crew`.
