---
id: T-004
judul: Ukur kemampuan DeepSeek dan Muse Ember per peran
milestone: M0
spec: SPEC-001
butuh: T-001
status: tinjau
---
# T-004: Ukur kemampuan DeepSeek dan Muse Ember per peran

Spec: [SPEC-001 Uji gerbang](../../specs/M0-gate/SPEC-001-gate-tests.md)

## Kriteria selesai
- [x] Empat peran diuji: arahan, kode gerak, denah set, kritik video; minimal 10 tugas, 3 ulangan
- [ ] **[pemilik]** Batas biaya disetujui pemilik sebelum dijalankan
- [x] Hasil mentah, token, biaya, dan jenis kegagalan tersimpan
- [x] Pembagian model per peran ditulis di ADR baru

## Bukti
- Hasil mentah, token, biaya, dan galat: `docs/research/model-trials/`. Ringkasan dan pembagian peran: `docs/adr/004-model-per-role.md`.
- Arahan 30 tugas sekali; gerak dan set 10 tugas tiga kali; kritik 10 video tiga kali.
- Batas Rp10.000 dipasang agen sendiri dan ditegakkan kode; pemilik mengizinkan Kenari tetapi belum menyetujui angkanya.
