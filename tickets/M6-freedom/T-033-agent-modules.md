---
id: T-033
judul: Modul buatan agen dan kotak pasir
milestone: M6
spec: SPEC-011
butuh: T-031
status: tinjau
---
# T-033: Modul buatan agen dan kotak pasir

Spec: [SPEC-011 Kebebasan dan pustaka](../../specs/M6-freedom/SPEC-011-freedom-and-library.md)

## Kriteria selesai
- [x] Modul tidak bisa mengakses jaringan atau file luar proyek; dibuktikan dengan tes serangan
- [x] Modul yang tidak bisa diulang persis ditolak dengan penjelasan
- [x] Model murah membuat minimal 6 dari 10 modul beragam; sisanya dicatat penyebabnya

## Bukti
- `tests/py/test_modules.py`: serangan jaringan dan berkas ditolak.
- DeepSeek: 9 dari 10 modul sah pada putaran pertama pengujian. Setelah pemeriksa diperketat (K-009), 9 tugas yang diulang sah semua dan 8 terlihat jelas.
