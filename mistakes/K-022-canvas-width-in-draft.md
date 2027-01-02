# K-022: agen membaca ukuran nyata, bukan ukuran yang dijanjikan
Status: dicegah
Kata kunci: canvas.width, modul layar, draf

## Gejala
Poster buatan agen menyusut ke seperempat layar di draf.

## Penyebab
Panduan berkata kanvas selebar 1080, tetapi yang 1080 hanya skalanya. `canvas.width` berisi 540 di draf, dan agen memakainya untuk menata.

## Pencegahan
Kanvas modul benar-benar 1080 di semua ukuran render. `check()` melaporkan tulisan terpotong, bertumpuk, terlalu kecil, dan layar yang kosong. Tes: `tests/js/free.test.js`, `tests/py/test_free.py`.

## Asal
T-057
