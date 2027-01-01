---
id: T-001
judul: Siapkan lingkungan dan pemeriksa kelengkapan
milestone: M0
spec: SPEC-001
butuh: 
status: tinjau
---
# T-001: Siapkan lingkungan dan pemeriksa kelengkapan

Spec: [SPEC-001 Uji gerbang](../../specs/M0-gerbang/SPEC-001-uji-gerbang.md)

## Kriteria selesai
- [x] Satu perintah memeriksa Blender, Chromium, ffmpeg, Python, Node, dalang, dan GPU, lalu menyebut cara memasang yang kurang
- [x] Versi semua ketergantungan dikunci
- [ ] **[lokal]** Spesifikasi PC pemilik tercatat di `docs/riset/`

## Bukti
- `panggung lengkap` memeriksa semuanya dan menyebut cara memasang yang kurang.
- Versi dikunci di `pyproject.toml`, `package.json`, dan lockfile masing-masing.
- Spesifikasi PC: isi hasil `panggung lengkap` sesuai `docs/uji/lokal.md`.
