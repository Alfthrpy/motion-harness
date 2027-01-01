---
id: T-037
judul: Model sebagai penonton
milestone: M7
spec: SPEC-012
butuh: T-036
status: tinjau
---
# T-037: Model sebagai penonton

Spec: [SPEC-012 Pemeriksaan mutu](../../specs/M7-quality/SPEC-012-quality-checks.md)

## Kriteria selesai
- [x] Temuan menunjuk waktu dan baris
- [ ] **[pemilik]** Tingkat setuju dengan pemilik diukur pada contoh yang tidak dipakai saat menyetel
- [ ] **[pemilik]** Peran model ditentukan dari angka itu

## Bukti
- `tools/viewer.py` menunjuk waktu dan baris. Tingkat setuju dengan pemilik baru bisa diukur setelah T-036.
- Sementara itu perannya hanya pemberi petunjuk (ADR-004).
