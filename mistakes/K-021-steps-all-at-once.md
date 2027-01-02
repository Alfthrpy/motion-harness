# K-021: gerak yang lolos pemeriksaan belum tentu terlihat
Status: dicegah
Kata kunci: steps, after, gerak bebas, bersamaan

## Gejala
Naskah bilang sayap dikibaskan enam kali, arahannya lolos, tetapi sayap hanya bergeser 11 derajat lalu diam.

## Penyebab
Langkah gerak bebas tanpa `after` dimulai pada detik yang sama, sehingga saling meniadakan. Panduan sendiri mencontohkan langkah tanpa `after`. Semua gerak buatan agen terkena, termasuk `pegang_perut` dan `pegang_telinga`.

## Pencegahan
Langkah kini berurutan secara bawaan; `"after": 0` untuk bersamaan. Tes: "the steps of a free movement follow each other" di `tests/js/free.test.js`.

## Asal
T-057
