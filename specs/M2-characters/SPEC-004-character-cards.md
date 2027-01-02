---
id: SPEC-004
judul: Kartu tokoh
milestone: M2
status: draf
---
# SPEC-004: Kartu tokoh

Tokoh adalah file terkunci, bukan deskripsi di prompt. Inilah penjaga konsistensi.

## Isi kartu
- **Identitas:** nama, peran, sifat, cara bicara, kata khas.
- **Bentuk:** kepala, rambut, tubuh, pakaian, aksesori, dalam vektor berlapis.
- **Sudut:** depan, tiga perempat, samping, belakang; peralihannya dihitung, bukan ditukar.
- **Wajah:** rentang alis, kelopak, pupil, dan mulut yang masih terlihat sebagai tokoh ini.
- **Ciri pilihan:** `wajah.mata.bulu` (bulu mata), `wajah.mulut.warna` (bibir), `wajah.rona` (pipi), `kepala.anting` (`speckle` atau `cincin`). Tokoh yang harus terbaca perempuan tidak cukup hanya diberi rambut panjang.
- **Gerak:** berat, kecepatan, kelenturan, postur, kebiasaan kecil.
- **Suara:** pasangan untuk tiap penyedia, misalnya `{"dalang": "M2", "elevenlabs": "<voice_id>"}`.
- **Versi:** kartu yang disetujui tidak diubah; perubahan membuat versi baru.

## Aturan
- Setiap kartu menghasilkan **lembar tokoh**: semua sudut dan ekspresi dalam satu gambar. Pemilik menyetujui lembar ini.
- Ekspresi baru dirangkai dari rentang wajah yang sama. Di luar rentang adalah galat dengan batas yang benar.
- Ganti pakaian dan properti adalah varian kartu, bukan tokoh baru.
- Dua tokoh dalam satu video harus bisa dibedakan dari siluetnya.
- Figuran dibuat dari aturan yang sama dengan detail lebih sedikit.
