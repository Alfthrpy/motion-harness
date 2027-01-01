---
id: T-034
judul: Pustaka, pencarian, dan versi
milestone: M6
spec: SPEC-011
butuh: T-033
status: tinjau
---
# T-034: Pustaka, pencarian, dan versi

Spec: [SPEC-011 Kebebasan dan pustaka](../../specs/M6-kebebasan/SPEC-011-kebebasan-dan-pustaka.md)

## Kriteria selesai
- [x] Jalur karantina sampai pustaka berjalan
- [x] Modul kembar terdeteksi sebelum diterima
- [x] Video lama tetap memakai versi lama

## Bukti
- `tes/py/test_pustaka.py`: karantina, modul kembar, dan versi lama tetap terkunci.
