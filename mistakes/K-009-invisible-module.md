# K-009: Modul lolos uji teknis tetapi tidak terlihat
Status: dicegah
Kata kunci: modul, agen, pemeriksa

## Gejala
Sembilan dari sembilan modul buatan model murah lolos, tetapi hanya empat yang tampak baik saat gambarnya dibuka.

## Penyebab
Uji hanya memastikan ada piksel yang berubah. Modul di bawah lantai, terlalu kecil, atau terlalu samar tetap lolos.

## Pencegahan
`tools/module_trial.mjs` mengukur luas layar yang berubah dan titik terendah. Ada tes untuk keduanya. Angka lolos selalu disertai melihat gambarnya.
