---
id: SPEC-010
judul: Alat agen
milestone: M5
status: draf
---
# SPEC-010: Alat agen

Antarmuka yang membuat model murah terasa pintar: sedikit alat, umpan balik jelas, konteks kecil. Tersedia lewat MCP dan CLI dengan perilaku sama.

## Alat
| Alat | Guna |
|---|---|
| `mulai` | Membuat proyek video, mencatat kebutuhan pemilik |
| `cari` | Mencari tokoh, set, gerak, dan modul; mengembalikan ringkasan dan gambar kecil |
| `tulis_arahan` | Menyimpan dan memeriksa arahan |
| `suara` | Memeriksa penyedia, memilih suara, membuat audio |
| `lihat` | Merender beberapa frame atau potongan pendek |
| `buat` | Membuat gerak, properti, set, atau efek baru di karantina |
| `periksa` | Menjalankan pemeriksaan mutu |
| `render` | Membuat MP4 draf atau final |

## Aturan
- Setiap jawaban memuat langkah berikutnya yang disarankan dan dibatasi ukurannya. Detail disimpan di file.
- Pekerjaan lama berjalan di latar dan bisa ditanya kemajuannya.
- Keadaan proyek disimpan di file, sehingga agen yang lupa bisa memanggil `mulai` dengan nama yang sama untuk melanjutkan.
- Panduan dimuat per topik saat dibutuhkan. Panduan utama cukup satu halaman.
- Ada batas percobaan. Setelah habis, agen melapor dengan jujur apa yang gagal.
