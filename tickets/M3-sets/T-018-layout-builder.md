---
id: T-018
judul: Penyusun denah dari hubungan
milestone: M3
spec: SPEC-006
butuh: T-006
status: tinjau
---
# T-018: Penyusun denah dari hubungan

Spec: [SPEC-006 Pabrik set](../../specs/M3-sets/SPEC-006-set-factory.md)

## Kriteria selesai
- [x] Hubungan di SPEC-006 dipenuhi tanpa benda bertabrakan
- [x] Hubungan yang mustahil dilaporkan beserta penyebabnya
- [x] Model murah menyusun 10 ruang; keberhasilannya dicatat

## Bukti
- `tests/py/test_set.py`. DeepSeek menyusun 10 ruang, 29 dari 30 percobaan sah dan 21 langsung sah. Sah berarti tidak bertabrakan dan semua hubungan terpenuhi.
