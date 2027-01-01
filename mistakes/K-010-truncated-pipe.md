# K-010: Keluaran proses terpotong di 64 KB
Status: dicegah
Kata kunci: node, pipa, stdout

## Gejala
Modul yang sah dilaporkan gagal dengan alasan memori habis.

## Penyebab
`process.exit()` dipanggil sebelum pipa selesai ditulis.

## Pencegahan
Keluar di dalam panggilan balik `stdout.write`. `tests/py/test_modules.py` menguji modul sah dari ujung ke ujung.
