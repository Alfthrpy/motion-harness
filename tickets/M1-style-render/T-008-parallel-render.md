---
id: T-008
judul: Render paralel, lanjut, dan sebagian
milestone: M1
spec: SPEC-002
butuh: T-007
status: tinjau
---
# T-008: Render paralel, lanjut, dan sebagian

Spec: [SPEC-002 Kontrak render](../../specs/M1-style-render/SPEC-002-render-contract.md)

## Kriteria selesai
- [x] Render yang dihentikan paksa bisa dilanjutkan dan hasil akhirnya sama
- [x] Mengubah satu baris hanya merender rentang yang terpengaruh
- [ ] **[lokal]** Kecepatan di PC pemilik tercatat

## Bukti
- `test_dimatikan_paksa_lalu_lanjut` (SIGKILL) dan `test_perubahan_sebagian` lolos.
- Cloud tanpa GPU: 3,4 sampai 3,8 frame per detik saat mesin sibuk, jadi bukan patokan.
