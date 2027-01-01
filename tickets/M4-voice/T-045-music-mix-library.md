---
id: T-045
judul: Pustaka musik dan campuran baru
milestone: M4
spec: SPEC-015
butuh: T-044
status: blocked
---
# T-045: Pustaka musik dan campuran baru

Spec: [SPEC-015 Musik latar](../../specs/M4-suara/SPEC-015-musik.md)

## Kriteria selesai
- [x] Minimal dua pilihan untuk tiap suasana, semuanya berlisensi jelas
- [x] Selisih dialog dan musik diukur pemeriksa
- [ ] **[pemilik]** Memilih campuran baru dibanding versi lama dalam uji buta

## Bukti
- 14 lagu, dua untuk tiap dari tujuh suasana. Semua nada yang dipakai diukur sumbangnya di bawah 0,12 semitone.
- `kopi-utang`: musik 18 dB di bawah dialog. Peringatan muncul bila kurang dari 12 dB.
- Jeda di bawah 0,9 detik tidak membuat musik naik turun; dijaga tes.
