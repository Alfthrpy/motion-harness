# K-013: Agen mengubah tokoh bersama untuk satu video
Status: dicegah
Kata kunci: DeepSeek, tokoh, suara, konsistensi

## Gejala
DeepSeek mengganti suara Dimas di kartu bersama saat mengerjakan satu video. Semua video Dimas lain akan ikut berubah suara.

## Penyebab
Kartu baru terkunci setelah disetujui pemilik, dan alat `voice choose` tidak memeriksa kunci sama sekali.

## Pencegahan
Kartu bawaan terkunci. Suara yang sudah ada tidak bisa diganti; agen diarahkan menulis suara khusus di arahan videonya. Tes: `tests/py/test_shared_character.py`.
