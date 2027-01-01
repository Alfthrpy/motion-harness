# K-006: Angka kecepatan saat mesin sibuk tidak bisa dipakai
Status: dicegah
Kata kunci: performa, render, pengukuran

## Gejala
Waktu proses dalang diukur saat load mesin 4-10, sehingga harus diulang.

## Penyebab
Proses lain berjalan bersamaan.

## Pencegahan
Catat load, spesifikasi mesin, dan ada tidaknya GPU di samping setiap angka. Ulang bila load awal tinggi.

## Asal
dalang, logs/2026-12-22.md
