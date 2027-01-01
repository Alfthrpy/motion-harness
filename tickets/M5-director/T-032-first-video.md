---
id: T-032
judul: Video utuh pertama
milestone: M5
spec: SPEC-010
butuh: T-017, T-024, T-025, T-026, T-029, T-030, T-031
status: tinjau
---
# T-032: Video utuh pertama

Spec: [SPEC-010 Alat agen](../../specs/M5-director/SPEC-010-agent-tools.md)

## Kriteria selesai
- [x] Model murah membuat video sekitar 60 detik dari ide sampai MP4 tanpa bantuan
- [x] Revisi satu baris bekerja tanpa membuat ulang semuanya
- [ ] **[pemilik]** Membandingkan dengan video referensi dan menulis kekurangannya

## Bukti
- `video/janji-tetangga`: 60 detik, 28 baris, dibuat Ember dari satu kalimat ide sampai MP4. Ember memaknai pindah tempat sebagai pindah bangku, bukan ganti lokasi. Setelah MP4 pertama ia terus memoles sampai batas 40 langkah. Render akhirnya diulang setelah bug mesin K-012 dan K-015 diperbaiki.
- Revisi satu baris lewat `direction --line 0.26`: 42 detik dari perintah sampai MP4, 88 dari 903 frame dirender ulang.
- Baris 26 pada versi terakhir adalah revisi buatan agen pembangun untuk menguji perubahan satu baris, bukan tulisan Ember.
