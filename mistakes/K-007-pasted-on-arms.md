# K-007: Lengan tampak ditempel dan bengkok
Status: dicegah
Kata kunci: tokoh, lengan, tangan, siku

## Gejala
Pemilik melihat tangan tokoh aneh, lalu masih bengkok. Agen dan pemeriksa otomatis tidak melaporkannya.

## Penyebab
Garis tepi lengan menutup di bahu; arah siku dipilih dari tinggi tangan saja; lengan diam tidak cukup lurus; nilai kosong (`undefined`) membuat jari tidak tergambar tanpa galat.

## Pencegahan
`tests/js/arms.test.js` memeriksa arah siku, lurusnya lengan diam, dan loncatan. Setelah mengubah badan, buka `engine/arms.html` lewat `tools/snapshot.mjs` dan lihat dari dekat semua pose.
