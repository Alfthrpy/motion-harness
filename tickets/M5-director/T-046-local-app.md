---
id: T-046
judul: Aplikasi web lokal
milestone: M5
spec: SPEC-016
butuh: T-041
status: tinjau
---
# T-046: Aplikasi web lokal

Spec: [SPEC-016 Aplikasi lokal](../../specs/M5-sutradara/SPEC-016-aplikasi-lokal.md)

## Kriteria selesai
- [x] `panggung app` membuka daftar, video baru, tinjau, dan kelengkapan
- [x] Ide dari halaman menjadi draf lalu final tanpa membuka terminal
- [x] Permintaan dari situs lain, host asing, dan berkas di luar hasil video ditolak oleh tes
- [x] Nilai kunci tidak muncul di jawaban mana pun
- [x] Mode mudah dan lengkap, diingat peramban
- [x] Musik bisa didengar dan diganti tanpa agen
- [ ] **[pemilik]** Tampilan baru dinilai lebih gampang dan tidak generik
- [ ] **[lokal]** Dipakai di peramban PC pemilik

## Bukti
- Setelah dirombak: tiap layar difoto di Chromium pada lebar 1280, 900, 760, dan 390, kedua mode.
- Ganti musik pada `tidur-di-warkop` lewat tombolnya: draf mendapat suara baru dan tetap bisa disetujui.
- Empat layar dijalankan di Chromium pada lebar 1280 dan 390 tanpa galat konsol dan tanpa geser ke samping.
- `tidur-di-warkop`: dari satu kalimat sampai draf disetujui lewat tombol halaman. Render finalnya dihentikan pada 3% karena di cloud tanpa GPU butuh sekitar 47 menit; tombol Hentikan tidak meninggalkan proses.
- Jalur setuju lalu final sampai bisa diunduh dibuktikan dengan video 2 detik (`tes-final`).
- `pytest tes/py/test_tinjauan.py`: host asing, situs lain, berkas di luar hasil, kunci, Range, dan batas biaya.
- Belum dicoba di Windows; di sana penghentian proses memakai `taskkill`.
