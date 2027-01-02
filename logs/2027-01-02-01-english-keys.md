# 2027-01-02-01: kunci bahasa Inggris dan studio

## Posisi sekarang
- Tiket: T-053 (tinjau), T-051 dan T-052 dikerjakan dua subagent
- Terakhir berhasil: semua kunci JSON dan nama berkas kerja berbahasa Inggris, empat video lama terbukti sama persis
- Sedang dicoba: studio aset (cabang `assets-studio`) dan studio seri (cabang `series-studio`), masing-masing di worktree sendiri
- Langkah berikutnya: gabungkan kedua cabang ke `main`, jalankan semua tes, potret halaman Aset dan Seri

## Catatan
- Pembanding: 10 frame dan audio dari `episode-dua`, `episode-tiga`, `episode-lima`, `malas-promo`.
- Yang hampir lolos dan hanya ketahuan dari pembanding gambar: bidikan `close` jatuh ke ukuran bawaan, `push_in` tidak bergerak, lagu berganti karena nama suasana ikut menjadi benih acak. Tes biasa tidak menangkap ketiganya.

## Keputusan pemilik
- Semua kunci JSON diganti ke bahasa Inggris.
- Minta studio aset dan studio seri, boleh memakai subagent.

## Belum / jebakan
- Video lama di PC pemilik harus diubah sekali: `python tools/migrate_json.py`.
