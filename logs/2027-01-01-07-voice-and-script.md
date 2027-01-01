# 2027-01-01-07: suara, subtitle, dan naskah yang bisa diikuti

## Posisi sekarang
- Tiket: T-049 (cacat episode Ember), T-048 (ruang penulis)
- Terakhir berhasil: naskah `video/episode-dua/naskah.txt` dibacakan dalang polos, 109 detik
- Terakhir berhasil: final `episode-dua` 1080x1920, 30 fps, 115 detik, 3455 frame dalam 56 menit dengan `--samples 1`, tanpa peringatan
- Langkah berikutnya: cacat yang tersisa di `docs/defects/episode-ember.md` (K1, K3, H3, B6, C2)

## Catatan
- Pemilik: naskah tidak dimengerti, intonasi dan potongan kata tidak cocok, suaranya jelek. Penyebab di K-019.
- Dalang sekarang polos dengan 16 langkah. Subtitle per frasa. Panduan cerita meminta kalimat lisan yang utuh.
- Kalimat Ember naik dari 3,5 ke 7-11 kata, tetapi logika dan leluconnya masih lemah: ia membocorkan pembalikan dan menaruh petunjuk yang tidak masuk akal. Naskah yang dipakai ditulis agen pengembang, bukan Ember.
- Penyedia `kenari` ditulis, belum pernah menghasilkan suara: Kenari menjawab 402 saldo tidak cukup. TTS tidak termasuk paket.
- Bobot `latarDepan` 11 membuat kamera pasar memotret dari belakang dan tidak menolong warkop; kembali ke 5.

- Edge TTS dicoba atas permintaan pemilik: jalan tanpa kunci, tetapi suara Ardi sering menggantung dari cloud. Tidak dipasang.
- Ember menyutradarai `episode-dua`; agen pengembang memoles posisi, bidikan, dan gerak sesudahnya.
- Baru: benda `gorengan` dan `piring_kosong`, aksi `makan`. Diperbaiki: benda di tangan tokoh duduk tergambar di belakang badan; makanan yang habis muncul lagi di adegan berikutnya.

## Keputusan pemilik
- Dalang dipilih, dibandingkan dengan Edge: "masih bagus dalang sih jir".

- Draf `episode-dua` disetujui: "boleh lah hahaha". Lanjut final 1080p.

## Belum / jebakan
- Final dengan 5 sampel blur di cloud tanpa GPU hanya 0,27 fps (lebih dari 3 jam). Pakai `node tools/render.mjs <folder> --mode final --samples 1`, sekitar 1,1 fps; frame yang sudah jadi dilanjutkan bila terputus.
- K1 dan K3 di titik `kasir` belum beres; bobot kamera saja tidak cukup, kemungkinan letak `kasir` atau meja yang harus digeser.
- Hasil final 381 MB (crf 17). Untuk dikirim, dikodekan ulang ke crf 21 menjadi 56 MB.
