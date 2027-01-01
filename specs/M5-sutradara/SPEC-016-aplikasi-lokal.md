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
| Daftar video | Yang menunggu pemilik selalu paling atas |
| Video baru | Ide satu kalimat atau naskah jadi, lalu agen langsung bekerja |
| Tinjau | Cerita, papan cerita, atau draf; catatan menempel ke baris dan detik |
| Kelengkapan | Program yang kurang dan kunci API |

## Agen
- Agen bawaan memakai LLM dari `.env` dan alat yang sama dengan MCP. Ia berhenti setelah `serahkan`, saat biaya per video habis, atau saat dihentikan.
- Tanpa kunci LLM, aplikasi tetap bisa dipakai untuk meninjau; agen luar melanjutkan lewat MCP dengan `mulai(id)`.
- Setelah draf disetujui, render final dijalankan kode, tanpa LLM.

## Keamanan
- Hanya mendengar di 127.0.0.1. Host selain localhost dan permintaan ubah dari situs lain ditolak.
- Nilai kunci bisa diisi, tetapi tidak pernah dikirim balik ke halaman.
- Hanya berkas hasil di `video/<id>/` yang bisa diambil.
