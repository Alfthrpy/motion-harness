---
id: SPEC-010
judul: Alat agen
milestone: M5
status: draf
---
# SPEC-010: Alat agen

Antarmuka yang membuat model murah terasa pintar: sedikit alat, umpan balik jelas, konteks kecil. Tersedia lewat MCP dan CLI dengan perilaku sama.

Drama baru dikerjakan [sutradara bertahap](SPEC-025-director.md) lebih dulu. Alat di bawah ini untuk agen bebas: bentuk lain, bahan baru, dan catatan pemilik. `stage agent <id> --free` melewati sutradara.

## Alat
| Alat | Guna |
|---|---|
| `start` | Membuat proyek video, mencatat kebutuhan pemilik |
| `search` | Mencari tokoh, set, gerak, dan modul; mengembalikan ringkasan dan gambar kecil |
| `write_direction` | Menyimpan dan memeriksa arahan |
| `voice` | Memeriksa penyedia, memilih suara, membuat audio |
| `preview` | Merender beberapa frame atau potongan pendek |
| `create` | Membuat gerak, properti, set, atau efek baru di karantina |
| `check` | Menjalankan pemeriksaan mutu |
| `render` | Membuat MP4 draf atau final |

## Aturan
- Setiap jawaban memuat langkah berikutnya yang disarankan dan dibatasi ukurannya. Detail disimpan di file.
- Pekerjaan lama berjalan di latar dan bisa ditanya kemajuannya.
- Keadaan proyek disimpan di file, sehingga agen yang lupa bisa memanggil `start` dengan nama yang sama untuk melanjutkan.
- Panduan dimuat per topik saat dibutuhkan. Panduan utama cukup satu halaman.
- Ada batas percobaan. Setelah habis, agen melapor dengan jujur apa yang gagal.
