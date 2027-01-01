# K-001: Pustaka tertutup membuat harness mentok
Status: dicegah
Kata kunci: arsitektur, JSON, keragaman, skema

## Gejala
Rencana pertama hanya mengizinkan agen memilih aksi dari daftar. Pemilik menolaknya: makin beragam videonya, makin tidak tertangani.

## Penyebab
Mengejar keandalan model murah dengan membatasi, bukan dengan memberi fondasi dan umpan balik.

## Pencegahan
Aturan wajib 3 di AGENTS.md dan tiga tingkat kebebasan di SPEC-011. Setiap skema baru harus menjawab: apa yang terjadi bila yang diminta tidak ada di daftar?

## Asal
Sesi perencanaan, logs/2027-01-01-01-perencanaan.md
