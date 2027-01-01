# 2027-01-01, sesi 04: musik baru dan tampilan yang lebih gampang

## Permintaan pemilik
Musik diterapkan, antarmuka dipermudah atau diberi sakelar, tampilan dirombak supaya tidak generik.

## Posisi sekarang
- Tiket: T-045 `blocked` (menunggu T-044); T-043 `doing` (pustaka dan model musik belum diadu); T-044 `blocked` (uji model murah butuh batas biaya baru). T-046 tetap `tinjau` dengan kriteria baru.
- **Langkah berikutnya:** pemilik mendengarkan `out/musik/` dan memilih lagu yang layak dipertahankan. Yang ditolak ditulis ulang di `panggung/lagu.py`.
- Sesudah itu T-042 (antrean cacat mesin dan `selera.md`).

## Yang jadi
- 14 lagu, pemutar sampel, musik per adegan dan per kata, campuran baru, musik milik pemilik di `musik/`.
- Aplikasi: mode mudah dan lengkap, halaman depan baru, tombol Ganti musik tanpa LLM.

## Belum dibuktikan
- Tidak ada yang mendengarkan musiknya selain lewat ukuran. Nada, keseimbangan, dan kenyaringan terukur; enak atau tidak belum diketahui.
- Model murah belum diuji memakai perintah musik. Total biaya uji LLM tetap Rp9.803.
- Aplikasi belum dicoba di Windows.

## Jebakan
- `git checkout` pada klon parsial mengambil berkas satu per satu. `alat/sampel_musik.py` sekarang mengunduh paralel dari commit yang dikunci.
- Draf yang diserahkan sebelum pembaruan ini harus diserahkan ulang, karena sidik persetujuan kini mencakup berkas musik.
