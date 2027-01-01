---
id: T-003
judul: Adu renderer Three.js dan Blender
milestone: M0
spec: SPEC-001
butuh: T-002
status: tinjau
---
# T-003: Adu renderer Three.js dan Blender

Spec: [SPEC-001 Uji gerbang](../../specs/M0-gate/SPEC-001-gate-tests.md)

## Kriteria selesai
- [x] Shot, tokoh, set, cahaya, dan gerak kamera yang sama dibuat di dua renderer
- [ ] **[lokal]** Waktu render diukur di PC pemilik saat mesin sepi
- [ ] **[lokal]** Model murah mencoba 5 perubahan yang sama di tiap renderer; keberhasilannya dicatat
- [ ] **[pemilik]** Memilih lewat uji buta
- [ ] **[lokal]** ADR-002 diubah menjadi diterima

## Bukti
- `tools/export_shot.mjs` dan `tools/blender_compare.py`: shot, tokoh, set, dan kamera yang sama; bingkainya dilihat sama di Cycles CPU.
- Cahaya versi Blender sudah dinaikkan setelah terlihat lebih gelap, dan hasil barunya belum dilihat ulang.
- EEVEE butuh GPU, jadi langkah sisanya ada di `docs/testing/local.md`.
