# K-018: naskah panjang dipotong diam-diam sebelum sampai ke agen
Status: dicegah
Kata kunci: naskah, agen, batas, mulai

## Gejala
Ember mengulang arahan berkali-kali dan selalu salah di adegan 4. Akhir ceritanya ia karang sendiri.

## Penyebab
`mulai(id)` hanya menampilkan 2.500 huruf pertama naskah tanpa memberi tahu. Pemeriksa juga hanya menyebut satu kata yang salah tiap kali.

## Pencegahan
Naskah ditampilkan utuh dan bernomor. Agen menulis `{"naskah": 12}` dan kode mengisi kalimatnya; nomor yang hilang, berulang, atau tertukar disebut sekaligus. Dijaga dua tes di `test_direction.py`. Sebelum menyalahkan model, periksa apa yang benar-benar ia terima.

## Asal
Log `2027-01-01-06-ember-episode`.
