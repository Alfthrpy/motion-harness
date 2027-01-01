# 2027-01-01-01: perencanaan

## Posisi sekarang
- Tiket: belum ada yang dimulai
- Terakhir berhasil: struktur proyek, milestone, spec, dan tiket selesai ditulis
- Sedang dicoba: tidak ada
- Langkah berikutnya: pemilik meninjau INDEX.md dan papan tiket. Setelah setuju, mulai `tickets/M0-gerbang/T-001-lingkungan.md`

## Catatan
- Video referensi dibedah; hasilnya di `docs/riset/001-video-referensi.md`.
- Repo dalang dibaca pada commit `6a1fd74`. Waktu kata sudah dihitung di dalamnya tetapi belum keluar dari `speak`.
- Harga dan kemampuan model diperiksa lewat daftar model OpenRouter; tidak ada model yang dipanggil.
- `bpy` 5.3.1 berhasil dipasang dan di-import di Python 3.13. Belum pernah dipakai merender.
- Belum ada kode animasi, render, atau suara.

## Keputusan pemilik
- Referensi: tokoh 2D di lingkungan 3D, gerak natural, kepala berputar saat nengok.
- Harus lengkap dari awal sampai akhir dan bisa dijalankan model murah (DeepSeek v4.1, opsi Muse Ember 1.1).
- Bukan MVP; harus menjadi harness matang dan hasilnya bukan AI slop generik.
- Pustaka tertutup ditolak karena terlalu kaku (K-001).
- Pendekatan Remotion atau HyperFrames boleh dipakai, atau diambil intinya.
- Suara gratis memakai dalang. Layanan lain seperti ElevenLabs menjadi opsi: pengguna cukup mengisi API key, agen mengerjakan sisanya (ADR-003).
- Tech stack bebas asal hasilnya optimal.
- Repo proyek: https://github.com/Alfthrpy/motion-harness

## Belum / jebakan
- ADR-001, semua angka target, dan nama "panggung" adalah usulan yang belum disetujui pemilik.
- ADR-002 masih sementara; jangan membangun M1 sebelum T-003.
- Spesifikasi PC pemilik belum diketahui.
- Tiket setelah M0 sengaja belum rinci; dirinci ulang di T-006.
