---
id: T-027
judul: Skema dan pemeriksa arahan
milestone: M5
spec: SPEC-008
butuh: T-014, T-022
status: tinjau
---
# T-027: Skema dan pemeriksa arahan

Spec: [SPEC-008 Bahasa arahan](../../specs/M5-sutradara/SPEC-008-arahan.md)

## Kriteria selesai
- [x] Semua galat terkumpul dengan letak, masalah, dan saran
- [x] Dari 30 tugas, minimal 95% arahan model murah sah dalam paling banyak 3 putaran
- [x] Nama yang tidak ada diarahkan ke cara membuatnya

## Bukti
- `tes/py/test_arahan.py`. DeepSeek: 30 dari 30 arahan sah; 18 langsung, 11 pada putaran kedua, 1 pada putaran ketiga.
