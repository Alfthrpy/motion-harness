# 2027-01-02-08: episode "Yang Pegang Kunci"

## Posisi sekarang
- Tiket: T-061
- Terakhir berhasil: dua puluhan ide, empat naskah, satu revisi, satu episode 63 detik dengan suara ElevenLabs
- Sedang dicoba: -
- Langkah berikutnya: pemilik menilai; lalu perbaiki agen sutradara supaya tidak habis langkah

## Catatan
- `tools/script.py` memakai kunci `versions` padahal datanya `version`, jadi selalu berhenti sesudah versi pertama. Dibetulkan.
- `eleven_v3` nyaris tidak menghiraukan `speed`: baris 4,7 detik hanya menjadi 4,3.
- Agen sutradara memutar kunci di udara, karena pintu `pos_ronda@1` ada di dinding di belakang kamera. Lima set lain juga begitu.
- Agen berhenti di langkah ke-40: laporan mata terus menyebut "kunci terlalu kecil", dan render ditolak selama laporan itu belum bersih.

## Belum / jebakan
- Gerak tangan buatan agen pindah ke tangan kosong bila `hand` tidak diisi, sehingga "memutar kunci" dilakukan tangan yang tidak memegang kunci.
- Render yang ditolak karena laporan mata bisa menghabiskan semua langkah agen.
