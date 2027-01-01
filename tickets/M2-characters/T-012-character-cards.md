---
id: T-012
judul: Format kartu tokoh dan lembar tokoh
milestone: M2
spec: SPEC-004
butuh: T-010
status: tinjau
---
# T-012: Format kartu tokoh dan lembar tokoh

Spec: [SPEC-004 Kartu tokoh](../../specs/M2-characters/SPEC-004-character-cards.md)

## Kriteria selesai
- [x] Kartu diperiksa skema; galat menyebut bagian dan batas yang benar
- [x] Satu perintah menghasilkan lembar semua sudut dan ekspresi
- [x] Kartu yang disetujui tidak bisa ditimpa

## Bukti
- `test_modules.py::test_characters` dan `test_shared_character.py`. `stage sheet <id>` membuat lembar. Kartu bawaan dan yang disetujui terkunci.
