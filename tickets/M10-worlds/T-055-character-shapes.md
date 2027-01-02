---
id: T-055
judul: Bentuk tokoh dan perakitnya
milestone: M10
spec: SPEC-021
butuh: T-051
status: tinjau
---
# T-055: Bentuk tokoh dan perakitnya

Spec: [SPEC-021 Bentuk tokoh](../../specs/M10-worlds/SPEC-021-character-shapes.md)

## Kriteria selesai
- [x] Hewan, robot, monster, alien, dan makanan bisa digambar dari semua sudut dan semua ekspresi
- [x] Brief apa pun dari daftar menjadi kartu yang sah
- [x] Kartu lama tergambar persis sama
- [x] Studio aset membuat tokoh baru lewat brief
- [ ] **[pemilik]** Tokoh barunya enak dilihat

## Bukti
- `tests/js/cards.test.js`: panggilan gambar semua kartu bawaan dibandingkan dengan rekaman dari mesin sebelum perubahan.
- `tests/py/test_cast.py`: 600 brief acak sah; satu pemeran mudah dibedakan; dua puluh pemilik dengan brief sama mendapat orang berbeda.

## Belum
- Garis luar jenggot lebat sedikit bersudut.
