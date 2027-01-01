# K-014: Batas tunggu lebih pendek dari waktu jawab model
Status: dicegah
Kata kunci: llm, kenari, DeepSeek, timeout

## Gejala
Agen seperti macet. Permintaan arahan 60 detik selalu diputus pada 240 detik lalu diulang dari nol.

## Penyebab
DeepSeek lewat Kenari lambat menulis jawaban belasan ribu token. Batas tunggu dipilih tanpa mengukur.

## Pencegahan
Batas dinaikkan ke 900 detik, lama tiap panggilan dicatat (`detik`), dan agen uji bawaan dipindah ke Muse Ember.
