---
id: SPEC-016
judul: Aplikasi lokal
milestone: M5
status: draf
---
# SPEC-016: Aplikasi lokal

Permintaan pemilik (2027-01-01): ada antarmuka, cukup web di localhost dulu. Dibuka dengan `panggung app`.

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
Warna, garis, dan gambarnya dari warkop buatan mesin ini: dinding oranye, lambris hijau botol, papan nama merah, garis tinta tebal. Balon ucapan dipakai saat bertanya dan saat agen melapor.

## Agen
- Agen bawaan memakai LLM dari `.env` dan alat yang sama dengan MCP. Ia berhenti setelah `serahkan`, saat biaya per video habis, atau saat dihentikan.
- Tanpa kunci LLM, aplikasi tetap bisa dipakai untuk meninjau; agen luar melanjutkan lewat MCP dengan `mulai(id)`.
- Setelah draf disetujui, render final dijalankan kode, tanpa LLM.

## Keamanan
- Hanya mendengar di 127.0.0.1. Host selain localhost dan permintaan ubah dari situs lain ditolak.
- Nilai kunci bisa diisi, tetapi tidak pernah dikirim balik ke halaman.
- Hanya berkas hasil di `video/<id>/` yang bisa diambil.
