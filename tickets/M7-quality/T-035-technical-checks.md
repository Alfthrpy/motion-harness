---
id: T-035
judul: Pemeriksaan teknis dan frame acuan
milestone: M7
spec: SPEC-012
butuh: T-032
status: tinjau
---
# T-035: Pemeriksaan teknis dan frame acuan

Spec: [SPEC-012 Pemeriksaan mutu](../../specs/M7-mutu/SPEC-012-pemeriksaan-mutu.md)

## Kriteria selesai
- [x] Setiap cacat di SPEC-012 lapis 1 punya contoh sengaja rusak yang tertangkap
- [ ] **[pemilik]** Salah tuduh pada video yang disetujui diukur
- [x] Perubahan fondasi menampilkan perbedaan berdampingan

## Bukti
- `tes/py/test_mutu.py`: setiap cacat punya contoh rusak yang tertangkap. `alat/acuan.py` membuat perbandingan berdampingan.
- Pada 10 cerita uji yang belum diperbaiki agen ada 2 temuan. Salah tuduh baru bisa dihitung setelah ada video yang disetujui.
