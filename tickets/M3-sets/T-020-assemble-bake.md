---
id: T-020
judul: Perakitan dan pemanggangan di Blender
milestone: M3
spec: SPEC-006
butuh: T-018, T-019
status: tinjau
---
# T-020: Perakitan dan pemanggangan di Blender

Spec: [SPEC-006 Pabrik set](../../specs/M3-set/SPEC-006-pabrik-set.md)

## Kriteria selesai
- [x] Satu perintah mengubah denah menjadi paket set lengkap
- [ ] **[lokal]** Cahaya tiap suasana terpanggang tanpa bocor atau noda yang terlihat
- [x] Agen menerima foto baku dan denah atas

## Bukti
- `panggung set <denah>` menyusun, memanggang, dan memotret; `panggung foto <set>` membuat denah atas.
- Di CPU dengan 20 sampel masih ada belang tipis pada benda kecil. Panggang ulang di GPU memakai 256 sampel dan peta 2048.
