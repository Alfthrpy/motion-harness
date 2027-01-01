# AGENTS.md: panggung

Harness agar agen AI bermodel murah bisa membuat video motion yang layak tayang: tokoh 2D hidup di ruang 3D, dari cerita sampai MP4.

## Mulai sesi, atau setelah konteks dipadatkan
1. Jalankan `python3 tools/project.py lanjut`. Isinya posisi terakhir, tiket aktif, dan tiket yang siap dikerjakan.
2. Buka tiketnya, lalu spec yang disebut tiket itu. Jangan memuat semua spec.
3. Cari kata kunci pekerjaanmu di `mistakes/README.md`.
4. Peta lengkap ada di `INDEX.md`.

Ingatan percakapan bisa hilang. File di repo ini yang benar.

## Alur kerja
milestone -> spec -> tiket -> bukti -> log
- Satu tiket `doing` dalam satu waktu. Kerjakan hanya bila semua `butuh` sudah `done` atau `tinjau`.
- Pekerjaan tanpa tiket: buat tiketnya dulu. Perilaku baru: ubah spec dulu.
- `done` berarti semua kriteria dicentang dan bagian Bukti berisi perintah, angka, atau file hasil.
- Kriteria bertanda **[pemilik]** hanya boleh dicentang setelah pemilik menilai. Isi jawabannya di Bukti.
- Kriteria bertanda **[lokal]** hanya bisa dibuktikan di PC pemilik (GPU, Blender, layar).
- `tinjau` berarti semua yang bisa dikerjakan agen sudah terbukti, tersisa kriteria **[pemilik]** atau **[lokal]**, atau tiket yang dibutuhkan belum `done`. Tiket berikutnya boleh berjalan di atasnya, tetapi bisa berubah setelah dinilai.
- Setelah mengubah status: `python3 tools/project.py papan`, lalu `python3 tools/project.py cek`.

## Log dan kesalahan
- Satu file log per sesi, dibuat di awal sesi. Perbarui "Posisi sekarang" setiap ada hasil, keputusan, atau sebelum pekerjaan panjang; jangan menunggu akhir sesi.
- Bug atau salah langkah yang makan waktu, atau bisa terulang, dicatat di `mistakes/`. Bila bisa dicegah dengan tes, buat tesnya.
- Keputusan yang mahal dibalik dicatat di `docs/adr/`.

## Aturan wajib
1. **Gambar adalah fungsi waktu.** Frame ke-n harus sama walau dirender sendirian. Tanpa `Date.now()`, acak tanpa seed, atau keadaan dari frame sebelumnya.
2. **Arahan menempel ke kata, bukan detik.** Detik dihitung kode dari audio.
3. **JSON adalah jalan pintas, bukan pagar.** Bila pustaka tidak punya, agen boleh merangkai atau menulis kode (SPEC-011).
4. **Yang terkunci hanya fondasi:** kitab gaya, kartu tokoh, mesin gerak, kontrak render.
5. **Pesan galat harus bisa diperbaiki model kecil:** sebut letak, yang salah, dan pilihan yang benar.
6. **Jangan mengubah naskah pemilik** demi lolos pemeriksaan.
7. **Selera dinilai manusia.** Agen tidak boleh menyatakan "natural", "bagus", atau "tidak slop" dari metrik saja.
8. Angka klaim pihak lain dan hasil ukur sendiri selalu dibedakan.
9. Aset luar wajib punya catatan asal dan lisensi. Jangan meniru tokoh atau watermark kreator lain.
10. Bobot model, hasil render, dan kunci API tidak di-commit. Nilai kunci tidak boleh muncul di log, pesan galat, atau percakapan.
