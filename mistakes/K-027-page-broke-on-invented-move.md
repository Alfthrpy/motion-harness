# K-027: halaman video rusak karena gerak karangan
Status: dicegah
Kata kunci: unhashable, dict, 400, halaman video, gerak bebas, do, show_prop

## Gejala
Halaman video di aplikasi menampilkan "Tidak bisa dibuka. Unhashable type: 'dict'" dan `/api/video/<id>` membalas 400, padahal agen tetap bekerja dan videonya jadi.

## Penyebab
`do` boleh berupa nama atau gerak karangan (objek berisi `steps`). Sutradara bertahap memakai bentuk kedua untuk menunjukkan, memakai, dan menyembunyikan benda, sedangkan `app._describe_action` dan `story.acting` memakainya sebagai kunci. Episode dari sutradara baru hanya dicoba lewat terminal, tidak pernah dibuka di aplikasi.

## Pencegahan
`tests/py/test_invented_moves.py` mencoba kedua bentuk dan membuka semua video di repo lewat aplikasi.

## Asal
T-063, laporan pemakai pada v0.1.0
