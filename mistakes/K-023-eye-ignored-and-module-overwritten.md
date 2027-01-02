# K-023: laporan mata diabaikan, dan modul milik video lain tertimpa
Status: dicegah
Kata kunci: look, before_render, replace_it, modul

## Gejala
Mata melaporkan empat tulisan tertutup gambar dengan tepat, tetapi agen tetap merender. Di percobaan lain, agen satu video mengirim ulang modul yang sedang dipakai video lain.

## Penyebab
Laporan hanya berupa teks di jawaban alat, tanpa akibat bila dilewati. `replace_it` tidak memeriksa siapa pemakai modulnya.

## Pencegahan
`eyes.before_render` menahan render sekali selama laporan terakhir masih menyebut masalah atau gambarnya berubah sejak dilihat. `create_module` menolak menimpa modul yang dipakai video lain. Tes: `tests/py/test_eyes.py`.

## Asal
T-058
