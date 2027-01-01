---
id: T-013
judul: Wajah dan ekspresi
milestone: M2
spec: SPEC-004
butuh: T-012
status: tinjau
---
# T-013: Wajah dan ekspresi

Spec: [SPEC-004 Kartu tokoh](../../specs/M2-characters/SPEC-004-character-cards.md)

## Kriteria selesai
- [x] Minimal 12 ekspresi dari rentang wajah yang sama, termasuk campuran
- [x] Semua ekspresi utuh di semua sudut
- [ ] **[pemilik]** Menebak ekspresi tanpa label, minimal 80% benar

## Bukti
- 18 emosi dari rentang wajah yang sama. Lembar 18 emosi kali 7 sudut (`engine/sheet.html?id=raka@1&mode=ekspresi`) dilihat untuk Raka dan Nina: tidak ada fitur yang keluar dari wajah.
- Sebagai pembanding saja: Ember menebak emosi dengan benar sekitar separuh kali pada 10 video (`docs/adr/004-model-per-role.md`).
