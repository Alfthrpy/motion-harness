---
id: T-030
judul: Cerita, reaksi, dan ingatan pola
milestone: M5
spec: SPEC-009
butuh: T-027
status: tinjau
---
# T-030: Cerita, reaksi, dan ingatan pola

Spec: [SPEC-009 Cerita dan kamera](../../specs/M5-sutradara/SPEC-009-cerita-dan-kamera.md)

## Kriteria selesai
- [x] Pengulangan pembuka, konflik, akhir, dan kamera terdeteksi
- [x] Setiap baris penting punya reaksi
- [ ] **[pemilik]** Memilih cerita hasil alur ini dibanding hasil sekali minta, dalam uji buta

## Bukti
- `panggung/cerita.py` mengingatkan pengulangan, baris tanpa aksi, dan tidak adanya reaksi. Ini peringatan, bukan penilaian cerita.
