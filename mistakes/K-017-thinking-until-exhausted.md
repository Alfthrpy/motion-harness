# K-017: model murah bisa berpikir sampai jatah tokennya habis
Status: dicegah
Kata kunci: muse ember, reasoning, token, kenari

## Gejala
Panggilan penulis cerita berulang kali kembali kosong: `finish_reason: length`, 24.000 token, sekitar Rp136 tiap kali.

## Penyebab
Tugas terbuka seperti menulis cerita membuat Muse Ember 1.1 terus menimbang. Jatah habis sebelum satu kata jawaban ditulis.

## Pencegahan
`reasoning_effort: medium` saat menulis dan menyutradarai (`tools/script.py`, `tools/agent.py`). Tugas yang sama selesai dengan 5.841 token dalam 21 detik. Saat jawaban kosong, lihat `finish_reason` dan jumlah token sebelum mengulang.

## Asal
Log `2027-01-01-06-ember-episode`.
