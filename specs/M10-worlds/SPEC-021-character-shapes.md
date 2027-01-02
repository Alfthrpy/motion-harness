---
id: SPEC-021
judul: Bentuk tokoh
milestone: M10
status: draf
---
# SPEC-021: Bentuk tokoh

Tokoh bisa berbeda jenis, bukan hanya berbeda baju: manusia, hewan, robot, monster, alien, makanan. Semuanya tetap kartu JSON yang digambar mesin, jadi tetap konsisten dari semua sudut.

## Siapa mengerjakan apa
| Bagian | Pemilik keputusan |
|---|---|
| Siapa orangnya (nama, sifat, cara bicara) | Model |
| Brief bentuk: jenis, badan, pakaian, umur, kesan, topi, tambahan | Model atau pemilik, dari daftar `cast.FIELDS` |
| Ukuran, warna, mata, hidung, pola | Kode: `cast.grow(brief, seed, D)` |
| Keluarga rupa satu dunia (palet, proporsi, garis, mata) | Kode: `cast.dna(seed)` |

## Aturan
- Kartu yang sudah ada digambar persis sama. `tests/js/cards.golden.json` direkam dengan mesin sebelum perubahan ini.
- Brief apa pun yang lolos daftar harus menjadi kartu yang lolos `characters.check`.
- Benih yang sama selalu memberi orang yang sama.
- `cast.choose` membuat beberapa calon dan mengambil yang paling berbeda dari tokoh yang sudah ada.
- Bagian yang tidak masuk akal bersama (telinga kucing di bawah helm) dirapikan saat merakit, bukan dibiarkan gagal saat render.
