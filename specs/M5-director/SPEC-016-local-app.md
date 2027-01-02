---
id: SPEC-016
judul: Aplikasi lokal
milestone: M5
status: draf
---
# SPEC-016: Aplikasi lokal

Permintaan pemilik (2027-01-01): ada antarmuka, cukup web di localhost dulu. Dibuka dengan `stage app`.

## Layar
| Layar | Guna |
|---|---|
| Depan | Satu kolom ide, lalu daftar video; yang menunggu pemilik selalu paling atas |
| Tinjau | Cerita, papan cerita, atau draf; catatan menempel ke baris dan detik |
| Pengaturan | Kunci API dan program yang kurang |

## Mode
Pemilik merasa antarmuka pertama sulit dan tampilannya generik (2027-01-01).
- **Mudah** (bawaan): satu kolom ide, satu tombol. Saat meninjau: tonton, tekan "Ada yang salah di sini", pilih atau tulis masalahnya, atau setujui.
- **Lengkap**: semua pilihan dan rincian. Sakelarnya ada di tiap halaman dan diingat peramban.
- Hal yang menentukan hasil tidak boleh hilang di mode mudah: baris yang berubah tanpa diminta, biaya, dan galat tetap tampil.

## Tampilan
Pemilik merasa tampilan oranye dan krem terlalu kekuningan (2027-01-02). Sejak itu gambar yang membawa warna, antarmukanya tenang.
- **Warna:** kertas abu sejuk, tulisan tinta, satu hijau untuk pilihan dan tautan. Merah hanya untuk satu tindakan utama tiap layar (dan pesan galat). Kuning hanya berarti "giliranmu".
- **Ciri:** papan nama, judul Baloo, garis tinta di sekeliling gambar, dan balon ucapan saat bertanya atau saat agen melapor.
- **Satu bingkai:** semua halaman memakai lebar, tepi, ukuran huruf, dan jarak yang sama. Variabelnya di awal `app/app.css`.
- **Tidak dipakai:** emoji, gradasi, cahaya, kaca, kartu angka, lencana hiasan. Belum ada mode gelap.
- **Kehilangan:** yang bisa dikembalikan diberi tombol "Batalkan"; yang tidak bisa ditanyakan dulu. Ide dan catatan yang belum disimpan bertahan saat pindah halaman, tetapi hilang bila halaman dimuat ulang.
- **Akses:** kontras WCAG AA, fokus papan ketik terlihat, sasaran sentuh 44px, tanpa geser samping dari 320px, dan gerak dimatikan bila peramban meminta.

Komponen bersama di `app/app.css`. Pakai ini dulu sebelum membuat yang baru; `studio.css`, `series.css`, dan `style.css` hanya berisi yang khas halamannya.

| Kelas | Guna |
|---|---|
| `.lebar`, `.sempit`, `.judul-baris`, `.kembali` | Bingkai halaman, kolom baca, judul dengan tombol, jalan kembali |
| `.tombol`, `.utama`, `.tanda`, `.kecil`, `.tautan` | Tombol biasa, utama, giliranmu, kecil, dan yang tenang |
| `.stiker`, `.keping`, `.usul` | Tanda di gambar, pilihan tampilan, usulan isi |
| `.isian`, `.pilihan`, `.gaya` | Kolom formulir, susunannya, pilihan gaya bergambar |
| `.balon`, `.ajak` | Balon ucapan, dan balon di samping gambar |
| `.kisi`, `.kartu`, `.gambar`, `.daftar` | Kisi kartu bergambar, dan baris untuk yang belum bergambar |
| `.tinjau`, `.putus` | Halaman dua sisi, dan bilah keputusan yang selalu terlihat |
| `.pesan`, `.kosong`, `#kabar`, `dialog` | Galat, keadaan kosong, kabar singkat, jendela tanya |

## Agen
- Agen bawaan memakai LLM dari `.env` dan alat yang sama dengan MCP. Ia berhenti setelah `submit`, saat biaya per video habis, atau saat dihentikan.
- Tanpa kunci LLM, aplikasi tetap bisa dipakai untuk meninjau; agen luar melanjutkan lewat MCP dengan `start(id)`.
- Setelah draf disetujui, render final dijalankan kode, tanpa LLM.

## Keamanan
- Hanya mendengar di 127.0.0.1. Host selain localhost dan permintaan ubah dari situs lain ditolak.
- Nilai kunci bisa diisi, tetapi tidak pernah dikirim balik ke halaman.
- Hanya berkas hasil di `video/<id>/` yang bisa diambil.
