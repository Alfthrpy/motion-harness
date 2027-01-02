---
id: SPEC-026
judul: Pemasang Windows
milestone: M8
status: draf
---
# SPEC-026: Pemasang Windows

Orang yang bukan pengembang memasang satu berkas `.exe`, mengisi kunci LLM, lalu membuat video. Tidak ada yang perlu dipasang sendiri.

## Isi
- Paket berisi kode, Python, Node, Chromium tanpa jendela, dan ffmpeg. Blender dan model suara tidak ikut.
- Model suara diunduh sekali saat pertama dibuka, sekitar 540 MB, dengan batang kemajuan. Unduhan yang putus dilanjutkan.
- `Panggung.exe` membuka aplikasi di peramban dan tinggal di dekat jam. Membukanya dua kali hanya membuka halaman yang sama.
- `panggung.cmd` memberi semua perintah terminal, termasuk `mcp`.

## Aturan
- Dipasang untuk satu pengguna tanpa hak administrator, karena video dan pengaturan disimpan di folder aplikasi.
- Memperbarui atau mencopot tidak pernah menghapus yang dibuat pemilik: video, dunia, tokoh, pengaturan, dan kunci.
- Merek MALAS milik pemilik proyek tidak ikut dipaketkan.
- Program pihak ketiga disertai lisensi dan alamat sumbernya di `runtime/licenses`.
- Rilis hanya dibuat dari tag `v*` yang sama dengan versi di `pyproject.toml`, dan hanya sesudah hasil pasangnya lolos dicoba di Windows: pasang, buka, buat video pendek, copot.

## Bukti selesai
- `packaging/windows/smoke.ps1` lolos di Windows bersih.
- Pemilik memasangnya di PC sendiri.
