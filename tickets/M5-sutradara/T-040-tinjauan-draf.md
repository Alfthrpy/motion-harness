---
id: T-040
judul: Halaman tinjauan dan catatan per baris
milestone: M5
spec: SPEC-014
butuh: T-031
status: tinjau
---
# T-040: Halaman tinjauan dan catatan per baris

Spec: [SPEC-014 Tinjauan pemilik di tengah pengerjaan](../../specs/M5-sutradara/SPEC-014-tinjauan-pemilik.md)

## Kriteria selesai
- [x] Halaman tinjau memutar draf dan menyimpan catatan pada detik yang tampil
- [x] Catatan sampai ke agen lewat `mulai(id)` dengan nomor baris yang benar
- [ ] **[pemilik]** Memakai halaman itu untuk satu video sampai setuju

## Bukti
- Di peramban: catatan pada detik 7,6 menempel ke baris 0.3, teks yang sedang diketik tidak hilang saat halaman menyegarkan diri.
- `tes/py/test_tinjauan.py::test_putaran_catatan`: `mulai(id)` memuat nomor, isi, dan baris yang dicatat.
- Dipakai pada `tidur-di-warkop` lewat tombol halaman, dua putaran.
