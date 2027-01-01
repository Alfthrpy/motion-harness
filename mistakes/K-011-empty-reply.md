# K-011: HTTP 200 tanpa jawaban mematikan pengujian
Status: dicegah
Kata kunci: llm, kenari, api

## Gejala
Dua uji model berhenti di tengah dengan `KeyError: 'choices'`, dan sisa tugasnya tidak terukur.

## Penyebab
Penyedia kadang membalas 200 berisi galat. Kode hanya mencoba ulang untuk status HTTP yang gagal.

## Pencegahan
Balasan tanpa `choices` dianggap gangguan dan dicoba ulang sampai empat kali. Hasil ditulis per tugas, sehingga yang sudah selesai tidak hilang.
