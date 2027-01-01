# K-008: Peta cahaya malam berubah menjadi mosaik
Status: dicegah
Kata kunci: blender, panggang, lampu, set

## Gejala
Set luar ruangan malam hari penuh kotak-kotak acak.

## Penyebab
Lampu berada di dalam bola lampunya sendiri sehingga cahayanya terkurung, lalu pengisi lubang menganggap piksel gelap sebagai piksel kosong.

## Pencegahan
Bahan `pancar` tembus untuk sinar bayangan. Piksel kosong ditentukan dari gabungan semua sumber cahaya, bukan dari gelapnya satu sumber.
