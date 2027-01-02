---
id: SPEC-009
judul: Cerita dan kamera
milestone: M5
status: draf
---
# SPEC-009: Cerita dan kamera

Mencegah video yang rapi tetapi kosong.

## Cerita
- Setiap cerita menyebut: siapa mau apa, apa yang menghalangi, apa yang berubah, dan detail khas yang tidak bisa dipindah ke cerita lain.
- Detik-detik awal berisi kejadian atau pertanyaan, bukan perkenalan.
- Tiap tokoh bisa dikenali dari dialognya walau namanya ditutup.
- Agen membuat beberapa versi, mengkritik dengan daftar pertanyaan tetap, lalu menawarkan yang terpilih kepada pemilik.
- **Rencana sebelum kalimat:** penulis mengikuti `guides/writing.md`. Masalah selesai karena kejadian, tidak ada yang mengucapkan pelajarannya, dan jelas selalu menang atas cerdik. Alasannya di `docs/research/005-ai-fiction-habits.md`.
- Naskah dari pemilik dipakai apa adanya. Saran diberikan terpisah.
- **Ingatan pola:** pembuka, konflik, akhir, set, dan kamera tiap video dicatat. Agen diperingatkan bila mengulang.

## Kru
Cerita sampai sekitar 90 detik dikerjakan `tools/crew.py`, tanpa framework. Satu peran, satu tugas, satu bagian arahan:
- **Penulis** membuat banyak draf dari empat resep alur, dengan tempat dan tokoh yang diundi. Semua yang muncul wajib terdaftar.
- **Juri** menilai tiap draf berdampingan dengan naskah yang disukai pemilik, dua kali dengan urutan ditukar. Lulus bila tiap nilai minimal 6 dan rata-ratanya paling jauh 0,8 di bawah patokan. Yang ditolak disunting; bila tidak ada yang lulus, yang terbaik dipakai dan ditandai `passed: false`.
- **Penata posisi, pengarah akting, juru kamera** hanya bisa mengisi bagiannya; isi lain dibuang saat digabung.
- **Pemeriksa** mengembalikan cacat ke peran pemiliknya. Perbaikan yang menambah cacat dibatalkan.
- **Penonton** melihat lembar gambar, lalu keluhannya dikirim ke peran yang bersangkutan.
- Nilai juri hanya untuk membandingkan. Lucu atau tidak tetap dinilai pemilik.

## Akting
- Setiap adegan punya niat. Setiap baris penting punya reaksi dari pendengarnya.
- Reaksi boleh mendahului atau terlambat; tidak semua orang bereaksi bersamaan.
- Jeda dan diam adalah pilihan yang sah.

## Kamera
- Gerak kamera wajib punya alasan: mengikuti, mengungkap, menekan, atau berpindah perhatian. Bawaannya diam dengan goyangan sangat kecil.
- Kode menjaga garis arah pandang, ruang di atas kepala, ruang di depan wajah, dan area aman subtitle serta tombol aplikasi.
- Kamera tidak menembus benda.
- Satu pusat perhatian pada satu waktu.
