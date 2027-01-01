---
id: T-007
judul: Inti render per frame
milestone: M1
spec: SPEC-002
butuh: T-006
status: tinjau
---
# T-007: Inti render per frame

Spec: [SPEC-002 Kontrak render](../../specs/M1-style-render/SPEC-002-render-contract.md)

## Kriteria selesai
- [x] Mode `lihat`, `draf`, dan `final` berjalan
- [x] Tes: 20 frame acak identik dengan hasil render penuh
- [x] Aset yang hilang menghasilkan galat yang menyebut nama filenya

## Bukti
- `tests/py/test_render.py` dan `tests/js/render.test.js`: frame acak identik; berkas hilang disebut namanya.
- Mode `lihat`, `draf`, dan `final` dipakai oleh `stage preview` dan `stage render`.
