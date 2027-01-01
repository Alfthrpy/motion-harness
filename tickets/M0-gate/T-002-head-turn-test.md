---
id: T-002
judul: Uji nengok satu tokoh di set 3D
milestone: M0
spec: SPEC-001
butuh: T-001
status: tinjau
---
# T-002: Uji nengok satu tokoh di set 3D

Spec: [SPEC-001 Uji gerbang](../../specs/M0-gerbang/SPEC-001-uji-gerbang.md)

## Kriteria selesai
- [x] Klip minimal 5 detik berisi semua arah, sudut ekstrem, kedip, dan gerak susulan
- [x] Frame yang dirender sendirian identik dengan frame dari render penuh
- [x] Satu gerakan yang tidak disediakan berhasil dibuat tanpa mengubah fondasi
- [ ] **[pemilik]** Gerakannya terasa hidup, tidak seperti gambar yang digeser

## Bukti
- `video/uji-nengok/draf.mp4`, 9,5 detik: semua arah, sudut 95 derajat ke dua sisi.
- `tes/py/test_render.py::test_dua_puluh_frame_sendirian_identik` lolos.
- Gerak "kepleset" dibuat DeepSeek lewat rangkaian, tanpa mengubah mesin.
