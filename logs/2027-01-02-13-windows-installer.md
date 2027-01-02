# 2027-01-02-13: pemasang Windows

## Posisi sekarang
- Tiket: T-063
- Terakhir berhasil: rilis `v0.1.0` terbit, 252 MB, dibangun dan dicoba di Windows
- Sedang dicoba: tidak ada. Sesi cloud tidak boleh memasang tag (403), jadi pemilik yang menerbitkan dari halaman rilis GitHub
- Langkah berikutnya: pemilik memasangnya di PC sendiri; pilih lisensi repo

## Catatan
- Render yang dilanjutkan berbeda sedikit di Windows. Dugaan pertama (kanvas di GPU) salah; penyebabnya unggahan tekstur pertama (K-026).
- `assets/catalog.json` berisi kategori buatan pemilik, jadi pembaruan tidak menimpanya.
- Rilis baru: naikkan versi di `pyproject.toml`, tulis `packaging/notes/v<versi>.md`, lalu dorong tag `v<versi>` atau buat rilis dengan tag itu di GitHub. Alurnya mengisi `.exe` dan catatannya.
