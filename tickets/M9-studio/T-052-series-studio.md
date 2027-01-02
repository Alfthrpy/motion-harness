---
id: T-052
judul: Studio seri
milestone: M9
spec: SPEC-019
butuh: T-046
status: tinjau
---
# T-052: Studio seri

Spec: [SPEC-019 Studio seri](../../specs/M9-studio/SPEC-019-series-studio.md)

## Kriteria selesai
- [x] Seri bisa dibuat, diisi, disunting, dan dihapus tanpa menyentuh video
- [x] Episode bisa ditambah, diurutkan dengan tombol, diberi babak, dan dibuang
- [x] Model mengusulkan isi seri dan ide episode, lalu pemilik memilih
- [x] Satu episode dibuat dengan bawaan dan konteks seri sampai berhenti di persetujuan cerita
- [x] Antrean berjalan satu per satu, menunggu persetujuan, dan berhenti di batas biaya
- [x] Ringkasan episode sebelumnya sampai ke agen episode berikutnya
- [x] Halaman bisa dipakai di lebar 390 px tanpa geser ke samping
- [x] Satu episode dari antrean selesai sampai MP4
- [ ] **[pemilik]** Tampilan dan alurnya enak dipakai
- [ ] **[pemilik]** Ide episode dan ceritanya terasa satu dunia

## Bukti
- `.venv/bin/python -m pytest -q tests/py/test_series.py`: 16 lulus, LLM tiruan.
- `tests/py/test_review.py test_mcp.py test_guides.py test_direction.py test_crew.py`: 73 lulus.
- LLM sungguhan, biaya hasil ukur sendiri dari catatan aplikasi, total Rp333,16:
  - usulan isi seri dan ide episode untuk dua seri percobaan, ditambah dua ringkasan: Rp124,54
  - satu episode lewat antrean sampai cerita menunggu persetujuan, 13 langkah: Rp208,62. Antrean lalu menunggu dan tidak memulai episode berikutnya.
- Diperiksa di browser: isian yang belum disimpan bertahan saat halaman menyegarkan diri dan saat pindah halaman, urutan diubah dengan keyboard tanpa kehilangan fokus, `<b>` tampil sebagai teks, lebar 390 px tanpa luapan.
- Seri dan video percobaan sudah dihapus.
- Antrean dua episode, LLM dan render sungguhan: episode pertama lewat persetujuan cerita dan draf, final 1080x1920 selama 26 detik (790 frame, 906 detik tanpa GPU), lalu episode kedua mulai sendiri dan berhenti menunggu persetujuan cerita. Finalnya dirender dari terminal dengan `--samples 1`, karena versi penuh lebih dari sejam di mesin tanpa GPU. Batas biaya dan pembatalan dibuktikan dengan tes.
