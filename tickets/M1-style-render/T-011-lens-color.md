---
id: T-011
judul: Lensa dan warna akhir
milestone: M1
spec: SPEC-003
butuh: T-010
status: tinjau
---
# T-011: Lensa dan warna akhir

Spec: [SPEC-003 Kitab gaya](../../specs/M1-style-render/SPEC-003-style-bible.md)

## Kriteria selesai
- [x] Kedalaman fokus, blur gerak, dan warna akhir bisa dimatikan satu per satu
- [ ] **[pemilik]** Versi dengan efek lebih disukai daripada versi polos dalam uji buta

## Bukti
- `engine/post.js`: fokus, vinyet, grain, serat, dan cetak bisa dimatikan satu per satu; blur lewat kitab gaya.
- Uji buta pemilik: `tools/rate.py pasang`.
