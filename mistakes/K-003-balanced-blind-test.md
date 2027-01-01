# K-003: Uji buta tidak sah bila posisi A/B tidak seimbang
Status: dicegah
Kata kunci: uji buta, penilaian, pemilik

## Gejala
Di dalang, putaran pertama uji buta dibatalkan karena posisi A dan B tidak seimbang.

## Penyebab
Pengacakan biasa bisa berat sebelah pada jumlah contoh kecil.

## Pencegahan
Seimbangkan posisi dulu, baru acak urutannya. Simpan kuncinya terpisah dan kunci aturan menang sebelum hasil dibuat (SPEC-012).

## Asal
dalang, logs/2026-12-22.md
