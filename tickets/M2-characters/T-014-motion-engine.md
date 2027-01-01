---
id: T-014
judul: Mesin gerak dasar
milestone: M2
spec: SPEC-005
butuh: T-012
status: tinjau
---
# T-014: Mesin gerak dasar

Spec: [SPEC-005 Mesin gerak](../../specs/M2-characters/SPEC-005-motion-engine.md)

## Kriteria selesai
- [x] Urutan mata, kepala, badan, dan susulan berjalan otomatis
- [x] Sifat tokoh mengubah gerak yang sama secara terlihat
- [x] Tes menangkap loncatan dan sendi di luar batas

## Bukti
- `tests/js/motion.test.js`: urutan mata, kepala, badan; sifat tokoh; loncatan, NaN, dan batas sendi untuk semua aksi, termasuk jalan yang dipotong aksi lain (K-012).
