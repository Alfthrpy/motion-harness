# K-025: agen murah habis langkah sebelum video jadi
Status: dicegah
Kata kunci: langkah habis, director, skema, pegangan, posisi, render tertahan

## Gejala
Empat puluh langkah habis untuk memperbaiki arahan, tanpa satu video pun. Nama emosi dan aksi dikarang, tokoh memberi benda yang tidak dipegangnya, dan tiap perbaikan melahirkan cacat baru.

## Penyebab
Model diminta mengingat siapa memegang apa, mengira jarak di ruang, dan menebak bidikan. Semua itu hitungan, bukan selera. Selain itu setiap suntingan memasang lagi penahan render dari "mata", jadi render tidak pernah tercapai.

## Pencegahan
Sutradara bertahap (SPEC-025): jawaban dikunci skema, dunia disimulasikan kode, posisi dan bidikan dicari dengan mengukur, lalu video selalu dirender. Penahan render paling banyak tiga kali di antara dua giliran pemilik (`eyes.MAX_HOLDS`). Tes: `tests/py/test_blocking.py`, `tests/py/test_director.py`, `tests/py/test_eyes.py`.

## Asal
T-062
