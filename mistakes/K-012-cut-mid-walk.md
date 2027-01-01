# K-012: Tes satu aksi lolos, dua aksi bertumpuk menghasilkan NaN
Status: dicegah
Kata kunci: gerak, NaN, jalan, rute

## Gejala
Video 60 detik buatan Ember kehilangan satu tokoh selama 15 detik: ia berjalan memutari bangku lalu disuruh duduk sebelum sampai. Semua tes gerak lolos.

## Penyebab
Arah jalan memutar dibaca dari ruas jalan yang aktif. Aksi lain menggantikan ruas itu sehingga arahnya kosong. Tes hanya mencoba tiap aksi sendirian.

## Pencegahan
- Tes di `tests/js/motion.test.js` memotong jalan memutar dengan lima aksi lain pada empat jeda.
- `periksa` berhenti dengan pesan jelas bila letak tokoh bukan angka.
