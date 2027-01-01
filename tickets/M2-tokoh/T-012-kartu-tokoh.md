---
id: T-012
judul: Format kartu tokoh dan lembar tokoh
milestone: M2
spec: SPEC-004
butuh: T-010
status: tinjau
---
# T-012: Format kartu tokoh dan lembar tokoh

Spec: [SPEC-004 Kartu tokoh](../../specs/M2-tokoh/SPEC-004-kartu-tokoh.md)

## Kriteria selesai
- [x] Kartu diperiksa skema; galat menyebut bagian dan batas yang benar
- [x] Satu perintah menghasilkan lembar semua sudut dan ekspresi
- [x] Kartu yang disetujui tidak bisa ditimpa

## Bukti
- `test_modul.py::test_tokoh` dan `test_tokoh_bersama.py`. `panggung lembar <id>` membuat lembar. Kartu bawaan dan yang disetujui terkunci.
